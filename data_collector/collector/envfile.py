"""读写 .env 文件（数据库连接串、API 令牌放这里，不进代码、不进 git）。

格式就是一行一个 KEY=VALUE；# 开头是注释。
程序启动时自动读取项目目录下的 .env；已经在系统环境变量里设置的值优先。
"""

from __future__ import annotations

import os
from pathlib import Path


def _parse_line(line: str) -> tuple[str, str] | None:
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        return None
    key, value = line.split("=", 1)
    key = key.strip()
    if key.startswith("export "):
        key = key[len("export "):].strip()
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1]
    return key, value


def read_env(path: str | Path) -> dict[str, str]:
    path = Path(path)
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        parsed = _parse_line(line)
        if parsed:
            out[parsed[0]] = parsed[1]
    return out


def load_env(path: str | Path) -> list[str]:
    """把 .env 里的值放进环境变量（不覆盖已经存在的）。返回加载了哪些键。"""
    loaded = []
    for key, value in read_env(path).items():
        if key not in os.environ:
            os.environ[key] = value
            loaded.append(key)
    return loaded


def set_env_value(path: str | Path, key: str, value: str) -> None:
    """更新或追加一行 KEY=VALUE，保留文件里的其他内容。"""
    path = Path(path)
    lines = path.read_text(encoding="utf-8-sig").splitlines() if path.exists() else [
        "# 本地密钥文件：不要提交到 git，不要截图发给别人",
    ]
    new_line = f'{key}="{value}"'
    for i, line in enumerate(lines):
        parsed = _parse_line(line)
        if parsed and parsed[0] == key:
            lines[i] = new_line
            break
    else:
        lines.append(new_line)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)   # 只有自己能读（Windows 上没有这个概念，忽略）
    except OSError:
        pass
