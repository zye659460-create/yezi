"""读取规则表 config/judge_rules.yaml。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from collector.judge.page import PageMarkers

VERDICTS = ("ACCEPT", "WARN", "QUARANTINE", "REJECT")
SEVERITY = {v: i for i, v in enumerate(VERDICTS)}

DEFAULT_RULES_PATH = Path(__file__).resolve().parents[2] / "config" / "judge_rules.yaml"


@dataclass
class RuleConf:
    rule_id: str
    scope: str
    verdict: str
    desc: str
    enabled: bool = True
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class RuleSet:
    markers: PageMarkers
    rules: dict[str, RuleConf]


def load_rules(path: str | Path | None = None) -> RuleSet:
    path = Path(path) if path else DEFAULT_RULES_PATH
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    rules: dict[str, RuleConf] = {}
    for rule_id, conf in (data.get("rules") or {}).items():
        verdict = str(conf.get("verdict", "QUARANTINE")).upper()
        if verdict not in SEVERITY:
            raise ValueError(f"规则 {rule_id} 的 verdict={verdict} 不合法，只能是 {VERDICTS}")
        scope = conf.get("scope", "record")
        if scope not in ("batch", "record"):
            raise ValueError(f"规则 {rule_id} 的 scope={scope} 不合法，只能是 batch 或 record")
        rules[rule_id] = RuleConf(
            rule_id=rule_id,
            scope=scope,
            verdict=verdict,
            desc=conf.get("desc", ""),
            enabled=bool(conf.get("enabled", True)),
            params=dict(conf.get("params") or {}),
        )
    return RuleSet(markers=PageMarkers.from_dict(data.get("page_markers")), rules=rules)
