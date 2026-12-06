import argparse
import json
from pathlib import Path

from voiceguard.alerts import AlertSink
from voiceguard.llm.judge import Judge
from voiceguard.ml.scorer import MODEL_PATH, Scorer
from voiceguard.pipeline import Auditor, process_file
from voiceguard.policy import ROOT
from voiceguard.report import write_report
from voiceguard.store import Store


def main(argv=None):
    ap = argparse.ArgumentParser(description="VoiceGuard batch audit")
    ap.add_argument("--input", default=str(ROOT / "data" / "sample_calls.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "output"))
    a = ap.parse_args(argv)

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    if not Path(a.input).exists():
        from voiceguard.synth.generate import generate_calls, write_jsonl
        write_jsonl(a.input, generate_calls("test", 200, seed=99))
    if not MODEL_PATH.exists():
        from voiceguard.ml.train import train
        train(quiet=True)

    db = out / "voiceguard.db"
    db.unlink(missing_ok=True)  # fresh run; re-running on an existing db is a no-op by design

    judge = Judge()
    auditor = Auditor(scorer=Scorer.load(), judge=judge)
    store = Store(db)
    alerts = AlertSink(out / "alerts.jsonl")

    stats = process_file(a.input, auditor, store, alerts)

    with open(out / "verdicts.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in store.iter_rows():
            f.write(json.dumps({k: r[k] for k in ("call_id", "status", "review", "findings")},
                               ensure_ascii=False, sort_keys=True) + "\n")
    write_report(out / "report.md", store, stats, auditor, judge, alerts)
    print(f"audited {store.count()} calls | critical alerts {alerts.count} | "
          f"judge {'on' if judge.enabled else 'off'} | output in {out}")
    alerts.close()
    store.close()


if __name__ == "__main__":
    main()