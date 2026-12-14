"""端到端：调度 + 熔断 + 授权 + 结构变化 + 回退 + 缺口 + 补采，全部落在数据库里。"""

from datetime import datetime, timedelta, timezone

import httpx

from collector.storage import Repo
from tests.conftest import HTML_SOURCE, html_response, json_response, ranking_html

CAPTCHA_PAGE = '<html><body><div id="challenge-platform"><h1>Verify you are human</h1></div></body></html>'


def latest(engine, dataset="product_heat"):
    return {r["item_key"]: r for r in Repo(engine).latest_values(dataset)}


# ---------------- 正常 + 验证码 ----------------

def test_captcha_opens_breaker_keeps_last_data_and_marks_stale(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    site.set("/ranking", html_response(ranking_html([("P001", "1.2万"), ("P002", "8,450")])))
    rep = runner.run_source("shop_rank")
    assert rep.status == "success" and rep.accepted == 2
    assert latest(engine)["P001"]["value"] == 12000

    clock.advance(hours=1)
    site.set("/ranking", html_response(CAPTCHA_PAGE, 403))
    rep = runner.run_source("shop_rank")
    assert rep.status == "failed" and rep.error_kind == "captcha"
    assert rep.diagnostic_id is not None

    st = runner.repo.get_state("shop_rank")
    assert st["breaker"] == "open"
    assert st["data_stale"] is True
    assert st["last_success_at"] == datetime(2026, 12, 14, 0, 0, tzinfo=timezone.utc)
    # 最后一次成功的数据还在，并被标记为“已过期”
    rows = latest(engine)
    assert rows["P001"]["value"] == 12000 and rows["P001"]["data_stale"] is True
    # 诊断样本保存了验证页原文
    assert "challenge-platform" in runner.repo.get_diagnostic(rep.diagnostic_id)["sample"]

    # 冷却期内：不发出任何请求
    calls_before = len(site.calls)
    clock.advance(hours=2)
    rep = runner.run_source("shop_rank")
    assert rep.status == "skipped" and rep.error_kind == "circuit_open"
    assert len(site.calls) == calls_before


def test_breaker_half_open_recovers_after_cooldown(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    site.set("/ranking", html_response(CAPTCHA_PAGE, 200))
    assert runner.run_source("shop_rank").error_kind == "captcha"

    clock.advance(hours=25)  # 超过 24 小时冷却期 → 试探一次
    site.set("/ranking", html_response(ranking_html([("P001", "100")])))
    rep = runner.run_source("shop_rank")
    assert rep.status == "success"
    st = runner.repo.get_state("shop_rank")
    assert st["breaker"] == "closed" and st["data_stale"] is False and st["consecutive_failures"] == 0


def test_half_open_failure_doubles_cooldown(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    site.set("/ranking", html_response(CAPTCHA_PAGE, 200))
    runner.run_source("shop_rank")
    clock.advance(hours=25)
    runner.run_source("shop_rank")  # 试探仍是验证码
    st = runner.repo.get_state("shop_rank")
    assert st["breaker"] == "open" and st["cooldown_hours"] == 48


def test_captcha_manual_reset_mode(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE], defaults={"breaker": {"captcha_manual_reset": True}})
    site.set("/ranking", html_response(CAPTCHA_PAGE, 200))
    runner.run_source("shop_rank")
    clock.advance(days=10)
    rep = runner.run_source("shop_rank")
    assert rep.status == "skipped" and "reset" in rep.message


# ---------------- 429 ----------------

def test_429_defers_next_run_and_slows_schedule(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    site.set("/ranking", html_response("Too Many Requests", 429, {"Retry-After": "7200"}))
    rep = runner.run_source("shop_rank")
    assert rep.error_kind == "rate_limited"
    assert site.count("/ranking") == 1
    st = runner.repo.get_state("shop_rank")
    assert st["interval_multiplier"] == 2
    assert st["next_allowed_at"] >= clock.now() + timedelta(seconds=7199)

    # 1 小时后：既没到“翻倍后的调度间隔”，也没过 Retry-After，不会再请求
    clock.advance(hours=1)
    assert runner.due_sources() == []
    rep = runner.run_source("shop_rank")
    assert rep.status == "skipped" and rep.error_kind == "rate_limit_cooldown"
    assert site.count("/ranking") == 1

    # 过了 Retry-After 且成功后，降频倍数减半
    clock.advance(hours=2)
    site.set("/ranking", html_response(ranking_html([("P001", "10")])))
    assert runner.run_source("shop_rank").status == "success"
    assert runner.repo.get_state("shop_rank")["interval_multiplier"] == 1


# ---------------- 401 / 403 / 授权 ----------------

def test_401_stops_until_user_authorizes(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    site.set("/ranking", html_response("unauthorized", 401))
    rep = runner.run_source("shop_rank")
    assert rep.error_kind == "auth_required"
    assert runner.repo.get_state("shop_rank")["needs_auth"] is True

    clock.advance(days=3)
    assert runner.run_source("shop_rank").error_kind == "needs_auth"
    assert site.count("/ranking") == 1          # 等待授权期间一次都不请求

    runner.repo.update_state("shop_rank", needs_auth=False, needs_auth_reason=None)  # = auth-done
    site.set("/ranking", html_response(ranking_html([("P001", "10")])))
    assert runner.run_source("shop_rank").status == "success"


def test_403_records_reason_and_stops(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    site.set("/ranking", html_response("<h1>Access denied</h1>", 403))
    rep = runner.run_source("shop_rank")
    assert rep.error_kind == "forbidden"
    st = runner.repo.get_state("shop_rank")
    assert st["needs_auth"] is True and "403" in st["needs_auth_reason"]
    runs = runner.repo.list_runs("shop_rank")
    assert runs[0]["http_status"] == 403 and runs[0]["error_kind"] == "forbidden"


def test_oauth_without_token_sends_no_request(engine, site, clock, make_runner, monkeypatch):
    monkeypatch.delenv("SHOP_API_TOKEN", raising=False)
    src = {
        "name": "official", "plugin": "oauth_api", "dataset": "shop_sales",
        "options": {"url": "https://api.shop.test/stats", "token_env": "SHOP_API_TOKEN",
                    "items_path": "data", "item_key_path": "id", "value_path": "sold"},
    }
    runner = make_runner([src])
    rep = runner.run_source("official")
    assert rep.error_kind == "auth_required" and rep.requests == 0
    assert site.calls == []

    monkeypatch.setenv("SHOP_API_TOKEN", "tok-123")
    runner.repo.update_state("official", needs_auth=False)
    site.set("/stats", json_response({"data": [{"id": "A", "sold": 5}]}))
    assert runner.run_source("official").status == "success"
    assert site.requests[-1].headers["Authorization"] == "Bearer tok-123"


# ---------------- 结构变化 / 解析失败 ----------------

def test_structure_change_writes_nothing_and_keeps_sample(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    site.set("/ranking", html_response(ranking_html([("P001", "500")])))
    runner.run_source("shop_rank")

    redesigned = '<html><body><section class="rank-list"><article data-id="P001"><p class="score">0</p></article></section></body></html>'
    site.set("/ranking", html_response(redesigned))
    for i in range(3):
        clock.advance(hours=1)
        rep = runner.run_source("shop_rank")
        assert rep.error_kind == "structure_changed"
    # 没有写入任何“0”
    assert Repo(engine).count_records("shop_rank") == 1
    assert latest(engine)["P001"]["value"] == 500
    # 连续 3 次 → 熔断；诊断样本里有改版后的页面
    st = runner.repo.get_state("shop_rank")
    assert st["breaker"] == "open" and st["consecutive_failures"] == 3
    diags = runner.repo.list_diagnostics("shop_rank")
    assert len(diags) == 3 and diags[0]["kind"] == "structure_changed"
    assert "rank-list" in runner.repo.get_diagnostic(diags[0]["id"])["sample"]


def test_unparsable_value_is_rejected_not_zero(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    site.set("/ranking", html_response(ranking_html([("P001", "1,234"), ("P002", "--"), ("P003", "0")])))
    rep = runner.run_source("shop_rank")
    assert rep.status == "success" and rep.accepted == 2 and rep.rejected == 1
    rows = latest(engine)
    assert "P002" not in rows                # 没解析出来的不入库
    assert rows["P003"]["value"] == 0        # 页面上明确写着 0 的才是 0


def test_all_values_unparsable_rejects_whole_batch(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    site.set("/ranking", html_response(ranking_html([("P001", "--"), ("P002", "N/A")])))
    rep = runner.run_source("shop_rank")
    assert rep.status == "failed" and rep.error_kind == "judge_rejected"
    assert Repo(engine).count_records() == 0


def test_sudden_zero_is_quarantined_not_published(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    for v in ("5000", "5200", "4900"):
        site.set("/ranking", html_response(ranking_html([("P001", v), ("P002", "300")])))
        runner.run_source("shop_rank")
        clock.advance(hours=1)
    site.set("/ranking", html_response(ranking_html([("P001", "0"), ("P002", "310")])))
    rep = runner.run_source("shop_rank")
    assert rep.quarantined == 1 and rep.accepted == 1
    assert latest(engine)["P001"]["value"] == 4900          # “最新数据”里仍是上次可信的值
    assert Repo(engine).count_records("shop_rank", status="quarantined") == 1


# ---------------- 回退来源 / 手动导入 ----------------

def test_falls_back_to_manual_import_when_public_page_down(engine, site, clock, make_runner, tmp_path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    (inbox / "export.csv").write_text("item_key,value,observed_at\nP001,777,2026-12-13 23:00\n", encoding="utf-8")
    primary = {**HTML_SOURCE, "fallbacks": ["manual"]}
    manual = {"name": "manual", "plugin": "manual_import", "dataset": "product_heat", "schedule": False,
              "options": {"inbox": str(inbox), "metric": "heat", "timezone": "UTC"}}
    runner = make_runner([primary, manual])
    site.set("/ranking", html_response("Service Unavailable", 503))
    rep = runner.run_source("shop_rank")
    assert rep.status == "failed" and rep.error_kind == "unavailable"
    assert rep.fallbacks and rep.fallbacks[0].status == "success"
    assert latest(engine)["P001"]["source"] == "manual"
    assert (inbox / "processed").exists() and not (inbox / "export.csv").exists()
    runs = runner.repo.list_runs("manual")
    assert runs[0]["fallback_for"] == "shop_rank"


# ---------------- 连续失败 / 缺口 / 补采 ----------------

def test_consecutive_failures_and_snapshot_gap_is_not_faked(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    site.set("/ranking", html_response(ranking_html([("P001", "100")])))
    first_success = clock.now()          # 运行开始的时刻就是这次成功的时间
    runner.run_source("shop_rank")

    site.set("/ranking", html_response("down", 502))
    for _ in range(2):
        clock.advance(hours=1)
        runner.run_source("shop_rank")
    st = runner.repo.get_state("shop_rank")
    assert st["consecutive_failures"] == 2
    assert st["last_error_kind"] == "unavailable"
    assert st["last_success_at"] == first_success
    gaps = runner.repo.list_gaps("shop_rank", status="pending")
    assert len(gaps) == 1 and gaps[0]["window_start"] == first_success   # 连续失败合并成一个缺口

    clock.advance(hours=1)
    site.set("/ranking", html_response(ranking_html([("P001", "120")])))
    runner.run_source("shop_rank")
    gap = runner.repo.list_gaps("shop_rank")[0]
    assert gap["status"] == "unrecoverable" and "不补假数据" in gap["reason"]
    assert Repo(engine).count_records("shop_rank") == 2   # 只有两次真实观测，中间没有被补任何数据


def test_time_series_source_backfills_missing_window_after_recovery(engine, site, clock, make_runner):
    src = {
        "name": "trend_api", "plugin": "json_api", "dataset": "keyword_trend",
        "interval_minutes": 1440, "backfill_chunk_hours": 24, "max_retries": 0,
        "options": {"url": "https://api.trend.test/v1/points",
                    "params": {"from": "{start_date}", "to": "{end_date}"}, "window_params": True,
                    "items_path": "points", "item_key_path": "kw", "value_path": "score",
                    "observed_at_path": "date", "metric": "score", "timezone": "UTC"},
    }

    def api(request: httpx.Request):
        start = datetime.fromisoformat(request.url.params["from"]).date()
        end = datetime.fromisoformat(request.url.params["to"]).date()
        days = (end - start).days            # [from, to) 按天
        points = [{"kw": "防災グッズ", "score": 100 + d, "date": (start + timedelta(days=d)).isoformat()}
                  for d in range(days)]
        return httpx.Response(200, json={"points": points})

    runner = make_runner([src])
    site.set("/v1/points", api)
    assert runner.run_source("trend_api").status == "success"   # 12-13 这一天

    site.set("/v1/points", json_response({"error": "maintenance"}, 503))
    for _ in range(2):
        clock.advance(days=1)
        runner.run_source("trend_api")
    assert len(runner.repo.list_gaps("trend_api", status="pending")) == 1

    clock.advance(days=1)
    site.set("/v1/points", api)
    rep = runner.run_source("trend_api")
    assert rep.status == "success" and rep.gaps_resolved == 1
    assert runner.repo.list_gaps("trend_api")[0]["status"] == "backfilled"
    dates = sorted(r["observed_at"].date().isoformat() for r in _all_records(engine, "trend_api"))
    assert dates == ["2026-12-13", "2026-12-14", "2026-12-15", "2026-12-16"]   # 失败的两天被真实数据补上


def _all_records(engine, source):
    from sqlalchemy import select
    from collector.storage.db import records
    with engine.connect() as conn:
        return [dict(r._mapping) for r in conn.execute(select(records).where(records.c.source == source))]


def test_run_due_only_runs_due_sources(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE, {**HTML_SOURCE, "name": "paused", "enabled": False}])
    site.set("/ranking", html_response(ranking_html([("P001", "1")])))
    assert [r.source for r in runner.run_due()] == ["shop_rank"]
    clock.advance(minutes=30)
    assert runner.run_due() == []
    clock.advance(minutes=31)
    assert [r.source for r in runner.run_due()] == ["shop_rank"]


def test_lease_prevents_parallel_runs(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    assert runner.repo.try_lease("shop_rank", clock.now(), 1800) is True
    rep = runner.run_source("shop_rank")
    assert rep.status == "skipped" and "正在运行" in rep.message
    assert site.calls == []
