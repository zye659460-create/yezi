"""手动导入：CSV（含 Excel 的 BOM）、JSON、HTML；格式不对的文件被拒收并写明原因。"""

import json
import os
from datetime import timedelta

from collector.storage import Repo


def manual_source(inbox, **options):
    return {"name": "manual", "plugin": "manual_import", "dataset": "product_heat",
            "options": {"inbox": str(inbox), "metric": "heat", "timezone": "Asia/Tokyo", **options}}


def test_csv_with_bom_and_japanese_time(engine, clock, make_runner, tmp_path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    (inbox / "a.csv").write_bytes("item_key,value,observed_at\nP001,1.2万,2026-12-14 09:00\n".encode("utf-8-sig"))
    runner = make_runner([manual_source(inbox)])
    rep = runner.run_source("manual")
    assert rep.status == "success" and rep.accepted == 1
    row = Repo(engine).latest_values("product_heat")[0]
    assert row["value"] == 12000
    assert row["observed_at"].isoformat() == "2026-12-14T00:00:00+00:00"   # 东京 9 点 = UTC 0 点


def test_csv_without_observed_at_is_rejected_with_reason(engine, clock, make_runner, tmp_path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    (inbox / "bad.csv").write_text("item_key,value\nP001,10\n", encoding="utf-8")
    runner = make_runner([manual_source(inbox)])
    rep = runner.run_source("manual")
    assert rep.status == "no_data"
    reasons = list((inbox / "rejected").glob("*.reason.txt"))
    assert reasons and "observed_at" in reasons[0].read_text(encoding="utf-8")
    assert Repo(engine).count_records() == 0


def test_json_records_import(engine, clock, make_runner, tmp_path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    data = {"records": [{"item_key": "K1", "value": 5, "observed_at": "2026-12-13T12:00:00Z"}]}
    (inbox / "k.json").write_text(json.dumps(data), encoding="utf-8")
    rep = make_runner([manual_source(inbox)]).run_source("manual")
    assert rep.accepted == 1


def test_saved_html_page_import_uses_file_time(engine, clock, make_runner, tmp_path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    html = '<ul><li class="item"><span class="item-id">P9</span><span class="heat">321</span></li></ul>'
    saved = inbox / "saved.html"
    saved.write_text(html, encoding="utf-8")
    saved_at = (clock.now() - timedelta(hours=2)).timestamp()
    os.utime(saved, (saved_at, saved_at))   # 页面是两小时前保存的
    src = manual_source(inbox, html={"item_selector": "li.item", "metric": "heat",
                                     "fields": {"item_key": {"selector": ".item-id"}, "value": {"selector": ".heat"}}})
    rep = make_runner([src]).run_source("manual")
    assert rep.accepted == 1
    row = Repo(engine).latest_values("product_heat")[0]
    assert row["value"] == 321
    assert row["observed_at"] == clock.now() - timedelta(hours=2)


def test_empty_inbox_is_not_a_failure(engine, clock, make_runner, tmp_path):
    rep = make_runner([manual_source(tmp_path / "empty")]).run_source("manual")
    assert rep.status == "no_data"
