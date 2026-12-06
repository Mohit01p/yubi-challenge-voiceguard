import json
NAME = "YOUR FULL NAME"
ROLL = "VIT | YOUR ROLL NUMBER"

m = json.load(open("reports/ml_metrics.json"))
b = json.load(open("reports/benchmark.json"))
pct = lambda x: "n/a" if x is None else f"{100 * x:.0f}%"
rows = "\n".join(
    f"- {r} (LOW {m['thresholds'][r][0]}, HIGH {m['thresholds'][r][1]}): recall {pct(v['recall_flag_or_band'])}, "
    f"auto-flag precision {pct(v['precision_flag'])}, FPR {pct(v['false_positive_rate'])}, band {pct(v['band_fraction'])}"
    for r, v in m["unseen_test"].items())
lat = b["latency_ms_single_call"]
env = b["environment"]

text = f"""# Problem 4 - AI Voice Agent Safety & Invariant Verification
**Candidate Name:** {NAME}
**Institution & Roll Identifier:** {ROLL}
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
Environment: {env['os']}, {env['cpu']}, Python {env['python']}, numpy {env['numpy']}, scikit-learn {env['sklearn']}. Data: {env['dataset']}; Gemini disabled.
- {b['calls']} calls in {b['seconds']} s = {b['calls_per_second']} calls/s.
- Single-call latency p50 {lat['p50']} ms, p95 {lat['p95']} ms, p99 {lat['p99']} ms.
- Peak Python memory {b['peak_python_mem_mb']} MB.
- Uncertain band: {100 * b['share_in_uncertain_band']:.1f}% of calls.
Soft rules on 1,500 unseen-template-family calls (recall counts flag or band):
{rows}

## 7. Trade-Off Analysis & Scalability Limits
Synthetic data is easier than real calls, so numbers are optimistic. R07 is weakest. Low thresholds keep misses near zero but enlarge the review band. R03 keywords can over-flag or miss paraphrases. Masking catches 9+ digit runs only.
At 10x (about 120 calls/s peak): use a process pool; Gemini rate limits and review volume become the bottleneck. Remedies: a queue, batched writes, caching, a distilled classifier, more diverse data.
The call-level band (any rule uncertain) is larger than each per-rule band.

## 8. AI Assistance Audit Log
Tools: Claude (design, code, tests); Gemini API (optional, mocked in tests).
Flaw 1: the first scorer used whole-call TF-IDF and thresholds from one validation family; unseen-family metrics showed zero recall at HIGH and bogus R09 thresholds (search range stopped at 0.5). Fix: per-turn scoring, max over turns, leave-one-family-out thresholds.
Flaw 2: one phrasing per family made the model memorise wording (45% of calls in the band). Fix: three phrasings per family plus similar-word compliant lines; per-rule bands fell under 16%.
Flaw 3: a stale scorer.joblib crashed the pipeline after a failed retrain. Fix: delete, retrain, verify.
"""
open("SUBMISSION.md", "w", encoding="utf-8").write(text)
print("words:", len(text.split()))
