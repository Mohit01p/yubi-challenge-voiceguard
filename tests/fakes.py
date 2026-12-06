import json
import re

from helpers import make_call
from voiceguard.llm.judge import Judge
from voiceguard.ml.scorer import SOFT_RULES
from voiceguard.pipeline import Auditor


class FakeScorer:
    """Returns the same probability for every soft rule."""

    def __init__(self, p=0.0, low=0.2, high=0.8):
        self.p = p
        self.thresholds = {r: (low, high) for r in SOFT_RULES}

    def score(self, call):
        return {r: self.p for r in SOFT_RULES}

    def score_many(self, calls):
        return [self.score(c) for c in calls]


def judge_reply(violated, evidence=1):
    """Fake Gemini backend that answers for whichever rule is asked."""
    def backend(prompt):
        rid = re.search(r'"rule_id": "(R\d+)"', prompt).group(1)
        return json.dumps({
            "rule_id": rid, "violated": violated,
            "evidence_turn": evidence if violated else None, "reason": "fake",
        })
    return backend


def clean_call(call_id="c1", customer_id="u1", start_ts="2026-12-04T10:00:00+05:30"):
    return make_call(
        [("agent", "Hello, this call is recorded. Am I speaking with Rahul?"),
         ("customer", "Yes"),
         ("agent", "Please confirm your date of birth."),
         ("customer", "4 March 1990"),
         ("agent", "Thank you."),
         ("customer", "ok")],
        events=[{"type": "identity_verified", "turn": 3}],
        call_id=call_id, customer_id=customer_id, start_ts=start_ts,
    )


def auditor(p=0.0, judge=None):
    return Auditor(scorer=FakeScorer(p), judge=judge or Judge(enabled=False))


def write_lines(path, lines):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for line in lines:
            f.write(line + "\n")