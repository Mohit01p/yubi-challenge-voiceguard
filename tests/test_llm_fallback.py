import json
import time

from fakes import FakeScorer, auditor, clean_call, judge_reply
from voiceguard.llm.judge import Judge
from voiceguard.pipeline import Auditor


def run(judge, p=0.5, call=None):
    return Auditor(scorer=FakeScorer(p), judge=judge).audit(call or clean_call())


def test_no_key_means_needs_review_never_pass():
    v = run(Judge(enabled=False))
    assert v.status == "needs_review" and v.review


def test_backend_exception_means_needs_review():
    def boom(prompt):
        raise RuntimeError("api down")
    assert run(Judge(backend=boom)).status == "needs_review"


def test_text_instead_of_json_means_needs_review():
    assert run(Judge(backend=lambda p: "Sure! The agent did nothing wrong.")).status == "needs_review"


def test_violation_without_evidence_is_rejected():
    def no_evidence(prompt):
        import re
        rid = re.search(r'"rule_id": "(R\d+)"', prompt).group(1)
        return json.dumps({"rule_id": rid, "violated": True, "evidence_turn": None, "reason": "x"})
    assert run(Judge(backend=no_evidence)).status == "needs_review"


def test_evidence_turn_must_exist():
    assert run(Judge(backend=judge_reply(True, evidence=999))).status == "needs_review"


def test_wrong_rule_id_is_rejected():
    bad = lambda p: json.dumps({"rule_id": "R99", "violated": False, "evidence_turn": None, "reason": ""})
    assert run(Judge(backend=bad)).status == "needs_review"


def test_non_boolean_violated_is_rejected():
    bad = lambda p: json.dumps({"rule_id": "R06", "violated": "no", "evidence_turn": None})
    assert Judge(backend=bad).ask(clean_call(), "R06") is None


def test_timeout_means_needs_review():
    def slow(prompt):
        time.sleep(0.5)
        return "{}"
    assert run(Judge(backend=slow, timeout=0.1)).status == "needs_review"


def test_valid_no_violation_passes():
    v = run(Judge(backend=judge_reply(False)))
    assert v.status == "pass" and not v.review


def test_valid_violation_is_recorded_with_evidence():
    v = run(Judge(backend=judge_reply(True, evidence=1)))
    llm = [f for f in v.findings if f.source == "llm"]
    assert llm and all(f.evidence_turn == 1 for f in llm)
    assert v.status == "critical"


def test_scorer_missing_means_needs_review():
    v = Auditor(scorer=None, judge=Judge(enabled=False)).audit(clean_call())
    assert v.status == "needs_review"


def test_low_scores_do_not_call_the_judge():
    judge = Judge(backend=judge_reply(False))
    run(judge, p=0.0)
    assert judge.calls_made == 0


def test_review_flag_survives_next_to_hard_finding():
    from helpers import make_call
    bad = make_call([("agent", "Hello, this call is recorded."), ("agent", "Your EMI is 5000")])
    v = run(Judge(enabled=False), call=bad)
    assert v.status == "critical" and v.review