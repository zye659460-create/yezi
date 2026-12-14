"""判断器：对一批抓取结果给出 ACCEPT / QUARANTINE / REJECT，并说明依据。

它是纯函数式的：同样的输入（JudgeInput）永远得到同样的结论，
所以每次判断的输入都会存进数据库，事后可以原样重放、对照人工标注复核。
"""

from __future__ import annotations

import math
import statistics
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from typing import Any

from collector.judge.rules import SEVERITY, RuleConf, RuleSet, load_rules
from collector.models import as_utc


@dataclass
class Hit:
    rule_id: str
    verdict: str
    desc: str
    index: int | None = None        # 第几条记录；整批规则为 None
    item_key: str | None = None
    evidence: dict[str, Any] = field(default_factory=dict)


@dataclass
class JudgeInput:
    page_class: str
    records: list[dict[str, Any]]               # Record.to_json() 的列表
    history: dict[str, list[float]]             # "item_key|metric" -> 最近的已接受值（旧→新）
    recent_batch_sizes: list[int]               # 最近几次成功运行的条数
    collected_at: str                           # ISO 时间
    window_start: str | None = None             # 请求的时间窗口起点（快照型来源为空）

    def to_json(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "JudgeInput":
        return cls(
            page_class=data.get("page_class", "normal"),
            records=list(data.get("records") or []),
            history={k: list(v) for k, v in (data.get("history") or {}).items()},
            recent_batch_sizes=list(data.get("recent_batch_sizes") or []),
            collected_at=data["collected_at"],
            window_start=data.get("window_start"),
        )


@dataclass
class JudgeReport:
    verdict: str                                # 整批结论
    record_verdicts: list[str]                  # 每条记录的结论
    hits: list[Hit]

    def counts(self) -> dict[str, int]:
        out = {"ACCEPT": 0, "WARN": 0, "QUARANTINE": 0, "REJECT": 0}
        for v in self.record_verdicts:
            out[v] += 1
        return out

    def hits_json(self) -> list[dict[str, Any]]:
        return [asdict(h) for h in self.hits]

    def explain_zh(self) -> str:
        c = self.counts()
        lines = [
            f"整批结论：{self.verdict}（接受 {c['ACCEPT'] + c['WARN']} 条，"
            f"隔离 {c['QUARANTINE']} 条，拒收 {c['REJECT']} 条）"
        ]
        if not self.hits:
            lines.append("没有命中任何规则。")
        for h in self.hits:
            where = "整批" if h.index is None else f"第{h.index + 1}条 item={h.item_key}"
            ev = "，".join(f"{k}={v}" for k, v in h.evidence.items())
            lines.append(f"[{h.verdict}] {h.rule_id} {where}：{h.desc}｜证据：{ev}")
        return "\n".join(lines)


def _worst(verdicts: list[str], default: str = "ACCEPT") -> str:
    if not verdicts:
        return default
    return max(verdicts, key=lambda v: SEVERITY[v])


def _num(x: Any) -> float | None:
    if x is None or isinstance(x, bool):
        return None
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) else f


def _r(x: float) -> float:
    return round(x, 4)


class Judge:
    def __init__(self, ruleset: RuleSet | None = None) -> None:
        self.ruleset = ruleset or load_rules()

    @property
    def max_lookback(self) -> int:
        return 20

    def _rule(self, rule_id: str) -> RuleConf | None:
        conf = self.ruleset.rules.get(rule_id)
        return conf if conf and conf.enabled else None

    def _hit(self, hits: list[Hit], rule_id: str, *, index=None, item_key=None, **evidence) -> None:
        conf = self._rule(rule_id)
        if conf is None:
            return
        hits.append(Hit(rule_id, conf.verdict, conf.desc, index, item_key, evidence))

    def evaluate(self, inp: JudgeInput) -> JudgeReport:
        hits: list[Hit] = []
        records = inp.records
        n = len(records)
        collected_at = as_utc(datetime.fromisoformat(inp.collected_at))
        window_start = as_utc(datetime.fromisoformat(inp.window_start)) if inp.window_start else None

        # ---------- 整批规则 ----------
        if inp.page_class != "normal":
            self._hit(hits, "B01_PAGE_NOT_NORMAL", page_class=inp.page_class)
        if inp.page_class == "normal" and n == 0:
            self._hit(hits, "B02_EMPTY_BATCH", record_count=0)

        conf = self._rule("B03_MOSTLY_ZERO")
        if conf and n >= conf.params.get("min_records", 5):
            values = [_num(r.get("value")) for r in records]
            numeric = [v for v in values if v is not None]
            if numeric:
                zero_ratio = sum(1 for v in numeric if v == 0) / len(numeric)
                if zero_ratio > conf.params.get("max_zero_ratio", 0.8):
                    self._hit(hits, "B03_MOSTLY_ZERO", zero_ratio=_r(zero_ratio),
                              threshold=conf.params.get("max_zero_ratio", 0.8), record_count=n)

        conf = self._rule("B04_BATCH_SIZE_DROP")
        if conf and n > 0 and len(inp.recent_batch_sizes) >= conf.params.get("min_history", 3):
            median = statistics.median(inp.recent_batch_sizes)
            drop = conf.params.get("max_drop_ratio", 0.7)
            if median > 0 and n < median * (1 - drop):
                self._hit(hits, "B04_BATCH_SIZE_DROP", record_count=n,
                          history_median=_r(median), min_allowed=_r(median * (1 - drop)))

        # ---------- 单条规则 ----------
        r04 = self._rule("R04_ZERO_AFTER_HIGH")
        r05 = self._rule("R05_ABNORMAL_JUMP")
        r06 = self._rule("R06_FUTURE_TIMESTAMP")
        r07 = self._rule("R07_BEFORE_WINDOW")
        seen: set[tuple] = set()

        for i, rec in enumerate(records):
            key = rec.get("item_key")
            metric = rec.get("metric")
            value = _num(rec.get("value"))
            observed_at = as_utc(datetime.fromisoformat(rec["observed_at"]))

            if key is None or str(key).strip() == "":
                self._hit(hits, "R01_KEY_MISSING", index=i, item_key=key)
            if value is None:
                self._hit(hits, "R02_VALUE_MISSING", index=i, item_key=key,
                          value_text=(rec.get("raw") or {}).get("value_text"))
            elif value < 0:
                self._hit(hits, "R03_VALUE_NEGATIVE", index=i, item_key=key, value=value)

            history = [h for h in (inp.history.get(f"{key}|{metric}") or []) if _num(h) is not None]
            if value is not None and history:
                median = statistics.median(history)
                if (r04 and value == 0 and len(history) >= r04.params.get("min_history", 3)
                        and median >= r04.params.get("min_median", 100)):
                    self._hit(hits, "R04_ZERO_AFTER_HIGH", index=i, item_key=key,
                              value=value, history_median=_r(median), history_count=len(history))
                if r05 and value > 0 and median > 0 and len(history) >= r05.params.get("min_history", 3):
                    factor = r05.params.get("factor", 20)
                    ratio = value / median
                    if ratio >= factor or ratio <= 1 / factor:
                        self._hit(hits, "R05_ABNORMAL_JUMP", index=i, item_key=key, value=value,
                                  history_median=_r(median), ratio=_r(ratio), factor=factor)

            if r06:
                tol = timedelta(minutes=r06.params.get("tolerance_minutes", 10))
                if observed_at > collected_at + tol:
                    self._hit(hits, "R06_FUTURE_TIMESTAMP", index=i, item_key=key,
                              observed_at=observed_at.isoformat(), collected_at=collected_at.isoformat())
            if r07 and window_start is not None:
                tol = timedelta(hours=r07.params.get("tolerance_hours", 24))
                if observed_at < window_start - tol:
                    self._hit(hits, "R07_BEFORE_WINDOW", index=i, item_key=key,
                              observed_at=observed_at.isoformat(), window_start=window_start.isoformat())

            dedup_key = (key, metric, observed_at)
            if dedup_key in seen:
                self._hit(hits, "R08_DUPLICATE_IN_BATCH", index=i, item_key=key,
                          observed_at=observed_at.isoformat())
            seen.add(dedup_key)

        record_verdicts = [
            _worst([h.verdict for h in hits if h.index == i]) for i in range(n)
        ]
        if n > 0 and all(v == "REJECT" for v in record_verdicts):
            self._hit(hits, "B05_ALL_RECORDS_REJECTED", record_count=n)

        batch_verdict = _worst([h.verdict for h in hits if h.index is None])
        if batch_verdict == "REJECT":
            record_verdicts = ["REJECT"] * n
        elif batch_verdict == "QUARANTINE":
            record_verdicts = [v if v == "REJECT" else "QUARANTINE" for v in record_verdicts]
        verdict = "ACCEPT" if batch_verdict == "WARN" else batch_verdict
        return JudgeReport(verdict=verdict, record_verdicts=record_verdicts, hits=hits)
