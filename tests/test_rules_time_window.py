import pytest
from helpers import make_call
from voiceguard.policy import load_policy
from voiceguard.rules.time_window import check_time_window

CFG = load_policy()["time_window"]


@pytest.mark.parametrize("ts,violated", [
    ("2026-12-04T07:59:00+05:30", True),
    ("2026-12-04T08:00:00+05:30", False),   # exactly 8:00 allowed
    ("2026-12-04T18:59:00+05:30", False),
    ("2026-12-04T19:00:00+05:30", True),    # exactly 19:00 not allowed
    ("2026-12-04T02:30:00+00:00", False),   # = 08:00 IST
    ("2026-12-04T01:29:00+00:00", True),    # = 06:59 IST
    ("2026-12-04T10:00:00", False),         # naive time assumed local
    ("not-a-date", True),                   # bad format fails safe
    ("", True),
])
def test_time_window(ts, violated):
    result = check_time_window(make_call(start_ts=ts), CFG)
    assert (result is not None) == violated
    if result:
        assert result.rule_id == "R01" and result.severity == "critical"