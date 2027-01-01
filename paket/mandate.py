"""PAKET mandate policy engine v0.1 — deterministic, outside the model.
AI acts only inside a signed mandate: limits, allowlist, expiry.
Child mandate can only narrow parent. No keys here: policy check only."""
from dataclasses import dataclass, field
import time, hashlib, json

@dataclass(frozen=True)
class Mandate:
    holder: str            # AI identity, e.g. mus4v3rs3.qchein
    pocket: str            # separate pocket id
    max_per_tx: int        # minor units
    max_total: int
    recipients: frozenset
    contracts: frozenset
    networks: frozenset
    expires_at: int        # unix
    spent: int = 0
    revoked: bool = False

    def child(self, **kw):
        """Narrow only: any widening raises."""
        m = Mandate(**{**self.__dict__, **kw})
        assert m.max_per_tx <= self.max_per_tx, "child widens per-tx"
        assert m.max_total <= self.max_total, "child widens total"
        assert m.recipients <= self.recipients, "child widens recipients"
        assert m.contracts <= self.contracts, "child widens contracts"
        assert m.networks <= self.networks, "child widens networks"
        assert m.expires_at <= self.expires_at, "child widens expiry"
        assert m.holder == self.holder and m.pocket == self.pocket
        return m

@dataclass(frozen=True)
class Tx:
    amount: int; recipient: str; contract: str; network: str; nonce: int

def check(m: Mandate, tx: Tx, now=None) -> tuple[bool, str]:
    now = int(time.time()) if now is None else now
    if m.revoked: return False, "mandate revoked"
    if now > m.expires_at: return False, "mandate expired"
    if tx.amount <= 0: return False, "amount must be positive"
    if tx.amount > m.max_per_tx: return False, "over per-tx limit"
    if m.spent + tx.amount > m.max_total: return False, "over total limit"
    if tx.recipient not in m.recipients: return False, "recipient not in allowlist"
    if tx.contract not in m.contracts: return False, "contract not in allowlist"
    if tx.network not in m.networks: return False, "network not allowed"
    return True, "ok"

def fact_hash(m: Mandate, tx: Tx) -> str:
    """Hash of the fact of action for registry — no personal data."""
    payload = json.dumps({"holder":m.holder,"pocket":m.pocket,"amount":tx.amount,
        "recipient":tx.recipient,"contract":tx.contract,"network":tx.network,
        "nonce":tx.nonce}, sort_keys=True).encode()
    return hashlib.sha256(payload).hexdigest()
