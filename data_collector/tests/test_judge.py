"""判断器：标准答案集全部通过；可重放；人工反馈能发现判错。"""

from collector.judge.engine import Judge, JudgeInput
from collector.judge.evaluate import eval_feedback, eval_judge_cases, eval_page_cases, load_golden
from collector.judge.rules import load_rules
from tests.conftest import HTML_SOURCE, html_response, ranking_html


def test_golden_set_all_pass():
    ruleset = load_rules()
    golden = load_golden()
    rows = eval_judge_cases(Judge(ruleset), golden["judge_cases"])
    rows += eval_page_cases(ruleset.markers, golden["page_cases"], golden["_base_dir"])
    failed = [f"{r.name}: {r.detail}" for r in rows if not r.passed]
    assert not failed, "\n".join(failed)
    assert len(rows) >= 20


def test_every_rule_in_table_is_covered_by_golden_set():
    """规则表里每一条规则，至少有一个标准答案用例要求它命中。"""
    golden = load_golden()
    required = set()
    for case in golden["judge_cases"]:
        required |= set((case.get("expect") or {}).get("must_hit") or [])
    assert set(load_rules().rules) <= required


def test_replay_is_deterministic(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    site.set("/ranking", html_response(ranking_html([("P001", "100"), ("P002", "--")])))
    rep = runner.run_source("shop_rank")
    stored = runner.repo.get_judgment(rep.judgment_ids[0])
    replay = Judge(load_rules()).evaluate(JudgeInput.from_json(stored["input"]))
    assert replay.verdict == stored["verdict"]
    assert [h["rule_id"] for h in replay.hits_json()] == [h["rule_id"] for h in stored["hits"]]


def test_human_feedback_reveals_disagreement(engine, site, clock, make_runner):
    runner = make_runner([HTML_SOURCE])
    site.set("/ranking", html_response(ranking_html([("P001", "100")])))
    rep = runner.run_source("shop_rank")
    jid = rep.judgment_ids[0]

    # 人工认为这批其实应该隔离（例如发现是测试页面）
    runner.repo.label_judgment(jid, "QUARANTINE", "这是活动预告页，不是真实排行", clock.now())
    rows = eval_feedback(Judge(load_rules()), runner.repo.labeled_judgments())
    assert len(rows) == 1 and rows[0].passed is False
    assert rows[0].expected == "QUARANTINE" and rows[0].got == "ACCEPT"

    runner.repo.label_judgment(jid, "ACCEPT", None, clock.now())
    assert eval_feedback(Judge(load_rules()), runner.repo.labeled_judgments())[0].passed is True


def test_explanation_cites_rule_and_evidence():
    report = Judge(load_rules()).evaluate(JudgeInput.from_json({
        "page_class": "normal",
        "records": [{"item_key": "A", "metric": "heat", "value": 0, "observed_at": "2026-12-14T00:00:00+00:00", "raw": {}}],
        "history": {"A|heat": [5000, 5100, 4900]},
        "recent_batch_sizes": [],
        "collected_at": "2026-12-14T00:00:00+00:00",
    }))
    text = report.explain_zh()
    assert "R04_ZERO_AFTER_HIGH" in text and "history_median=5000" in text
