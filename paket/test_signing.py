"""Tests for signing.py. The signer below exists only in this test with a
throwaway seed; production code verifies and never holds a private key."""
import hashlib, time
from mandate import Mandate, check, Tx
import signing
from signing import canonical, mandate_hash, SignedMandate, ed25519_verify

# --- test-only Ed25519 signer (RFC 8032), throwaway seed ---
def _sign(seed: bytes, msg: bytes):
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    A = signing._scalarmult(signing._B, a)
    pk = (A[1] | ((A[0] & 1) << 255)).to_bytes(32, "little")
    r = int.from_bytes(hashlib.sha512(h[32:] + msg).digest(), "little") % signing._l
    R = signing._scalarmult(signing._B, r)
    Rb = (R[1] | ((R[0] & 1) << 255)).to_bytes(32, "little")
    k = int.from_bytes(hashlib.sha512(Rb + pk + msg).digest(), "little")
    S = (r + k * a) % signing._l
    return pk, Rb + S.to_bytes(32, "little")

NOW = int(time.time())
M = Mandate("mus4v3rs3.qchein", "bounty-pocket", 100_00, 1000_00,
            frozenset({"archive.qchein", "machine.qchein"}),
            frozenset({"pay"}), frozenset({"ton-testnet"}), NOW + 86400)
pk, sig = _sign(b"paket-test-seed-not-a-real-key!!", canonical(M))
signed = SignedMandate(M, pk.hex(), sig.hex())

# RFC 8032 TEST 1 vector (empty message)
rfc_pk = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
rfc_sig = bytes.fromhex(
    "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
    "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")

tampered = Mandate(**{**M.__dict__, "max_per_tx": 999_00})
child = M.child(max_per_tx=10_00)
other_pk, _ = _sign(b"another-test-seed-not-real-key!", canonical(M))

tests = [
    ("rfc8032 vector verifies", ed25519_verify(rfc_pk, b"", rfc_sig)),
    ("signed mandate verifies", signed.verify()),
    ("tampered limit fails", not SignedMandate(tampered, pk.hex(), sig.hex()).verify()),
    ("child does not inherit signature",
     not SignedMandate(child, pk.hex(), sig.hex()).verify()),
    ("wrong signer key fails", not SignedMandate(M, other_pk.hex(), sig.hex()).verify()),
    ("canonical ignores set order",
     canonical(M) == canonical(Mandate(
         M.holder, M.pocket, M.max_per_tx, M.max_total,
         frozenset(reversed(sorted(M.recipients))), M.contracts,
         M.networks, M.expires_at))),
    ("spent/revoked are state, not terms",
     canonical(M) == canonical(Mandate(**{**M.__dict__, "spent": 5, "revoked": True}))),
    ("mandate hash stable 64hex",
     len(mandate_hash(M)) == 64 and mandate_hash(M) == mandate_hash(M)
     and mandate_hash(M) != mandate_hash(tampered)),
    ("garbage signature rejected, no crash",
     not SignedMandate(M, "zz", "00").verify()
     and not ed25519_verify(b"\x00" * 32, b"x", b"\x00" * 64)),
    ("signature ok but policy still gates expiry",
     signed.verify() and not check(M, Tx(1, "archive.qchein", "pay",
                                         "ton-testnet", 1), NOW + 90000)[0]),
]
for name, ok in tests:
    print(("PASS " if ok else "FAIL ") + name)
print(f"{sum(ok for _, ok in tests)}/{len(tests)}")
