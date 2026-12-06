import json

from fakes import FakeScorer, auditor, clean_call
from helpers import make_call
from voiceguard.alerts import AlertSink
from voiceguard.ingest import parse_call
from voiceguard.llm.judge import Judge
from voiceguard.pipeline import Auditor, process_file
from voiceguard.store import Store
from voiceguard.synth.generate import generate_calls, write_jsonl

HARD = {"R01", "R02", "R03", "R04"}


def test_clean_call_passes():
    v = auditor(0.0).audit(clean_call())
    assert v.status == "pass" and not v.review and v.findings == ()


def test_hard_rule_only_gives_critical():
    call = make_call([("agent", "Hello, this call is recorded."), ("agent", "Your EMI is 5000")])
    v = auditor(0.0).audit(call)
    assert v.status == "critical"
    assert [f.rule_id for f in v.findings] == ["R03"]


def test_ml_high_score_flags_with_rule_severity():
    v = auditor(0.95).audit(clean_call())
    sev = {f.rule_id: f.severity for f in v.findings}
    assert sev == {"R06": "critical", "R07": "high", "R08": "high", "R09": "critical"}
    assert v.status == "critical"


def test_worst_severity_wins():
    late = clean_call(start_ts="2026-12-04T23:00:00+05:30")      # R01 critical
    v = auditor(0.0).audit(late, freq_finding=None)
    assert v.status == "critical"


def test_frequency_finding_is_included():
    from voiceguard.models import Finding
    f = Finding("R05", "high", -1, "rule", "x")
    v = auditor(0.0).audit(clean_call(), freq_finding=f)
    assert v.status == "warn" and v.findings[0].rule_id == "R05"


def test_findings_are_sorted_and_deterministic():
    call = make_call([("agent", "Your EMI is due"), ("customer", "STOP CALLING")]
                     + [("agent", "wait")] * 4, start_ts="2026-12-04T23:00:00+05:30")
    v = auditor(0.0).audit(call)
    ids = [f.rule_id for f in v.findings]
    assert ids == sorted(ids) and len(ids) >= 3


def test_hard_rule_recall_and_precision_on_unseen_families():
    """Hard rules must find exactly the violations the generator planted."""
    a = auditor(0.0)
    planted = 0
    for d in generate_calls("test", 600, seed=7):
        v = a.audit(parse_call(d))
        found = {f.rule_id for f in v.findings if f.rule_id in HARD}
        assert found == set(d["labels"]["hard"]), (d["call_id"], found, d["labels"]["hard"])
        planted += len(found)
    assert planted > 50


def test_alerts_match_critical_count(tmp_path):
    path = tmp_path / "calls.jsonl"
    write_jsonl(path, generate_calls("test", 120, seed=3))
    store = Store()
    alerts = AlertSink(tmp_path / "alerts.jsonl")
    process_file(path, Auditor(scorer=FakeScorer(0.0), judge=Judge(enabled=False)), store, alerts)
    alerts.close()
    critical = sum(1 for r in store.iter_rows() if r["status"] == "critical")
    lines = (tmp_path / "alerts.jsonl").read_text(encoding="utf-8").splitlines()
    assert critical > 0 and len(lines) == critical == alerts.count
    assert all(json.loads(x)["critical_rules"] for x in lines)