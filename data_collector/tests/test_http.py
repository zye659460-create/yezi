"""抓取器层面：429 / 401 / 403 / 验证码 / 5xx / robots.txt / 请求间隔。"""

import random
from datetime import datetime, timezone

import httpx
import pytest

from collector.errors import AuthRequired, CaptchaDetected, Forbidden, RateLimited, RobotsDisallowed, SourceUnavailable
from collector.http import FetchPolicy, PoliteFetcher, parse_retry_after
from collector.judge.rules import load_rules
from tests.conftest import html_response

URL = "https://shop.test/p"


def make_fetcher(site, clock, **policy):
    base = dict(user_agent="TestCollector/0.1", min_interval_seconds=1, jitter_seconds=(0, 0),
                max_retries=2, backoff_base_seconds=2, max_inline_wait_seconds=60, respect_robots_txt=False)
    base.update(policy)
    return PoliteFetcher("t", FetchPolicy(**base), load_rules().markers, transport=site.transport,
                         sleep=clock.sleep, monotonic=clock.monotonic, wall_clock=clock.now, rng=random.Random(0))


def test_parse_retry_after():
    now = datetime(2026, 12, 14, 0, 0, tzinfo=timezone.utc)
    assert parse_retry_after("120", now) == 120
    assert parse_retry_after("Mon, 14 Dec 2026 00:05:00 GMT", now) == 300
    assert parse_retry_after("garbage", now) is None
    assert parse_retry_after(None, now) is None


def test_429_short_retry_after_is_honoured_then_succeeds(site, clock):
    site.set("/p", html_response("slow down", 429, {"Retry-After": "7"}), html_response("<p>ok</p>"))
    f = make_fetcher(site, clock)
    resp = f.get(URL)
    assert resp.status_code == 200
    assert site.count("/p") == 2
    assert max(f.waits) >= 7          # 至少等了 Retry-After 要求的 7 秒


def test_429_long_retry_after_gives_up_without_hammering(site, clock):
    site.set("/p", html_response("slow down", 429, {"Retry-After": "3600"}))
    f = make_fetcher(site, clock)
    with pytest.raises(RateLimited) as exc:
        f.get(URL)
    assert site.count("/p") == 1      # 不会立即反复请求
    assert f.waits == []              # 也不会在进程里傻等一小时
    assert exc.value.retry_after >= 3600


def test_429_without_header_uses_exponential_backoff_and_stops(site, clock):
    site.set("/p", html_response("slow down", 429))
    f = make_fetcher(site, clock)
    with pytest.raises(RateLimited):
        f.get(URL)
    assert site.count("/p") == 3      # 1 次 + 最多 2 次重试
    backoffs = [w for w in f.waits if w >= 2]
    assert backoffs == [2, 4]         # 2 秒、4 秒：指数退避


def test_401_stops_immediately(site, clock):
    site.set("/p", html_response("unauthorized", 401))
    f = make_fetcher(site, clock)
    with pytest.raises(AuthRequired):
        f.get(URL)
    assert site.count("/p") == 1


def test_403_stops_immediately(site, clock):
    site.set("/p", html_response("<h1>Forbidden</h1>", 403))
    f = make_fetcher(site, clock)
    with pytest.raises(Forbidden):
        f.get(URL)
    assert site.count("/p") == 1


def test_403_challenge_page_is_reported_as_captcha(site, clock):
    site.set("/p", html_response('<div id="challenge-platform">Verify you are human</div>', 403))
    f = make_fetcher(site, clock)
    with pytest.raises(CaptchaDetected) as exc:
        f.get(URL)
    assert site.count("/p") == 1
    assert "challenge-platform" in exc.value.sample


def test_5xx_retries_a_little_then_reports_unavailable(site, clock):
    site.set("/p", html_response("oops", 503))
    f = make_fetcher(site, clock)
    with pytest.raises(SourceUnavailable):
        f.get(URL)
    assert site.count("/p") == 3


def test_network_error_reports_unavailable(site, clock):
    def boom(request):
        raise httpx.ConnectError("dns failed", request=request)
    site.set("/p", boom)
    f = make_fetcher(site, clock)
    with pytest.raises(SourceUnavailable):
        f.get(URL)


def test_min_interval_between_requests(site, clock):
    site.set("/p", html_response("<p>ok</p>"))
    f = make_fetcher(site, clock, min_interval_seconds=10)
    f.get(URL)
    f.get(URL)
    assert f.waits and abs(f.waits[0] - 10) < 1e-6


def test_honest_user_agent_is_sent(site, clock):
    site.set("/p", html_response("<p>ok</p>"))
    make_fetcher(site, clock).get(URL)
    assert site.requests[-1].headers["User-Agent"] == "TestCollector/0.1"


def test_robots_txt_is_respected(site, clock):
    site.set("/robots.txt", lambda r: httpx.Response(200, text="User-agent: *\nDisallow: /private\n"))
    site.set("/public", html_response("<p>ok</p>"))
    site.set("/private", html_response("<p>secret</p>"))
    f = make_fetcher(site, clock, respect_robots_txt=True)
    assert f.get("https://shop.test/public").status_code == 200
    with pytest.raises(RobotsDisallowed):
        f.get("https://shop.test/private")
    assert site.count("/private") == 0
    assert site.count("/robots.txt") == 1  # robots.txt 只读一次
