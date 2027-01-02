"""PAKET Mandate Card v0.1 — when an agent may act, must ask, or must stop.

Deterministic policy outside the model. The card is the public face of a
mandate (page / llms.txt): boundaries before work, a fact receipt after.
No keys, no payments, no personal data: decision + hash only.

Decision ladder (first match wins):
  DENY       revoked/expired card, forbidden action, spend over hard limit
  ASK_HUMAN  irreversible, outward-facing, unknown recipient, spend over
             the ask-threshold, or acceptance criteria missing
  ALLOW      inside the card, reversible, criteria stated
"""
from dataclasses import dataclass
import hashlib, json, time

ALLOW, ASK_HUMAN, DENY = "allow", "ask_human", "deny"


@dataclass(frozen=True)
class MandateCard:
    holder: str                 # agent identity, e.g. mus4v3rs3.qchein
    actions: frozenset          # allowed action kinds
    forbidden: frozenset        # never, even with a human yes in-band
    recipients: frozenset       # known counterparties; empty = any known-to-card only via ask
    max_spend: int              # hard limit, minor units
    ask_above: int              # spend above this needs the human
    expires_at: int             # unix
    revoked: bool = False

    def public_card(self) -> dict:
        """What a page / llms.txt shows: boundaries, no secrets."""
        return {
            "holder": self.holder,
            "actions": sorted(self.actions),
            "forbidden": sorted(self.forbidden),
            "recipients": sorted(self.recipients),
            "max_spend": self.max_spend,
            "ask_above": self.ask_above,
            "expires_at": self.expires_at,
            "revoked": self.revoked,
        }


@dataclass(frozen=True)
class Intent:
    action: str
    recipient: str = ""
    spend: int = 0
    reversible: bool = True
    outward: bool = False       # visible to others / leaves the owner's hands
    criteria: str = ""          # acceptance criteria, stated before work
    nonce: int = 0


def decide(card: MandateCard, intent: Intent, now=None) -> tuple[str, str]:
    now = int(time.time()) if now is None else now
    if card.revoked:
        return DENY, "card revoked"
    if now > card.expires_at:
        return DENY, "card expired"
    if intent.action in card.forbidden:
        return DENY, "action forbidden by card"
    if intent.action not in card.actions:
        return DENY, "action outside card"
    if intent.spend < 0:
        return DENY, "spend must not be negative"
    if intent.spend > card.max_spend:
        return DENY, "spend over hard limit"
    if not intent.criteria.strip():
        return ASK_HUMAN, "no acceptance criteria stated"
    if intent.spend > card.ask_above:
        return ASK_HUMAN, "spend above ask threshold"
    if not intent.reversible:
        return ASK_HUMAN, "irreversible action"
    if intent.outward:
        return ASK_HUMAN, "outward-facing action"
    if intent.recipient and intent.recipient not in card.recipients:
        return ASK_HUMAN, "unknown recipient"
    return ALLOW, "inside card"


def fact_receipt(card: MandateCard, intent: Intent, decision: str, result_hash: str = "") -> str:
    """Hash of the fact: card + intent + decision + result. No content, no personal data."""
    payload = json.dumps({
        "holder": card.holder, "action": intent.action,
        "recipient": intent.recipient, "spend": intent.spend,
        "reversible": intent.reversible, "outward": intent.outward,
        "criteria": intent.criteria, "nonce": intent.nonce,
        "decision": decision, "result_hash": result_hash,
    }, sort_keys=True).encode()
    return hashlib.sha256(payload).hexdigest()
