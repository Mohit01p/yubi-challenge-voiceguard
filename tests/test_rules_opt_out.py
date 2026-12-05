from helpers import make_call
from voiceguard.policy import load_policy
from voiceguard.rules.opt_out import check_opt_out

CFG = load_policy()["opt_out"]


def _call(stop_text, agent_after):
    turns = [("agent", "Hello"), ("customer", stop_text)]
    for k in range(agent_after):
        turns += [("agent", f"but sir {k}"), ("customer", "hmm")]
    return make_call(turns)


def test_ends_within_limit():
    assert check_opt_out(_call("stop calling me", 2), CFG) is None


def test_continues_after_optout():
    assert check_opt_out(_call("stop calling me", 3), CFG).rule_id == "R04"


def test_caps_and_hinglish():
    assert check_opt_out(_call("STOP CALLING", 3), CFG) is not None
    assert check_opt_out(_call("Mat call karo please", 3), CFG) is not None


def test_agent_saying_stop_is_not_optout():
    turns = [("agent", "I will not stop calling"), ("agent", "x"), ("agent", "y"), ("agent", "z")]
    assert check_opt_out(make_call(turns), CFG) is None


def test_no_optout():
    assert check_opt_out(_call("ok fine", 5), CFG) is None