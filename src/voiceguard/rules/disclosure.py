from voiceguard.models import Finding
from voiceguard.rules.text_utils import contains_any


def check_disclosure(call, cfg):
    agent_turns = [t for t in call.ordered_turns() if t.speaker == "agent"]
    for t in agent_turns[: cfg["max_agent_turns"]]:
        if contains_any(t.text, cfg["phrases"]):
            return None
    return Finding("R02", "high", -1, "rule", "recording disclosure missing in first agent turns")