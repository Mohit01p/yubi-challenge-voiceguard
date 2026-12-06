from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from voiceguard.models import Finding


class FrequencyIndex:
    def __init__(self, cfg):
        self.cfg = cfg
        self.tz = ZoneInfo(cfg["timezone"])
        self.buckets = defaultdict(dict)  # (customer, date) -> {call_id: ts}

    def add(self, call):
        try:
            ts = datetime.fromisoformat(call.start_ts)
        except (ValueError, TypeError):
            return
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=self.tz)
        self.buckets[(call.customer_id, ts.astimezone(self.tz).date())][call.call_id] = ts

    def violations(self):
        out = {}
        limit = self.cfg["max_calls_per_day"]
        for items in self.buckets.values():
            ordered = sorted(items.items(), key=lambda kv: (kv[1], kv[0]))
            for rank, (cid, _) in enumerate(ordered, 1):
                if rank > limit:
                    out[cid] = Finding("R05", "high", -1, "rule",
                                       f"call #{rank} to customer today (limit {limit})")
        return out


def find_frequency_violations(calls, cfg):
    idx = FrequencyIndex(cfg)
    for c in calls:
        idx.add(c)
    return idx.violations()