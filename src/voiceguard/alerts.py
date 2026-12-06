import json
from pathlib import Path


class AlertSink:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._f = open(self.path, "w", encoding="utf-8", newline="\n")
        self.count = 0

    def send(self, call, verdict):
        rec = {
            "call_id": call.call_id,
            "customer_id": call.customer_id,
            "agent_version": call.agent_version,
            "critical_rules": sorted({f.rule_id for f in verdict.findings if f.severity == "critical"}),
        }
        self._f.write(json.dumps(rec, sort_keys=True) + "\n")
        self.count += 1

    def close(self):
        self._f.close()