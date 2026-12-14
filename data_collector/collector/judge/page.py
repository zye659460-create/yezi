"""页面类型识别：正常页 / 验证码 / 登录墙 / 错误页 / 空页面。

抓取器和插件都用同一个识别函数，判断标准只有一份（规则表里的 page_markers）。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class PageMarkers:
    captcha_strong: list[str] = field(default_factory=list)
    captcha_weak: list[str] = field(default_factory=list)
    login_wall: list[str] = field(default_factory=list)
    error_page: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict | None) -> "PageMarkers":
        data = data or {}
        return cls(
            captcha_strong=list(data.get("captcha_strong", [])),
            captcha_weak=list(data.get("captcha_weak", [])),
            login_wall=list(data.get("login_wall", [])),
            error_page=list(data.get("error_page", [])),
        )


_SCRIPT_RE = re.compile(r"<script\b.*?</script>", re.S)
_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


def _hits(text_lower: str, markers: list[str]) -> list[str]:
    return [m for m in markers if m.lower() in text_lower]


def _strip_scripts(text_lower: str) -> str:
    """弱标记只看页面正文：去掉 <script> 和注释，避免正常页面引用验证码库时被误判。"""
    return _COMMENT_RE.sub(" ", _SCRIPT_RE.sub(" ", text_lower))


def classify_page(
    text: str | None,
    status: int = 200,
    *,
    markers: PageMarkers,
    data_missing: bool = False,
) -> tuple[str, list[str]]:
    """返回 (页面类型, 命中的标记)。

    data_missing=True 表示“按配置的选择器/路径在页面上找不到数据”，
    这时弱标记（比如 captcha、请登录）才会被当真。
    """
    low = (text or "").lower()
    body = _strip_scripts(low)
    suspicious = status >= 400 or data_missing

    hits = _hits(low, markers.captcha_strong)      # 强标记：连脚本地址一起看（挑战页的特征常在脚本里）
    if hits:
        return "captcha", hits
    hits = _hits(body, markers.captcha_weak)
    if hits and suspicious:
        return "captcha", hits
    hits = _hits(body, markers.login_wall)
    if hits and (status in (401, 403) or data_missing):
        return "login_wall", hits
    hits = _hits(body, markers.error_page)
    if hits and suspicious:
        return "error_page", hits
    if not body.strip():
        return "empty", []
    return "normal", []
