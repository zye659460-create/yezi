"""筛选：红线 → 定价 → 评分 → 结论。两个入口：

screen_styles      用市场数据判断「哪类款式值得去找货」
screen_candidates  用你填的 1688 候选表判断「这件货能不能上」
"""

from __future__ import annotations

import re
import statistics
from datetime import date, timedelta
from typing import Any

from selection import pricing

SIZE_ALIASES = {"LL": "XL", "2L": "XL", "2XL": "XXL", "3L": "XXL"}


def _has_any(text: str, words: list[str]) -> list[str]:
    low = text.lower()
    return [w for w in words if w.lower() in low]


# ---------- 季节 ----------
def selling_days(season: str, today: date, conf: dict) -> int:
    """到货后还能卖多少天。"""
    arrival = today + timedelta(days=conf["arrival_days"])
    month, day = map(int, conf["ends"][season].split("-"))
    end = date(arrival.year, month, day)
    if (arrival - end).days > 120:      # 截止日早已过去，说明指的是下一年
        end = date(arrival.year + 1, month, day)
    return (end - arrival).days


# ---------- 尺码 ----------
def parse_sizes(text: str) -> set[str]:
    """从「S/M/L/XL」「S-XL」「M~LL」里读出尺码集合。"""
    order = ["XS", "S", "M", "L", "XL", "XXL"]
    up = re.sub(r"[（(].*?[)）]", " ", str(text or "")).upper()
    m = re.search(r"\b(XS|S|M|L)\s*[-~〜～—–至到]\s*(\d?XL|XXL|LL|3L|2L|L|M)\b", up)
    if m:
        lo, hi = m.group(1), SIZE_ALIASES.get(m.group(2), m.group(2))
        if hi in order:
            return set(order[order.index(lo):order.index(hi) + 1])
    found = re.findall(r"(?<![A-Z0-9])(XS|S|M|L|XL|XXL|LL|[23]XL|[23]L)(?![A-Z0-9])", up)
    return {SIZE_ALIASES.get(s, s) for s in found}


# ---------- 评分里能算出来的部分 ----------
def freight_points(price: float, weight: float, p: dict) -> float:
    """C 直邮经济性 15 分：运费占到手收入 ≤10% 满分，≥35% 为 0，中间按比例。"""
    ratio = pricing.freight_cny(weight, p) / pricing.net_income_cny(price, p)
    return round(15 * min(1.0, max(0.0, (0.35 - ratio) / 0.25)), 1)


def price_points(price: float, weight: float, p: dict, cost: float | None) -> float:
    """D 价格带与毛利 15 分 = 价格档最多 8 分 + 利润空间最多 7 分。"""
    band = pricing.band_of(price, p)
    pts = band["points"] if band else (6 if 2680 < price < 4980 else 3)
    if cost is not None:
        gap = pricing.profit_cny(price, cost, weight, p) / pricing.target_profit(price, p)
        pts += 7 if gap >= 1 else 4 if gap >= 0.8 else 0
    else:                                       # 没有成本：看给工厂留了多少空间
        room = pricing.cost_ceiling_cny(price, weight, p)
        pts += 7 if room >= 60 else 5 if room >= 45 else 3 if room >= 30 else 0
    return float(pts)


def competition_points(hits: int, max_reviews: int | None, basic: bool) -> float:
    """G 竞争度 10 分：上榜越多、头部评价越厚、又是基本款，扣得越多。"""
    pts = 10 - 4 * min(1.0, hits / 25)
    if max_reviews and max_reviews >= 5000:
        pts -= 3
    elif max_reviews and max_reviews >= 1000:
        pts -= 1.5
    return round(max(0.0, pts - (2 if basic else 0)), 1)


def verdict_of(total: float) -> str:
    return "上架" if total >= 80 else "小批量测试" if total >= 70 else "淘汰"


# ---------- 券后价 ----------
def effective_price(name: str, price: int) -> int:
    """标题里写明了券后价就用券后价，否则用标价。

    「最大」「まとめ買い」「2点以上」这类有条件的折扣不算，所以真实成交价只会更低。
    """
    def ok(v: float) -> bool:
        return 0.3 * price <= v < price

    for m in re.finditer(r"(クーポン(?:利用|使用)?[でに]?[☆:：]?|CP利用価格)\s*([\d,]+)円(?!OFF|オフ|クーポン)", name):
        v = int(m.group(2).replace(",", "") or 0)
        if ok(v):
            return v
    if "半額クーポン" in name:
        return price // 2
    conditional = r"最大|まとめ|枚|点以上|点購入|よりどり"
    for m in re.finditer(r"([\d,]+)円\s?(?:OFF|オフ)\s?クーポン", name):
        if not re.search(conditional, name[max(0, m.start() - 12):m.start()]):
            v = price - int(m.group(1).replace(",", "") or 0)
            if ok(v):
                return v
    for m in re.finditer(r"(\d{1,2})[%％]\s?(?:OFF|オフ)\s?クーポン", name):
        if not re.search(conditional, name[max(0, m.start() - 12):m.start()]):
            v = price * (100 - int(m.group(1))) // 100
            if ok(v):
                return v
    return price


# ---------- 市场侧：按款式汇总 ----------
# 乐天店铺会把类目名写进标题，匹配款式前去掉，否则「ベスト・ジレ」会让所有马甲都算成 ジレ
CATEGORY_WORDS = re.compile(r"ベスト・ジレ|カーディガン・ボレロ|シャツ・ブラウス|スウェット・トレーナー|ジャケット・アウター|"
                            r"ワンピース・ドレス|ロング・マキシスカート|Tシャツ・カットソー|ニット・セーター")


def clean_market(snapshot: dict, conf: dict) -> list[dict]:
    """合并各类目、去重，并标出不参与比价的商品。"""
    merged: dict[str, dict] = {}
    exc = conf["market_exclude"]
    for cat in snapshot["categories"]:
        for it in cat["items"]:
            row = merged.setdefault(it["key"], {**it, "genres": [], "ranks": {}})
            row["genres"].append(cat["genre_id"])
            if it["rank"]:
                row["ranks"][cat["genre_id"]] = it["rank"]
            if it["reviews"] is not None and row["reviews"] is None:
                row.update(reviews=it["reviews"], score=it["score"], tags=it["tags"], name=it["name"])
    low, high = conf["pricing"]["comparable"]
    for row in merged.values():
        row["effective"] = effective_price(row["name"], row["price"])
        row["excluded"] = (
            [f"非本类目:{w}" for w in _has_any(row["name"], exc["not_our_item"])]
            + [f"大牌:{w}" for w in exc["big_brands"] if w in row["name"]]
            + ([] if low <= row["effective"] <= high else ["价格不可比"])
        )
    return list(merged.values())


def match_style(name: str, style: dict) -> bool:
    name = CATEGORY_WORDS.sub(" ", name)
    if style.get("exclude") and re.search(style["exclude"], name):
        return False
    return re.search(style["pattern"], name) is not None


def screen_styles(snapshot: dict, conf: dict, today: date) -> list[dict]:
    p, red = conf["pricing"], conf["redlines"]
    items = clean_market(snapshot, conf)
    out = []
    for st in conf["styles"]:
        genres = set(st["genres"])
        pool = [i for i in items if genres & set(i["genres"]) and not i["excluded"] and match_style(i["name"], st)]
        ranked = [i for i in pool if genres & set(i["ranks"])]
        best = min((r for i in ranked for g, r in i["ranks"].items() if g in genres), default=None)
        row: dict[str, Any] = {
            "id": st["id"], "name": st["name"], "season": st["season"], "weight_kg": st["weight_kg"],
            "hits": len(ranked), "best_rank": best, "sample": len(pool),
            "max_reviews": max((i["reviews"] for i in pool if i["reviews"] is not None), default=None),
            "days_left": selling_days(st["season"], today, conf["season"]),
            "refs": sorted(ranked, key=lambda i: min(i["ranks"].values()))[:5],
            "redlines": [], "notes": [st["note"]] if st.get("note") else [],
        }
        out.append(row)
        # 需求证据：只看排行榜
        row["demand"] = ("强" if row["hits"] >= 8 and best <= 20 else
                         "中" if row["hits"] >= 4 else "弱")
        if row["days_left"] < conf["season"]["min_selling_days"]:
            row["redlines"].append(f"过季：到货后只剩 {row['days_left']} 天可卖")
        if len(ranked) < 3:
            row.update(total=None, verdict="证据不足")
            row["notes"].append("排行榜里不足 3 款，不给价格和评分")
            continue
        prices = sorted(i["effective"] for i in ranked)
        q = statistics.quantiles(prices, n=4, method="inclusive")
        price = min(pricing.round_down_80(q[1]), p["max_price"])
        row.update(p25=q[0], median=q[1], p75=q[2], price=price)
        w = st["weight_kg"]
        row.update(
            freight=pricing.freight_cny(w, p), net=pricing.net_income_cny(price, p),
            target=pricing.target_profit(price, p), ceiling=pricing.cost_ceiling_cny(price, w, p),
            ceiling_low=pricing.cost_ceiling_cny(pricing.round_down_80(q[0]), w, p),
            list_price=price / p["discount"],
        )
        row["target_margin"] = row["target"] / row["net"]
        if price < red["min_price"]:
            row["redlines"].append(f"单价 {price:,} 円 < {red['min_price']:,} 円")
        if w > red["max_weight_kg"] and not (price >= red["heavy_ok_price"] and row["target_margin"] >= red["heavy_ok_margin"]):
            row["redlines"].append(f"重量 {w}kg（假设）> {red['max_weight_kg']}kg")
        scores = {
            "A": st["aesthetic"], "B": st["fit"], "C": freight_points(price, w, p),
            "D": price_points(price, w, p, None), "E": st["filmable"], "F": st["compliance"],
            "G": competition_points(row["hits"], row["max_reviews"], st.get("basic", False)),
        }
        row["scores"], row["total"] = scores, round(sum(scores.values()), 1)
        if row["redlines"]:
            row["verdict"] = "淘汰"
        else:
            # 没有工厂报价和样品前，最高只给到「小批量测试」
            row["verdict"] = "淘汰" if verdict_of(row["total"]) == "淘汰" else "小批量测试"
            if row["demand"] == "弱":
                row["notes"].append("上榜款少，需求证据弱")
    order = {"小批量测试": 0, "证据不足": 1, "淘汰": 2}
    demand = {"强": 0, "中": 1, "弱": 2}      # 同结论里，先看需求再看总分
    out.sort(key=lambda r: (order[r["verdict"]], demand[r["demand"]], -(r["total"] or 0)))
    return out


# ---------- 货源侧：逐个候选 ----------
def _num(v: Any) -> float | None:
    m = re.search(r"\d+(?:\.\d+)?", str(v or "").replace(",", ""))
    return float(m.group()) if m else None


def screen_candidates(rows: list[dict], styles: list[dict], conf: dict, today: date) -> list[dict]:
    """rows 的列名见 examples/candidates_template.csv。styles 是 screen_styles 的结果。"""
    p, red = conf["pricing"], conf["redlines"]
    by_id = {s["id"]: s for s in styles}
    by_name = {s["name"]: s for s in styles}
    conf_by_id = {s["id"]: s for s in conf["styles"]}
    out = []
    for raw in rows:
        title = str(raw.get("标题") or "")
        assumed: list[str] = []
        reds: list[str] = []
        key = str(raw.get("款式") or "").strip()
        style = by_id.get(key) or by_name.get(key)
        sc = conf_by_id[style["id"]] if style else None
        row: dict[str, Any] = {"title": title, "link": raw.get("链接"), "style": style["name"] if style else None,
                               "redlines": reds, "assumed": assumed, "scores": None, "total": None}
        out.append(row)

        cost = _num(raw.get("成本元"))
        weight = _num(raw.get("重量g"))
        weight = weight / 1000 if weight else None
        if weight is None and sc:
            weight = sc["weight_kg"]
            assumed.append(f"重量按同款式 {weight}kg 假设")
        price = _num(raw.get("售价円"))
        if price is None and style and style.get("price"):
            price = style["price"]
            assumed.append(f"售价按市场中位 {price:,} 円")
        row.update(cost=cost, weight_kg=weight, price=price)

        # 红线
        size_text = f"{raw.get('尺码') or ''}"
        if _has_any(f"{size_text} {title}", red["one_size"]):
            reds.append("只有均码")
        elif size_text.strip():
            missing = [s for s in red["required_sizes"] if s not in parse_sizes(size_text)]
            if missing:
                reds.append("尺码不齐，缺 " + "/".join(missing))
        for label, words in (("品牌/IP", red["brand_ip"]), ("需资质", red["licensed"]),
                             ("过露/荧光/亮片", red["revealing"]), ("需精确罩杯", red["sized_bra"])):
            if hit := _has_any(title, words):
                reds.append(f"{label}：{'、'.join(hit)}")
        if price is not None and price < red["min_price"]:
            reds.append(f"单价 {price:,.0f} 円 < {red['min_price']:,} 円")
        if style and style["days_left"] < conf["season"]["min_selling_days"]:
            reds.append(f"过季：到货后只剩 {style['days_left']} 天可卖")

        if None not in (cost, weight, price):
            profit = pricing.profit_cny(price, cost, weight, p)
            net = pricing.net_income_cny(price, p)
            row.update(freight=pricing.freight_cny(weight, p), profit=profit, margin=profit / net,
                       landed=cost + pricing.freight_cny(weight, p), target=pricing.target_profit(price, p),
                       suggested=pricing.suggested_price_jpy(cost, weight, pricing.target_profit(price, p), p),
                       list_price=price / p["discount"])
            if profit < row["target"]:
                assumed.append(f"毛利比目标少 {row['target'] - profit:.1f} 元")
        if weight is not None and weight > red["max_weight_kg"]:
            ok = price and price >= red["heavy_ok_price"] and row.get("margin", 0) >= red["heavy_ok_margin"]
            if not ok:
                reds.append(f"重量 {weight}kg > {red['max_weight_kg']}kg")

        # 缺关键信息时不硬给结论
        missing = [n for n, v in (("款式", style), ("成本元", cost), ("重量g", weight), ("售价円", price),
                                  ("尺码", size_text.strip() or None)) if v is None]
        if reds:
            row["verdict"] = "淘汰"
        elif missing:
            row["verdict"] = "待补：" + "、".join(missing)
        if missing:
            continue
        scores = {
            "A": sc["aesthetic"], "B": sc["fit"], "C": freight_points(price, weight, p),
            "D": price_points(price, weight, p, cost), "E": sc["filmable"], "F": sc["compliance"],
            "G": competition_points(style["hits"], style["max_reviews"], sc.get("basic", False)),
        }
        row["scores"], row["total"] = scores, round(sum(scores.values()), 1)
        if not reds:
            row["verdict"] = verdict_of(row["total"])
            if row["profit"] <= 0:
                row["verdict"] = "淘汰"
            elif row["verdict"] == "上架" and (row["profit"] < row["target"] or any("重量" in a for a in assumed)):
                row["verdict"] = "小批量测试"      # 毛利没达标或重量没实测，先不直接上架
    return out


# ---------- 1688 货源：和成本上限对比 ----------
def _rate(text: Any) -> float:
    return _num(text) or 0.0


def screen_supply(styles: list[dict], offers_by_style: dict[str, list[dict]], conf: dict) -> None:
    """给每类款式补上 supply：多少货源价格做得下来，以及最值得先问的几个。"""
    p, red, sup = conf["pricing"], conf["redlines"], conf["supply"]
    must = {s["id"]: s["supply"]["must"] for s in conf["styles"] if s.get("supply")}
    bad_words = red["brand_ip"] + red["licensed"] + red["revealing"] + red["sized_bra"] + red["one_size"] + sup["exclude"]
    for row in styles:
        offers = offers_by_style.get(row["id"])
        if not offers or not row.get("price"):
            continue
        usable = []
        for o in offers:
            if not re.search(must[row["id"]], o["title"], re.I) or _has_any(o["title"], bad_words):
                continue
            cost = o["price"] + sup["domestic_extra_cny"]
            profit = pricing.profit_cny(row["price"], cost, row["weight_kg"], p)
            usable.append({**o, "cost": cost, "profit": profit,
                           "margin": profit / pricing.net_income_cny(row["price"], p), "ok": cost <= row["ceiling"]})
        if not usable:
            row["supply"] = {"total": len(offers), "usable": 0, "ok": 0, "median": None, "top": []}
            continue
        pick = [o for o in usable if o["ok"] and (o["moq"] or 1) <= sup["max_moq"]]
        # 有回头率和销量的排前面；价格不参与排序，避免总把最便宜的顶上来
        pick.sort(key=lambda o: (-(_rate(o["repeat_rate"]) >= 20), -_rate(o["sold"]), -_rate(o["repeat_rate"])))
        row["supply"] = {
            "total": len(offers), "usable": len(usable), "ok": sum(o["ok"] for o in usable),
            "median": statistics.median(o["price"] for o in usable), "top": pick[:sup["top_n"]],
        }
