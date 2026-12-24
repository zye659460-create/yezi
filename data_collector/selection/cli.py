"""命令行：
  python -m selection fetch                 抓一次市场数据，存到 out/日期/market.json
  python -m selection styles                用最近一次数据筛款式，出 Excel
  python -m selection run                   fetch + styles 一起做
  python -m selection check 候选.csv         逐个判断 1688 候选（列名见 examples/candidates_template.csv）
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yaml

from collector.errors import CaptchaDetected, CollectorError, Forbidden, AuthRequired, RateLimited
from collector.http import FetchPolicy, PoliteFetcher
from collector.judge.page import PageMarkers
from selection.rakuten import fetch_category
from selection.report import write_candidates_xlsx, write_styles_xlsx
from selection.screen import clean_market, screen_candidates, screen_styles

ROOT = Path(__file__).resolve().parents[1]
JST = timezone(timedelta(hours=9))
STOP_ERRORS = (CaptchaDetected, Forbidden, AuthRequired, RateLimited)   # 对方拒绝或限流：整轮停下


def load_yaml(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def cmd_fetch(conf: dict, out_root: Path) -> Path:
    src = conf["source"]
    markers = PageMarkers.from_dict(load_yaml(ROOT / "config" / "judge_rules.yaml")["page_markers"])
    fetcher = PoliteFetcher("rakuten_category", FetchPolicy(
        user_agent=src["user_agent"], min_interval_seconds=src["min_interval_seconds"]), markers)
    now = datetime.now(JST)
    categories, failures = [], []
    try:
        for genre_id, label in src["genres"].items():
            try:
                cat = fetch_category(fetcher, genre_id)
            except CollectorError as exc:
                failures.append({"genre_id": genre_id, "name": label, "error": exc.message})
                print(f"  ✗ {label}：{exc.message}", flush=True)
                if isinstance(exc, STOP_ERRORS):
                    print("  对方拒绝访问或限流，本轮停止，不重试、不绕过。")
                    break
                continue
            cat["genre_name"] = label
            categories.append(cat)
            ranked = sum(1 for i in cat["items"] if i["rank"])
            print(f"  ✓ {label}：{len(cat['items'])} 款（其中排行 {ranked} 款）", flush=True)
    finally:
        fetcher.close()
    if not categories:
        raise SystemExit("一个类目都没抓到，没有生成数据文件。")
    folder = out_root / now.strftime("%Y-%m-%d")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "market.json"
    path.write_text(json.dumps({"source": "楽天市場 类目页", "fetched_at": now.isoformat(timespec="minutes"),
                                "categories": categories, "failures": failures}, ensure_ascii=False),
                    encoding="utf-8")
    print(f"已保存：{path}")
    return path


def latest_snapshot(out_root: Path) -> Path:
    files = sorted(out_root.glob("*/market.json"))
    if not files:
        raise SystemExit("还没有市场数据，请先运行：python -m selection fetch")
    return files[-1]


def read_candidates(path: Path) -> list[dict]:
    for enc in ("utf-8-sig", "gbk"):            # Excel 在中文 Windows 上常存成 GBK
        try:
            with open(path, encoding=enc, newline="") as f:
                return [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values() if isinstance(v, str))]
        except UnicodeDecodeError:
            continue
    raise SystemExit(f"读不了 {path}：请另存为 CSV UTF-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="selection", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["fetch", "styles", "run", "check"])
    ap.add_argument("file", nargs="?", help="check 用的候选 CSV")
    ap.add_argument("--config", type=Path, default=ROOT / "config" / "selection.yaml")
    ap.add_argument("--out", type=Path, default=ROOT / "out")
    ap.add_argument("--date", type=date.fromisoformat, help="按哪天下单来判断过季，默认今天")
    args = ap.parse_args(argv)
    conf = load_yaml(args.config)
    conf["copy"] = load_yaml(ROOT / "config" / "selection_copy.yaml")
    today = args.date or datetime.now(JST).date()

    if args.command == "check" and not args.file:
        ap.error("check 后面要写候选 CSV 的文件名")
    snap_path = cmd_fetch(conf, args.out) if args.command in ("fetch", "run") else latest_snapshot(args.out)
    if args.command == "fetch":
        return 0
    snapshot = json.loads(snap_path.read_text(encoding="utf-8"))
    styles = screen_styles(snapshot, conf, today)

    if args.command == "check":
        rows = screen_candidates(read_candidates(Path(args.file)), styles, conf, today)
        for r in rows:
            why = "；".join(r["redlines"] or r["assumed"]) or "-"
            print(f"{r['verdict']}\t{r['total'] or '-'}\t{r['title'][:30]}\t{why}")
        out = snap_path.parent / "候选判断.xlsx"
        write_candidates_xlsx(out, rows, conf)
    else:
        for r in styles:
            price = f"{r['price']:,}円 成本≤{r['ceiling']:.0f}元" if r.get("price") else "-"
            print(f"{r['verdict']}\t{r['total'] or '-'}\t{r['name']}\t上榜{r['hits']}\t{price}\t{'；'.join(r['redlines'])}")
        out = snap_path.parent / "款式筛选.xlsx"
        write_styles_xlsx(out, styles, clean_market(snapshot, conf), snapshot, conf, today)
    print(f"已生成：{out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
