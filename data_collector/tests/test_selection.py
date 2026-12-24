"""选品筛选的测试：公式对照项目说明里的算例，红线逐条验证，页面解析用小样本。"""

import json
from datetime import date, datetime, timedelta, timezone

import httpx
import pytest
import yaml

from collector.errors import StructureChanged
from selection import pricing
from selection.cli import ROOT, cmd_supply, make_fetcher
from selection.alibaba import keyword_url, parse_offers
from selection.rakuten import parse_category
from selection.screen import effective_price, match_style, parse_sizes, screen_candidates, screen_styles, screen_supply, selling_days

CONF = yaml.safe_load((ROOT / "config" / "selection.yaml").read_text(encoding="utf-8"))
P = CONF["pricing"]
TODAY = date(2026, 12, 24)


# ---------- 定价：项目说明第 3 节的示例 ----------
def test_project_example():
    assert pricing.freight_cny(0.85, P) == pytest.approx(34.75)
    price = pricing.suggested_price_jpy(40, 0.85, 40, P)
    assert price == pytest.approx(3094.38, abs=0.01)
    assert pricing.profit_cny(price, 40, 0.85, P) == pytest.approx(40)
    assert price / P["discount"] == pytest.approx(4760.59, abs=0.01)


def test_first_weight_interpolation():
    assert [pricing.first_weight_jpy(w, P) for w in (0.1, 0.35, 0.6, 0.85, 1.2)] == [245, 245, 395, 545, 545]


def test_ceiling_leaves_exact_target():
    ceiling = pricing.cost_ceiling_cny(3480, 0.4, P)
    profit = pricing.profit_cny(3480, ceiling, 0.4, P)
    assert profit == pytest.approx(pricing.target_profit(3480, P))
    assert profit / pricing.net_income_cny(3480, P) == pytest.approx(0.44)


def test_round_down_80():
    assert [pricing.round_down_80(x) for x in (3315, 3380, 3379, 2999)] == [3280, 3380, 3280, 2980]


# ---------- 尺码与季节 ----------
@pytest.mark.parametrize("text,ok", [
    ("S/M/L/XL", True), ("S-XL", True), ("S~2XL", True), ("S M L LL", True), ("S,M,L,2L", True), ("S,M,L,2XL", False),
    ("M/L/XL", False), ("S/M/L", False), ("均码", False), ("", False), ("S（80斤）M（100斤）L（120斤）XL（130斤）", True),
])
def test_sizes(text, ok):
    assert (set("SML") | {"XL"} <= parse_sizes(text)) is ok


def test_selling_days():
    assert selling_days("深冬", TODAY, CONF["season"]) == 36         # 1/10 到货 → 2/15
    assert selling_days("春夏", TODAY, CONF["season"]) > 45
    assert selling_days("深冬", date(2026, 9, 1), CONF["season"]) > 100


# ---------- 页面解析 ----------
def _page(ranking, listing):
    data = {"ranking": {"fullGenreName": "测试", "items": ranking}, "ichibaSearch": {"items": listing}}
    blob = json.dumps({"state": {"data": data}}, ensure_ascii=False)
    return "<script>window.__INITIAL_STATE__ = " + blob[:-1] + ',"x":undefined,"t":new Date("2026-12-24")};</script>'


def test_parse_merges_ranking_and_listing():
    ranking = [{"rank": 1, "previousRank": 2, "name": "リブ…", "price": 1990, "url": "u", "itemId": "9", "shopId": "7"}]
    listing = [{"name": "リブニット 完全な名前", "price": 1990, "url": "u", "code": "9", "shop": {"id": 7, "name": "店"},
                "review": {"numReviews": 12, "score": 4.5}, "shipping": {"price": 0},
                "tags": [{"name": "M", "tag_group": {"name": "サイズ"}}]}]
    cat = parse_category(_page(ranking, listing), 1)
    assert len(cat["items"]) == 1
    item = cat["items"][0]
    assert (item["rank"], item["reviews"], item["name"], item["tags"]) == (1, 12, "リブニット 完全な名前", {"サイズ": ["M"]})


@pytest.mark.parametrize("html", ["<html>アクセスが集中しております</html>", _page([], [])])
def test_parse_never_returns_empty(html):
    with pytest.raises(StructureChanged):
        parse_category(html, 1)


@pytest.mark.parametrize("name,price,expected", [
    ("【12/24！クーポンで3,225円～】デニム", 6450, 3225), ("【クーポン利用で4,744円】カーデ", 5929, 4744),
    ("【半額クーポン対象】ベスト", 4980, 2490), ("【12/25まで！1,500円OFFクーポン】", 4280, 2780),
    ("【ラスト全品10％OFFクーポン】", 3990, 3591), ("最大30％OFFクーポン！", 4950, 4950),
    ("まとめ買いクーポン2点以上で 10％OFF", 2999, 2999), ("普通のニット", 2990, 2990),
])
def test_effective_price(name, price, expected):
    assert effective_price(name, price) == expected


def test_category_words_do_not_count_as_style():
    gilet = next(s for s in CONF["styles"] if s["id"] == "gilet")
    assert not match_style("ニットベスト トップス ベスト・ジレ ブラック", gilet)
    assert match_style("ロングジレ レディース", gilet)


# ---------- 款式筛选 ----------
def _snapshot(names_prices, genre=206440):
    items = [{"key": f"1/{n}", "name": name, "price": price, "url": "u", "rank": n + 1, "previous_rank": None,
              "reviews": None, "score": None, "tags": {}, "shipping": None, "shop": None}
             for n, (name, price) in enumerate(names_prices)]
    return {"categories": [{"genre_id": genre, "genre_name": "パンツ", "items": items}]}


def _style(rows, sid):
    return next(r for r in rows if r["id"] == sid)


def test_styles_market_price_and_exclusions():
    snap = _snapshot([("カーブパンツ A", 3000), ("カーブパンツ B", 3500), ("カーブパンツ C", 4000),
                      ("SHIPS カーブパンツ", 4000), ("カーブパンツ 高級", 19000), ("カーブデニム", 2000)])
    r = _style(screen_styles(snap, CONF, TODAY), "curve_pants")
    assert (r["hits"], r["median"], r["price"]) == (3, 3500, 3480)      # 大牌、高价和牛仔款不参与比价
    assert r["verdict"] != "上架"                                        # 没有报价时不给「上架」


def test_styles_redlines():
    rows = screen_styles(_snapshot([("裏起毛 パンツ", 1900 + i) for i in range(4)]), CONF, TODAY)
    fleece = _style(rows, "fleece_pants")
    assert fleece["verdict"] == "淘汰" and "过季" in fleece["redlines"][0]
    assert _style(rows, "gilet")["verdict"] == "证据不足" or _style(rows, "gilet")["total"] is None


# ---------- 候选判断 ----------
@pytest.fixture
def styles():
    return screen_styles(_snapshot([("カーブパンツ", 3500)] * 1 + [(f"カーブパンツ{i}", 3500) for i in range(5)]), CONF, TODAY)


def _check(styles, **kw):
    base = {"标题": "弧线裤 高腰", "款式": "curve_pants", "成本元": "40", "重量g": "480", "尺码": "S-XL", "售价円": "3480"}
    return screen_candidates([{**base, **kw}], styles, CONF, TODAY)[0]


def test_candidate_pass(styles):
    r = _check(styles)
    assert r["redlines"] == [] and r["verdict"] == "上架"
    assert r["profit"] == pytest.approx(3480 * 0.89 / 24 - 40 - pricing.freight_cny(0.48, P))


@pytest.mark.parametrize("change,word", [
    ({"尺码": "均码"}, "均码"), ({"尺码": "M/L"}, "尺码不齐"), ({"标题": "迪士尼 弧线裤"}, "品牌/IP"),
    ({"标题": "露腰 弧线裤"}, "过露"), ({"售价円": "1280"}, "单价"), ({"重量g": "950"}, "重量"),
])
def test_candidate_redlines(styles, change, word):
    r = _check(styles, **change)
    assert r["verdict"] == "淘汰" and any(word in x for x in r["redlines"])


def test_candidate_missing_cost_is_not_judged(styles):
    r = _check(styles, 成本元="")
    assert r["verdict"] == "待补：成本元" and r["total"] is None


def test_candidate_assumed_weight_cannot_be_listed(styles):
    r = _check(styles, 重量g="")
    assert r["verdict"] == "小批量测试" and any("假设" in a for a in r["assumed"])


def test_candidate_negative_profit(styles):
    assert _check(styles, 成本元="150")["verdict"] == "淘汰"


# ---------- 上架素材 ----------
def test_copy_rules():
    copy = yaml.safe_load((ROOT / "config" / "selection_copy.yaml").read_text(encoding="utf-8"))
    ids = {s["id"] for s in CONF["styles"]}
    banned = ("痩せる", "治る", "美白", "No.1", "kg")
    for sid, c in copy["styles"].items():
        assert sid in ids
        assert (len(c["names"]), len(c["shots"]), len(c["confirm"])) == (3, 4, 3) and len(c["risks"]) <= 2
        assert all(len(s.split("|")[1]) <= 10 for s in c["shots"]), sid
        assert not any(b in t for b in banned for t in c["names"] + c["shots"])


def test_target_profit_between_bands():
    net = lambda x: pricing.net_income_cny(x, P)
    assert pricing.target_profit(2480, P) == 30
    assert pricing.target_profit(2980, P) == 40
    assert pricing.target_profit(3980, P) == pytest.approx(0.38 * net(3980))


# ---------- 1688 货源 ----------
def _offer_page(products):
    inner = json.dumps({"search": {"products": products}}, ensure_ascii=False)
    return "<script>x['home-seo-stream'] = " + json.dumps(inner, ensure_ascii=False) + ";</script>"


def _product(n, title, price, **kw):
    return {"productId": str(n), "title": title, "priceMin": price, "priceMax": price, "moq": 1, "unit": "件",
            "detailUrl": f"https://detail.1688.com/offer/{n}.html", "isAd": False, **kw}


def test_1688_parse_and_url():
    assert keyword_url("针织马甲女").endswith("/kq/-D5EBD6AFC2EDBCD7C5AE.html")
    offers = parse_offers(_offer_page([_product(1, "弯刀裤", 30), _product(2, "弯刀裤", 30, isAd=True)]))
    assert [(o["id"], o["price"]) for o in offers] == [("1", 30.0)]
    with pytest.raises(StructureChanged):
        parse_offers("<html>请登录</html>")


def test_supply_against_ceiling(styles):
    offers = parse_offers(_offer_page([
        _product(1, "弯刀裤女 高腰", 30, repeatRate="30%"), _product(2, "弯刀裤女 贵", 200), _product(3, "弯刀裤女 加绒", 20),
        _product(4, "弯刀裤女 均码", 20), _product(5, "半身裙", 20), _product(6, "弯刀裤女 大单", 30, moq=100),
    ]))
    screen_supply(styles, {"curve_pants": offers}, CONF)
    s = _style(styles, "curve_pants")["supply"]
    assert (s["usable"], s["ok"], [o["id"] for o in s["top"]]) == (3, 2, ["1"])
    assert s["top"][0]["cost"] == 30 + CONF["supply"]["domestic_extra_cny"]


def test_supply_stops_on_verification_and_cools_down(tmp_path):
    """第一页正常、第二页弹验证：保住第一页，停下；冷却期内一次都不访问，过后再试。"""
    calls = []
    good = _offer_page([_product(1, "x", 30)])

    def handler(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /kq/\nDisallow: /")
        calls.append(req.url.path)
        return httpx.Response(200, text=good if len(calls) != 2 else "<script src='/_____tmd_____/x'></script>")

    def fetcher():
        f = make_fetcher(CONF, "t")
        f.client = httpx.Client(transport=httpx.MockTransport(handler))
        f.sleep = lambda s: None
        return f

    todo = [{"id": i, "name": i, "verdict": "小批量测试"} for i in ("curve_pants", "gilet", "peplum")]
    path, t0 = tmp_path / "s.json", datetime(2026, 12, 24, 15, tzinfo=timezone(timedelta(hours=9)))
    d = cmd_supply(CONF, todo, path, fetcher(), t0)
    assert (list(d["offers"]), len(calls)) == (["curve_pants"], 2) and d["blocked_at"]
    cmd_supply(CONF, todo, path, fetcher(), t0 + timedelta(hours=5))
    assert len(calls) == 2
    d = cmd_supply(CONF, todo, path, fetcher(), t0 + timedelta(hours=25))
    assert list(d["offers"]) == ["curve_pants", "gilet", "peplum"] and d["blocked_at"] is None
