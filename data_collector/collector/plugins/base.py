"""数据源插件的基类和注册表。

写一个新数据源 = 写一个继承 SourcePlugin 的类，实现 fetch(window)。
插件只负责“取数 + 解析”；限流、熔断、补采、判断、入库都由 runner 统一处理。
"""

from __future__ import annotations

import importlib
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable

from collector.http import PoliteFetcher
from collector.judge.page import PageMarkers
from collector.models import FetchResult, Window

PLUGINS: dict[str, type["SourcePlugin"]] = {}


def register(name: str):
    def deco(cls: type["SourcePlugin"]) -> type["SourcePlugin"]:
        cls.plugin_name = name
        PLUGINS[name] = cls
        return cls
    return deco


def get_plugin_class(spec: str) -> type["SourcePlugin"]:
    """spec 可以是内置名（html_page），也可以是 '模块路径:类名'（my_plugins.shop:MyPlugin）。"""
    if spec in PLUGINS:
        return PLUGINS[spec]
    if ":" in spec:
        module_name, attr = spec.split(":", 1)
        cls = getattr(importlib.import_module(module_name), attr)
        if not (isinstance(cls, type) and issubclass(cls, SourcePlugin)):
            raise TypeError(f"{spec} 不是 SourcePlugin 的子类")
        return cls
    raise KeyError(f"未知插件：{spec}。内置插件有：{sorted(PLUGINS)}")


@dataclass
class PluginContext:
    source: str
    dataset: str
    options: dict[str, Any]
    markers: PageMarkers
    fetcher: PoliteFetcher | None
    now: Callable[[], datetime]


class SourcePlugin(ABC):
    plugin_name = "base"
    needs_network = True
    default_respect_robots = True

    def __init__(self, ctx: PluginContext) -> None:
        self.ctx = ctx
        self.options = ctx.options
        self.validate_options()

    @property
    def supports_backfill(self) -> bool:
        """能否按时间窗口取历史数据。能 = 失败恢复后可以补采；不能 = 缺口只能保留。"""
        return False

    def validate_options(self) -> None:
        """检查配置是否齐全，缺了就抛 ValueError（启动时就报错，而不是半夜跑挂）。"""

    def require_options(self, *names: str) -> None:
        missing = [n for n in names if self.options.get(n) in (None, "")]
        if missing:
            raise ValueError(f"数据源 {self.ctx.source} 缺少配置项：{missing}")

    def check_ready(self) -> None:
        """发请求前的检查（例如有没有授权令牌）。不满足就抛 AuthRequired，不会发出任何请求。"""

    @abstractmethod
    def fetch(self, window: Window) -> FetchResult:
        """取一个时间窗口的数据。遇到问题抛 collector.errors 里的错误，不要自己吞掉。"""

    def on_committed(self, result: FetchResult) -> None:
        """数据已入库后的回调（例如把已导入的文件挪走）。"""

    def on_rejected(self, result: FetchResult, reason: str) -> None:
        """数据被判断器拒收后的回调。"""
