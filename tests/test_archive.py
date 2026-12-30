import json
import unittest
from dataclasses import replace

from bqrp.archive import ArchiveCoin, build_archive, validate_archive
from bqrp.claims import ProofType, SnapshotLedger
from bqrp.core_rpc import cross_check_archive
from bqrp.errors import ValidationError
from bqrp.types import MAX_MONEY_SATS, OutPoint
from bqrp.vectors import BITCOIN_GENESIS_HASH

BLOCK_HASH = "00" * 18 + "ab" * 14
ACTIVATION_ID = "44" * 32
DESTINATION = "cc" * 32

ALICE = ArchiveCoin(
    outpoint=OutPoint("aa" * 32, 0, 250_000),
    script_pubkey_hex="0014" + "11" * 20,
    coinbase=False,
    height=800_000,
)
BOB = ArchiveCoin(
    outpoint=OutPoint("bb" * 32, 1, 100_000),
    script_pubkey_hex="5120" + "22" * 32,
    coinbase=True,
    height=799_900,
)
CAROL = ArchiveCoin(
    outpoint=OutPoint("aa" * 32, 2, 50_000),
    script_pubkey_hex="76a914" + "33" * 20 + "88ac",
    coinbase=False,
    height=800_001,
)


def archive(coins=(ALICE, BOB, CAROL), **overrides):
    values = {
        "chain_id": BITCOIN_GENESIS_HASH,
        "height": 800_100,
        "block_hash": BLOCK_HASH,
        "coins": list(coins),
    }
    values.update(overrides)
    return build_archive(**values)


class ArchiveTests(unittest.TestCase):
    def test_build_is_deterministic_and_order_independent(self):
        first = archive()
        second = archive(coins=(CAROL, ALICE, BOB))
        self.assertEqual(first, second)
        self.assertEqual(first.archive_id, second.archive_id)
        self.assertEqual(first.coin_root, second.coin_root)
        self.assertEqual(first.coin_count, 3)
        self.assertEqual(first.total_sats, 400_000)
        self.assertTrue(validate_archive(first))

    def test_snapshot_root_is_archive_id(self):
        built = archive()
        self.assertEqual(built.snapshot_root, built.archive_id)

    def test_tamper_detection(self):
        built = archive()
        tampered_coins = (
            replace(ALICE, outpoint=OutPoint("aa" * 32, 0, 250_001)),
            replace(ALICE, script_pubkey_hex="0014" + "99" * 20),
            replace(ALICE, height=800_002),
            replace(ALICE, coinbase=True),
        )
        for coin in tampered_coins:
            forged = replace(built, coins=(coin, BOB, CAROL))
            self.assertFalse(validate_archive(forged))
        self.assertFalse(validate_archive(replace(built, height=800_101)))
        self.assertFalse(validate_archive(replace(built, block_hash="55" * 32)))
        self.assertFalse(validate_archive(replace(built, coin_root="66" * 32)))

    def test_duplicate_outpoint_rejected(self):
        with self.assertRaises(ValidationError):
            archive(coins=(ALICE, replace(ALICE, height=1)))

    def test_supply_cap_rejected(self):
        whale = ArchiveCoin(
            outpoint=OutPoint("dd" * 32, 0, MAX_MONEY_SATS),
            script_pubkey_hex="51",
            coinbase=False,
            height=1,
        )
        with self.assertRaises(ValidationError):
            archive(coins=(whale, ALICE))

    def test_empty_archive(self):
        built = archive(coins=())
        self.assertEqual(built.coin_count, 0)
        self.assertEqual(built.total_sats, 0)
        self.assertTrue(validate_archive(built))

    def test_json_roundtrip(self):
        built = archive()
        restored = type(built).from_dict(json.loads(json.dumps(built.to_dict())))
        self.assertEqual(restored, built)

    def test_from_dict_rejects_tampered_roots(self):
        data = archive().to_dict()
        data["coins"][0]["amount_sats"] += 1
        with self.assertRaises(ValidationError):
            type(archive()).from_dict(data)

    def test_ledger_integration_claim(self):
        built = archive()
        ledger = SnapshotLedger(BITCOIN_GENESIS_HASH, built.snapshot_root, ACTIVATION_ID)
        built.register_into_ledger(ledger)
        claim = ledger.submit_claim(
            outpoint=ALICE.outpoint,
            destination_descriptor_hash=DESTINATION,
            proof_bound_destination_descriptor_hash=DESTINATION,
            proof_type=ProofType.PRECOMMITMENT,
            fee_sats=1_000,
        )
        self.assertEqual(claim.payout_sats, 249_000)
        self.assertEqual(claim.snapshot_root, built.archive_id)

    def test_register_into_mismatched_ledger_rejected(self):
        built = archive()
        ledger = SnapshotLedger(BITCOIN_GENESIS_HASH, "77" * 32, ACTIVATION_ID)
        with self.assertRaises(ValidationError):
            built.register_into_ledger(ledger)


class MockCore:
    """In-memory stand-in for a Bitcoin Core node (read-only methods)."""

    def __init__(self, built, **overrides):
        self.info = {
            "height": built.height,
            "bestblock": built.block_hash,
            "txouts": built.coin_count,
            "total_amount": built.total_sats / 100_000_000,
            "muhash": "ee" * 32,
        }
        self.info.update(overrides)
        self.block_hash = overrides.get("blockhash", built.block_hash)

    def call(self, method, *params):
        if method == "getblockhash":
            return self.block_hash
        if method == "gettxoutsetinfo":
            return dict(self.info)
        raise AssertionError(method)


class CrossCheckTests(unittest.TestCase):
    def test_cross_check_match(self):
        built = archive()
        result = cross_check_archive(built, MockCore(built))
        self.assertTrue(result.ok)
        self.assertTrue(result.archive_valid)
        self.assertEqual(result.mismatches, {})
        self.assertIn("coin_count", result.matches)
        self.assertIn("total_sats", result.matches)

    def test_cross_check_mismatch(self):
        built = archive()
        mock = MockCore(built, txouts=built.coin_count + 1, blockhash="55" * 32)
        result = cross_check_archive(built, mock)
        self.assertFalse(result.ok)
        self.assertIn("coin_count", result.mismatches)
        self.assertIn("block_hash", result.mismatches)
        self.assertEqual(
            result.mismatches["coin_count"],
            (built.coin_count, built.coin_count + 1),
        )


if __name__ == "__main__":
    unittest.main()
