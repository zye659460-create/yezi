"""把筛选结果写成 Excel。灰底=抓来或算出来的，黄底=等你填。"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HEAD = PatternFill("solid", fgColor="1F3864")
INPUT = PatternFill("solid", fgColor="FFF2CC")
VERDICT = {"上架": "C6E0B4", "小批量测试": "E2EFDA", "淘汰": "F8CBAD", "证据不足": "EDEDED"}
THIN = Border(bottom=Side(style="thin", color="D9D9D9"))
FONT = "Microsoft YaHei"
DIMS = [("A", "审美20"), ("B", "版型尺码15"), ("C", "直邮15"), ("D", "价格毛利15"), ("E", "可拍15"), ("F", "合规10"), ("G", "竞争10")]


def _sheet(wb: Workbook, title: str, headers: list[str], rows: list[list], widths: list[int], formats: dict[int, str] | None = None):
    ws = wb.create_sheet(title)
    ws.append(headers)
    for r in rows:
        ws.append(r)
    for c in ws[1]:
        c.font = Font(name=FONT, bold=True, color="FFFFFF", size=10)
        c.fill = HEAD
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.font = Font(name=FONT, size=10)
            c.border = THIN
            c.alignment = Alignment(wrap_text=True, vertical="center")
            if formats and c.column in formats:
                c.number_format = formats[c.column]
            if isinstance(c.value, str) and c.value.startswith("https://"):
                c.hyperlink = c.value
                c.font = Font(name=FONT, size=10, color="0563C1", underline="single")
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[1].height = 34
    ws.freeze_panes = "C2"
    if rows:
        ws.auto_filter.ref = ws.dimensions
    return ws


def _color(ws, col: int) -> None:
    for (c,) in ws.iter_rows(min_row=2, min_col=col, max_col=col):
        color = VERDICT.get(str(c.value).split("：")[0], "FFF2CC")
        c.fill = PatternFill("solid", fgColor=color)


def write_styles_xlsx(path: Path, styles: list[dict], items: list[dict], snapshot: dict, conf: dict, today: date, supply: dict | None = None) -> None:
    wb = Workbook()
    wb.remove(wb.active)
    dash = lambda r, k: r.get(k) if r.get(k) is not None else "-"

    ws = _sheet(wb, "款式结论",
        ["结论", "款式", "总分", "建议售价(円)", "产品成本上限(元)", "按低价位卖的成本上限(元)", "目标毛利(元)", "目标毛利率", "头程(元)",
         "重量kg(假设)", "到货后可卖天数", "需求", "上榜款数", "最高名次", "低价位P25(円)", "中位价(円)", "高价位P75(円)", "1688标价中位(元)", "1688做得下来/可用货源"]
        + [d for _, d in DIMS] + ["淘汰原因／备注"],
        [[r["verdict"], r["name"], dash(r, "total"), dash(r, "price"), dash(r, "ceiling"), dash(r, "ceiling_low"),
          dash(r, "target"), dash(r, "target_margin"), dash(r, "freight"), r["weight_kg"], r["days_left"], r["demand"],
          r["hits"], dash(r, "best_rank"), dash(r, "p25"), dash(r, "median"), dash(r, "p75"),
          (r.get("supply") or {}).get("median") or "-", f"{r['supply']['ok']} / {r['supply']['usable']}" if r.get("supply") else "-"]
         + [(r.get("scores") or {}).get(k, "-") for k, _ in DIMS]
         + ["；".join(r["redlines"] + r["notes"])] for r in styles],
        [12, 30, 8, 11, 12, 14, 10, 10, 9, 10, 11, 7, 8, 8, 11, 11, 11, 11, 13] + [8] * 7 + [38],
        {4: "#,##0", 5: "0.0", 6: "0.0", 7: "0.0", 8: "0%", 9: "0.00", 15: "#,##0", 16: "#,##0", 17: "#,##0"})
    _color(ws, 1)

    if supply:
        w = conf["supply"]
        ws = _sheet(wb, "1688候选",
            ["款式", "1688 标题", "标价(元)", "起订量", "产品成本(元,含假设国内运费包装)", "建议售价(円)", "毛利(元)", "毛利率", "页面显示已售",
             "回头率", "发货地", "供应商", "尺码 S–XL", "实重(g)", "成分%", "链接"],
            [[r["name"], o["title"], o["price"], f"{o['moq']}{o['unit'] or ''}", o["cost"], r["price"], o["profit"], o["margin"],
              o["sold"] or "-", o["repeat_rate"] or "-", o["city"] or "-", o["supplier"], None, None, None, o["url"]]
             for r in styles if r.get("supply") for o in r["supply"]["top"]],
            [24, 52, 9, 8, 14, 11, 9, 8, 10, 9, 10, 28, 14, 10, 14, 46],
            {3: "0.00", 5: "0.00", 6: "#,##0", 7: "0.0", 8: "0%"})
        for row in ws.iter_rows(min_row=2, min_col=13, max_col=15):
            for c in row:
                c.fill = INPUT

    # 上架素材：商品名、15 秒脚本、合规、问工厂、风险
    copy = conf.get("copy") or {}
    rows = []
    for r in styles:
        c = (copy.get("styles") or {}).get(r["id"])
        if not c or r["verdict"] != "小批量测试":
            continue
        shots = [f"{n}. {s.split('|')[0]}\n字幕：{s.split('|')[1]}" for n, s in enumerate(c["shots"], 1)]
        rows.append([r["name"], "\n".join(c["names"]), *shots, copy["common_compliance"],
                     "\n".join(f"{n}. {x}" for n, x in enumerate(c["confirm"], 1)),
                     "\n".join(f"{n}. {x}" for n, x in enumerate(c["risks"], 1))])
    _sheet(wb, "上架素材", ["款式", "日文商品名×3", "镜头1", "镜头2", "镜头3", "镜头4", "合规检查", "向工厂确认3件事", "风险"],
           rows, [26, 50, 20, 20, 20, 20, 46, 44, 40])

    # 询价测算：带公式，填成本和实测重量后自动算毛利
    p = conf["pricing"]
    todo = [r for r in styles if r["verdict"] == "小批量测试"]
    fw = p["first_weight"]
    slope = (fw["high_jpy"] - fw["low_jpy"]) / (fw["high_kg"] - fw["low_kg"])
    rows = []
    for n, r in enumerate(todo, 2):
        first = f"MAX({fw['low_jpy']},MIN({fw['high_jpy']},{fw['low_jpy']}+(C{n}-{fw['low_kg']})*{slope:g}))"
        rows.append([r["name"], None, r["weight_kg"], r["price"],
                     f"=({first}+{p['per_kg_jpy']}*C{n})/{p['fx']}",
                     f"=D{n}*(1-{p['commission']})/{p['fx']}",
                     f'=IF(B{n}="","",B{n}+E{n})', f'=IF(B{n}="","",F{n}-B{n}-E{n})', f'=IF(B{n}="","",H{n}/F{n})',
                     round(r["target"], 1), f'=IF(B{n}="","待报价",IF(H{n}>=J{n},"达标",IF(H{n}>0,"毛利不够","亏损")))',
                     f"=D{n}/{p['discount']}"])
    ws = _sheet(wb, "询价测算",
        ["款式", "工厂报价(元,含包装)", "重量kg(先按假设,到样后改实测)", "售价(円)", "头程(元)", "到手收入(元)", "到岸成本(元)",
         "毛利(元)", "毛利率", "目标毛利(元)", "判断", "展示折前价(円,仅参考)"],
        rows, [30, 14, 18, 11, 10, 12, 12, 10, 9, 12, 12, 14],
        {4: "#,##0", 5: "0.00", 6: "0.00", 7: "0.00", 8: "0.00", 9: "0.0%", 12: "#,##0"})
    for row in ws.iter_rows(min_row=2, min_col=2, max_col=4):
        for c in row:
            c.fill = INPUT

    _sheet(wb, "参考商品",
        ["款式", "类目排名", "商品名(乐天)", "标价(円)", "券后价(円)", "评价数", "链接"],
        [[r["name"], min(i["ranks"].values()), i["name"], i["price"], i["effective"], i["reviews"] if i["reviews"] is not None else "未取到", i["url"]]
         for r in styles for i in r["refs"]],
        [28, 9, 70, 10, 10, 10, 48], {4: "#,##0", 5: "#,##0"})

    names = {c["genre_id"]: c["genre_name"] for c in snapshot["categories"]}
    rows = [["、".join(dict.fromkeys(names[g] for g in i["genres"])), min(i["ranks"].values(), default=None), i["name"], i["price"], i["effective"],
             i["reviews"], "、".join(next((v for k, v in i["tags"].items() if k.startswith("サイズ")), [])),
             "、".join(i["tags"].get("原産国/製造国", [])), "；".join(i["excluded"]), i["url"]] for i in items]
    rows.sort(key=lambda r: (r[0], r[1] or 999))
    _sheet(wb, "全部抓取商品",
        ["类目", "排名", "商品名(乐天)", "标价(円)", "券后价(円)", "评价数", "尺码标签", "产地标签", "未参与比价的原因", "链接"],
        rows, [22, 7, 70, 10, 10, 9, 18, 12, 22, 48], {4: "#,##0", 5: "#,##0"})

    s, red = conf["season"], conf["redlines"]
    notes = [
        ["数据来源", f"{snapshot['source']}（公开网页），抓取时间 {snapshot['fetched_at']}（日本时间）"],
        ["抓到的类目", "、".join(names.values())],
        ["没抓到的类目", "；".join(f"{f['name']}：{f['error']}" for f in snapshot["failures"]) or "无"],
        ["参数", f"汇率 {p['fx']} 円/元；佣金 {p['commission']:.0%}；续重 {p['per_kg_jpy']} 円/kg；首重 0.35kg {fw['low_jpy']} 円、0.85kg {fw['high_jpy']} 円；折扣系数 {p['discount']}"],
        ["建议售价", f"同款上榜商品券后价的中位数，向下取到以 80 结尾，最高 {p['max_price']:,} 円。大牌、内衣、家居服，以及券后价不在 {p['comparable'][0]:,}–{p['comparable'][1]:,} 円 的已剔除"],
        ["成本上限", "到手收入 − 头程 − 目标毛利。目标毛利：2,180–2,680 円 留 30 元；3,180–3,680 円 留 44%；3,680 円 以上留 38%；其余留 40 元"],
        ["毛利口径", "不含退货、达人佣金、广告"],
        ["过季判断", f"下单日 {today}，约 {s['arrival_days']} 天后到日本；到货后可卖不足 {s['min_selling_days']} 天算过季。截止日为人工判断：{s['ends']}"],
        ["需求", "强 = 上榜 ≥8 款且最高名次 ≤20；中 = 上榜 ≥4 款；其余为弱"],
        ["评分", "A 审美、B 版型、E 可拍、F 合规是人工打分（config/selection.yaml）；C、D、G 由程序计算"],
        ["重量", "全部是假设，样品到手后要称重"],
        ["局限 1", "乐天不是 TikTok，只能说明日本人在买什么；TikTok 日本站的销量：无公开数据"],
        ["局限 2", "抓取当天乐天在做大促，价格含限时折扣；只有标题写明的券才算进券后价，实际成交可能更低"],
        ["局限 3", "排行榜里的商品名会被截断，个别商品可能归错款式；评价数只有部分商品能取到"],
        ["红线", f"重量 >{red['max_weight_kg']}kg、均码或缺 S–XL、品牌/IP、需资质、过露/荧光/亮片、需精确罩杯、单价 <{red['min_price']} 円、过季"],
    ]
    if supply:
        notes += [
            ["1688 数据", f"{supply['source']}。已有：" + "；".join(f"{r['name']}（{supply['fetched_at'][r['id']]}）" for r in styles if r["id"] in supply["fetched_at"])
             + "。其余款式还没有货源价：1688 连读几页就弹人机验证，程序每次只补 2 类"],
            ["1688 成本", f"标价（最低规格价）+ {conf['supply']['domestic_extra_cny']} 元国内运费和包装（假设）。不是厂家正式报价，毛利按假设重量算"],
            ["1688 候选怎么选", f"成本不超过上限、起订量 ≤{conf['supply']['max_moq']}、标题没命中红线词；先排有回头率和销量的。尺码、实重、成分页面上没有，黄底格要问厂家，均码直接淘汰"],
        ]
    _sheet(wb, "口径说明", ["项目", "说明"], notes, [16, 110])
    wb.save(path)


def write_candidates_xlsx(path: Path, rows: list[dict], conf: dict) -> None:
    wb = Workbook()
    wb.remove(wb.active)
    dash = lambda r, k: r.get(k) if r.get(k) is not None else "-"
    ws = _sheet(wb, "候选判断",
        ["结论", "标题", "款式", "总分", "成本(元)", "重量kg", "头程(元)", "到岸成本(元)", "售价(円)", "毛利(元)", "毛利率",
         "保目标毛利的售价(円)", "展示折前价(円,仅参考)"] + [d for _, d in DIMS] + ["红线", "假设与提醒", "链接"],
        [[r["verdict"], r["title"], r["style"] or "未填", dash(r, "total"), dash(r, "cost"), dash(r, "weight_kg"), dash(r, "freight"),
          dash(r, "landed"), dash(r, "price"), dash(r, "profit"), dash(r, "margin"), dash(r, "suggested"), dash(r, "list_price")]
         + [(r["scores"] or {}).get(k, "-") for k, _ in DIMS]
         + ["；".join(r["redlines"]), "；".join(r["assumed"]), r["link"]] for r in rows],
        [16, 34, 26, 8, 9, 9, 9, 11, 10, 9, 9, 13, 13] + [8] * 7 + [32, 32, 44],
        {7: "0.00", 8: "0.00", 9: "#,##0", 10: "0.00", 11: "0.0%", 12: "#,##0", 13: "#,##0"})
    _color(ws, 1)
    wb.save(path)
