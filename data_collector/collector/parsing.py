"""数字、时间、JSON 路径的解析工具。解析不出来一律返回 None，不猜、不补 0。"""

from __future__ import annotations

import math
import re
import unicodedata
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

MISSING = object()

_UNITS = {
    "万": 1e4, "萬": 1e4, "w": 1e4, "W": 1e4,
    "亿": 1e8, "億": 1e8,
    "千": 1e3, "k": 1e3, "K": 1e3,
    "m": 1e6, "M": 1e6,
    "b": 1e9, "B": 1e9,
}
_NUM_RE = re.compile(r"^([-+]?\d+(?:\.\d+)?)\s*(万|萬|亿|億|千|[wWkKmMbB])?$")


def parse_number(value: Any) -> float | None:
    """'1,234' -> 1234；'1.2万' -> 12000；'３.５K' -> 3500；'--' / '' / None -> None。"""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        f = float(value)
        return None if math.isnan(f) or math.isinf(f) else f
    text = unicodedata.normalize("NFKC", str(value)).strip()
    text = text.replace(",", "").replace(" ", "")
    for suffix in ("件", "回", "人", "個", "个", "円", "¥", "￥", "+"):
        text = text.replace(suffix, "")
    m = _NUM_RE.match(text)
    if not m:
        return None
    number = float(m.group(1))
    unit = m.group(2)
    if unit:
        number *= _UNITS[unit]
    return number


def parse_datetime(value: Any, default_tz: str = "UTC") -> datetime | None:
    """支持 ISO 8601、'2026-12-14'、'2026/12/14 10:00'、Unix 秒/毫秒。不带时区时按 default_tz 解释。"""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        ts = float(value)
        if ts > 1e12:  # 毫秒
            ts /= 1000
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    else:
        text = unicodedata.normalize("NFKC", str(value)).strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        dt = None
        try:
            dt = datetime.fromisoformat(text)
        except ValueError:
            for fmt in ("%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y/%m/%d", "%Y-%m-%d %H:%M"):
                try:
                    dt = datetime.strptime(text, fmt)
                    break
                except ValueError:
                    continue
        if dt is None:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo(default_tz))
    return dt.astimezone(timezone.utc)


def get_path(data: Any, path: str | None) -> Any:
    """按 'data.items.0.stats.heat' 取值；路径不存在返回 MISSING（与值为 None 区分）。"""
    if path is None or path == "":
        return data
    current = data
    for part in path.split("."):
        if isinstance(current, dict):
            if part not in current:
                return MISSING
            current = current[part]
        elif isinstance(current, list):
            try:
                current = current[int(part)]
            except (ValueError, IndexError):
                return MISSING
        else:
            return MISSING
    return current
