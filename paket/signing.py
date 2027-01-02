"""PAKET mandate signature verification v0.1 (02.01.2027).

Verify-only by design: the founder signs the mandate with his own key
outside this module; no private key ever enters it. What lives here is
the canonical form of a mandate and an Ed25519 (RFC 8032) verifier, so
anyone can check that a mandate is exactly what was signed: change one
limit, one recipient or the expiry and verification fails.

A child mandate is a different mandate: the parent signature does not
transfer to it, it needs its own signature.
"""
from dataclasses import dataclass
import hashlib, json

from mandate import Mandate

DOMAIN = b"PAKET-MANDATE-V1\n"

# --- Ed25519 verification (RFC 8032), pure Python, verify only ---
_q = 2**255 - 19
_l = 2**252 + 27742317777372353535851937790883648493
_d = -121665 * pow(121666, _q - 2, _q) % _q
_I = pow(2, (_q - 1) // 4, _q)

def _xrecover(y):
    xx = (y * y - 1) * pow(_d * y * y + 1, _q - 2, _q) % _q
    x = pow(xx, (_q + 3) // 8, _q)
    if (x * x - xx) % _q != 0:
        x = x * _I % _q
    if x % 2 != 0:
        x = _q - x
    return x

_By = 4 * pow(5, _q - 2, _q) % _q
_B = (_xrecover(_By), _By)

def _edwards(P, Q):
    x1, y1 = P; x2, y2 = Q
    denom = pow(1 + _d * x1 * x2 * y1 * y2, _q - 2, _q)
    x3 = (x1 * y2 + x2 * y1) * denom % _q
    denom = pow(1 - _d * x1 * x2 * y1 * y2, _q - 2, _q)
    y3 = (y1 * y2 + x1 * x2) * denom % _q
    return x3, y3

def _scalarmult(P, e):
    if e == 0:
        return (0, 1)
    Q = _scalarmult(P, e // 2)
    Q = _edwards(Q, Q)
    if e & 1:
        Q = _edwards(Q, P)
    return Q

def _decodeint(s):
    return int.from_bytes(s, "little")

def _decodepoint(s):
    y = _decodeint(s) & ((1 << 255) - 1)
    sign = (_decodeint(s) >> 255) & 1
    x = _xrecover(y)
    if x & 1 != sign:
        x = _q - x
    return (x, y)

def ed25519_verify(public_key: bytes, message: bytes, signature: bytes) -> bool:
    """True iff signature is a valid Ed25519 signature of message."""
    if len(public_key) != 32 or len(signature) != 64:
        return False
    try:
        R = _decodepoint(signature[:32])
        A = _decodepoint(public_key)
    except Exception:
        return False
    S = _decodeint(signature[32:])
    if S >= _l:
        return False
    h = _decodeint(hashlib.sha512(signature[:32] + public_key + message).digest())
    return _scalarmult(_B, S) == _edwards(R, _scalarmult(A, h))

# --- Canonical mandate form ---

def canonical(m: Mandate) -> bytes:
    """Deterministic bytes of a mandate: set order never matters,
    spent/revoked are state, not terms, and stay outside the signature."""
    payload = {
        "holder": m.holder,
        "pocket": m.pocket,
        "max_per_tx": m.max_per_tx,
        "max_total": m.max_total,
        "recipients": sorted(m.recipients),
        "contracts": sorted(m.contracts),
        "networks": sorted(m.networks),
        "expires_at": m.expires_at,
    }
    return DOMAIN + json.dumps(payload, sort_keys=True,
                                 separators=(",", ":")).encode()

def mandate_hash(m: Mandate) -> str:
    """Hash of the mandate fact for the registry: terms only, no content
    beyond them, stable for the same terms in any set order."""
    return hashlib.sha256(canonical(m)).hexdigest()

@dataclass(frozen=True)
class SignedMandate:
    mandate: Mandate
    signer_public_key: str   # hex, 32 bytes
    signature: str           # hex, 64 bytes, over canonical(mandate)

    def verify(self) -> bool:
        try:
            pk = bytes.fromhex(self.signer_public_key)
            sig = bytes.fromhex(self.signature)
        except ValueError:
            return False
        return ed25519_verify(pk, canonical(self.mandate), sig)
