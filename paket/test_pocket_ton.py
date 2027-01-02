"""Tests for pocket_ton. Run: python3 -m pytest test_pocket_ton.py -q
or plain: python3 test_pocket_ton.py"""
import time

from mandate import Mandate
from pocket_ton import Pocket, parse_address

# ImprintSBT v2, TON testnet (deployed and verified 2027-01-01).
TESTNET = "kQCbFbNxOy5XLeVq4fPXrCjjyuGLA8XgGKZezkjg_GycEdKI"
NOW = int(time.time())


def make_pocket(**over):
    mandate = Mandate(
        holder="mus4v3rs3.qchein", pocket="ton-testnet-1",
        max_per_tx=100_000_000, max_total=300_000_000,
        recipients=frozenset({TESTNET}), contracts=frozenset({"native"}),
        networks=frozenset({"ton-testnet"}), expires_at=NOW + 3600,
        **over)
    return Pocket(mandate=mandate, address=TESTNET)


def expect_error(fn, needle):
    try:
        fn()
    except ValueError as exc:
        assert needle in str(exc), f"{needle!r} not in {exc}"
        return
    raise AssertionError(f"expected ValueError containing {needle!r}")


def test_parse_testnet_address():
    a = parse_address(TESTNET)
    assert a.testnet and a.workchain == 0 and len(a.account_hash) == 64


def test_crc_rejects_corruption():
    bad = TESTNET[:-1] + ("A" if TESTNET[-1] != "A" else "B")
    expect_error(lambda: parse_address(bad), "CRC")


def test_mainnet_address_rejected_as_pocket():
    # Same account hash, mainnet bounceable tag: rebuild with valid CRC.
    import base64
    from pocket_ton import _crc16
    blob = bytearray(base64.urlsafe_b64decode(TESTNET + "=="))
    blob[0] = 0x11
    blob[34:] = _crc16(bytes(blob[:34])).to_bytes(2, "big")
    mainnet = base64.urlsafe_b64encode(bytes(blob)).decode().rstrip("=")
    assert not parse_address(mainnet).testnet
    mandate = make_pocket().mandate
    expect_error(lambda: Pocket(mandate=mandate, address=mainnet), "not testnet")


def test_intent_inside_mandate():
    intent = make_pocket().prepare_transfer(TESTNET, 50_000_000, nonce=1,
                                             balance_nano=1_000_000_000, now=NOW)
    assert intent["signed"] is False and intent["network"] == "ton-testnet"
    assert len(intent["fact_hash"]) == 64


def test_over_per_tx_limit_refused():
    expect_error(lambda: make_pocket().prepare_transfer(TESTNET, 100_000_001, 1, now=NOW),
                 "per-tx")


def test_recipient_outside_allowlist_refused():
    other = "kQ" + TESTNET[2:]  # same string would pass; use mandate without it
    pocket = Pocket(mandate=Mandate(
        holder="mus4v3rs3.qchein", pocket="ton-testnet-1",
        max_per_tx=100_000_000, max_total=300_000_000,
        recipients=frozenset(), contracts=frozenset({"native"}),
        networks=frozenset({"ton-testnet"}), expires_at=NOW + 3600),
        address=TESTNET)
    expect_error(lambda: pocket.prepare_transfer(other, 1_000_000, 1, now=NOW), "allowlist")


def test_fee_reserve_kept():
    expect_error(lambda: make_pocket().prepare_transfer(
        TESTNET, 50_000_000, 1, balance_nano=55_000_000, now=NOW), "fee reserve")


def test_expired_mandate_refused():
    expect_error(lambda: make_pocket().prepare_transfer(TESTNET, 1_000_000, 1, now=NOW + 7200),
                 "expired")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)}/{len(tests)}")
