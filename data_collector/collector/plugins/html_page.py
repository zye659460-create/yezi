"""公开 HTML 页面插件：按 CSS 选择器取条目和数值。

配置示例（config/sources.yaml）：
    plugin: html_page
    options:
      url: https://example.com/ranking
      item_selector: "ul.ranking > li"       # 每个条目
      metric: heat
      fields:
        item_key: {selector: "a.title", attr: "href"}
        value:    {selector: ".heat"}
        title:    {selector: "a.title"}      # 其他字段会存进 raw
      max_missing_ratio: 0.5                 # 超过一半条目缺字段 → 判定结构变化
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from bs4 import BeautifulSoup

from collector.errors import AuthRequired, CaptchaDetected, StructureChanged
from collector.judge.page import PageMarkers, classify_page
from collector.models import FetchResult, Record, Window
from collector.parsing import parse_number
from collector.plugins.base import SourcePlugin, register


def _extract(element, spec: dict[str, Any] | str | None) -> str | None:
    if spec is None:
        return None
    if isinstance(spec, str):
        spec = {"selector": spec}
    selector = spec.get("selector")
    node = element.select_one(selector) if selector else element
    if node is None:
        return None
    attr = spec.get("attr")
    if attr:
        value = node.get(attr)
        return str(value).strip() if value is not None else None
    text = node.get_text(" ", strip=True)
    return text if text != "" else None


def parse_html_items(
    html: str,
    options: dict[str, Any],
    *,
    observed_at: datetime,
    markers: PageMarkers,
    status: int = 200,
    url: str | None = None,
    raw_extra: dict[str, Any] | None = None,
) -> FetchResult:
    soup = BeautifulSoup(html, "html.parser")
    item_selector = options["item_selector"]
    items = soup.select(item_selector)
    if not items:
        page_class, hits = classify_page(html, status, markers=markers, data_missing=True)
        if page_class == "captcha":
            raise CaptchaDetected(f"页面上没有数据且出现验证码标记：{hits[:3]}", http_status=status, url=url, sample=html)
        if page_class == "login_wall":
            raise AuthRequired(f"页面上没有数据且要求登录：{hits[:3]}", http_status=status, url=url, sample=html)
        raise StructureChanged(
            f"选择器 {item_selector!r} 没有匹配到任何条目（页面类型：{page_class}），可能是页面改版",
            http_status=status, url=url, sample=html,
        )

    fields = options.get("fields") or {}
    metric = options.get("metric", "value")
    records: list[Record] = []
    broken = 0
    for el in items:
        key = _extract(el, fields.get("item_key"))
        value_text = _extract(el, fields.get("value"))
        raw = {"value_text": value_text}
        for name, spec in fields.items():
            if name not in ("item_key", "value"):
                raw[name] = _extract(el, spec)
        if raw_extra:
            raw.update(raw_extra)
        if key is None or value_text is None:
            broken += 1
        records.append(Record(
            item_key=key,
            metric=metric,
            value=parse_number(value_text),   # 解析不了就是 None，交给判断器拒收，绝不写 0
            observed_at=observed_at,
            raw=raw,
        ))

    ratio = broken / len(items)
    if ratio > float(options.get("max_missing_ratio", 0.5)):
        raise StructureChanged(
            f"{len(items)} 个条目中有 {broken} 个缺少标识或数值字段（{ratio:.0%}），可能是页面改版",
            http_status=status, url=url, sample=html,
        )
    return FetchResult(records=records, page_class="normal", http_status=status, url=url, sample=html)


@register("html_page")
class HtmlPagePlugin(SourcePlugin):
    def validate_options(self) -> None:
        self.require_options("url", "item_selector", "fields")
        fields = self.options["fields"]
        if "item_key" not in fields or "value" not in fields:
            raise ValueError(f"数据源 {self.ctx.source} 的 fields 必须包含 item_key 和 value")

    def fetch(self, window: Window) -> FetchResult:
        resp = self.ctx.fetcher.get(self.options["url"])
        return parse_html_items(
            resp.text, self.options,
            observed_at=window.end, markers=self.ctx.markers,
            status=resp.status_code, url=str(resp.url),
        )
