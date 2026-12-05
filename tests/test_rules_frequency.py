from helpers import make_call
from voiceguard.policy import load_policy
from voiceguard.rules.frequency import find_frequency_violations

CFG = load_policy()["frequency"]


def _calls(n, customer="u1", day="2026-12-04"):
    return [make_call(call_id=f"c{k}", customer_id=customer,
                      start_ts=f"{day}T{9 + k:02d}:00:00+05:30") for k in range(n)]


def test_within_limit():
    assert find_frequency_violations(_calls(3), CFG) == {}


def test_fourth_call_flagged():
    out = find_frequency_violations(_calls(4), CFG)
    assert list(out) == ["c3"]


def test_other_customer_and_day_not_counted():
    calls = _calls(3) + _calls(3, customer="u2") + _calls(3, day="2026-12-05")
    for i, c in enumerate(calls):
        object.__setattr__(c, "call_id", f"x{i}")
    assert find_frequency_violations(calls, CFG) == {}


def test_order_independent_and_dedup():
    calls = _calls(5)
    a = find_frequency_violations(calls, CFG)
    b = find_frequency_violations(list(reversed(calls)) + calls, CFG)
    assert a == b