# Problem 4 – AI Voice Agent Safety & Invariant Verification
**Candidate Name:** <full name>
**Institution & Roll Identifier:** <VIT | roll number>
**GitHub Repository Link:** https://github.com/Mohit01p/yubi-challenge-voiceguard
**Target Commit Hash:** <sha, also sent in the submission message>

## 1. Problem Definition
Audit 100,000 daily voice-agent calls for policy and safety violations, with provable guarantees on critical rules. Input: transcripts plus metadata. Output: one verdict per call (pass / warn / critical / needs_review), alerts and a report.

## 2. Solution Approach with Use Case
Use case: a compliance team reviews yesterday's calls each morning.
1. Ingest JSONL: validate, dedup by call_id, mask phone/account numbers.
2. Hard rules R01–R05 (call window, recording disclosure, verify-before-disclose, opt-out, daily call cap) as exact code.
3. ML scorer for soft rules R06–R09 (threats, false promises, missed human handover, third-party disclosure).
4. Uncertain scores go to an optional Gemini judge, which must cite an evidence turn.
5. Merge (worst severity wins), store in SQLite, alert on critical, write report.

Trade-offs: guarantees come from plain code, never an LLM; the ML covers fuzzy language; Gemini is used only on the uncertain band for cost and latency; without a key those calls go to human review (fail safe, not fail open).

## 3. User Interface Design
Output is `output/report.md` (verdict counts, findings by rule, by agent version, routing stats), `verdicts.jsonl`, `alerts.jsonl` and a SQLite store. A React review dashboard was designed but not built within the time limit.

## 4. System Architecture & Technical Approach
Hard rules are state machines over ordered turns (O(turns)). R03/R04 check order and speaker (customer turns only for opt-out). R01 uses zoneinfo; bad timestamps are critical. R05 uses a streaming index of (timestamp, call_id) per customer-day.
Soft scoring: each agent turn is paired with the preceding customer turn. TF-IDF (word and char n-grams, for Hinglish spelling variants) + Logistic Regression gives a per-turn probability; the call score is the max over turns. Thresholds LOW/HIGH per rule come from leave-one-template-family-out predictions. Between LOW and HIGH the call goes to RAG (TF-IDF rule retrieval) + Gemini with strict JSON.

## 5. Invariants, Concurrency & Edge Conditions
Tested (77 tests, hypothesis property and fuzz tests):
- Exactly one verdict per call_id (SQLite primary key, INSERT OR IGNORE), including duplicates, garbage lines and random LLM failures.
- Idempotent and byte-identical output on repeat; independent of input order.
- Hard findings cannot be removed by ML or Gemini (mocked "no violation").
- Gemini down, timeout, non-JSON, wrong rule, non-boolean, missing/invalid evidence all give needs_review, never pass.
- Sensitive info before verification is never pass (property test over event positions).
- Edge cases: empty and 500-turn calls, bad or naive timestamps, exact 8:00 and 19:00, Hindi/caps/Hinglish stop phrases, out-of-order turns, agent saying "stop" is ignored.
- Hard rules match planted violations exactly on 600 unseen-family calls.

## 6. Empirical Benchmarks
Environment: Windows 11, Intel Core (Family 6 Model 142), 4 threads, 4 GB-class laptop, Python 3.12.4, numpy 2.5.5, scikit-learn 1.9.1. Data: 100,000 synthetic calls from an unseen template family, seed 11; Gemini disabled.
- Throughput 184 calls/s (543 s for 100,000).
- Single-call latency p50 2.97 ms, p95 5.79 ms, p99 7.5 ms.
- Peak Python memory 57 MB (streaming, chunked).
- Uncertain band: 44.8% of calls (target was under 10%; missed).
Soft-rule results on 1,500 unseen-family calls (auto-flag at HIGH; recall counts flag or band):
- R06: recall 100%, flag precision 53%, FPR 14.9%.
- R07: no auto-flags (HIGH 0.99), recall via band 98%, band 33%.
- R08: recall 100% (flag 97%), precision 43%, FPR 12.7%.
- R09: recall 100%, precision 100% (partly shared vocabulary; treat with caution).

## 7. Trade-Off Analysis & Scalability Limits
Synthetic data is easier than real calls and has only five hand-written phrasings per rule, so the classifier cannot generalise to unseen wording. It trades precision for recall (very low LOW thresholds), which keeps misses near zero but inflates the review band. Fixes: more paraphrase diversity, real labelled data, a distilled classifier. Keyword rules (R03) can over-flag a pre-verification identity request or miss paraphrases. Masking catches 9+ digit runs only.
At 10x (1M calls/day, ~120 calls/s peak): one core (184/s) is marginal, so use a process pool; Gemini rate limits and review-queue volume become the bottleneck. Add a queue (Redis/Kafka), batched writes and a smaller uncertain band.

## 8. AI Assistance Audit Log
Tools: Claude (design, code, tests); Gemini API (optional judge, mocked in tests).
Flaw 1: the first scorer used whole-call TF-IDF and thresholds from a single validation family. Metrics on the unseen family exposed it: zero recall at HIGH, HIGH = 0.98, and R09 thresholds of 0.50/0.55 caused by a search range that stopped at 0.5. Diagnosis: one violating sentence was diluted in ~10 turns of boilerplate, and R08 depends on the agent reply to the customer request. Fix: turn-level scoring, max over turns, leave-one-family-out thresholds.
Flaw 2: the stale `scorer.joblib` from the old model was loaded after a failed retrain, giving a `tuple has no attribute lower` crash. Fix: delete the model, retrain, verify the file contents.