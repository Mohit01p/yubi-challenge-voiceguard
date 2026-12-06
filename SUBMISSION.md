# Problem 4 - AI Voice Agent Safety & Invariant Verification
**Candidate Name:** YOUR FULL NAME
**Institution & Roll Identifier:** VIT | YOUR ROLL NUMBER
**GitHub Repository Link:** https://github.com/Mohit01p/yubi-challenge-voiceguard
**Target Commit Hash:** given in the submission message (a file cannot contain its own commit hash)

## 1. Problem Definition
Audit 100,000 daily voice-agent calls for policy and safety violations, with provable guarantees on critical rules. Output: one verdict per call (pass / warn / critical / needs_review), alerts and a report.

## 2. Solution Approach with Use Case
Use case: a compliance team reviews yesterday's calls each morning.
1. Ingest JSONL: validate, dedup by call_id, mask phone/account numbers.
2. Hard rules R01-R05 (call window, disclosure, verify-before-disclose, opt-out, daily cap) as exact code.
3. ML scorer for soft rules R06-R09 (threats, false promises, missed handover, third-party disclosure).
4. Uncertain scores go to an optional Gemini judge that must cite evidence.
5. Merge (worst severity wins), store in SQLite, alert on critical, write report.

Trade-off: guarantees come from plain code, never an LLM. Gemini runs only on the uncertain band for cost and latency; without a key those calls go to human review (fail safe).

## 3. User Interface Design
Output is report.md, verdicts.jsonl, alerts.jsonl and a SQLite store. A React dashboard was designed but not built in the time limit.

## 4. System Architecture & Technical Approach
Hard rules are O(turns) state machines over ordered turns; R01 uses zoneinfo, R05 a streaming (timestamp, call_id) index.
Soft scoring: each agent turn plus the preceding customer turn, TF-IDF (word and char n-grams for Hinglish) plus Logistic Regression; call score is the max over turns. LOW/HIGH per rule come from leave-one-template-family-out predictions. The band goes to rule retrieval plus Gemini with strict JSON.

## 5. Invariants, Concurrency & Edge Conditions
Tested with pytest and hypothesis:
- Exactly one verdict per call_id (SQLite primary key), despite duplicates, garbage and random LLM failures.
- Idempotent, deterministic, independent of input order.
- Hard findings cannot be removed by ML or Gemini.
- Gemini down, timeout, bad JSON or missing evidence gives needs_review, never pass.
- Sensitive info before verification is never pass.
- Edge cases: empty and 500-turn calls, bad timestamps, exact 8:00 and 19:00, Hindi/caps stop phrases, out-of-order turns.

## 6. Empirical Benchmarks
Environment: Windows-11-10.0.26300-SP0, Intel64 Family 6 Model 142 Stepping 12, GenuineIntel, Python 3.12.4, numpy 2.5.5, scikit-learn 1.9.1. Data: 5000 synthetic calls, unseen template family, seed 11; Gemini disabled.
- 5000 calls in 33.96 s = 147.2 calls/s.
- Single-call latency p50 5.38 ms, p95 12.13 ms, p99 17.86 ms.
- Peak Python memory 10.0 MB.
- Uncertain band: 34.7% of calls.
Soft rules on 1,500 unseen-template-family calls (recall counts flag or band):
- R06 (LOW 0.04, HIGH 0.52): recall 100%, auto-flag precision 100%, FPR 0%, band 15%
- R07 (LOW 0.04, HIGH 0.35): recall 92%, auto-flag precision 39%, FPR 6%, band 12%
- R08 (LOW 0.05, HIGH 0.1): recall 100%, auto-flag precision 77%, FPR 2%, band 1%
- R09 (LOW 0.01, HIGH 0.16): recall 100%, auto-flag precision 81%, FPR 2%, band 9%

## 7. Trade-Off Analysis & Scalability Limits
Synthetic data is easier than real calls, so numbers are optimistic. R07 is weakest. Low thresholds keep misses near zero but enlarge the review band. R03 keywords can over-flag or miss paraphrases. Masking catches 9+ digit runs only.
At 10x (about 120 calls/s peak): use a process pool; Gemini rate limits and review volume become the bottleneck. Remedies: a queue, batched writes, caching, a distilled classifier, more diverse data.
The call-level band (any rule uncertain) is larger than each per-rule band.

## 8. AI Assistance Audit Log
Tools: Claude (design, code, tests); Gemini API (optional, mocked in tests).
Flaw 1: the first scorer used whole-call TF-IDF and thresholds from one validation family; unseen-family metrics showed zero recall at HIGH and bogus R09 thresholds (search range stopped at 0.5). Fix: per-turn scoring, max over turns, leave-one-family-out thresholds.
Flaw 2: one phrasing per family made the model memorise wording (45% of calls in the band). Fix: three phrasings per family plus similar-word compliant lines; per-rule bands fell under 16%.
Flaw 3: a stale scorer.joblib crashed the pipeline after a failed retrain. Fix: delete, retrain, verify.
