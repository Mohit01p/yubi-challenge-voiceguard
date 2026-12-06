from dataclasses import asdict, dataclass

from voiceguard.ingest import IngestStats, read_jsonl
from voiceguard.models import Finding
from voiceguard.policy import load_policy
from voiceguard.rules.disclosure import check_disclosure
from voiceguard.rules.frequency import FrequencyIndex
from voiceguard.rules.opt_out import check_opt_out
from voiceguard.rules.time_window import check_time_window
from voiceguard.rules.verify_order import check_verify_before_disclose

SEV = {"medium": 1, "high": 2, "critical": 3}


@dataclass(frozen=True)
class Verdict:
    call_id: str
    status: str      # pass / warn / critical / needs_review
    review: bool     # True if a human should look (soft check could not decide)
    findings: tuple

    def to_dict(self):
        return {"call_id": self.call_id, "status": self.status, "review": self.review,
                "findings": [asdict(f) for f in self.findings]}


class Auditor:
    def __init__(self, scorer=None, judge=None, policy=None):
        self.policy = policy or load_policy()
        self.scorer = scorer   # None means soft checks unavailable: calls go to review (fail safe)
        self.judge = judge
        self.total = 0
        self.band_calls = 0    # calls where at least one rule fell in the uncertain band
        p = self.policy
        self.hard = [
            (check_time_window, p["time_window"]),
            (check_disclosure, p["disclosure"]),
            (check_verify_before_disclose, p["verification"]),
            (check_opt_out, p["opt_out"]),
        ]

    def audit(self, call, freq_finding=None, scores=None):
        self.total += 1
        try:
            return self._audit(call, freq_finding, scores)
        except Exception as e:  # never crash, never silently pass
            f = Finding("INTERNAL", "high", -1, "rule", f"internal error: {type(e).__name__}")
            return Verdict(call.call_id, "needs_review", True, (f,))

    def _audit(self, call, freq_finding, scores):
        findings = []
        for fn, cfg in self.hard:
            f = fn(call, cfg)
            if f:
                findings.append(f)
        if freq_finding:
            findings.append(freq_finding)

        review = False
        if self.scorer is None:
            review = True
        else:
            scores = scores if scores is not None else self.scorer.score(call)
            in_band = False
            for rule_id in sorted(scores):
                p = scores[rule_id]
                low, high = self.scorer.thresholds[rule_id]
                sev = self.policy["soft_severity"][rule_id]
                if p >= high:
                    findings.append(Finding(rule_id, sev, -1, "ml", f"ml score {p:.2f}"))
                elif p > low:
                    in_band = True
                    v = self.judge.ask(call, rule_id) if self.judge else None
                    if v is None:
                        review = True
                    elif v["violated"]:
                        findings.append(Finding(rule_id, sev, v["evidence_turn"], "llm",
                                                v["reason"] or "llm judge"))
            if in_band:
                self.band_calls += 1

        findings.sort(key=lambda f: (f.rule_id, f.evidence_turn, f.source))
        worst = max((SEV.get(f.severity, 0) for f in findings), default=0)
        if worst == 3:
            status = "critical"
        elif worst > 0:
            status = "warn"
        elif review:
            status = "needs_review"
        else:
            status = "pass"
        return Verdict(call.call_id, status, review, tuple(findings))


def process_file(path, auditor, store, alerts=None, chunk=256):
    """Streams a JSONL file. Memory stays flat: two passes, chunked scoring."""
    index = FrequencyIndex(auditor.policy["frequency"])
    for c in read_jsonl(path):          # pass 1: only (timestamp, call_id) are kept
        index.add(c)
    freq = index.violations()

    stats = IngestStats()
    buf = []

    def flush():
        if not buf:
            return
        scores = auditor.scorer.score_many(buf) if auditor.scorer else [None] * len(buf)
        for c, s in zip(buf, scores):
            v = auditor.audit(c, freq.get(c.call_id), s)
            if store.put(c, v) and alerts and v.status == "critical":
                alerts.send(c, v)
        buf.clear()

    for c in read_jsonl(path, stats):   # pass 2
        if store.has(c.call_id):        # idempotent: the first stored verdict wins
            continue
        buf.append(c)
        if len(buf) >= chunk:
            flush()
    flush()
    store.commit()
    return stats