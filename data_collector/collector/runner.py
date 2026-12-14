"""调度与执行：每种错误对应固定动作，全部写进数据库，可查可复核。

| 情况                     | 动作                                                                 |
|--------------------------|----------------------------------------------------------------------|
| 429 请求过于频繁         | 抓取器内按 Retry-After + 指数退避少量重试；仍不行则本次放弃，         |
|                          | 记录 next_allowed_at，并把该来源的调度间隔翻倍（上限可配，成功后减半） |
| 401 / 403 / 缺令牌 / 登录墙 | 立刻停止，标记“等待授权”，之后不再请求，直到执行 auth-done         |
| robots.txt 不允许        | 同上，停止并说明原因                                                 |
| 验证码 / 人机验证        | 熔断：暂停该来源（冷却期可配），保留最后一次成功数据，标记“数据已过期” |
| 页面结构变化 / 判断器拒收 | 不写入任何数值，保存诊断样本；连续 N 次后熔断                         |
| 5xx / 超时 / 网络错误    | 尝试回退来源（其他公开来源或手动导入）；连续 N 次后短暂熔断           |
| 连续失败                 | 记录错误类型、连续次数、最后成功时间、缺口时段；                      |
|                          | 恢复后：支持按时间段取数的来源自动补采，快照型来源把缺口标为“无法补采” |
"""

from __future__ import annotations

import random
import time
import traceback
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Callable

import httpx

from collector.config import AppConfig, SourceConfig
from collector.errors import CollectorError, JudgeRejected
from collector.http import PoliteFetcher
from collector.judge.engine import Judge, JudgeInput, JudgeReport
from collector.models import ERROR_LABELS_ZH, ErrorKind, FetchResult, Window, utcnow
from collector.plugins import PluginContext, SourcePlugin, get_plugin_class
from collector.storage.repo import Repo

STOP_KINDS = {ErrorKind.AUTH_REQUIRED, ErrorKind.FORBIDDEN, ErrorKind.ROBOTS_DISALLOWED}
SAMPLE_KINDS = {
    ErrorKind.CAPTCHA, ErrorKind.STRUCTURE_CHANGED, ErrorKind.JUDGE_REJECTED,
    ErrorKind.FORBIDDEN, ErrorKind.AUTH_REQUIRED, ErrorKind.INTERNAL,
}


@dataclass
class RunReport:
    source: str
    status: str                      # success / no_data / failed / skipped
    run_id: int | None = None
    error_kind: str | None = None
    message: str = ""
    accepted: int = 0
    quarantined: int = 0
    rejected: int = 0
    requests: int = 0
    judgment_ids: list[int] = field(default_factory=list)
    diagnostic_id: int | None = None
    gaps_resolved: int = 0
    fallback_for: str | None = None
    fallbacks: list["RunReport"] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def summary_zh(self, indent: str = "") -> str:
        prefix = f"{indent}[{self.source}]" + (f"（作为 {self.fallback_for} 的回退）" if self.fallback_for else "")
        if self.status == "success":
            line = (f"{prefix} 成功：接受 {self.accepted} 条，隔离 {self.quarantined} 条，拒收 {self.rejected} 条，"
                    f"请求 {self.requests} 次")
            if self.gaps_resolved:
                line += f"，处理了 {self.gaps_resolved} 个缺口"
        elif self.status == "no_data":
            line = f"{prefix} 没有新数据" + (f"：{'；'.join(self.notes)}" if self.notes else "")
        elif self.status == "skipped":
            line = f"{prefix} 跳过：{self.message}"
        else:
            label = ERROR_LABELS_ZH.get(self.error_kind or "", self.error_kind)
            line = f"{prefix} 失败（{label}）：{self.message}"
            if self.diagnostic_id:
                line += f"｜诊断样本 #{self.diagnostic_id}"
        if self.judgment_ids:
            line += f"｜判断记录 #{', #'.join(map(str, self.judgment_ids))}"
        lines = [line]
        for fb in self.fallbacks:
            lines.append(fb.summary_zh(indent + "    ↳ "))
        return "\n".join(lines)


class Runner:
    LEASE_SECONDS = 1800

    def __init__(
        self,
        config: AppConfig,
        repo: Repo,
        judge: Judge,
        *,
        now: Callable[[], datetime] = utcnow,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
        rng: random.Random | None = None,
    ) -> None:
        self.config = config
        self.repo = repo
        self.judge = judge
        self.now = now
        self.transport = transport
        self.sleep = sleep
        self.monotonic = monotonic
        self.rng = rng or random.Random()
        self.repo.sync_sources(config.sources.values(), now())

    # ---------- 插件 ----------
    def make_plugin(self, cfg: SourceConfig) -> SourcePlugin:
        cls = get_plugin_class(cfg.plugin)
        fetcher = None
        if cls.needs_network:
            fetcher = PoliteFetcher(
                cfg.name, cfg.policy, self.judge.ruleset.markers,
                transport=self.transport, sleep=self.sleep, monotonic=self.monotonic,
                wall_clock=self.now, rng=self.rng,
            )
        ctx = PluginContext(cfg.name, cfg.dataset, cfg.options, self.judge.ruleset.markers, fetcher, self.now)
        return cls(ctx)

    # ---------- 调度 ----------
    def due_sources(self, now: datetime | None = None) -> list[str]:
        now = now or self.now()
        due = []
        for name, cfg in self.config.sources.items():
            if not cfg.enabled or not cfg.schedule:
                continue
            st = self.repo.get_state(name)
            last = st["last_attempt_at"]
            interval = timedelta(minutes=cfg.interval_minutes * (st["interval_multiplier"] or 1.0))
            if last is None or now >= last + interval:
                due.append(name)
        return due

    def run_due(self) -> list[RunReport]:
        reports = []
        for name in self.due_sources():
            reports.append(self.run_source(name))
        return reports

    # ---------- 单个来源 ----------
    def run_source(self, name: str, *, fallback_for: str | None = None, _depth: int = 0) -> RunReport:
        cfg = self.config.sources[name]
        now = self.now()
        if not cfg.enabled:
            return RunReport(name, "skipped", message="已在配置中停用", fallback_for=fallback_for)
        st = self.repo.get_state(name)

        skip: tuple[str, str] | None = None
        if st["needs_auth"]:
            skip = ("needs_auth", f"等待授权：{st['needs_auth_reason']}（授权后执行 auth-done {name}）")
        elif st["breaker"] == "open":
            resume = st["resume_after"]
            if resume is None or now < resume:
                when = "需要人工执行 reset" if resume is None else f"{resume:%Y-%m-%d %H:%M} UTC 后自动试探恢复"
                skip = ("circuit_open", f"熔断中（{st['breaker_reason']}），{when}")
            else:
                self.repo.update_state(name, breaker="half_open")
        elif st["next_allowed_at"] and now < st["next_allowed_at"]:
            skip = ("rate_limit_cooldown", f"限流冷却中，{st['next_allowed_at']:%Y-%m-%d %H:%M:%S} UTC 之前不请求")

        if skip:
            report = self._record_skip(cfg, st, now, skip[0], skip[1], fallback_for)
            return self._fallback(cfg, report, _depth)

        if not self.repo.try_lease(name, now, self.LEASE_SECONDS):
            return RunReport(name, "skipped", message="另一个任务正在运行这个来源", fallback_for=fallback_for)
        try:
            report = self._execute(cfg, now, fallback_for)
        finally:
            self.repo.release_lease(name)
        if report.status == "failed":
            report = self._fallback(cfg, report, _depth)
        return report

    def _fallback(self, cfg: SourceConfig, report: RunReport, depth: int) -> RunReport:
        if depth >= 2 or not cfg.fallbacks:
            return report
        for fb in cfg.fallbacks:
            fr = self.run_source(fb, fallback_for=cfg.name, _depth=depth + 1)
            report.fallbacks.append(fr)
            if fr.status == "success":
                break
        return report

    def _is_stale(self, cfg: SourceConfig, st: dict, now: datetime, breaker: str | None = None) -> bool:
        if (breaker or st["breaker"]) == "open":
            return True
        last = st["last_success_at"]
        return last is None or now - last > timedelta(hours=cfg.stale_after_hours)

    def _record_skip(self, cfg, st, now, kind, message, fallback_for) -> RunReport:
        run_id = self.repo.start_run(cfg.name, cfg.dataset, now, status="skipped", fallback_for=fallback_for)
        self.repo.finish_run(run_id, finished_at=now, error_kind=kind, error_message=message)
        gap_start = st["last_window_end"] or (now - timedelta(minutes=cfg.interval_minutes))
        if gap_start < now:
            self.repo.open_or_extend_gap(cfg.name, gap_start, now, f"跳过：{kind}", now)
        self.repo.update_state(cfg.name, last_attempt_at=now, data_stale=self._is_stale(cfg, st, now))
        return RunReport(cfg.name, "skipped", run_id=run_id, error_kind=kind, message=message, fallback_for=fallback_for)

    def _plan_windows(self, cfg: SourceConfig, st: dict, plugin: SourcePlugin, now: datetime) -> list[Window]:
        interval = timedelta(minutes=cfg.interval_minutes)
        if not plugin.supports_backfill:
            return [Window(start=now - interval, end=now)]
        start = st["last_window_end"] or (now - interval)
        earliest = now - timedelta(days=cfg.backfill_max_days)
        if start < earliest:
            reason = f"超过最大补采范围（{cfg.backfill_max_days:g} 天），保留缺口"
            if self.repo.clip_pending_gaps(cfg.name, earliest, now, reason) == 0:
                self.repo.add_gap(cfg.name, start, earliest, "unrecoverable", reason, now)
            start = earliest
        chunk = timedelta(hours=cfg.backfill_chunk_hours)
        windows, s = [], start
        while s < now:
            e = min(s + chunk, now)
            windows.append(Window(s, e))
            s = e
        return windows or [Window(start, now)]

    def _judge(self, cfg: SourceConfig, plugin: SourcePlugin, run_id: int, result: FetchResult,
               window: Window, now: datetime) -> tuple[JudgeReport, int]:
        keys = {(r.item_key, r.metric) for r in result.records if r.item_key}
        inp = JudgeInput(
            page_class=result.page_class,
            records=[r.to_json() for r in result.records],
            history=self.repo.history_for(cfg.dataset, cfg.name, keys, self.judge.max_lookback),
            recent_batch_sizes=self.repo.recent_batch_sizes(cfg.name, 7),
            collected_at=now.isoformat(),
            window_start=window.start.isoformat() if plugin.supports_backfill else None,
        )
        report = self.judge.evaluate(inp)
        jid = self.repo.add_judgment(run_id, cfg.name, cfg.dataset, report.verdict, report.counts(),
                                     report.hits_json(), inp.to_json(), now)
        return report, jid

    def _execute(self, cfg: SourceConfig, now: datetime, fallback_for: str | None) -> RunReport:
        st = self.repo.get_state(cfg.name)
        run_id = self.repo.start_run(cfg.name, cfg.dataset, now, fallback_for=fallback_for)
        self.repo.update_state(cfg.name, last_attempt_at=now)
        report = RunReport(cfg.name, "running", run_id=run_id, fallback_for=fallback_for)
        plugin: SourcePlugin | None = None
        windows: list[Window] = []
        error: CollectorError | None = None
        try:
            plugin = self.make_plugin(cfg)
            plugin.check_ready()
            windows = self._plan_windows(cfg, st, plugin, now)
            got_data = False
            for window in windows:
                result = plugin.fetch(window)
                report.notes.extend(result.notes)
                if result.nothing_new:
                    continue
                got_data = True
                if result.records or not result.empty_ok:
                    jr, jid = self._judge(cfg, plugin, run_id, result, window, now)
                    report.judgment_ids.append(jid)
                    if jr.verdict == "REJECT":
                        rule_ids = sorted({h.rule_id for h in jr.hits if h.index is None})
                        reason = f"判断器整批拒收（判断记录 #{jid}，规则 {rule_ids}）"
                        plugin.on_rejected(result, reason)
                        raise JudgeRejected(reason, http_status=result.http_status, url=result.url, sample=result.sample)
                    hits_by_index: dict[int, list[dict]] = {}
                    for h in jr.hits_json():
                        if h["index"] is not None:
                            hits_by_index.setdefault(h["index"], []).append(h)
                    counts = self.repo.write_records(cfg.dataset, cfg.name, run_id, result.records,
                                                     jr.record_verdicts, hits_by_index, now)
                    report.accepted += counts["accepted"]
                    report.quarantined += counts["quarantined"]
                    report.rejected += counts["rejected"]
                plugin.on_committed(result)
                self.repo.update_state(cfg.name, last_window_end=window.end)
            report.status = "success" if got_data else "no_data"
            if got_data:
                self._on_success(cfg, plugin, now, report)
        except CollectorError as exc:
            error = exc
        except Exception as exc:  # 采集器自身的 bug：记录完整堆栈，不让整个调度崩掉
            error = CollectorError(f"{type(exc).__name__}: {exc}", sample=traceback.format_exc())
        finally:
            if plugin is not None and plugin.ctx.fetcher is not None:
                report.requests = plugin.ctx.fetcher.request_count
                plugin.ctx.fetcher.close()

        if error is not None:
            report.status = "failed"
            report.error_kind = error.kind.value
            report.message = error.message
            report.diagnostic_id = self._on_failure(cfg, run_id, error, now)

        self.repo.finish_run(
            run_id,
            finished_at=self.now(),
            status=report.status,
            error_kind=report.error_kind,
            error_message=report.message or None,
            http_status=getattr(error, "http_status", None),
            window_start=windows[0].start if windows else None,
            window_end=windows[-1].end if windows else None,
            requests_made=report.requests,
            records_accepted=report.accepted,
            records_quarantined=report.quarantined,
            records_rejected=report.rejected,
        )
        return report

    def _on_success(self, cfg: SourceConfig, plugin: SourcePlugin, now: datetime, report: RunReport) -> None:
        st = self.repo.get_state(cfg.name)
        self.repo.update_state(
            cfg.name,
            breaker="closed", breaker_reason=None, opened_at=None, resume_after=None, cooldown_hours=None,
            consecutive_failures=0, last_success_at=now, data_stale=False, next_allowed_at=None,
            interval_multiplier=max(1.0, (st["interval_multiplier"] or 1.0) / 2),
        )
        if plugin.supports_backfill:
            report.gaps_resolved = self.repo.resolve_gaps(
                cfg.name, "backfilled", f"来源恢复后已按时间窗口补采（截至 {now:%Y-%m-%d %H:%M} UTC）", now, upto=now)
        else:
            report.gaps_resolved = self.repo.resolve_gaps(
                cfg.name, "unrecoverable",
                "该来源只提供当前快照，失败期间的数据无法补采；缺口保留，不插值、不补假数据", now)

    def _on_failure(self, cfg: SourceConfig, run_id: int, exc: CollectorError, now: datetime) -> int | None:
        st = self.repo.get_state(cfg.name)
        kind = exc.kind
        b = cfg.breaker
        fails = (st["consecutive_failures"] or 0) + 1
        was_half_open = st["breaker"] == "half_open"
        upd: dict = {
            "consecutive_failures": fails,
            "last_error_kind": kind.value,
            "last_error_message": exc.message[:2000],
            "last_error_at": now,
        }

        diag_id = None
        if exc.sample is not None or kind in SAMPLE_KINDS:
            diag_id = self.repo.add_diagnostic(
                run_id=run_id, source=cfg.name, kind=kind.value, http_status=exc.http_status,
                url=exc.url, message=exc.message, sample=exc.sample, created_at=now,
            )

        open_hours: float | None = None
        manual_reset = False
        if kind == ErrorKind.RATE_LIMITED:
            upd["interval_multiplier"] = min(cfg.max_interval_multiplier, (st["interval_multiplier"] or 1.0) * 2)
            upd["next_allowed_at"] = now + timedelta(seconds=exc.retry_after or 0)
        elif kind in STOP_KINDS:
            upd["needs_auth"] = True
            upd["needs_auth_reason"] = exc.message
        elif kind == ErrorKind.CAPTCHA:
            open_hours = b.captcha_cooldown_hours
            manual_reset = b.captcha_manual_reset
        elif kind in (ErrorKind.STRUCTURE_CHANGED, ErrorKind.JUDGE_REJECTED, ErrorKind.INTERNAL):
            if fails >= b.structure_fail_threshold:
                open_hours = b.structure_cooldown_hours
        elif kind == ErrorKind.UNAVAILABLE:
            if fails >= b.unavailable_fail_threshold:
                open_hours = b.unavailable_cooldown_hours

        if was_half_open and kind not in STOP_KINDS:
            base = st["cooldown_hours"] or open_hours or 1.0
            open_hours = min(b.max_cooldown_hours, max(base * 2, open_hours or 0))
        if open_hours is not None:
            upd.update(
                breaker="open",
                breaker_reason=f"{ERROR_LABELS_ZH.get(kind.value, kind.value)}：{exc.message[:200]}",
                opened_at=now,
                cooldown_hours=open_hours,
                resume_after=None if manual_reset else now + timedelta(hours=open_hours),
            )

        upd["data_stale"] = self._is_stale(cfg, st, now, upd.get("breaker"))
        gap_start = st["last_window_end"] or (now - timedelta(minutes=cfg.interval_minutes))
        if gap_start < now:
            self.repo.open_or_extend_gap(cfg.name, gap_start, now, f"失败：{kind.value}", now)
        self.repo.update_state(cfg.name, **upd)
        return diag_id
