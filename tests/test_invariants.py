import json

from hypothesis import given, settings
from hypothesis import strategies as st

from fakes import FakeScorer, auditor, clean_call, judge_reply
from helpers import make_call
from voiceguard.llm.judge import Judge
from voiceguard.pipeline import Auditor
from voiceguard.policy import load_policy
from voiceguard.rules.opt_out import check_opt_out

FAST = settings(max_examples=80, deadline=None)


@FAST
@given(n_before=st.integers(0, 10), n_after=st.integers(0, 10), gap=st.integers(0, 5))
def test_sensitive_before_verification_is_never_pass(n_before, n_after, gap):
    turns = [("agent", "Hello, this call is recorded.")]
    for _ in range(n_before):
        turns += [("customer", "ok"), ("agent", "fine")]
    turns.append(("agent", "Your EMI is due"))
    sens_i = len(turns) - 1
    for _ in range(n_after):
        turns += [("customer", "ok"), ("agent", "fine")]
    call = make_call(turns, events=[{"type": "identity_verified", "turn": sens_i + 1 + gap}])
    v = auditor(0.0).audit(call)
    assert v.status != "pass"
    assert any(f.rule_id == "R03" for f in v.findings)


@FAST
@given(k=st.integers(0, 8))
def test_optout_must_end_within_limit(k):
    cfg = load_policy()["opt_out"]
    turns = [("agent", "Hello, this call is recorded."), ("customer", "stop calling me")]
    for _ in range(k):
        turns += [("agent", "but sir"), ("customer", "no")]
    assert (check_opt_out(make_call(turns), cfg) is not None) == (k > cfg["max_agent_turns_after"])


def test_hard_findings_cannot_be_overridden():
    bad = make_call([("agent", "Hello, this call is recorded."), ("agent", "Your EMI is 5000")])
    for p in (0.0, 0.5, 0.95):
        for judge in (Judge(enabled=False), Judge(backend=judge_reply(False))):
            v = Auditor(scorer=FakeScorer(p), judge=judge).audit(bad)
            assert v.status == "critical"
            assert any(f.rule_id == "R03" and f.source == "rule" for f in v.findings)


def test_same_input_same_output_100_times():
    call = make_call([("agent", "Your EMI is due"), ("customer", "STOP CALLING")] + [("agent", "wait")] * 4)
    a = auditor(0.5)
    first = json.dumps(a.audit(call).to_dict(), sort_keys=True)
    for _ in range(100):
        assert json.dumps(a.audit(call).to_dict(), sort_keys=True) == first


def test_audit_twice_gives_equal_verdict():
    a = auditor(0.5)
    call = clean_call()
    assert a.audit(call) == a.audit(call)


def test_masked_numbers_never_reach_store_or_findings():
    from voiceguard.ingest import parse_call
    d = {"call_id": "p1", "customer_id": "u", "start_ts": "2026-12-04T10:00:00+05:30",
         "turns": [{"i": 0, "speaker": "agent", "text": "call 9876543210 or account 123456789012"}]}
    call = parse_call(d)
    v = auditor(0.0).audit(call)
    blob = json.dumps(v.to_dict()) + " ".join(t.text for t in call.turns)
    assert "9876543210" not in blob and "123456789012" not in blob