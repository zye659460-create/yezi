"""读 1688 的公开关键词页（s.1688.com/kq/-编码.html），拿货源标价、起订量、发货地、供应商。

这个目录是 1688 的 robots.txt 明确允许程序读取的；带条件的搜索页不允许，所以不碰。
页面里没有重量、尺码、成分，这三项要点进商品页或问厂家。
"""

from __future__ import annotations

import json
import re
from typing import Any

from collector.errors import StructureChanged

KEYWORD_URL = "https://s.1688.com/kq/-{code}.html"
_LOADER = "['home-seo-stream'] = "


def keyword_url(keyword: str) -> str:
    return KEYWORD_URL.format(code=keyword.encode("gbk").hex().upper())


def parse_offers(html: str, url: str | None = None) -> list[dict[str, Any]]:
    start = html.find(_LOADER)
    if start < 0:
        raise StructureChanged("1688 页面里找不到商品数据", url=url, sample=html)
    try:
        # 数据是「JSON 字符串里再包一层 JSON」，所以解两次
        text = json.JSONDecoder().raw_decode(html[start + len(_LOADER):])[0]
        products = json.loads(text)["search"]["products"]
    except (ValueError, KeyError, TypeError) as exc:
        raise StructureChanged(f"1688 商品数据解析失败：{exc}", url=url, sample=html) from exc
    offers = []
    for p in products:
        if p.get("isAd") or not p.get("priceMin"):      # 广告位和没标价的不要
            continue
        offers.append({
            "id": p["productId"], "title": p["title"], "price": float(p["priceMin"]),
            "price_max": float(p.get("priceMax") or p["priceMin"]), "moq": p.get("moq"), "unit": p.get("unit"),
            "sold": p.get("monthlySalesText"), "repeat_rate": p.get("repeatRate"),
            "supplier": p.get("supplierName"), "years": p.get("membershipYears"),
            "city": p.get("shipFromCity"), "url": p["detailUrl"],
        })
    if not offers:
        raise StructureChanged("1688 页面里没有任何带价格的商品", url=url, sample=html)
    return offers


def fetch_offers(fetcher, keyword: str) -> list[dict[str, Any]]:
    url = keyword_url(keyword)
    return parse_offers(fetcher.get(url).text, url)
