# How the data was generated

No real calls were provided, so all data is synthetic (`src/voiceguard/synth/generate.py`).

- Calls are built from templates: disclosure, identity check, EMI details, optional violation or compliant snippet, optional opt-out, closing.
- Each soft rule (R06-R09) has 6 template families with 3 phrasings each. Family 3 is Hinglish.
- Light paraphrase noise is added: filler words, swapped-letter typos, stretched words.
- Splits are by template family, not random:
  - dev = families 0-4 (training, with leave-one-family-out for thresholds)
  - test = family 5 (never seen in training), different seed
- `data/sample_calls.jsonl` is 200 calls from the unseen test family (seed 99).
- Every record carries its true labels, so metrics are measured exactly.

Limit: synthetic calls are cleaner than real calls. Metrics here are optimistic.
