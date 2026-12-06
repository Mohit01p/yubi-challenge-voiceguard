"""Run: python benchmarks/bench_pipeline.py [N]   (default 100000)"""
import json
import platform
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import sklearn  # noqa: E402

from voiceguard.ingest import read_jsonl  # noqa: E402
from voiceguard.llm.judge import Judge  # noqa: E402
from voiceguard.ml.scorer import Scorer  # noqa: E402
from voiceguard.pipeline import Auditor, process_file  # noqa: E402
from voiceguard.store import Store  # noqa: E402
from voiceguard.synth.generate import generate_calls, write_jsonl  # noqa: E402


def peak_rss_mb():
    try:
        import psutil
        return round(psutil.Process().memory_info().rss / 1e6, 1)
    except ImportError:
        return None


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    path = out / f"bench_{n}.jsonl"
    if not path.exists():
        print("generating", n, "calls ...")
        write_jsonl(path, generate_calls("test", n, seed=11))

    # per-call latency (hard rules + scoring, one call at a time)
    auditor = Auditor(scorer=Scorer.load(), judge=Judge(enabled=False))
    lat = []
    for k, c in enumerate(read_jsonl(path)):
        if k >= 2000:
            break
        t = time.perf_counter()
        auditor.audit(c)
        lat.append((time.perf_counter() - t) * 1000)
    lat = np.array(lat)

    # full batch throughput + peak python memory
    db = out / "bench.db"
    db.unlink(missing_ok=True)
    store = Store(db)
    auditor = Auditor(scorer=Scorer.load(), judge=Judge(enabled=False))
    tracemalloc.start()
    t0 = time.perf_counter()
    stats = process_file(path, auditor, store)
    dt = time.perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    result = {
        "calls": stats.accepted,
        "seconds": round(dt, 2),
        "calls_per_second": round(stats.accepted / dt, 1),
        "latency_ms_single_call": {
            "p50": round(float(np.percentile(lat, 50)), 2),
            "p95": round(float(np.percentile(lat, 95)), 2),
            "p99": round(float(np.percentile(lat, 99)), 2),
        },
        "peak_python_mem_mb": round(peak / 1e6, 1),
        "process_rss_mb": peak_rss_mb(),
        "share_in_uncertain_band": round(auditor.band_calls / max(auditor.total, 1), 4),
        "environment": {
            "python": platform.python_version(), "os": platform.platform(),
            "cpu": platform.processor(), "numpy": np.__version__, "sklearn": sklearn.__version__,
            "dataset": f"{n} synthetic calls, unseen template family, seed 11",
            "gemini": "disabled",
        },
    }
    print(json.dumps(result, indent=2))
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "benchmark.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    store.close()


if __name__ == "__main__":
    main()
