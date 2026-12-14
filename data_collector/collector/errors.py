"""采集过程中的可预期错误。每种错误对应一种固定的处理动作（见 runner.py）。"""

from __future__ import annotations

from collector.models import ErrorKind

SAMPLE_MAX_CHARS = 200_000


class CollectorError(Exception):
    kind: ErrorKind = ErrorKind.INTERNAL

    def __init__(
        self,
        message: str,
        *,
        http_status: int | None = None,
        url: str | None = None,
        sample: str | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.http_status = http_status
        self.url = url
        self.sample = sample[:SAMPLE_MAX_CHARS] if sample else sample
        self.retry_after = retry_after


class RateLimited(CollectorError):
    kind = ErrorKind.RATE_LIMITED


class AuthRequired(CollectorError):
    kind = ErrorKind.AUTH_REQUIRED


class Forbidden(CollectorError):
    kind = ErrorKind.FORBIDDEN


class CaptchaDetected(CollectorError):
    kind = ErrorKind.CAPTCHA


class StructureChanged(CollectorError):
    kind = ErrorKind.STRUCTURE_CHANGED


class SourceUnavailable(CollectorError):
    kind = ErrorKind.UNAVAILABLE


class RobotsDisallowed(CollectorError):
    kind = ErrorKind.ROBOTS_DISALLOWED


class JudgeRejected(CollectorError):
    kind = ErrorKind.JUDGE_REJECTED
