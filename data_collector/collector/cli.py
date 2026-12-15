"""命令行入口：python -m collector <命令>

常用：
  setup-db                     连接 Supabase：粘贴连接串 + 输入密码，测试后保存到 .env 并建表
  check-db                     检查数据库连接和数据表
  init-db                      建表（第一次用）
  run <来源>                   跑一个来源
  run-due                      跑所有“到点了”的来源（给 cron / 定时任务用）
  schedule                     常驻进程，每隔一段时间执行一次 run-due
  status                       每个来源的健康状态（熔断、等待授权、最后成功时间、数据是否过期）
  latest <数据集>              每个条目最新的已接受数值
  gaps / diagnostics / runs    缺口、诊断样本、运行记录
  reset <来源>                 修好解析器后手动解除熔断
  auth-done <来源>             你本人完成授权后，解除“等待授权”
  judgments / judge-explain    判断器的结论和依据
  feedback <判断编号> --label   人工标注正确结论
  judge-eval                   用标准答案集 + 人工标注复核判断器
"""

from __future__ import annotations

import argparse
import getpass
import os
import shutil
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any

from collector.config import DEFAULT_CONFIG_PATH, PROJECT_ROOT, load_config
from collector.envfile import load_env, read_env, set_env_value
from collector.judge.engine import Judge
from collector.judge.evaluate import (
    DEFAULT_GOLDEN_PATH,
    confusion,
    eval_feedback,
    eval_judge_cases,
    eval_page_cases,
    load_golden,
)
from collector.judge.rules import VERDICTS, load_rules
from collector.models import ERROR_LABELS_ZH, utcnow
from collector.runner import Runner
from collector.storage import Repo, init_db, make_engine
from collector.storage.db import database_url
from collector.supabase import PLACEHOLDERS, analyze_url, build_url, check_connection, explain_error

DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"


# ---------- 输出工具 ----------
def _width(s: str) -> int:
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def _fmt(v: Any) -> str:
    if v is None:
        return "-"
    if isinstance(v, bool):
        return "是" if v else "否"
    if isinstance(v, datetime):
        return v.strftime("%m-%d %H:%M")
    if isinstance(v, float):
        return f"{v:,.2f}".rstrip("0").rstrip(".")
    return str(v)


def print_table(headers: list[str], rows: list[list[Any]]) -> None:
    cells = [[_fmt(c) for c in row] for row in rows]
    widths = [max([_width(h)] + [_width(r[i]) for r in cells]) for i, h in enumerate(headers)]

    def line(values):
        return "  ".join(v + " " * (w - _width(v)) for v, w in zip(values, widths))

    print(line(headers))
    print("  ".join("-" * w for w in widths))
    for r in cells:
        print(line(r))
    if not rows:
        print("（空）")


# ---------- 命令 ----------
def _setup(args):
    if not args.db and "DATABASE_URL" not in os.environ:
        print("提示：没有找到数据库连接串，使用本地 SQLite 文件 collector.db（仅供试用）。"
              "要连 Supabase 请先运行 setup-db", file=sys.stderr)
    engine = make_engine(args.db)
    repo = Repo(engine)
    return engine, repo


def _runner(args, repo) -> Runner:
    config = load_config(args.config)
    judge = Judge(load_rules(args.rules))
    return Runner(config, repo, judge)


def _short_error(exc: BaseException) -> str:
    lines = [ln for ln in str(exc).splitlines() if ln.strip() and "sqlalche.me" not in ln]
    return " ".join(lines[:3])[:500]


def cmd_setup_db(args) -> int:
    env_path = Path(args.env_file)
    print("=== 连接 Supabase 数据库 ===")
    print("1. 打开 Supabase 项目后台，点页面顶部的 Connect 按钮")
    print("2. 在 Connection String 里：Type 选 URI，Method 选 Session pooler")
    print("3. 复制整串，形如 postgresql://postgres.xxxx:[YOUR-PASSWORD]@aws-0-xxx.pooler.supabase.com:5432/postgres")
    print()
    if read_env(env_path).get("DATABASE_URL") and not args.yes:
        answer = input(f"{env_path} 里已经有连接串，要替换吗？[y/N] ").strip().lower()
        if answer not in ("y", "yes", "是"):
            print("保持原样，没有修改。")
            return 0
    raw = args.url or input("粘贴连接串后按回车：").strip()
    password = None
    if any(ph in raw for ph in PLACEHOLDERS):
        password = getpass.getpass("输入数据库密码（输入时屏幕不显示，这是正常的，输完按回车）：")
    try:
        url = build_url(raw, password)
    except ValueError as exc:
        print(f"连接串有问题：{exc}")
        return 2
    for note in analyze_url(url):
        print(f"提醒：{note}")

    from sqlalchemy.engine import make_url

    print(f"正在连接 {make_url(url).render_as_string(hide_password=True)} …")
    engine = make_engine(url)
    try:
        info = check_connection(engine)
    except Exception as exc:  # 连接失败：给出原因和中文建议，不保存
        print(f"连接失败：{_short_error(exc)}")
        print(f"建议：{explain_error(exc)}")
        print("连接串没有保存。改好后重新运行 setup-db。")
        return 1
    set_env_value(env_path, "DATABASE_URL", url)
    os.environ["DATABASE_URL"] = url
    print(f"连接成功：{info['server']}｜用户 {info['user']}｜加密连接：{_fmt(info['ssl'])}")
    print(f"连接串已保存到 {env_path}（这个文件不会提交到 git，也不要发给别人）")
    init_db(engine)
    print("数据表已建好，并已开启行级安全（Supabase 的网页 API 读不到这些表，本程序不受影响）。")
    return 0


def cmd_check_db(args) -> int:
    from sqlalchemy.engine import make_url

    url = database_url(args.db)
    if url.startswith("sqlite"):
        print("当前用的是本地 SQLite，不是 Supabase。要连 Supabase 请先运行 setup-db。")
    else:
        for note in analyze_url(url):
            print(f"提醒：{note}")
    print(f"正在连接 {make_url(url).render_as_string(hide_password=True)} …")
    try:
        info = check_connection(make_engine(args.db))
    except Exception as exc:
        print(f"连接失败：{_short_error(exc)}")
        print(f"建议：{explain_error(exc)}")
        return 1
    print_table(["项目", "结果"], [
        ["数据库", info["server"]],
        ["用户 / 库名", f"{info['user']} / {info['database']}"],
        ["加密连接", "-" if info["ssl"] is None else ("是" if info["ssl"] else "否")],
        ["数据表", "已建好" if info["tables_ready"] else f"缺少 {', '.join(info['missing_tables'])}"],
    ])
    if not info["tables_ready"]:
        print("还没建表：运行 python -m collector init-db")
    return 0


def cmd_demo(args) -> int:
    """用示例 CSV 走一遍完整链路：放进 inbox/demo → 导入 → 判断 → 入库 → 查看。数据集是 demo，不影响真实数据。"""
    engine, repo = _setup(args)
    init_db(engine)
    runner = _runner(args, repo)
    cfg = runner.config.sources.get("manual_demo")
    if cfg is None:
        print("配置里没有 manual_demo 来源（config/sources.yaml）")
        return 2
    inbox = Path(cfg.options["inbox"])
    inbox.mkdir(parents=True, exist_ok=True)
    shutil.copy(PROJECT_ROOT / "examples" / "sample_export.csv", inbox / "sample_export.csv")
    print(f"已把示例文件 sample_export.csv 放进 {inbox.resolve()}")
    print(f"数据库：{engine.url.render_as_string(hide_password=True)}\n")
    report = runner.run_source("manual_demo")
    print(report.summary_zh() + "\n")
    rows = [[r["item_key"], r["value"], r["observed_at"], "数据已过期" if r["data_stale"] else "正常"]
            for r in repo.latest_values("demo", 20)]
    print_table(["条目", "数值", "观测时间(UTC)", "新鲜度"], rows)
    if report.judgment_ids:
        print(f"\n示例里 P004 的数值是“--”，所以被拒收而不是写成 0。查看依据：python -m collector judge-explain {report.judgment_ids[-1]}")
    if engine.dialect.name == "postgresql":
        print("在 Supabase 后台 Table Editor 里打开 latest_records_v（或 records 表，dataset = demo）也能看到这几行。")
    print("下一步：把你自己的 CSV 放进 inbox/manual_inbox/，双击 3_import.bat")
    return 0 if report.status == "success" else 1


def cmd_init_db(args) -> int:
    engine, _ = _setup(args)
    init_db(engine)
    print(f"数据表已就绪：{engine.url.render_as_string(hide_password=True)}")
    return 0


def cmd_run(args) -> int:
    _, repo = _setup(args)
    runner = _runner(args, repo)
    if args.source not in runner.config.sources:
        print(f"没有这个来源：{args.source}。可用：{sorted(runner.config.sources)}")
        return 2
    report = runner.run_source(args.source)
    print(report.summary_zh())
    return 0 if report.status in ("success", "no_data") else 1


def cmd_run_due(args) -> int:
    _, repo = _setup(args)
    runner = _runner(args, repo)
    reports = runner.run_due()
    if not reports:
        print("没有到点的来源。")
    for r in reports:
        print(r.summary_zh())
    return 0


def cmd_schedule(args) -> int:
    _, repo = _setup(args)
    print(f"定时模式：每 {args.tick} 秒检查一次到点的来源（Ctrl+C 退出）")
    try:
        while True:
            runner = _runner(args, repo)  # 每轮重新读配置，改了 sources.yaml 不用重启
            for r in runner.run_due():
                print(f"{utcnow():%Y-%m-%d %H:%M:%S} UTC  " + r.summary_zh())
            time.sleep(args.tick)
    except KeyboardInterrupt:
        print("已退出。")
    return 0


def cmd_status(args) -> int:
    _, repo = _setup(args)
    runner = _runner(args, repo)
    now = utcnow()
    rows = []
    for st in repo.all_states():
        cfg = runner.config.sources.get(st["source"])
        if cfg is None:
            continue
        stale = runner._is_stale(cfg, st, now) or st["data_stale"]
        breaker = {"closed": "正常", "open": "熔断", "half_open": "试探中"}.get(st["breaker"], st["breaker"])
        rows.append([
            st["source"], cfg.plugin, "停用" if not cfg.enabled else breaker,
            "等待授权" if st["needs_auth"] else "-",
            st["last_success_at"], st["consecutive_failures"],
            ERROR_LABELS_ZH.get(st["last_error_kind"] or "", st["last_error_kind"]),
            f"x{st['interval_multiplier']:g}" if st["interval_multiplier"] and st["interval_multiplier"] > 1 else "-",
            "-" if not cfg.enabled else ("数据已过期" if stale else "正常"),
        ])
    print_table(["来源", "插件", "状态", "授权", "最后成功(UTC)", "连续失败", "最近错误", "降频", "数据"], rows)
    for st in repo.all_states():
        if st["breaker"] == "open" and st["source"] in runner.config.sources:
            when = "需要人工 reset" if st["resume_after"] is None else f"{st['resume_after']:%Y-%m-%d %H:%M} UTC 后试探恢复"
            print(f"· {st['source']} 熔断原因：{st['breaker_reason']}；{when}")
        if st["needs_auth"] and st["source"] in runner.config.sources:
            print(f"· {st['source']} 等待授权：{st['needs_auth_reason']}")
    return 0


def cmd_latest(args) -> int:
    _, repo = _setup(args)
    rows = [[r["source"], r["item_key"], r["metric"], r["value"], r["observed_at"],
             "数据已过期" if r["data_stale"] else "正常"] for r in repo.latest_values(args.dataset, args.limit)]
    print_table(["来源", "条目", "指标", "数值", "观测时间(UTC)", "新鲜度"], rows)
    return 0


def cmd_runs(args) -> int:
    _, repo = _setup(args)
    rows = [[r["id"], r["source"], r["started_at"], r["status"],
             ERROR_LABELS_ZH.get(r["error_kind"] or "", r["error_kind"]), r["http_status"], r["requests_made"],
             f"{r['records_accepted']}/{r['records_quarantined']}/{r['records_rejected']}", r["fallback_for"]]
            for r in repo.list_runs(args.source, args.limit)]
    print_table(["#", "来源", "开始(UTC)", "状态", "错误", "HTTP", "请求数", "接受/隔离/拒收", "回退自"], rows)
    return 0


def cmd_gaps(args) -> int:
    _, repo = _setup(args)
    label = {"pending": "待补采", "backfilled": "已补采", "unrecoverable": "无法补采"}
    rows = [[g["id"], g["source"], g["window_start"], g["window_end"], label.get(g["status"], g["status"]), g["reason"]]
            for g in repo.list_gaps(args.source, args.status)]
    print_table(["#", "来源", "开始(UTC)", "结束(UTC)", "状态", "说明"], rows)
    return 0


def cmd_diagnostics(args) -> int:
    _, repo = _setup(args)
    if args.show:
        d = repo.get_diagnostic(args.show)
        if not d:
            print("没有这个诊断样本")
            return 2
        print(f"#{d['id']} {d['source']} {d['kind']} HTTP={d['http_status']} {d['url']}\n{d['message']}")
        if args.out:
            Path(args.out).write_text(d["sample"] or "", encoding="utf-8")
            print(f"样本已保存到 {args.out}（可用浏览器打开对照选择器）")
        else:
            print((d["sample"] or "")[:2000])
        return 0
    rows = [[d["id"], d["source"], d["kind"], d["http_status"], d["created_at"], d["sample_chars"], d["message"][:60]]
            for d in repo.list_diagnostics(args.source, args.limit)]
    print_table(["#", "来源", "类型", "HTTP", "时间(UTC)", "样本字数", "说明"], rows)
    return 0


def cmd_reset(args) -> int:
    _, repo = _setup(args)
    repo.update_state(args.source, breaker="closed", breaker_reason=None, opened_at=None, resume_after=None,
                      cooldown_hours=None, consecutive_failures=0)
    print(f"{args.source} 已解除熔断（授权状态和限流冷却不受影响）。")
    return 0


def cmd_auth_done(args) -> int:
    _, repo = _setup(args)
    repo.update_state(args.source, needs_auth=False, needs_auth_reason=None)
    print(f"{args.source} 已解除“等待授权”，下次调度会重新尝试。")
    return 0


def cmd_judgments(args) -> int:
    _, repo = _setup(args)
    rows = [[j["id"], j["run_id"], j["source"], j["verdict"],
             "/".join(str((j["counts"] or {}).get(k, 0)) for k in ("ACCEPT", "QUARANTINE", "REJECT")),
             j["created_at"], j["human_label"]]
            for j in repo.list_judgments(args.source, args.verdict, args.limit)]
    print_table(["#", "运行#", "来源", "结论", "接受/隔离/拒收", "时间(UTC)", "人工标注"], rows)
    return 0


def cmd_judge_explain(args) -> int:
    _, repo = _setup(args)
    j = repo.get_judgment(args.judgment_id)
    if not j:
        print("没有这条判断记录")
        return 2
    from collector.judge.engine import JudgeInput

    judge = Judge(load_rules(args.rules))
    replay = judge.evaluate(JudgeInput.from_json(j["input"]))
    print(f"判断 #{j['id']}｜来源 {j['source']}｜当时结论 {j['verdict']}｜按当前规则重放结论 {replay.verdict}")
    if j["human_label"]:
        print(f"人工标注：{j['human_label']}（{j['human_note'] or ''}）")
    print(replay.explain_zh())
    return 0


def cmd_feedback(args) -> int:
    _, repo = _setup(args)
    ok = repo.label_judgment(args.judgment_id, args.label, args.note, utcnow())
    print("已记录人工标注。用 judge-eval --with-feedback 复核判断器。" if ok else "没有这条判断记录")
    return 0 if ok else 2


def cmd_judge_eval(args) -> int:
    ruleset = load_rules(args.rules)
    judge = Judge(ruleset)
    golden = load_golden(args.golden)
    rows = eval_judge_cases(judge, golden.get("judge_cases"))
    rows += eval_page_cases(ruleset.markers, golden.get("page_cases"), golden["_base_dir"])
    if args.with_feedback:
        _, repo = _setup(args)
        rows += eval_feedback(judge, repo.labeled_judgments())
    print_table(["类型", "用例", "应为", "实际", "结果", "说明"],
                [[r.kind, r.name, r.expected, r.got, "通过" if r.passed else "不通过", r.detail] for r in rows])
    passed = sum(r.passed for r in rows)
    print(f"\n通过 {passed}/{len(rows)}")
    verdict_rows = [r for r in rows if r.kind != "page"]
    if verdict_rows:
        cm = confusion(verdict_rows)
        print("\n混淆矩阵（行=应为，列=实际）：")
        print_table(["应为\\实际", *VERDICTS[0:1], *VERDICTS[2:]],
                    [[e, *(cm.get((e, g), 0) for g in ("ACCEPT", "QUARANTINE", "REJECT"))]
                     for e in ("ACCEPT", "QUARANTINE", "REJECT")])
    return 0 if passed == len(rows) else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m collector", description="插件化数据采集器")
    p.add_argument("--db", help="数据库地址（默认读环境变量 DATABASE_URL）")
    p.add_argument("--config", default=str(DEFAULT_CONFIG_PATH), help="数据源配置 sources.yaml")
    p.add_argument("--rules", default=None, help="判断规则表 judge_rules.yaml")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("setup-db", help="连接 Supabase：粘贴连接串、输入密码、测试连接、保存到 .env 并建表")
    s.add_argument("--url", help="连接串（不填则交互式粘贴）")
    s.add_argument("--env-file", default=str(DEFAULT_ENV_PATH), help="保存到哪个 .env 文件")
    s.add_argument("--yes", action="store_true", help="已有连接串时直接替换，不再询问")
    s.set_defaults(func=cmd_setup_db)
    sub.add_parser("check-db", help="检查数据库连接和数据表").set_defaults(func=cmd_check_db)
    sub.add_parser("demo", help="用示例 CSV 验证整条链路（数据集 demo）").set_defaults(func=cmd_demo)
    sub.add_parser("init-db", help="建表").set_defaults(func=cmd_init_db)
    s = sub.add_parser("run", help="跑一个来源")
    s.add_argument("source")
    s.set_defaults(func=cmd_run)
    sub.add_parser("run-due", help="跑所有到点的来源").set_defaults(func=cmd_run_due)
    s = sub.add_parser("schedule", help="常驻定时运行")
    s.add_argument("--tick", type=int, default=60, help="检查间隔（秒）")
    s.set_defaults(func=cmd_schedule)
    sub.add_parser("status", help="来源健康状态").set_defaults(func=cmd_status)
    s = sub.add_parser("latest", help="最新数值")
    s.add_argument("dataset")
    s.add_argument("--limit", type=int, default=50)
    s.set_defaults(func=cmd_latest)
    s = sub.add_parser("runs", help="运行记录")
    s.add_argument("--source")
    s.add_argument("--limit", type=int, default=20)
    s.set_defaults(func=cmd_runs)
    s = sub.add_parser("gaps", help="采集缺口")
    s.add_argument("--source")
    s.add_argument("--status", choices=["pending", "backfilled", "unrecoverable"])
    s.set_defaults(func=cmd_gaps)
    s = sub.add_parser("diagnostics", help="诊断样本")
    s.add_argument("--source")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--show", type=int, help="查看某个样本")
    s.add_argument("--out", help="把样本保存成文件")
    s.set_defaults(func=cmd_diagnostics)
    s = sub.add_parser("reset", help="解除熔断")
    s.add_argument("source")
    s.set_defaults(func=cmd_reset)
    s = sub.add_parser("auth-done", help="完成授权后解除等待")
    s.add_argument("source")
    s.set_defaults(func=cmd_auth_done)
    s = sub.add_parser("judgments", help="判断记录")
    s.add_argument("--source")
    s.add_argument("--verdict", choices=["ACCEPT", "QUARANTINE", "REJECT"])
    s.add_argument("--limit", type=int, default=20)
    s.set_defaults(func=cmd_judgments)
    s = sub.add_parser("judge-explain", help="查看一次判断的依据")
    s.add_argument("judgment_id", type=int)
    s.set_defaults(func=cmd_judge_explain)
    s = sub.add_parser("feedback", help="人工标注正确结论")
    s.add_argument("judgment_id", type=int)
    s.add_argument("--label", required=True, choices=["ACCEPT", "QUARANTINE", "REJECT"])
    s.add_argument("--note")
    s.set_defaults(func=cmd_feedback)
    s = sub.add_parser("judge-eval", help="复核判断器")
    s.add_argument("--golden", default=str(DEFAULT_GOLDEN_PATH))
    s.add_argument("--with-feedback", action="store_true", help="同时复核数据库里的人工标注")
    s.set_defaults(func=cmd_judge_eval)
    return p


def main(argv: list[str] | None = None) -> int:
    load_env(DEFAULT_ENV_PATH)   # 自动读取项目目录下的 .env（系统环境变量优先）
    args = build_parser().parse_args(argv)
    return args.func(args)
