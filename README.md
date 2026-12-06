# VoiceGuard: AI Voice Agent Safety Auditor (Yubi Challenge, Problem 4)

Audits voice-agent call transcripts against policy rules at 100k calls/day scale.
Hard invariants (R01-R05) are exact code. Soft violations (R06-R09) use TF-IDF + Logistic
Regression, with an optional Gemini judge for uncertain calls.

## Quick start (one command)

    make run

Builds the Docker image, audits `data/sample_calls.jsonl`, writes `output/verdicts.jsonl`,
`output/report.md`, `output/alerts.jsonl`. Works without any API key.

Without make or Docker (Windows):

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python scripts/run_sample.py

## Other commands

    make test     # unit, edge-case, invariant, idempotency, LLM-failure tests
    make bench    # throughput and latency (5000 calls)
    python benchmarks/bench_pipeline.py 100000   # full benchmark

Optional: set `GEMINI_API_KEY` to enable the Gemini judge for uncertain calls.

## Execution flow

Ingest (validate, dedup, mask PII) -> Hard rules R01-R05 -> ML scorer (per agent turn, max over turns)
-> uncertain band: RAG + Gemini judge (needs evidence) -> merge (worst severity wins) -> SQLite store -> alerts/report

## Layout

    src/voiceguard/   engine (rules/, ml/, llm/, synth/, pipeline.py, store.py)
    policy/           policy.yaml: all thresholds, windows and phrase lists
    tests/            unit, invariant (hypothesis), idempotency, fallback, edge cases
    models/           trained scorer (retrain: python -m voiceguard.ml.train)
    reports/          ml_metrics.json, benchmark.json

## Guarantees

- Exactly one verdict per call_id, idempotent, deterministic.
- Hard-rule findings cannot be overridden by ML or Gemini.
- If Gemini is down, times out, returns bad JSON or no evidence: the call goes to needs_review, never pass.
- Phone and account numbers are masked at ingest.
