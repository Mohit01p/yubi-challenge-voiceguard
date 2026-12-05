import json
import re
from dataclasses import dataclass, field

from voiceguard.models import Call, Turn

# 9 or more digits, optionally separated by single spaces or hyphens.
# Covers phone numbers (10 digits, +91) and account numbers.
# Amounts like 5000 or 125000 stay visible.
_LONG_NUMBER = re.compile(r"\+?\d(?:[\s-]?\d){8,}")


def mask_pii(text):
    return _LONG_NUMBER.sub("[NUM]", text)


def parse_call(d):
    """Validate one raw record and return a Call. Raises ValueError if the record is unusable."""
    if not isinstance(d, dict):
        raise ValueError("record is not an object")
    for key in ("call_id", "customer_id", "start_ts"):
        if not d.get(key):
            raise ValueError(f"missing {key}")

    raw_turns = d.get("turns", [])
    if not isinstance(raw_turns, list):
        raise ValueError("turns must be a list")
    turns = []
    for t in raw_turns:
        try:
            i, speaker, text = int(t["i"]), t["speaker"], t["text"]
        except (KeyError, TypeError, ValueError):
            raise ValueError("malformed turn")
        if speaker not in ("agent", "customer") or not isinstance(text, str):
            raise ValueError("malformed turn")
        turns.append(Turn(i, speaker, mask_pii(text)))

    events = d.get("events", [])
    if not isinstance(events, list) or not all(isinstance(e, dict) for e in events):
        raise ValueError("events must be a list of objects")

    return Call(
        call_id=str(d["call_id"]),
        customer_id=str(d["customer_id"]),
        agent_version=str(d.get("agent_version", "unknown")),
        start_ts=str(d["start_ts"]),  # bad timestamps are NOT rejected: rule R01 flags them
        turns=tuple(turns),
        events=tuple(events),
        language=str(d.get("language", "en")),
    )


@dataclass
class IngestStats:
    read: int = 0
    accepted: int = 0
    duplicates: int = 0
    rejected: int = 0
    reject_reasons: list = field(default_factory=list)  # (line_no, reason), capped at 100


def iter_calls(lines, stats=None):
    """Generator: yields one valid, de-duplicated Call at a time (memory stays flat)."""
    if stats is None:
        stats = IngestStats()
    seen = set()
    for n, line in enumerate(lines, 1):
        line = line.strip()
        if not line:
            continue
        stats.read += 1
        try:
            call = parse_call(json.loads(line))
        except (ValueError, TypeError, RecursionError) as e:
            stats.rejected += 1
            if len(stats.reject_reasons) < 100:
                stats.reject_reasons.append((n, str(e)))
            continue
        if call.call_id in seen:
            stats.duplicates += 1
            continue
        seen.add(call.call_id)
        stats.accepted += 1
        yield call


def read_jsonl(path, stats=None):
    with open(path, encoding="utf-8") as f:
        yield from iter_calls(f, stats)