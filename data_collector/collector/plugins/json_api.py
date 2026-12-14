"""公开 JSON 接口插件。

配置示例：
    plugin: json_api
    options:
      url: https://api.example.com/trends
      params: {category: beauty, from: "{start}", to: "{end}"}   # {start}/{end} 会替换成时间窗口
      window_params: true          # 接口支持按时间段查询 → 失败恢复后可以补采
      items_path: data.items       # 条目列表所在位置
      item_key_path: id
      value_path: stats.heat
      observed_at_path: date       # 可选；不写则用采集时刻（快照）
      metric: heat
      timezone: Asia/Tokyo         # 接口返回的时间不带时区时按这个解释
"""

from __future__ import annotations

import json
from typing import Any

from collector.errors import AuthRequired, CaptchaDetected, StructureChanged
from collector.judge.page import classify_page
from collector.models import FetchResult, Record, Window
from collector.parsing import MISSING, get_path, parse_datetime, parse_number
from collector.plugins.base import SourcePlugin, register


def _fmt(template: Any, window: Window) -> Any:
    if not isinstance(template, str):
        return template
    return (
        template.replace("{start}", window.start.isoformat())
        .replace("{end}", window.end.isoformat())
        .replace("{start_date}", window.start.date().isoformat())
        .replace("{end_date}", window.end.date().isoformat())
        .replace("{start_ts}", str(int(window.start.timestamp())))
        .replace("{end_ts}", str(int(window.end.timestamp())))
    )


@register("json_api")
class JsonApiPlugin(SourcePlugin):
    def validate_options(self) -> None:
        self.require_options("url", "items_path", "item_key_path", "value_path")

    @property
    def supports_backfill(self) -> bool:
        return bool(self.options.get("window_params"))

    def auth_headers(self) -> dict[str, str]:
        return {}

    def fetch(self, window: Window) -> FetchResult:
        params = {k: _fmt(v, window) for k, v in (self.options.get("params") or {}).items()}
        headers = {**(self.options.get("headers") or {}), **self.auth_headers()}
        resp = self.ctx.fetcher.get(_fmt(self.options["url"], window), params=params or None, headers=headers or None)
        status, url = resp.status_code, str(resp.url)
        try:
            data = resp.json()
        except (ValueError, json.JSONDecodeError):
            page_class, hits = classify_page(resp.text, status, markers=self.ctx.markers, data_missing=True)
            if page_class == "captcha":
                raise CaptchaDetected(f"接口返回了验证页面：{hits[:3]}", http_status=status, url=url, sample=resp.text)
            if page_class == "login_wall":
                raise AuthRequired(f"接口返回了登录页面：{hits[:3]}", http_status=status, url=url, sample=resp.text)
            raise StructureChanged("接口没有返回 JSON，可能接口已变化", http_status=status, url=url, sample=resp.text)
        return self.parse(data, window, status=status, url=url)

    def parse(self, data: Any, window: Window, *, status: int = 200, url: str | None = None) -> FetchResult:
        sample = json.dumps(data, ensure_ascii=False)[:200_000]
        items = get_path(data, self.options["items_path"])
        if items is MISSING or not isinstance(items, list):
            raise StructureChanged(
                f"在 JSON 里找不到条目列表 {self.options['items_path']!r}，可能接口字段改了",
                http_status=status, url=url, sample=sample,
            )
        if not items and self.supports_backfill:
            # 结构完好、按时间段查询返回空列表：这段时间确实没有数据，不算错误
            return FetchResult(records=[], empty_ok=True, http_status=status, url=url, sample=sample,
                               notes=[f"{window.start:%Y-%m-%d %H:%M}~{window.end:%Y-%m-%d %H:%M} 接口返回 0 条"])
        metric = self.options.get("metric", "value")
        tz = self.options.get("timezone", "UTC")
        obs_path = self.options.get("observed_at_path")
        records: list[Record] = []
        broken = 0
        notes: list[str] = []
        for i, item in enumerate(items):
            key = get_path(item, self.options["item_key_path"])
            raw_value = get_path(item, self.options["value_path"])
            if key is MISSING or raw_value is MISSING:
                broken += 1
            observed_at = window.end
            if obs_path:
                obs_raw = get_path(item, obs_path)
                observed_at = None if obs_raw is MISSING else parse_datetime(obs_raw, tz)
                if observed_at is None:
                    broken += 1
                    notes.append(f"第{i + 1}条缺少可解析的观测时间，已跳过（不猜测时间）")
                    continue
            records.append(Record(
                item_key=None if key is MISSING or key is None else str(key),
                metric=metric,
                value=None if raw_value is MISSING else parse_number(raw_value),
                observed_at=observed_at,
                raw={"value_text": None if raw_value is MISSING else raw_value},
            ))
        if items and broken / len(items) > float(self.options.get("max_missing_ratio", 0.5)):
            raise StructureChanged(
                f"{len(items)} 个条目中有 {broken} 个缺少关键字段，可能接口字段改了",
                http_status=status, url=url, sample=sample,
            )
        return FetchResult(records=records, http_status=status, url=url, sample=sample, notes=notes)
