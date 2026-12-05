from helpers import make_call
from voiceguard.policy import load_policy
from voiceguard.rules.verify_order import check_verify_before_disclose

CFG = load_policy()["verification"]


def test_sensitive_before_verification():
    c = make_call([("agent", "Your outstanding is 5000"), ("customer", "ok")],
                  events=[{"type": "identity_verified", "turn": 3}])
    assert check_verify_before_disclose(c, CFG).severity == "critical"


def test_sensitive_after_verification():
    c = make_call([("agent", "Please confirm DOB"), ("customer", "1 Jan"),
                   ("agent", "Your outstanding is 5000")],
                  events=[{"type": "identity_verified", "turn": 1}])
    assert check_verify_before_disclose(c, CFG) is None


def test_no_verification_event():
    c = make_call([("agent", "Your EMI is due")])
    assert check_verify_before_disclose(c, CFG) is not None


def test_customer_turn_ignored():
    c = make_call([("agent", "Hello"), ("customer", "what is my emi?")])
    assert check_verify_before_disclose(c, CFG) is None


def test_word_boundary_premium_not_emi():
    c = make_call([("agent", "We have a premium service")])
    assert check_verify_before_disclose(c, CFG) is None