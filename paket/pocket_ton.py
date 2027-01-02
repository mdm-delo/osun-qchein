"""PAKET TON testnet pocket v0.1 — unsigned intent builder, no keys.

Binds a Mandate to one TON testnet pocket address. A transfer exists
only as an unsigned intent with a fact hash for the registry; signing
stays with the pocket key holder, outside this module. Nothing here
touches the network or spends anything.
"""
import base64
from dataclasses import dataclass

from mandate import Mandate, Tx, check, fact_hash

NETWORK = "ton-testnet"
NATIVE = "native"
DEFAULT_FEE_RESERVE_NANO = 10_000_000  # 0.01 GRAM held back for fees


def _crc16(data: bytes) -> int:
    crc = 0
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


@dataclass(frozen=True)
class TonAddress:
    raw: str            # friendly form as given
    testnet: bool
    bounceable: bool
    workchain: int
    account_hash: str   # hex, 32 bytes


def parse_address(address: str) -> TonAddress:
    """Parse and CRC-check a friendly TON address. Raises ValueError."""
    if not isinstance(address, str) or len(address) != 48:
        raise ValueError("friendly address must be 48 characters")
    try:
        blob = base64.urlsafe_b64decode(address + "==")
    except Exception as exc:
        raise ValueError("address is not base64url") from exc
    if len(blob) != 36:
        raise ValueError("decoded address must be 36 bytes")
    if _crc16(blob[:34]) != int.from_bytes(blob[34:], "big"):
        raise ValueError("address CRC mismatch")
    tag = blob[0]
    testnet = bool(tag & 0x80)
    base_tag = tag & 0x7F
    if base_tag not in (0x11, 0x51):
        raise ValueError(f"unknown address tag {tag:#04x}")
    workchain = int.from_bytes(blob[1:2], "big", signed=True)
    if workchain not in (0, -1):
        raise ValueError(f"unsupported workchain {workchain}")
    return TonAddress(address, testnet, base_tag == 0x11, workchain, blob[2:34].hex())


@dataclass(frozen=True)
class Pocket:
    mandate: Mandate
    address: str                 # testnet pocket, friendly form
    fee_reserve_nano: int = DEFAULT_FEE_RESERVE_NANO

    def __post_init__(self):
        parsed = parse_address(self.address)
        if not parsed.testnet:
            raise ValueError("pocket address is not testnet")
        if NETWORK not in self.mandate.networks:
            raise ValueError("mandate does not allow ton-testnet")

    def prepare_transfer(self, recipient: str, amount_nano: int, nonce: int,
                         balance_nano: int | None = None, now: int | None = None) -> dict:
        """Return an unsigned intent, or raise ValueError with the reason."""
        target = parse_address(recipient)
        if not target.testnet:
            raise ValueError("recipient is not a testnet address")
        if balance_nano is not None and amount_nano + self.fee_reserve_nano > balance_nano:
            raise ValueError("amount plus fee reserve exceeds pocket balance")
        tx = Tx(amount=amount_nano, recipient=recipient, contract=NATIVE,
                network=NETWORK, nonce=nonce)
        ok, reason = check(self.mandate, tx, now=now)
        if not ok:
            raise ValueError(reason)
        return {
            "kind": "paket.unsigned_intent",
            "network": NETWORK,
            "from_pocket": self.address,
            "to": recipient,
            "amount_nano": amount_nano,
            "fee_reserve_nano": self.fee_reserve_nano,
            "nonce": nonce,
            "holder": self.mandate.holder,
            "fact_hash": fact_hash(self.mandate, tx),
            "signed": False,
        }
