"""Supabase 连接向导、.env、demo 命令、CSV 编码。"""

import json
import os

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url

from collector import cli
from collector.envfile import load_env, read_env, set_env_value
from collector.storage import Repo, make_engine
from collector.storage.db import connect_args_for, metadata
from collector.supabase import analyze_url, build_url, explain_error

POOLER = "postgresql://postgres.abcdefghij:[YOUR-PASSWORD]@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres"


@pytest.fixture
def isolated_env(monkeypatch):
    """保证测试里设置的 DATABASE_URL 不会泄漏到别的测试。"""
    monkeypatch.setenv("DATABASE_URL", "placeholder")
    monkeypatch.delenv("DATABASE_URL")
    return monkeypatch


# ---------- 连接串整理 ----------

def test_build_url_escapes_password_and_adds_ssl():
    password = "p@ss#w/rd:%?"
    url = build_url(POOLER, password)
    assert url.startswith("postgresql+psycopg://postgres.abcdefghij:p%40ss%23w%2Frd%3A%25%3F@")
    assert url.endswith("/postgres?sslmode=require")
    assert make_url(url).password == password


def test_build_url_requires_password_for_placeholder():
    with pytest.raises(ValueError):
        build_url(POOLER, "")


def test_build_url_keeps_non_supabase_hosts_untouched():
    assert build_url("postgres://u:p@localhost:5432/db") == "postgresql+psycopg://u:p@localhost:5432/db"


def test_build_url_rejects_non_postgres():
    with pytest.raises(ValueError):
        build_url("mysql://u:p@host/db")


def test_analyze_url_warns_about_common_supabase_mistakes():
    direct = "postgresql://postgres:x@db.abcdefghij.supabase.co:5432/postgres"
    assert any("IPv6" in n for n in analyze_url(direct))
    tx = "postgresql://postgres.abcdefghij:x@aws-0-ap-northeast-1.pooler.supabase.com:6543/postgres"
    assert any("Transaction pooler" in n for n in analyze_url(tx))
    no_ref = "postgresql://postgres:x@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres"
    assert any("postgres.<项目ID>" in n for n in analyze_url(no_ref))
    assert analyze_url(build_url(POOLER, "x")) == []


@pytest.mark.parametrize("message, expected", [
    ('FATAL:  password authentication failed for user "postgres"', "密码不对"),
    ("FATAL: Tenant or user not found", "用户名或区域不对"),
    ('could not translate host name "db.x.supabase.co" to address', "域名解析失败"),
    ("connection timeout expired", "连接超时"),
    ("something unexpected", "未识别"),
])
def test_explain_error(message, expected):
    assert expected in explain_error(Exception(message))


def test_transaction_pooler_disables_prepared_statements():
    assert connect_args_for("postgresql+psycopg://u:p@h.pooler.supabase.com:6543/postgres")["prepare_threshold"] is None
    assert "prepare_threshold" not in connect_args_for("postgresql+psycopg://u:p@h.pooler.supabase.com:5432/postgres")
    assert connect_args_for("sqlite:///x.db") == {}


# ---------- .env ----------

def test_env_file_roundtrip(tmp_path, isolated_env):
    env = tmp_path / ".env"
    env.write_text("# 注释\nOTHER=keep\n", encoding="utf-8")
    set_env_value(env, "DATABASE_URL", "postgresql+psycopg://a:b%40c@h/db")
    set_env_value(env, "DATABASE_URL", "postgresql+psycopg://a:new@h/db")   # 更新而不是重复追加
    content = env.read_text(encoding="utf-8")
    assert content.count("DATABASE_URL=") == 1 and "OTHER=keep" in content and "# 注释" in content
    assert read_env(env)["DATABASE_URL"] == "postgresql+psycopg://a:new@h/db"

    isolated_env.setenv("OTHER", "from-system")
    loaded = load_env(env)
    assert os.environ["OTHER"] == "from-system"          # 系统环境变量优先
    assert loaded == ["DATABASE_URL"]


# ---------- 命令 ----------

def test_demo_command_runs_full_pipeline_on_sqlite(tmp_path, isolated_env, capsys):
    isolated_env.chdir(tmp_path)
    db = f"sqlite:///{tmp_path / 'demo.db'}"
    assert cli.main(["--db", db, "demo"]) == 0
    assert cli.main(["--db", db, "demo"]) == 0           # 重复运行不会产生重复数据
    out = capsys.readouterr().out
    assert "接受 3 条" in out and "拒收 1 条" in out and "P001" in out
    repo = Repo(make_engine(db))
    assert {r["item_key"] for r in repo.latest_values("demo")} == {"P001", "P002", "P003"}
    assert repo.latest_values("product_heat") == []      # 没有混进真实数据集
    assert (tmp_path / "inbox" / "demo" / "processed").exists()


def test_check_db_on_sqlite(tmp_path, isolated_env, capsys):
    db = f"sqlite:///{tmp_path / 'c.db'}"
    assert cli.main(["--db", db, "init-db"]) == 0
    assert cli.main(["--db", db, "check-db"]) == 0
    assert "已建好" in capsys.readouterr().out


def test_gbk_csv_from_chinese_excel_is_imported(engine, clock, make_runner, tmp_path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    (inbox / "excel.csv").write_bytes("item_key,value,observed_at,title\nP001,99,2026-12-14 09:00,手持风扇\n".encode("gbk"))
    src = {"name": "manual", "plugin": "manual_import", "dataset": "product_heat",
           "options": {"inbox": str(inbox), "metric": "heat", "timezone": "Asia/Tokyo"}}
    rep = make_runner([src]).run_source("manual")
    assert rep.accepted == 1
    with engine.connect() as conn:
        stored = conn.execute(text("select raw from records")).scalar_one()
    raw = stored if isinstance(stored, dict) else json.loads(stored)
    assert raw["title"] == "手持风扇" and raw["encoding"] == "gb18030"


@pytest.mark.skipif(not os.environ.get("TEST_DATABASE_URL"), reason="需要 TEST_DATABASE_URL 指向可清空的 PostgreSQL")
def test_setup_db_wizard_end_to_end_on_postgres(tmp_path, isolated_env, capsys):
    target = make_url(os.environ["TEST_DATABASE_URL"])
    engine = make_engine(os.environ["TEST_DATABASE_URL"])
    with engine.begin() as conn:
        conn.execute(text("DROP VIEW IF EXISTS latest_records_v"))
        metadata.drop_all(conn)

    raw = f"postgresql://{target.username}:[YOUR-PASSWORD]@{target.host}:{target.port}/{target.database}"
    isolated_env.setattr("builtins.input", lambda prompt="": raw)
    isolated_env.setattr("getpass.getpass", lambda prompt="": "p@ss#word")
    env_file = tmp_path / ".env"
    assert cli.main(["setup-db", "--env-file", str(env_file)]) == 0

    out = capsys.readouterr().out
    assert "连接成功" in out and "p@ss#word" not in out          # 密码不会打印出来
    saved = read_env(env_file)["DATABASE_URL"]
    assert make_url(saved).password == "p@ss#word"
    assert set(metadata.tables) <= set(inspect(engine).get_table_names())
    with engine.connect() as conn:
        rls = dict(conn.execute(text(
            "select relname, relrowsecurity from pg_class where relname in ('records', 'source_state')")).all())
        view_opts = conn.execute(text("select reloptions from pg_class where relname = 'latest_records_v'")).scalar()
    assert rls == {"records": True, "source_state": True}
    assert "security_invoker=true" in (view_opts or [])

    # 已有连接串时默认不覆盖
    isolated_env.setattr("builtins.input", lambda prompt="": "n")
    assert cli.main(["setup-db", "--env-file", str(env_file)]) == 0
    assert read_env(env_file)["DATABASE_URL"] == saved


def test_setup_db_wrong_host_gives_hint_and_saves_nothing(tmp_path, isolated_env, capsys):
    isolated_env.setattr("builtins.input", lambda prompt="": "postgresql://postgres:[YOUR-PASSWORD]@no-such-host.invalid:5432/postgres")
    isolated_env.setattr("getpass.getpass", lambda prompt="": "x")
    env_file = tmp_path / ".env"
    assert cli.main(["setup-db", "--env-file", str(env_file)]) == 1
    out = capsys.readouterr().out
    assert "连接失败" in out and "建议" in out
    assert not env_file.exists()
