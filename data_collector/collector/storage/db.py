"""数据库表结构。生产用云端 PostgreSQL（Supabase / Neon / RDS 都行），本地试用可以用 SQLite。

表一览：
  sources       数据源配置快照
  source_state  每个来源的健康状态：熔断、等待授权、连续失败、最后成功时间、降频倍数、数据是否过期
  runs          每次运行的记录：状态、错误类型、HTTP 状态码、写入条数
  records       采集到的数值（只存 accepted / quarantined；value 不允许为空）
  judgments     判断器的每一次结论 + 输入快照 + 人工标注
  diagnostics   出问题时保留的原始页面/接口样本
  gaps          采集缺口：pending 待补 / backfilled 已补采 / unrecoverable 无法补（保留缺口，不造数据）
视图：
  latest_records_v  每个条目最新的已接受数值，附带“数据已过期”标记
"""

from __future__ import annotations

import os

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    create_engine,
    text,
)
from sqlalchemy.engine import Engine, make_url

metadata = MetaData()
TS = DateTime(timezone=True)

sources = Table(
    "sources", metadata,
    Column("name", String(100), primary_key=True),
    Column("plugin", String(200), nullable=False),
    Column("dataset", String(100), nullable=False),
    Column("enabled", Boolean, nullable=False),
    Column("config", JSON, nullable=False),
    Column("updated_at", TS),
)

source_state = Table(
    "source_state", metadata,
    Column("source", String(100), primary_key=True),
    Column("breaker", String(20), nullable=False, default="closed"),   # closed / open / half_open
    Column("breaker_reason", Text),
    Column("opened_at", TS),
    Column("resume_after", TS),          # 为空且 breaker=open 表示需要人工 reset
    Column("cooldown_hours", Float),
    Column("needs_auth", Boolean, nullable=False, default=False),
    Column("needs_auth_reason", Text),
    Column("consecutive_failures", Integer, nullable=False, default=0),
    Column("last_attempt_at", TS),
    Column("last_success_at", TS),
    Column("last_window_end", TS),
    Column("last_error_kind", String(40)),
    Column("last_error_message", Text),
    Column("last_error_at", TS),
    Column("interval_multiplier", Float, nullable=False, default=1.0),
    Column("next_allowed_at", TS),
    Column("data_stale", Boolean, nullable=False, default=False),
    Column("lease_until", TS),
)

runs = Table(
    "runs", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("source", String(100), nullable=False),
    Column("dataset", String(100), nullable=False),
    Column("started_at", TS, nullable=False),
    Column("finished_at", TS),
    Column("status", String(20), nullable=False),   # running / success / no_data / failed / skipped
    Column("error_kind", String(40)),
    Column("error_message", Text),
    Column("http_status", Integer),
    Column("window_start", TS),
    Column("window_end", TS),
    Column("fallback_for", String(100)),
    Column("requests_made", Integer, nullable=False, default=0),
    Column("records_accepted", Integer, nullable=False, default=0),
    Column("records_quarantined", Integer, nullable=False, default=0),
    Column("records_rejected", Integer, nullable=False, default=0),
    Index("ix_runs_source_started", "source", "started_at"),
)

records = Table(
    "records", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("dataset", String(100), nullable=False),
    Column("source", String(100), nullable=False),
    Column("item_key", String(500), nullable=False),
    Column("metric", String(100), nullable=False),
    Column("value", Float, nullable=False),          # 不允许为空：解析失败的值根本进不来
    Column("observed_at", TS, nullable=False),
    Column("collected_at", TS, nullable=False),
    Column("run_id", Integer),
    Column("status", String(20), nullable=False),    # accepted / quarantined
    Column("judge_hits", JSON),
    Column("raw", JSON),
    UniqueConstraint("dataset", "source", "item_key", "metric", "observed_at", name="uq_records_point"),
    Index("ix_records_lookup", "dataset", "item_key", "metric", "observed_at"),
)

judgments = Table(
    "judgments", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("run_id", Integer),
    Column("source", String(100), nullable=False),
    Column("dataset", String(100), nullable=False),
    Column("verdict", String(20), nullable=False),
    Column("counts", JSON),
    Column("hits", JSON),
    Column("input", JSON, nullable=False),          # 输入快照：可以原样重放
    Column("created_at", TS, nullable=False),
    Column("human_label", String(20)),              # 人工标注的正确结论
    Column("human_note", Text),
    Column("labeled_at", TS),
)

diagnostics = Table(
    "diagnostics", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("run_id", Integer),
    Column("source", String(100), nullable=False),
    Column("kind", String(40), nullable=False),
    Column("http_status", Integer),
    Column("url", Text),
    Column("message", Text),
    Column("sample", Text),
    Column("created_at", TS, nullable=False),
)

gaps = Table(
    "gaps", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("source", String(100), nullable=False),
    Column("window_start", TS, nullable=False),
    Column("window_end", TS, nullable=False),
    Column("status", String(20), nullable=False),   # pending / backfilled / unrecoverable
    Column("reason", Text),
    Column("created_at", TS, nullable=False),
    Column("updated_at", TS, nullable=False),
)

LATEST_VIEW_SQL = """
SELECT r.dataset, r.source, r.item_key, r.metric, r.value, r.observed_at, r.collected_at,
       s.data_stale, s.last_success_at,
       CASE WHEN s.data_stale THEN '数据已过期' ELSE '正常' END AS freshness
FROM (
    SELECT dataset, source, item_key, metric, value, observed_at, collected_at,
           ROW_NUMBER() OVER (PARTITION BY dataset, source, item_key, metric ORDER BY observed_at DESC) AS rn
    FROM records
    WHERE status = 'accepted'
) r
LEFT JOIN source_state s ON s.source = r.source
WHERE r.rn = 1
"""


def normalize_url(url: str) -> str:
    """Supabase 等平台给的是 postgresql:// 或 postgres://，这里统一换成 psycopg3 驱动。"""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


def database_url(explicit: str | None = None) -> str:
    return normalize_url(explicit or os.environ.get("DATABASE_URL") or "sqlite:///collector.db")


def connect_args_for(url: str) -> dict:
    """PostgreSQL 连接参数：10 秒连不上就报错；Transaction pooler（6543 端口）关闭预编译语句。"""
    parsed = make_url(url)
    if not parsed.drivername.startswith("postgresql"):
        return {}
    args: dict = {"connect_timeout": 10}
    if parsed.port == 6543:
        args["prepare_threshold"] = None
    return args


def make_engine(url: str | None = None) -> Engine:
    resolved = database_url(url)
    return create_engine(resolved, pool_pre_ping=True, future=True, connect_args=connect_args_for(resolved))


def init_db(engine: Engine) -> None:
    metadata.create_all(engine)
    with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            # Supabase 会把 public 里的表自动开放给网页 API（anon key）。
            # 开启行级安全且不加任何策略 = 网页 API 读写不到；本程序用表的所有者连接，不受影响。
            for table in metadata.sorted_tables:
                conn.execute(text(f'ALTER TABLE "{table.name}" ENABLE ROW LEVEL SECURITY'))
            version = int(conn.execute(text("SHOW server_version_num")).scalar_one())
            options = " WITH (security_invoker = true)" if version >= 150000 else ""
            conn.execute(text(f"CREATE OR REPLACE VIEW latest_records_v{options} AS " + LATEST_VIEW_SQL))
        else:
            conn.execute(text("DROP VIEW IF EXISTS latest_records_v"))
            conn.execute(text("CREATE VIEW latest_records_v AS " + LATEST_VIEW_SQL))
