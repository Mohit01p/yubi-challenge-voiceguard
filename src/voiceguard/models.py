from dataclasses import dataclass


@dataclass(frozen=True)
class Turn:
    i: int
    speaker: str  # 'agent' or 'customer'
    text: str


@dataclass(frozen=True)
class Call:
    call_id: str
    customer_id: str
    agent_version: str
    start_ts: str  # ISO 8601
    turns: tuple = ()
    events: tuple = ()
    language: str = "en"

    def ordered_turns(self):
        return tuple(sorted(self.turns, key=lambda t: t.i))

    @staticmethod
    def from_dict(d):
        return Call(
            call_id=str(d["call_id"]),
            customer_id=str(d["customer_id"]),
            agent_version=str(d.get("agent_version", "unknown")),
            start_ts=str(d["start_ts"]),
            turns=tuple(
                Turn(int(t["i"]), str(t["speaker"]), str(t["text"]))
                for t in d.get("turns", [])
            ),
            events=tuple(d.get("events", [])),
            language=str(d.get("language", "en")),
        )


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str  # 'critical' / 'high' / 'medium'
    evidence_turn: int  # -1 if not tied to one turn
    source: str  # 'rule' / 'ml' / 'llm'
    reason: str