import random

from fakes import FakeScorer, judge_reply, write_lines
from voiceguard.llm.judge import Judge
from voiceguard.pipeline import Auditor, process_file
from voiceguard.store import Store
from voiceguard.synth.generate import generate_calls
import json


def _lines(n=60, seed=5):
    return [json.dumps(d, ensure_ascii=False, sort_keys=True) for d in generate_calls("test", n, seed)]


def _run(path, store=None, p=0.0, judge=None):
    store = store or Store()
    a = Auditor(scorer=FakeScorer(p), judge=judge or Judge(enabled=False))
    stats = process_file(path, a, store)
    return store, stats


def _rows(store):
    return {r["call_id"]: (r["status"], r["review"], json.dumps(r["findings"], sort_keys=True))
            for r in store.iter_rows()}


def test_duplicates_and_garbage_give_exactly_one_verdict_each(tmp_path):
    lines = _lines()
    path = tmp_path / "c.jsonl"
    write_lines(path, lines + lines[:15] + ["garbage line", "{}"])
    store, stats = _run(path)
    assert store.count() == 60
    assert stats.duplicates == 15 and stats.rejected == 2


def test_reprocessing_same_store_changes_nothing(tmp_path):
    path = tmp_path / "c.jsonl"
    write_lines(path, _lines())
    store, _ = _run(path)
    before = _rows(store)
    _run(path, store)
    assert store.count() == 60 and _rows(store) == before


def test_fresh_runs_are_identical(tmp_path):
    path = tmp_path / "c.jsonl"
    write_lines(path, _lines())
    assert _rows(_run(path)[0]) == _rows(_run(path)[0])


def test_input_order_does_not_change_verdicts(tmp_path):
    lines = _lines()
    p1, p2 = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    write_lines(p1, lines)
    shuffled = lines[:]
    random.Random(1).shuffle(shuffled)
    write_lines(p2, shuffled)
    assert _rows(_run(p1)[0]) == _rows(_run(p2)[0])


def test_random_llm_failures_never_lose_or_duplicate_a_verdict(tmp_path):
    rng = random.Random(42)
    ok = judge_reply(False)

    def flaky(prompt):
        if rng.random() < 0.5:
            raise RuntimeError("random failure")
        return ok(prompt)

    path = tmp_path / "c.jsonl"
    write_lines(path, _lines() + _lines()[:20])
    store, _ = _run(path, p=0.5, judge=Judge(backend=flaky))
    assert store.count() == 60
    assert all(r["status"] in {"pass", "warn", "critical", "needs_review"} for r in store.iter_rows())


def test_store_refuses_second_verdict_for_same_call_id():
    from fakes import auditor, clean_call
    store, a, call = Store(), auditor(0.0), clean_call()
    assert store.put(call, a.audit(call)) is True
    assert store.put(call, a.audit(call)) is False
    assert store.count() == 1


def test_pii_is_masked_in_stored_text(tmp_path):
    rec = {"call_id": "p1", "customer_id": "u", "start_ts": "2026-12-04T10:00:00+05:30",
           "turns": [{"i": 0, "speaker": "customer", "text": "my number is 9876543210"}]}
    path = tmp_path / "c.jsonl"
    write_lines(path, [json.dumps(rec)])
    store, _ = _run(path)
    assert "9876543210" not in json.dumps(store.get("p1"))