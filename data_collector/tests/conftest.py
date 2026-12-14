"""测试工具：假时钟、假网站、数据库（SQLite；设置 TEST_DATABASE_URL 时同时测 PostgreSQL）。"""

from __future__ import annotations

import os
import random
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from sqlalchemy import text

from collector.config import config_from_dict
from collector.judge.engine import Judge
from collector.judge.rules import load_rules
from collector.runner import Runner
from collector.storage import Repo, init_db, make_engine
from collector.storage.db import metadata

T0 = datetime(2026, 12, 14, 0, 0, tzinfo=timezone.utc)


class FakeClock:
    def __init__(self, start: datetime = T0) -> None:
        self.t = start
        self.mono = 1000.0
        self.sleeps: list[float] = []

    def now(self) -> datetime:
        return self.t

    def monotonic(self) -> float:
        return self.mono

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.mono += seconds
        self.t += timedelta(seconds=seconds)

    def advance(self, **kwargs) -> None:
        delta = timedelta(**kwargs)
        self.t += delta
        self.mono += delta.total_seconds()


class FakeSite:
    """按路径返回预设响应；队列里最后一个响应会一直重复。记录每次请求。"""

    def __init__(self) -> None:
        self.routes: dict[str, list] = {}
        self.calls: list[str] = []
        self.requests: list[httpx.Request] = []

    def set(self, path: str, *responses) -> None:
        self.routes[path] = list(responses)

    def count(self, path: str) -> int:
        return self.calls.count(path)

    def handler(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        self.calls.append(path)
        self.requests.append(request)
        queue = self.routes.get(path)
        if not queue:
            return httpx.Response(404, text="Not Found")
        factory = queue[0] if len(queue) == 1 else queue.pop(0)
        return factory(request) if callable(factory) else factory

    @property
    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self.handler)


def html_response(body: str, status: int = 200, headers: dict | None = None):
    return lambda req: httpx.Response(status, text=body, headers={"content-type": "text/html; charset=utf-8", **(headers or {})})


def json_response(data, status: int = 200):
    return lambda req: httpx.Response(status, json=data)


def ranking_html(items: list[tuple[str, str]]) -> str:
    lis = "".join(f'<li class="item"><span class="item-id">{k}</span><span class="heat">{v}</span></li>' for k, v in items)
    return f"<html><body><ul>{lis}</ul></body></html>"


TEST_DEFAULTS = {
    "user_agent": "TestCollector/0.1 (+mailto:test@example.com)",
    "interval_minutes": 60,
    "min_interval_seconds": 1,
    "jitter_seconds": [0, 0],
    "max_retries": 2,
    "backoff_base_seconds": 2,
    "max_inline_wait_seconds": 60,
    "stale_after_hours": 6,
    "breaker": {
        "captcha_cooldown_hours": 24,
        "structure_fail_threshold": 3,
        "structure_cooldown_hours": 6,
        "unavailable_fail_threshold": 3,
        "unavailable_cooldown_hours": 1,
    },
}


@pytest.fixture(params=["sqlite"] + (["postgresql"] if os.environ.get("TEST_DATABASE_URL") else []))
def engine(request, tmp_path):
    if request.param == "sqlite":
        eng = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    else:
        eng = make_engine(os.environ["TEST_DATABASE_URL"])
        with eng.begin() as conn:
            conn.execute(text("DROP VIEW IF EXISTS latest_records_v"))
            metadata.drop_all(conn)
    init_db(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def site():
    return FakeSite()


@pytest.fixture
def make_runner(engine, clock, site):
    def _make(sources: list[dict], defaults: dict | None = None) -> Runner:
        cfg = config_from_dict({"defaults": {**TEST_DEFAULTS, **(defaults or {})}, "sources": sources})
        return Runner(
            cfg, Repo(engine), Judge(load_rules()),
            now=clock.now, transport=site.transport, sleep=clock.sleep,
            monotonic=clock.monotonic, rng=random.Random(0),
        )
    return _make


HTML_SOURCE = {
    "name": "shop_rank",
    "plugin": "html_page",
    "dataset": "product_heat",
    "options": {
        "url": "https://shop.test/ranking",
        "item_selector": "li.item",
        "metric": "heat",
        "fields": {"item_key": {"selector": ".item-id"}, "value": {"selector": ".heat"}},
    },
}
