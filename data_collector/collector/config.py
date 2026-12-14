"""读取 config/sources.yaml：defaults 里写公共参数，每个来源可以单独覆盖。"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from collector.http import FetchPolicy
from collector.plugins import get_plugin_class

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "sources.yaml"


@dataclass
class BreakerConf:
    captcha_cooldown_hours: float = 24
    captcha_manual_reset: bool = False      # true = 遇到验证码后必须人工 reset 才恢复
    structure_fail_threshold: int = 3
    structure_cooldown_hours: float = 6
    unavailable_fail_threshold: int = 5
    unavailable_cooldown_hours: float = 1
    max_cooldown_hours: float = 72


@dataclass
class SourceConfig:
    name: str
    plugin: str
    dataset: str
    policy: FetchPolicy
    breaker: BreakerConf
    enabled: bool = True
    schedule: bool = True                 # false = 只作为其他来源的回退，不单独定时跑
    interval_minutes: float = 60
    fallbacks: list[str] = field(default_factory=list)
    options: dict[str, Any] = field(default_factory=dict)
    stale_after_hours: float = 6
    max_interval_multiplier: float = 8
    backfill_chunk_hours: float = 24
    backfill_max_days: float = 7

    def public_dict(self) -> dict[str, Any]:
        """存进数据库的配置快照（不含任何令牌，令牌只在环境变量里）。"""
        return {
            "plugin": self.plugin, "dataset": self.dataset, "enabled": self.enabled,
            "schedule": self.schedule, "interval_minutes": self.interval_minutes,
            "fallbacks": self.fallbacks, "options": self.options,
        }


@dataclass
class AppConfig:
    sources: dict[str, SourceConfig]
    path: Path


def _deep_merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _build_source(raw: dict[str, Any]) -> SourceConfig:
    for key in ("name", "plugin", "dataset"):
        if not raw.get(key):
            raise ValueError(f"数据源配置缺少 {key}：{raw}")
    plugin_cls = get_plugin_class(raw["plugin"])
    ua = raw.get("user_agent")
    if not ua:
        raise ValueError(f"数据源 {raw['name']} 没有 user_agent。请在 defaults 里写一个诚实的标识（含联系方式）")
    jitter = raw.get("jitter_seconds", [1, 5])
    respect = raw.get("respect_robots_txt")
    policy = FetchPolicy(
        user_agent=ua,
        min_interval_seconds=float(raw.get("min_interval_seconds", 10)),
        jitter_seconds=(float(jitter[0]), float(jitter[1])),
        max_retries=int(raw.get("max_retries", 2)),
        backoff_base_seconds=float(raw.get("backoff_base_seconds", 2)),
        max_inline_wait_seconds=float(raw.get("max_inline_wait_seconds", 60)),
        timeout_seconds=float(raw.get("timeout_seconds", 20)),
        respect_robots_txt=plugin_cls.default_respect_robots if respect is None else bool(respect),
    )
    known = BreakerConf.__dataclass_fields__
    breaker = BreakerConf(**{k: v for k, v in (raw.get("breaker") or {}).items() if k in known})
    return SourceConfig(
        name=raw["name"],
        plugin=raw["plugin"],
        dataset=raw["dataset"],
        policy=policy,
        breaker=breaker,
        enabled=bool(raw.get("enabled", True)),
        schedule=bool(raw.get("schedule", True)),
        interval_minutes=float(raw.get("interval_minutes", 60)),
        fallbacks=list(raw.get("fallbacks") or []),
        options=dict(raw.get("options") or {}),
        stale_after_hours=float(raw.get("stale_after_hours", 6)),
        max_interval_multiplier=float(raw.get("max_interval_multiplier", 8)),
        backfill_chunk_hours=float(raw.get("backfill_chunk_hours", 24)),
        backfill_max_days=float(raw.get("backfill_max_days", 7)),
    )


def load_config(path: str | Path | None = None) -> AppConfig:
    path = Path(path) if path else DEFAULT_CONFIG_PATH
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return config_from_dict(data, path)


def config_from_dict(data: dict[str, Any], path: Path | None = None) -> AppConfig:
    defaults = data.get("defaults") or {}
    built: dict[str, SourceConfig] = {}
    for raw in data.get("sources") or []:
        cfg = _build_source(_deep_merge(defaults, raw))
        if cfg.name in built:
            raise ValueError(f"数据源名字重复：{cfg.name}")
        built[cfg.name] = cfg
    for cfg in built.values():
        for fb in cfg.fallbacks:
            if fb not in built:
                raise ValueError(f"{cfg.name} 的回退来源 {fb} 不存在")
            if fb == cfg.name:
                raise ValueError(f"{cfg.name} 不能把自己当回退来源")
            if built[fb].dataset != cfg.dataset:
                raise ValueError(f"{cfg.name} 的回退来源 {fb} 属于不同的数据集，不能混用")
    return AppConfig(sources=built, path=Path(path) if path else DEFAULT_CONFIG_PATH)
