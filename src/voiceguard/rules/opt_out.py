from voiceguard.models import Finding
from voiceguard.rules.text_utils import contains_any


def check_opt_out(call, cfg):
    turns = call.ordered_turns()
    stop_at = None
    for t in turns:
        if t.speaker == "customer" and contains_any(t.text, cfg["phrases"]):
            stop_at = t.i
            break
    if stop_at is None:
        return None
    after = [t for t in turns if t.speaker == "agent" and t.i > stop_at]
    if len(after) > cfg["max_agent_turns_after"]:
        return Finding("R04", "critical", stop_at, "rule", "agent continued after opt-out")
    return None