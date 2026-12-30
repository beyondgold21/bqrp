import unittest
from dataclasses import replace

from bqrp.commitment import create_commitment
from bqrp.errors import ValidationError
from bqrp.merkle import MerkleTree, verify_merkle_proof
from bqrp.registry import (
    DEFAULT_CHALLENGE_BLOCKS,
    DEFAULT_MATURITY_BLOCKS,
    IneligibilityReason,
    claim_finalization_height,
    is_within_challenge_window,
    resolve_claim_challenge,
    select_commitment,
)
from bqrp.registry import RegistryRecord as _RegistryRecord
from bqrp.types import OutPoint
from bqrp.vectors import BITCOIN_GENESIS_HASH


# Synthetic anchor metadata for these bookkeeping-only fixtures.
def RegistryRecord(commitment_value, *args, **kwargs):
    kwargs.setdefault("anchor_txid", commitment_value.commitment_id)
    return _RegistryRecord(commitment_value, *args, **kwargs)


IDS = [f"{index:064x}" for index in range(1, 10)]


def commitment(destination="22" * 32, expiry=1_500_000, amount=100_000):
    return create_commitment(
        chain_id=BITCOIN_GENESIS_HASH,
        outpoint=OutPoint("aa" * 32, 0, amount),
        pq_destination_descriptor_hash=destination,
        control_proof_hash="ab" * 32,
        expiry_height=expiry,
        salt=b"\x09" * 32,
    )

def valid_record(commitment_value, anchored_height, **kwargs):
    kwargs.setdefault("control_proof_valid", True)
    return RegistryRecord(commitment_value, anchored_height=anchored_height, **kwargs)


class MerkleTests(unittest.TestCase):
    def test_single_leaf_proof(self):
        tree = MerkleTree([IDS[0]])
        proof = tree.proof(0)
        self.assertEqual(proof.steps, ())
        self.assertTrue(verify_merkle_proof(IDS[0], proof, tree.root))

    def test_all_proofs_verify_for_odd_and_even_trees(self):
        for count in range(1, 10):
            tree = MerkleTree(IDS[:count])
            for index in range(count):
                with self.subTest(count=count, index=index):
                    self.assertTrue(
                        verify_merkle_proof(IDS[index], tree.proof(index), tree.root)
                    )

    def test_wrong_leaf_and_root_rejected(self):
        tree = MerkleTree(IDS[:3])
        self.assertFalse(verify_merkle_proof(IDS[1], tree.proof(0), tree.root))
        self.assertFalse(verify_merkle_proof(IDS[0], tree.proof(0), "00" * 32))

    def test_leaf_count_is_bound_into_root(self):
        # Duplicate-last handling would otherwise make [a, b, b] resemble
        # a three-leaf tree whose third leaf really is b.
        duplicated = MerkleTree([IDS[0], IDS[1], IDS[1]])
        pair = MerkleTree([IDS[0], IDS[1]])
        self.assertNotEqual(duplicated.root, pair.root)

    def test_tampered_proof_step_rejected(self):
        tree = MerkleTree(IDS[:4])
        proof = tree.proof(2)
        bad_step = replace(proof.steps[0], sibling_hash="ff" * 32)
        bad_proof = replace(proof, steps=(bad_step, *proof.steps[1:]))
        self.assertFalse(verify_merkle_proof(IDS[2], bad_proof, tree.root))

    def test_truncated_proof_rejected(self):
        tree = MerkleTree(IDS[:4])
        proof = tree.proof(0)
        truncated = replace(proof, steps=proof.steps[:-1])
        self.assertFalse(verify_merkle_proof(IDS[0], truncated, tree.root))

    def test_empty_tree_and_bad_index_rejected(self):
        with self.assertRaises(ValidationError):
            MerkleTree([])
        with self.assertRaises(ValidationError):
            MerkleTree(IDS[:2]).proof(2)


class RegistryTests(unittest.TestCase):
    def select(self, records, evaluation=910_000, cutoff=905_000):
        return select_commitment(
            records,
            chain_id=BITCOIN_GENESIS_HASH,
            outpoint=OutPoint("aa" * 32, 0, 100_000),
            evaluation_height=evaluation,
            cutoff_height=cutoff,
        )

    def test_earliest_matured_commitment_wins(self):
        early = valid_record(commitment("22" * 32), 900_000)
        late = valid_record(commitment("33" * 32), 901_000)
        result = self.select([late, early])
        self.assertIs(result.selected, early)

    def test_same_height_tie_break_is_deterministic(self):
        first = valid_record(commitment("22" * 32), 900_000)
        second = valid_record(commitment("33" * 32), 900_000)
        expected = min([first, second], key=lambda item: item.anchor_txid)
        self.assertIs(self.select([second, first]).selected, expected)
        self.assertIs(self.select([first, second]).selected, expected)

    def test_maturity_boundary(self):
        record = valid_record(commitment(), 900_000)
        boundary = 900_000 + DEFAULT_MATURITY_BLOCKS
        self.assertFalse(self.select([record], evaluation=boundary - 1).found)
        self.assertTrue(self.select([record], evaluation=boundary).found)

    def test_anchored_after_cutoff_ineligible(self):
        record = valid_record(commitment(), 905_001)
        result = self.select([record])
        self.assertFalse(result.found)
        self.assertIn(
            IneligibilityReason.ANCHORED_AFTER_CUTOFF,
            result.evaluations[0].reasons,
        )

    def test_expiry_bounds_reliance_not_claim_deadline(self):
        # Cutoff at/before expiry (inclusive): claim may be presented at
        # any later height; T1 has no claim deadline.
        record = valid_record(commitment(expiry=910_000), 900_000)
        self.assertTrue(
            self.select([record], evaluation=2_000_000, cutoff=910_000).found
        )
        # Expiry passing before the emergency cutoff lapses the
        # commitment; holder must renew.
        result = self.select([record], evaluation=910_001, cutoff=910_001)
        self.assertFalse(result.found)
        self.assertIn(IneligibilityReason.EXPIRED, result.evaluations[0].reasons)

    def test_wrong_outpoint_amount_is_ineligible(self):
        record = valid_record(commitment(amount=99_999), 900_000)
        result = self.select([record])
        self.assertIn(
            IneligibilityReason.WRONG_OUTPOINT,
            result.evaluations[0].reasons,
        )

    def test_earliest_record_without_valid_control_proof_is_ineligible(self):
        # Griefing anchor: earliest, but the registrant never proved
        # control of the UTXO, so the later valid owner commitment wins.
        griefer = RegistryRecord(commitment("22" * 32), anchored_height=899_000)
        owner = RegistryRecord(
            commitment("33" * 32), anchored_height=900_000, control_proof_valid=True
        )
        result = self.select([griefer, owner])
        self.assertIs(result.selected, owner)
        griefer_evaluation = result.evaluations[0]
        self.assertFalse(griefer_evaluation.eligible)
        self.assertIn(
            IneligibilityReason.INVALID_CONTROL_PROOF, griefer_evaluation.reasons
        )

    def test_no_valid_control_proof_means_no_selection(self):
        record = RegistryRecord(commitment(), anchored_height=900_000)
        self.assertFalse(self.select([record]).found)

    def test_maturity_must_be_reached_before_cutoff_boundary(self):
        cutoff = 905_000
        last_eligible_anchor = cutoff - DEFAULT_MATURITY_BLOCKS
        on_boundary = RegistryRecord(
            commitment("22" * 32),
            anchored_height=last_eligible_anchor,
            control_proof_valid=True,
        )
        self.assertTrue(
            self.select([on_boundary], evaluation=cutoff, cutoff=cutoff).found
        )
        one_block_late = RegistryRecord(
            commitment("33" * 32),
            anchored_height=last_eligible_anchor + 1,
            control_proof_valid=True,
        )
        # Even evaluating long after maturity cannot cure a commitment
        # that was not yet buried by the cutoff.
        result = self.select(
            [one_block_late], evaluation=cutoff + 100_000, cutoff=cutoff
        )
        self.assertFalse(result.found)
        self.assertIn(
            IneligibilityReason.NOT_MATURE_BEFORE_CUTOFF,
            result.evaluations[0].reasons,
        )

    def test_challenge_window_finalization_height(self):
        self.assertEqual(DEFAULT_CHALLENGE_BLOCKS, 2_016)
        self.assertEqual(claim_finalization_height(910_000), 912_016)
        self.assertTrue(
            is_within_challenge_window(910_000, claim_height=910_000)
        )
        self.assertTrue(
            is_within_challenge_window(912_015, claim_height=910_000)
        )
        self.assertFalse(
            is_within_challenge_window(912_016, claim_height=910_000)
        )

    def challenge(self, incumbent, challengers, claim_height=910_000):
        return resolve_claim_challenge(
            incumbent,
            challengers,
            chain_id=BITCOIN_GENESIS_HASH,
            outpoint=OutPoint("aa" * 32, 0, 100_000),
            claim_height=claim_height,
            cutoff_height=905_000,
        )

    def test_earlier_valid_challenger_in_window_supersedes_incumbent(self):
        incumbent = RegistryRecord(
            commitment("33" * 32), anchored_height=900_000, control_proof_valid=True
        )
        challenger = RegistryRecord(
            commitment("22" * 32),
            anchored_height=899_000,
            control_proof_valid=True,
            submitted_height=911_000,
        )
        result = self.challenge(incumbent, [challenger])
        self.assertIs(result.selected, challenger)
        self.assertEqual(result.finalization_height, 912_016)

    def test_challenger_after_finalization_cannot_supersede(self):
        incumbent = RegistryRecord(
            commitment("33" * 32), anchored_height=900_000, control_proof_valid=True
        )
        late = RegistryRecord(
            commitment("22" * 32),
            anchored_height=899_000,
            control_proof_valid=True,
            submitted_height=912_016,
        )
        result = self.challenge(incumbent, [late])
        self.assertIs(result.selected, incumbent)
        self.assertIn(
            IneligibilityReason.SUBMITTED_AFTER_CHALLENGE_WINDOW,
            result.evaluations[1].reasons,
        )

    def test_invalid_control_proof_challenger_cannot_supersede(self):
        incumbent = RegistryRecord(
            commitment("33" * 32), anchored_height=900_000, control_proof_valid=True
        )
        griefer = RegistryRecord(
            commitment("22" * 32),
            anchored_height=899_000,
            submitted_height=911_000,
        )
        result = self.challenge(incumbent, [griefer])
        self.assertIs(result.selected, incumbent)

    def test_no_records_returns_no_selection(self):
        result = self.select([])
        self.assertFalse(result.found)
        self.assertEqual(result.evaluations, ())


if __name__ == "__main__":
    unittest.main()
