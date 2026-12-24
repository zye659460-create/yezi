"""抓乐天市场的公开类目页（www.rakuten.co.jp/category/编号/）。

每个类目页自带一段 JSON，里面有两份数据：
- 该类目当天的销量排行前 100（名次、上次名次、商品名、价格）；
- 默认排序的 45 个商品（评价数、尺码、颜色、材质、原产国等标签）。

只读公开页面，沿用 collector 的“礼貌抓取器”：遵守 robots.txt、每次请求间隔 10 秒以上、
遇到 403 或验证码立刻停止，不伪装、不绕过。
"""

from __future__ import annotations

import json
import re
from typing import Any

from collector.errors import StructureChanged

BASE_URL = "https://www.rakuten.co.jp/category/{genre_id}/"
_STATE_KEY = "window.__INITIAL_STATE__ = "


def extract_state(html: str, url: str | None = None) -> dict[str, Any]:
    """取出页面内嵌的 JSON。找不到就报“页面结构变化”，绝不返回空数据冒充成功。"""
    start = html.find(_STATE_KEY)
    if start < 0:
        raise StructureChanged("页面里找不到商品数据（__INITIAL_STATE__）", url=url, sample=html)
    text = html[start + len(_STATE_KEY):]
    # 页面里是 JavaScript 写法，换成标准 JSON
    text = re.sub(r":undefined\b", ":null", text)
    text = re.sub(r':new Date\(("[^"]*")\)', r":\1", text)
    try:
        return json.JSONDecoder().raw_decode(text)[0]["state"]["data"]
    except (ValueError, KeyError, TypeError) as exc:
        raise StructureChanged(f"商品数据解析失败：{exc}", url=url, sample=html) from exc


def _tags(item: dict[str, Any]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for tag in item.get("tags") or []:
        group = (tag.get("tag_group") or {}).get("name")
        if group and tag.get("name"):
            out.setdefault(group, []).append(tag["name"])
    return out


def parse_category(html: str, genre_id: int, url: str | None = None) -> dict[str, Any]:
    """返回 {genre_id, genre_name, subgenres, items}。同一商品在两份数据里都有时合并成一条。"""
    data = extract_state(html, url)
    ranking = ((data.get("ranking") or {}).get("items")) or []
    listing = ((data.get("ichibaSearch") or {}).get("items")) or []
    if not ranking and not listing:
        raise StructureChanged("页面里没有任何商品", url=url, sample=html)

    sub = data.get("genreSubgenresThumbnail") or {}
    name = sub.get("name") or (data.get("ranking") or {}).get("fullGenreName") or str(genre_id)
    items: dict[str, dict[str, Any]] = {}

    for r in ranking:
        key = f"{r['shopId']}/{r['itemId']}"
        items[key] = {
            "key": key, "name": r["name"], "price": r["price"], "url": r["url"],
            "rank": r["rank"], "previous_rank": r.get("previousRank"),
            "reviews": None, "score": None, "tags": {}, "shipping": None, "shop": None,
        }
    for it in listing:
        shop = it.get("shop") or {}
        key = f"{shop.get('id')}/{it.get('code')}"
        review = it.get("review") or {}
        row = items.setdefault(key, {
            "key": key, "price": it["price"], "url": it["url"], "rank": None, "previous_rank": None,
        })
        row.update({
            "name": it["name"],                       # 这里是完整商品名，排行里的是截断的
            "reviews": review.get("numReviews"), "score": review.get("score"),
            "tags": _tags(it), "shipping": (it.get("shipping") or {}).get("price"),
            "shop": shop.get("name"),
        })
    return {
        "genre_id": genre_id, "genre_name": name, "url": url,
        "subgenres": [{"id": g["id"], "name": g["name"]} for g in sub.get("subGenres") or []],
        "items": list(items.values()),
    }


def fetch_category(fetcher, genre_id: int) -> dict[str, Any]:
    url = BASE_URL.format(genre_id=genre_id)
    resp = fetcher.get(url)
    return parse_category(resp.text, genre_id, url)
