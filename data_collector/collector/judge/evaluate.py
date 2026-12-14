"""判断器的复核：用“标准答案集”和“人工反馈”检验判断器到底准不准。

- golden/judge_cases.yaml 里每个用例写明输入和应得结论；
- 人工在 judgments 表里标注过的记录（feedback 命令）也会被重放复核；
- 输出逐条对照表 + 混淆矩阵，任何一条不通过都会列出命中的规则，方便改规则表。
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from collector.judge.engine import Judge, JudgeInput
from collector.judge.page import PageMarkers, classify_page

DEFAULT_GOLDEN_PATH = Path(__file__).resolve().parents[2] / "golden" / "judge_cases.yaml"


@dataclass
class EvalRow:
    kind: str        # judge / page / feedback
    name: str
    expected: str
    got: str
    passed: bool
    detail: str = ""


def load_golden(path: str | Path | None = None) -> dict[str, Any]:
    path = Path(path) if path else DEFAULT_GOLDEN_PATH
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    data["_base_dir"] = path.parent
    return data


def _normalize_input(raw: dict[str, Any]) -> JudgeInput:
    data = dict(raw)
    data.setdefault("page_class", "normal")
    data.setdefault("history", {})
    data.setdefault("recent_batch_sizes", [])
    records = []
    for r in data.get("records") or []:
        r = dict(r)
        r.setdefault("metric", "heat")
        r.setdefault("raw", {})
        r.setdefault("observed_at", data["collected_at"])
        records.append(r)
    data["records"] = records
    return JudgeInput.from_json(data)


def eval_judge_cases(judge: Judge, cases: list[dict[str, Any]]) -> list[EvalRow]:
    rows = []
    for case in cases or []:
        expect = case.get("expect") or {}
        report = judge.evaluate(_normalize_input(case["input"]))
        hit_ids = {h.rule_id for h in report.hits}
        problems = []
        if expect.get("verdict") and report.verdict != expect["verdict"]:
            problems.append(f"整批结论应为 {expect['verdict']}，实际 {report.verdict}")
        if "record_verdicts" in expect and report.record_verdicts != list(expect["record_verdicts"]):
            problems.append(f"逐条结论应为 {expect['record_verdicts']}，实际 {report.record_verdicts}")
        missing = set(expect.get("must_hit") or []) - hit_ids
        if missing:
            problems.append(f"应命中但没命中：{sorted(missing)}")
        unexpected = set(expect.get("must_not_hit") or []) & hit_ids
        if unexpected:
            problems.append(f"不应命中却命中：{sorted(unexpected)}")
        rows.append(EvalRow(
            kind="judge",
            name=case.get("name", "?"),
            expected=expect.get("verdict", "-"),
            got=report.verdict,
            passed=not problems,
            detail="；".join(problems) if problems else f"命中规则：{sorted(hit_ids) or '无'}",
        ))
    return rows


def eval_page_cases(markers: PageMarkers, cases: list[dict[str, Any]], base_dir: Path) -> list[EvalRow]:
    rows = []
    for case in cases or []:
        if "file" in case:
            text = (Path(base_dir) / case["file"]).read_text(encoding="utf-8")
        else:
            text = case.get("text", "")
        got, hits = classify_page(
            text, case.get("status", 200), markers=markers, data_missing=bool(case.get("data_missing"))
        )
        expected = case["expect"]
        rows.append(EvalRow(
            kind="page",
            name=case.get("name", case.get("file", "?")),
            expected=expected,
            got=got,
            passed=got == expected,
            detail=f"命中标记：{hits[:3] or '无'}",
        ))
    return rows


def eval_feedback(judge: Judge, labeled: list[dict[str, Any]]) -> list[EvalRow]:
    """labeled: judgments 表里有 human_label 的行（含 input、human_label、id）。"""
    rows = []
    for j in labeled:
        report = judge.evaluate(JudgeInput.from_json(j["input"]))
        rows.append(EvalRow(
            kind="feedback",
            name=f"判断#{j['id']} {j.get('source', '')}",
            expected=j["human_label"],
            got=report.verdict,
            passed=report.verdict == j["human_label"],
            detail=(j.get("human_note") or "") + f"｜命中规则：{sorted({h.rule_id for h in report.hits}) or '无'}",
        ))
    return rows


def confusion(rows: list[EvalRow]) -> Counter:
    return Counter((r.expected, r.got) for r in rows)
