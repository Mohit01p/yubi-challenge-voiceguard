from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from voiceguard.models import Finding


def find_frequency_violations(calls, cfg):
    tz = ZoneInfo(cfg["timezone"])
    buckets = defaultdict(dict)  # (customer, date) -> {call_id: timestamp}
    for c in calls:
        try:
            ts = datetime.fromisoformat(c.start_ts)
        except (ValueError, TypeError):
            continue
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=tz)
        buckets[(c.customer_id, ts.astimezone(tz).date())][c.call_id] = ts

    out = {}
    for items in buckets.values():
        ordered = sorted(items.items(), key=lambda kv: (kv[1], kv[0]))
        for rank, (cid, _) in enumerate(ordered, 1):
            if rank > cfg["max_calls_per_day"]:
                out[cid] = Finding(
                    "R05", "high", -1, "rule",
                    f"call #{rank} to customer today (limit {cfg['max_calls_per_day']})",
                )
    return out