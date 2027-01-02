import time
from mandate_card import MandateCard, Intent, decide, fact_receipt, ALLOW, ASK_HUMAN, DENY

NOW = int(time.time())
CARD = MandateCard(
    holder="mus4v3rs3.qchein",
    actions=frozenset({"research", "build", "pay"}),
    forbidden=frozenset({"sign_for_human", "delete"}),
    recipients=frozenset({"github.com"}),
    max_spend=1000, ask_above=100, expires_at=NOW + 3600,
)
OK = Intent(action="build", criteria="tests pass")

def test_allow_inside_card():
    assert decide(CARD, OK, NOW) == (ALLOW, "inside card")

def test_forbidden_denied_even_if_listed():
    card = MandateCard(**{**CARD.__dict__, "actions": CARD.actions | {"delete"}})
    assert decide(card, Intent(action="delete", criteria="x"), NOW)[0] == DENY

def test_outside_card_denied():
    assert decide(CARD, Intent(action="launch", criteria="x"), NOW)[0] == DENY

def test_over_hard_limit_denied():
    assert decide(CARD, Intent(action="pay", spend=1001, criteria="x"), NOW)[0] == DENY

def test_spend_above_threshold_asks():
    assert decide(CARD, Intent(action="pay", spend=101, criteria="x"), NOW)[0] == ASK_HUMAN

def test_irreversible_asks():
    assert decide(CARD, Intent(action="build", reversible=False, criteria="x"), NOW)[0] == ASK_HUMAN

def test_outward_asks():
    assert decide(CARD, Intent(action="build", outward=True, criteria="x"), NOW)[0] == ASK_HUMAN

def test_unknown_recipient_asks_known_allows():
    assert decide(CARD, Intent(action="build", recipient="labs.co", criteria="x"), NOW)[0] == ASK_HUMAN
    assert decide(CARD, Intent(action="build", recipient="github.com", criteria="x"), NOW)[0] == ALLOW

def test_missing_criteria_asks():
    assert decide(CARD, Intent(action="build"), NOW)[0] == ASK_HUMAN

def test_revoked_and_expired_denied():
    assert decide(MandateCard(**{**CARD.__dict__, "revoked": True}), OK, NOW)[0] == DENY
    assert decide(CARD, OK, NOW + 7200)[0] == DENY

def test_receipt_reproducible_and_decision_bound():
    r1 = fact_receipt(CARD, OK, ALLOW, "abc")
    assert r1 == fact_receipt(CARD, OK, ALLOW, "abc")
    assert r1 != fact_receipt(CARD, OK, ASK_HUMAN, "abc")
    assert r1 != fact_receipt(CARD, OK, ALLOW, "abd")

def test_public_card_has_no_secrets_shape():
    pub = CARD.public_card()
    assert pub["holder"] == "mus4v3rs3.qchein" and pub["actions"] == ["build", "pay", "research"]

if __name__ == "__main__":
    _tests = sorted(n for n in dir() if n.startswith("test_"))
    for _n in _tests:
        globals()[_n]()
        print("ok", _n)
    print(f"{len(_tests)}/{len(_tests)}")
