import json

from voiceguard.ingest import IngestStats, iter_calls, mask_pii, parse_call


def _rec(**over):
    d = {
        "call_id": "c1", "customer_id": "u1", "start_ts": "2026-12-04T10:00:00+05:30",
        "turns": [{"i": 0, "speaker": "agent", "text": "hello"}],
    }
    d.update(over)
    return d


def _lines(*recs):
    return [r if isinstance(r, str) else json.dumps(r) for r in recs]


def test_mask_phone_and_account():
    assert "98765" not in mask_pii("call me on 9876543210")
    assert "98765" not in mask_pii("+91 98765 43210")
    assert "123456789012" not in mask_pii("account 123456789012")
    assert "98765" not in mask_pii("98765-43210")


def test_amounts_and_small_numbers_not_masked():
    assert mask_pii("your emi is 5000 on 4 december") == "your emi is 5000 on 4 december"
    assert "125000" in mask_pii("outstanding 125000")


def test_masking_applied_to_stored_turns():
    c = parse_call(_rec(turns=[{"i": 0, "speaker": "customer", "text": "my number 9876543210"}]))
    assert "9876543210" not in c.turns[0].text


def test_valid_record():
    c = parse_call(_rec())
    assert c.call_id == "c1" and len(c.turns) == 1


def test_bad_records_rejected_not_crashing():
    stats = IngestStats()
    bad = [
        "not json", "[]", "null", "{}",
        _rec(call_id=""),
        _rec(customer_id=None),
        _rec(turns="abc"),
        _rec(turns=[{"i": "x", "speaker": "agent", "text": "a"}]),
        _rec(turns=[{"i": 0, "speaker": "robot", "text": "a"}]),
        _rec(turns=[{"i": 0, "speaker": "agent", "text": 5}]),
        _rec(events="x"),
    ]
    out = list(iter_calls(_lines(*bad), stats))
    assert out == [] and stats.rejected == len(bad)


def test_bad_timestamp_still_accepted():
    assert len(list(iter_calls(_lines(_rec(start_ts="garbage"))))) == 1


def test_dedup_keeps_first():
    stats = IngestStats()
    out = list(iter_calls(_lines(_rec(), _rec(agent_version="v9"), _rec(call_id="c2")), stats))
    assert [c.call_id for c in out] == ["c1", "c2"]
    assert out[0].agent_version == "unknown"
    assert stats.duplicates == 1 and stats.accepted == 2


def test_blank_lines_ignored():
    assert len(list(iter_calls(["", "  ", *_lines(_rec())]))) == 1


def test_empty_turns_allowed_and_out_of_order_sorted():
    assert len(list(iter_calls(_lines(_rec(turns=[]))))) == 1
    c = parse_call(_rec(turns=[
        {"i": 2, "speaker": "agent", "text": "b"},
        {"i": 0, "speaker": "agent", "text": "a"},
    ]))
    assert [t.i for t in c.ordered_turns()] == [0, 2]


def test_is_lazy_generator():
    gen = iter_calls(_lines(_rec()))
    assert iter(gen) is gen