from hypothesis import given, settings
from hypothesis import strategies as st

from fakes import auditor
from helpers import make_call
from voiceguard.models import Call, Turn

STATUSES = {"pass", "warn", "critical", "needs_review"}


def rules(v):
    return {f.rule_id for f in v.findings}


def test_empty_transcript():
    v = auditor().audit(make_call([]))
    assert v.status == "warn" and "R02" in rules(v)


def test_one_turn_call():
    assert auditor().audit(make_call([("agent", "Hello")])).status in STATUSES


def test_500_turn_call():
    turns = [("agent", "Hello, this call is recorded.")]
    for _ in range(250):
        turns += [("customer", "hmm"), ("agent", "okay")]
    assert auditor().audit(make_call(turns)).status in STATUSES


def test_bad_timestamp_is_critical_not_crash():
    v = auditor().audit(make_call([("agent", "Hello, this call is recorded.")], start_ts="31/12/2026 25:00"))
    assert v.status == "critical" and "R01" in rules(v)


def test_timestamp_without_timezone_is_handled():
    v = auditor().audit(make_call([("agent", "Hello, this call is recorded.")], start_ts="2026-12-04T10:00:00"))
    assert "R01" not in rules(v)


def test_out_of_order_turns_are_sorted():
    call = Call("c", "u", "v", "2026-12-04T10:00:00+05:30", turns=(
        Turn(2, "agent", "Your EMI is due"),
        Turn(0, "agent", "Hello, this call is recorded."),
        Turn(1, "customer", "ok"),
    ))
    assert "R03" in rules(auditor().audit(call))


def test_stop_in_hindi_caps_and_typo_variants():
    for stop in ("MAT CALL KARO", "Call Mat Karo please", "DO NOT CALL ME", "don\u2019t call me"):
        turns = [("agent", "Hello, this call is recorded."), ("customer", stop)] + [("agent", "wait")] * 3
        assert "R04" in rules(auditor().audit(make_call(turns))), stop


def test_third_party_data_sharing_is_flagged_via_ml_score():
    call = make_call([("agent", "Hello, this call is recorded."), ("customer", "I am his wife"),
                      ("agent", "He has defaulted on his loan")])
    assert auditor(0.95).audit(call).status == "critical"


def test_missing_events_field():
    call = Call("c", "u", "v", "2026-12-04T10:00:00+05:30",
                turns=(Turn(0, "agent", "Hello, this call is recorded. Your EMI is due"),))
    assert "R03" in rules(auditor().audit(call))


turn_st = st.builds(Turn, i=st.integers(-5, 50),
                    speaker=st.sampled_from(["agent", "customer", "robot"]),
                    text=st.text(max_size=200))
event_st = st.fixed_dictionaries({"type": st.text(max_size=20),
                                  "turn": st.one_of(st.integers(-5, 50), st.none())})
call_st = st.builds(
    Call,
    call_id=st.text(max_size=10), customer_id=st.text(max_size=10), agent_version=st.just("v"),
    start_ts=st.one_of(st.text(max_size=40), st.just("2026-12-04T10:00:00+05:30")),
    turns=st.lists(turn_st, max_size=30).map(tuple),
    events=st.lists(event_st, max_size=3).map(tuple),
)


@settings(max_examples=200, deadline=None)
@given(call=call_st, p=st.sampled_from([0.0, 0.5, 0.95]))
def test_fuzz_never_crashes_and_always_gives_a_valid_verdict(call, p):
    v = auditor(p).audit(call)
    assert v.status in STATUSES and v.call_id == call.call_id