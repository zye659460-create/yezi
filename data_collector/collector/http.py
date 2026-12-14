"""礼貌抓取器：所有网络请求都经过这里。

它只做“退让”，不做“绕过”：
- 固定、诚实的 User-Agent（不轮换、不伪装浏览器），不用代理池；
- 遵守 robots.txt（可在配置里对官方 API 关闭）；
- 同一来源两次请求之间至少间隔 min_interval + 随机抖动；
- 429：读取 Retry-After，指数退避 + 随机抖动；等待时间超过上限就不在本次重试，交给下次调度；
- 401/403：立刻停止，不重试；
- 验证码/人机验证：立刻停止，交给熔断器；
- 5xx/超时：少量退避重试，仍失败则报“来源暂时不可用”。
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Callable
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx

from collector.errors import (
    AuthRequired,
    CaptchaDetected,
    Forbidden,
    RateLimited,
    RobotsDisallowed,
    SourceUnavailable,
)
from collector.judge.page import PageMarkers, classify_page


@dataclass
class FetchPolicy:
    user_agent: str
    min_interval_seconds: float = 10.0
    jitter_seconds: tuple[float, float] = (1.0, 5.0)
    max_retries: int = 2
    backoff_base_seconds: float = 2.0
    max_inline_wait_seconds: float = 60.0
    timeout_seconds: float = 20.0
    respect_robots_txt: bool = True


def parse_retry_after(value: str | None, now: datetime | None = None) -> float | None:
    """Retry-After 可以是秒数，也可以是 HTTP 日期。解析不了返回 None。"""
    if not value:
        return None
    value = value.strip()
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if when is None:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    now = now or datetime.now(timezone.utc)
    return max(0.0, (when - now).total_seconds())


class PoliteFetcher:
    def __init__(
        self,
        source: str,
        policy: FetchPolicy,
        markers: PageMarkers,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], datetime] | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.source = source
        self.policy = policy
        self.markers = markers
        self.sleep = sleep
        self.monotonic = monotonic
        self.wall_clock = wall_clock or (lambda: datetime.now(timezone.utc))
        self.rng = rng or random.Random()
        self.client = httpx.Client(
            headers={
                "User-Agent": policy.user_agent,
                "Accept-Language": "ja,zh-CN;q=0.8,en;q=0.5",
            },
            timeout=policy.timeout_seconds,
            transport=transport,
            follow_redirects=True,
        )
        self._last_request_at: float | None = None
        self._robots: dict[str, RobotFileParser | None] = {}
        self.request_count = 0
        self.waits: list[float] = []   # 记录每次主动等待的秒数，便于审计和测试

    def close(self) -> None:
        self.client.close()

    # ---------- 节奏控制 ----------
    def _jitter(self) -> float:
        low, high = self.policy.jitter_seconds
        return self.rng.uniform(low, high) if high > 0 else 0.0

    def _wait(self, seconds: float) -> None:
        if seconds > 0:
            self.waits.append(seconds)
            self.sleep(seconds)

    def _pace(self) -> None:
        if self._last_request_at is None:
            return
        elapsed = self.monotonic() - self._last_request_at
        self._wait(self.policy.min_interval_seconds - elapsed + self._jitter())

    def _send(self, url: str, **kwargs) -> httpx.Response:
        self._pace()
        self.request_count += 1
        try:
            return self.client.get(url, **kwargs)
        finally:
            self._last_request_at = self.monotonic()

    def _backoff(self, attempt: int) -> float:
        return self.policy.backoff_base_seconds * (2 ** attempt) + self._jitter()

    # ---------- robots.txt ----------
    def _check_robots(self, url: str) -> None:
        if not self.policy.respect_robots_txt:
            return
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self._robots:
            try:
                resp = self._send(origin + "/robots.txt")
            except httpx.HTTPError as exc:
                raise SourceUnavailable(f"读取 robots.txt 失败：{type(exc).__name__}", url=url) from exc
            if resp.status_code == 200:
                parser = RobotFileParser()
                parser.parse(resp.text.splitlines())
                self._robots[origin] = parser
            elif resp.status_code >= 500 or resp.status_code == 429:
                raise SourceUnavailable(
                    f"robots.txt 暂时读不到（HTTP {resp.status_code}），本次不抓取", url=url,
                    http_status=resp.status_code,
                )
            else:  # 404 等：网站没有设置 robots.txt，视为允许
                self._robots[origin] = None
        parser = self._robots[origin]
        if parser is not None and not parser.can_fetch(self.policy.user_agent, url):
            raise RobotsDisallowed(
                "robots.txt 不允许抓取这个地址；请改用官方 API 或手动导出文件", url=url
            )

    # ---------- 主入口 ----------
    def get(self, url: str, *, params: dict | None = None, headers: dict | None = None) -> httpx.Response:
        self._check_robots(url)
        attempt = 0
        while True:
            try:
                resp = self._send(url, params=params, headers=headers)
            except httpx.HTTPError as exc:  # 超时、连接失败等
                wait = self._backoff(attempt)
                if attempt < self.policy.max_retries and wait <= self.policy.max_inline_wait_seconds:
                    self._wait(wait)
                    attempt += 1
                    continue
                raise SourceUnavailable(f"网络错误：{type(exc).__name__}", url=url) from exc

            status = resp.status_code
            final_url = str(resp.url)

            if status == 429:
                retry_after = parse_retry_after(resp.headers.get("Retry-After"), self.wall_clock())
                wait = max(retry_after or 0.0, self._backoff(attempt))
                if attempt < self.policy.max_retries and wait <= self.policy.max_inline_wait_seconds:
                    self._wait(wait)
                    attempt += 1
                    continue
                raise RateLimited(
                    f"HTTP 429 请求过于频繁（Retry-After={resp.headers.get('Retry-After')!r}），"
                    f"本次不再重试",
                    http_status=429, url=final_url, retry_after=wait,
                )

            text = resp.text
            page_class, hits = classify_page(text, status, markers=self.markers)
            if page_class == "captcha":
                raise CaptchaDetected(
                    f"检测到验证码/人机验证（HTTP {status}，标记：{hits[:3]}）",
                    http_status=status, url=final_url, sample=text,
                )
            if status == 401 or page_class == "login_wall":
                raise AuthRequired(f"HTTP {status} 需要授权/登录", http_status=status, url=final_url, sample=text)
            if status in (403, 451):
                raise Forbidden(f"HTTP {status} 权限不足或被拒绝访问", http_status=status, url=final_url, sample=text)
            if status >= 500 or status == 408:
                retry_after = parse_retry_after(resp.headers.get("Retry-After"), self.wall_clock())
                wait = max(retry_after or 0.0, self._backoff(attempt))
                if attempt < self.policy.max_retries and wait <= self.policy.max_inline_wait_seconds:
                    self._wait(wait)
                    attempt += 1
                    continue
                raise SourceUnavailable(f"HTTP {status} 来源暂时不可用", http_status=status, url=final_url, sample=text)
            if status >= 400:
                raise SourceUnavailable(
                    f"HTTP {status}（地址可能已变化或资源不存在）", http_status=status, url=final_url, sample=text
                )
            return resp
