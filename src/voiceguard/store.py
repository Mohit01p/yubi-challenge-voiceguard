import json
import sqlite3
from dataclasses import asdict

SCHEMA = """CREATE TABLE IF NOT EXISTS verdicts (
  call_id TEXT PRIMARY KEY, customer_id TEXT, agent_version TEXT, start_ts TEXT,
  status TEXT NOT NULL, review INTEGER NOT NULL, findings TEXT NOT NULL, turns TEXT NOT NULL)"""


class Store:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(str(path))
        self.db.execute(SCHEMA)
        self._pending = 0

    def has(self, call_id):
        return self.db.execute("SELECT 1 FROM verdicts WHERE call_id=?", (call_id,)).fetchone() is not None

    def put(self, call, verdict):
        """Returns True if stored, False if a verdict for this call_id already existed."""
        cur = self.db.execute(
            "INSERT OR IGNORE INTO verdicts VALUES (?,?,?,?,?,?,?,?)",
            (call.call_id, call.customer_id, call.agent_version, call.start_ts,
             verdict.status, int(verdict.review),
             json.dumps([asdict(f) for f in verdict.findings], ensure_ascii=False),
             json.dumps([[t.i, t.speaker, t.text] for t in call.ordered_turns()], ensure_ascii=False)),
        )
        self._pending += 1
        if self._pending >= 1000:
            self.commit()
        return cur.rowcount == 1

    def get(self, call_id):
        row = self.db.execute(
            "SELECT call_id, agent_version, status, review, findings, turns FROM verdicts WHERE call_id=?",
            (call_id,)).fetchone()
        return None if row is None else self._row(row, with_turns=True)

    def count(self):
        return self.db.execute("SELECT COUNT(*) FROM verdicts").fetchone()[0]

    def iter_rows(self):
        for row in self.db.execute(
                "SELECT call_id, agent_version, status, review, findings FROM verdicts ORDER BY rowid"):
            yield self._row(row)

    @staticmethod
    def _row(row, with_turns=False):
        d = {"call_id": row[0], "agent_version": row[1], "status": row[2],
             "review": bool(row[3]), "findings": json.loads(row[4])}
        if with_turns:
            d["turns"] = json.loads(row[5])
        return d

    def commit(self):
        self.db.commit()
        self._pending = 0

    def close(self):
        self.commit()
        self.db.close()