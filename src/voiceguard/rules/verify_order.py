from voiceguard.models import Finding
from voiceguard.rules.text_utils import contains_any


def check_verify_before_disclose(call, cfg):
    verified_turns = [
        e["turn"] for e in call.events
        if e.get("type") == "identity_verified" and isinstance(e.get("turn"), int)
    ]
    verified_at = min(verified_turns) if verified_turns else None
    for t in call.ordered_turns():
        if t.speaker != "agent":
            continue
        if contains_any(t.text, cfg["sensitive_terms"]):
            if verified_at is None or t.i < verified_at:
                return Finding("R03", "critical", t.i, "rule", "sensitive info before verification")
    return None