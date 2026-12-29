import unittest

from bqrp.commitment import (
    build_control_message,
    control_proof_hash,
    create_commitment,
    create_commitment_with_control_proof,
    destination_descriptor_hash,
    verify_commitment,
    verify_opening,
)
from bqrp.errors import ValidationError
from bqrp.hashing import domain_hash, length_prefixed, sha256, tagged_hash
from bqrp.types import MAX_MONEY_SATS, OutPoint
from bqrp.vectors import BITCOIN_GENESIS_HASH

TXID = "0123456789abcdef" * 4
DESTINATION = "22" * 32
CONTROL_HASH = "ab" * 32


def make_commitment(**overrides):
    values = {
        "chain_id": BITCOIN_GENESIS_HASH,
        "outpoint": OutPoint(TXID, 3, 100_000),
        "pq_destination_descriptor_hash": DESTINATION,
        "control_proof_hash": CONTROL_HASH,
        "expiry_height": 1_500_000,
        "salt": b"\x07" * 32,
    }
    values.update(overrides)
    return create_commitment(**values)


class HashingTests(unittest.TestCase):
    def test_tagged_hash_is_deterministic(self):
        self.assertEqual(tagged_hash("BQRP/test/v1", b"abc"), tagged_hash("BQRP/test/v1", b"abc"))

    def test_tagged_hash_domain_separation(self):
        self.assertNotEqual(
            tagged_hash("BQRP/one/v1", b"abc"),
            tagged_hash("BQRP/two/v1", b"abc"),
        )

    def test_tagged_hash_matches_bip340_construction(self):
        tag_hash = sha256(b"BQRP/test/v1")
        self.assertEqual(
            tagged_hash("BQRP/test/v1", b"abc"),
            sha256(tag_hash + tag_hash + b"abc"),
        )

    def test_domain_hash_field_boundaries_are_unambiguous(self):
        self.assertNotEqual(
            domain_hash("BQRP/test/v1", b"ab", b"c"),
            domain_hash("BQRP/test/v1", b"a", b"bc"),
        )

    def test_length_prefix_uses_u64_big_endian(self):
        self.assertEqual(length_prefixed(b"abc"), b"\x00\x00\x00\x00\x00\x00\x00\x03abc")

    def test_empty_tag_rejected(self):
        with self.assertRaises(ValidationError):
            tagged_hash("", b"abc")


class OutPointTests(unittest.TestCase):
    def test_txid_normalized_to_lowercase(self):
        self.assertEqual(OutPoint(TXID.upper(), 0, 1).txid, TXID)

    def test_internal_byte_order_reverses_display_bytes(self):
        outpoint = OutPoint(TXID, 0, 1)
        self.assertEqual(outpoint.txid_internal_bytes, bytes.fromhex(TXID)[::-1])
        self.assertNotEqual(outpoint.txid_internal_bytes, outpoint.txid_display_bytes)

    def test_invalid_txid_rejected(self):
        for txid in ("xyz", "11" * 31, "11" * 33, "gg" * 32):
            with self.subTest(txid=txid), self.assertRaises(ValidationError):
                OutPoint(txid, 0, 1)

    def test_vout_bounds(self):
        self.assertEqual(OutPoint(TXID, (1 << 32) - 1, 1).vout, (1 << 32) - 1)
        for vout in (-1, 1 << 32, True, 1.5):
            with self.subTest(vout=vout), self.assertRaises(ValidationError):
                OutPoint(TXID, vout, 1)

    def test_amount_bounds(self):
        self.assertEqual(OutPoint(TXID, 0, MAX_MONEY_SATS).amount_sats, MAX_MONEY_SATS)
        for amount in (0, -1, MAX_MONEY_SATS + 1, False):
            with self.subTest(amount=amount), self.assertRaises(ValidationError):
                OutPoint(TXID, 0, amount)

    def test_serialization_is_deterministic_and_sensitive(self):
        self.assertEqual(OutPoint(TXID, 1, 2).serialize(), OutPoint(TXID, 1, 2).serialize())
        self.assertNotEqual(OutPoint(TXID, 1, 2).serialize(), OutPoint(TXID, 2, 2).serialize())
        self.assertNotEqual(OutPoint(TXID, 1, 2).serialize(), OutPoint(TXID, 1, 3).serialize())


class CommitmentTests(unittest.TestCase):
    def test_create_and_verify(self):
        commitment = make_commitment()
        self.assertTrue(verify_commitment(commitment, commitment.commitment_id))
        self.assertEqual(len(commitment.commitment_id), 64)

    def test_verify_opening(self):
        commitment = make_commitment()
        self.assertTrue(
            verify_opening(
                expected_commitment_id=commitment.commitment_id,
                chain_id=commitment.chain_id,
                outpoint=commitment.outpoint,
                pq_destination_descriptor_hash=commitment.pq_destination_descriptor_hash,
                control_proof_hash=commitment.control_proof_hash,
                expiry_height=commitment.expiry_height,
                salt=commitment.salt,
            )
        )

    def test_every_bound_field_changes_id(self):
        base = make_commitment()
        variants = [
            make_commitment(chain_id="ff" * 32),
            make_commitment(outpoint=OutPoint(TXID, 4, 100_000)),
            make_commitment(outpoint=OutPoint(TXID, 3, 100_001)),
            make_commitment(pq_destination_descriptor_hash="33" * 32),
            make_commitment(control_proof_hash="cd" * 32),
            make_commitment(expiry_height=1_500_001),
            make_commitment(salt=b"\x08" * 32),
        ]
        for variant in variants:
            self.assertNotEqual(base.commitment_id, variant.commitment_id)

    def test_wrong_or_malformed_expected_id_fails_closed(self):
        commitment = make_commitment()
        self.assertFalse(commitment.verify("00" * 32))
        self.assertFalse(commitment.verify("not-hex"))

    def test_salt_must_be_32_bytes(self):
        for salt in (b"", b"\x00" * 31, b"\x00" * 33, "00" * 32):
            with self.subTest(salt=salt), self.assertRaises(ValidationError):
                make_commitment(salt=salt)

    def test_invalid_hashes_and_expiry_rejected(self):
        with self.assertRaises(ValidationError):
            make_commitment(chain_id="00")
        with self.assertRaises(ValidationError):
            make_commitment(pq_destination_descriptor_hash="zz" * 32)
        with self.assertRaises(ValidationError):
            make_commitment(control_proof_hash="zz" * 32)
        with self.assertRaises(ValidationError):
            make_commitment(control_proof_hash="")
        with self.assertRaises(ValidationError):
            make_commitment(expiry_height=-1)


class ControlBindingTests(unittest.TestCase):
    def test_control_proof_hash_is_domain_separated_and_deterministic(self):
        proof = b"fake bip322 bundle"
        self.assertEqual(control_proof_hash(proof), control_proof_hash(proof))
        self.assertEqual(len(control_proof_hash(proof)), 64)
        self.assertNotEqual(control_proof_hash(proof), sha256(proof).hex())
        self.assertNotEqual(
            control_proof_hash(proof), control_proof_hash(b"other bundle")
        )
        with self.assertRaises(ValidationError):
            control_proof_hash(b"")

    def test_create_with_control_proof_binds_its_hash(self):
        commitment = create_commitment_with_control_proof(
            chain_id=BITCOIN_GENESIS_HASH,
            outpoint=OutPoint(TXID, 3, 100_000),
            pq_destination_descriptor_hash=DESTINATION,
            control_proof=b"fake bip322 bundle",
            expiry_height=1_500_000,
            salt=b"\x07" * 32,
        )
        self.assertEqual(
            commitment.control_proof_hash, control_proof_hash(b"fake bip322 bundle")
        )

    def test_destination_descriptor_hash_is_algorithm_agile(self):
        ml_dsa = destination_descriptor_hash(b"ml-dsa-65 descriptor bytes")
        slh_dsa = destination_descriptor_hash(b"slh-dsa-128s descriptor bytes")
        self.assertNotEqual(ml_dsa, slh_dsa)
        self.assertEqual(len(ml_dsa), 64)

    def test_control_message_binds_every_field(self):
        base = make_commitment()
        message = base.control_message()
        self.assertEqual(message.hex(), base.control_message_hex)
        variants = [
            make_commitment(chain_id="ff" * 32),
            make_commitment(outpoint=OutPoint(TXID, 4, 100_000)),
            make_commitment(outpoint=OutPoint(TXID, 3, 100_001)),
            make_commitment(pq_destination_descriptor_hash="33" * 32),
            make_commitment(expiry_height=1_500_001),
            make_commitment(salt=b"\x08" * 32),
        ]
        for variant in variants:
            self.assertNotEqual(message, variant.control_message())
        # The control-proof hash itself is bound by the commitment, not by
        # the message the proof signs (that would be circular).
        other_proof = make_commitment(control_proof_hash="cd" * 32)
        self.assertEqual(message, other_proof.control_message())
        self.assertNotEqual(base.commitment_id, other_proof.commitment_id)

    def test_control_message_accepts_salt_as_bytes_or_hex(self):
        kwargs = {
            "chain_id": BITCOIN_GENESIS_HASH,
            "outpoint": OutPoint(TXID, 3, 100_000),
            "pq_destination_descriptor_hash": DESTINATION,
            "expiry_height": 1_500_000,
        }
        from_bytes = build_control_message(salt=b"\x07" * 32, **kwargs)
        from_hex = build_control_message(salt=(b"\x07" * 32).hex(), **kwargs)
        self.assertEqual(from_bytes, from_hex)
        self.assertEqual(from_bytes, make_commitment().control_message())


if __name__ == "__main__":
    unittest.main()
