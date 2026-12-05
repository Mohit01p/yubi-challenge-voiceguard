from voiceguard.models import Call, Turn


def make_call(turns=(), events=(), start_ts="2026-12-04T10:00:00+05:30",
              call_id="c1", customer_id="u1"):
    return Call(
        call_id=call_id,
        customer_id=customer_id,
        agent_version="v1",
        start_ts=start_ts,
        turns=tuple(Turn(i, s, t) for i, (s, t) in enumerate(turns)),
        events=tuple(events),
    )