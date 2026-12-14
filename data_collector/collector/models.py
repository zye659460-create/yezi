"""基础数据结构：错误类型、时间窗口、记录、一次抓取的结果。"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(dt: datetime | None) -> datetime | None:
    """数据库（尤其 SQLite）读回来的时间可能不带时区，这里统一成 UTC。"""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class ErrorKind(str, enum.Enum):
    RATE_LIMITED = "rate_limited"            # HTTP 429 / 请求过于频繁
    AUTH_REQUIRED = "auth_required"          # HTTP 401 / 缺少授权 / 要求登录
    FORBIDDEN = "forbidden"                  # HTTP 403 / 权限不足
    CAPTCHA = "captcha"                      # 验证码 / 人机验证
    STRUCTURE_CHANGED = "structure_changed"  # 页面或接口结构变了，解析不出来
    UNAVAILABLE = "unavailable"              # 5xx / 超时 / 网络错误 / 404
    ROBOTS_DISALLOWED = "robots_disallowed"  # robots.txt 不允许
    JUDGE_REJECTED = "judge_rejected"        # 判断器整批拒收
    INTERNAL = "internal"                    # 采集器自身的程序错误


ERROR_LABELS_ZH: dict[str, str] = {
    ErrorKind.RATE_LIMITED.value: "请求过于频繁(429)",
    ErrorKind.AUTH_REQUIRED.value: "需要授权(401/登录)",
    ErrorKind.FORBIDDEN.value: "权限不足(403)",
    ErrorKind.CAPTCHA.value: "验证码/人机验证",
    ErrorKind.STRUCTURE_CHANGED.value: "页面结构变化",
    ErrorKind.UNAVAILABLE.value: "来源暂时不可用",
    ErrorKind.ROBOTS_DISALLOWED.value: "robots.txt 不允许",
    ErrorKind.JUDGE_REJECTED.value: "判断器拒收",
    ErrorKind.INTERNAL.value: "程序内部错误",
}


@dataclass
class Window:
    """一次采集覆盖的时间段。快照型来源只用 end（= 采集时刻）。"""

    start: datetime
    end: datetime


@dataclass
class Record:
    """一条观测值。value 为 None 表示“没解析出来”，绝不等于 0。"""

    item_key: str | None
    metric: str
    value: float | None
    observed_at: datetime
    raw: dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> dict[str, Any]:
        return {
            "item_key": self.item_key,
            "metric": self.metric,
            "value": self.value,
            "observed_at": self.observed_at.isoformat(),
            "raw": self.raw,
        }

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Record":
        return cls(
            item_key=data.get("item_key"),
            metric=data["metric"],
            value=data.get("value"),
            observed_at=as_utc(datetime.fromisoformat(data["observed_at"])),
            raw=data.get("raw") or {},
        )


@dataclass
class FetchResult:
    """插件一次 fetch 的产出。"""

    records: list[Record]
    page_class: str = "normal"         # normal / captcha / login_wall / error_page / empty
    http_status: int | None = None
    url: str | None = None
    sample: str | None = None          # 原始内容片段，出问题时存为诊断样本
    nothing_new: bool = False          # 例如手动导入文件夹里没有新文件（什么都没做）
    empty_ok: bool = False             # 来源正常响应，且这个时间段确实没有数据（按时间段取数的接口）
    notes: list[str] = field(default_factory=list)
    context: dict[str, Any] = field(default_factory=dict)  # 插件自用（例如待移动的文件）
