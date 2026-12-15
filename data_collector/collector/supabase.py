"""Supabase（以及任何 PostgreSQL）连接串的整理、检查和报错解释。

Supabase 后台点 Connect 会给三种连接串：
  Direct connection   db.<项目ID>.supabase.co:5432         只有 IPv6，很多家庭宽带和 GitHub Actions 连不上
  Session pooler      aws-0-<区域>.pooler.supabase.com:5432  推荐：IPv4 可用，支持本程序的所有功能
  Transaction pooler  aws-0-<区域>.pooler.supabase.com:6543  可用，但要关闭预编译语句（程序会自动处理）
"""

from __future__ import annotations

from urllib.parse import quote

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine, make_url

from collector.storage.db import metadata, normalize_url

PLACEHOLDERS = ("[YOUR-PASSWORD]", "[YOUR_PASSWORD]", "[PASSWORD]", "<password>")


def build_url(raw: str, password: str | None = None) -> str:
    """把从 Supabase 复制来的连接串整理成可用的样子：

    - 把 [YOUR-PASSWORD] 换成真实密码（自动转义 @ # / : ? % 等特殊字符）
    - 统一成 psycopg3 驱动
    - Supabase 地址自动加 sslmode=require（加密连接）
    """
    url = raw.strip().strip('"').strip("'")
    for ph in PLACEHOLDERS:
        if ph in url:
            if not password:
                raise ValueError("连接串里还有密码占位符，需要输入数据库密码")
            url = url.replace(ph, quote(password, safe=""))
    url = normalize_url(url)
    if not url.startswith("postgresql+psycopg://"):
        raise ValueError("连接串应以 postgresql:// 开头（在 Supabase 的 Connect 面板里选 URI 格式复制）")
    parsed = make_url(url)
    host = parsed.host or ""
    if is_supabase_host(host) and "sslmode" not in parsed.query:
        url += ("&" if "?" in url else "?") + "sslmode=require"
    return url


def is_supabase_host(host: str) -> bool:
    return host.endswith(".supabase.co") or host.endswith(".supabase.com")


def analyze_url(url: str) -> list[str]:
    """连接前的提醒（不连网也能发现的问题）。"""
    notes = []
    parsed = make_url(normalize_url(url))
    host = parsed.host or ""
    if any(ph in url for ph in PLACEHOLDERS):
        notes.append("连接串里还留着 [YOUR-PASSWORD] 占位符，没有换成真实密码")
    if host.startswith("db.") and host.endswith(".supabase.co"):
        notes.append("这是 Direct connection（直连）地址，只支持 IPv6。如果连不上，"
                     "请在 Supabase 的 Connect 面板改选 Session pooler 的连接串")
    if "pooler.supabase.com" in host:
        if parsed.port == 6543:
            notes.append("这是 Transaction pooler（6543 端口）。可以用，程序已自动关闭预编译语句；"
                         "更推荐 Session pooler（5432 端口）")
        if parsed.username and "." not in parsed.username:
            notes.append("pooler 地址的用户名应该是 postgres.<项目ID>（带一个点）。"
                         "请直接复制 Connect 面板里的完整连接串，不要手改")
    return notes


ERROR_HINTS: list[tuple[tuple[str, ...], str]] = [
    (("password authentication failed",),
     "密码不对。可以在 Supabase 后台 Project Settings → Database → Reset database password 重置，"
     "然后重新运行 setup-db"),
    (("tenant or user not found",),
     "用户名或区域不对。请在 Connect 面板复制 Session pooler 的完整连接串（用户名形如 postgres.abcdxyz），不要手改"),
    (("could not translate host name", "name or service not known", "nodename nor servname",
      "getaddrinfo failed", "no such host", "temporary failure in name resolution"),
     "找不到数据库服务器（域名解析失败）。请检查网络；如果地址是 db.xxx.supabase.co，"
     "请改用 Session pooler 连接串（直连地址只有 IPv6）"),
    (("network is unreachable", "no route to host", "cannot assign requested address"),
     "网络不通，常见原因是直连地址只有 IPv6。请改用 Session pooler 连接串"),
    (("timeout expired", "timed out", "connection timed out"),
     "连接超时。请确认电脑能打开 supabase.com；公司或校园网络可能屏蔽了 5432/6543 端口，可换个网络试试"),
    (("connection refused",),
     "服务器拒绝连接：端口或地址不对，或者 Supabase 项目处于暂停状态（免费项目长期不用会自动暂停，去后台恢复即可）"),
    (("ssl", "certificate"),
     "加密连接（SSL）出错。请确认连接串末尾是 sslmode=require"),
    (("too many connections", "max client", "remaining connection slots"),
     "数据库连接数满了。请改用 pooler 连接串，或关闭其他占用连接的程序"),
    (("prepared statement",),
     "Transaction pooler 不支持预编译语句。请改用 Session pooler（5432 端口）"),
    (("permission denied",),
     "数据库用户权限不足。请使用 Supabase 给的 postgres 用户连接串"),
]


def explain_error(exc: BaseException) -> str:
    message = str(exc).lower()
    for needles, hint in ERROR_HINTS:
        if any(n in message for n in needles):
            return hint
    return "未识别的错误，请把上面的英文报错（不要带密码）发给我一起看"


def check_connection(engine: Engine) -> dict:
    """连上数据库，返回服务器信息和本程序的表是否已建好。连不上会抛出原始异常。"""
    with engine.connect() as conn:
        if engine.dialect.name == "postgresql":
            version = conn.execute(text("select version()")).scalar_one()
            user = conn.execute(text("select current_user")).scalar_one()
            database = conn.execute(text("select current_database()")).scalar_one()
            ssl = conn.execute(text("select ssl from pg_stat_ssl where pid = pg_backend_pid()")).scalar()
        else:
            version = f"SQLite {conn.execute(text('select sqlite_version()')).scalar_one()}"
            user, database, ssl = "-", engine.url.database or "-", None
    existing = set(inspect(engine).get_table_names())
    expected = set(metadata.tables)
    return {
        "server": version.split(",")[0],
        "user": user,
        "database": database,
        "ssl": ssl,
        "tables_ready": expected <= existing,
        "missing_tables": sorted(expected - existing),
    }
