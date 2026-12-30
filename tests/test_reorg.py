"""Simulated chain-reorganization cases for the BQRP toy prototype.

The prototype has no chain, no fork choice, and no reorg/rollback API:
``SnapshotLedger`` state only moves forward inside one object, registry
records carry caller-supplied anchor heights, and nothing tracks block
confirmations. A "reorg" here is therefore simulated the only way the
existing APIs allow -- by discarding the orphaned branch's objects and
rebuilding state from the surviving branch's inputs (a fresh ledger, a
record list without the reorged-out anchor, or a record re-anchored at
its new height).

These tests assert only behavior the code actually implements under that
simulation. Known gaps they deliberately do **not** paper over:

- There is no undo path: a claim accepted by an orphaned-branch ledger
  object stays ``CLAIMED`` in that object forever. Recovery from a reorg
  is entirely the caller's job (rebuild), and nothing stops a caller from
  mistakenly merging two branch ledgers and double-counting.
- There is no provisional/challenged claim state in the ledger, so a
  reorg during the T1 challenge window can only be modeled as height
  arithmetic in ``bqrp.registry``, not as a ledger transition.
- Anchor existence and anchor height are caller assertions (batch data
  availability concerns only the historical v1 / future-research batch
  path, not the v2 direct-anchor core); the code cannot tell that an
  anchor was reorged out.
- Nullifier uniqueness is enforced per ledger object only. Two ledgers
  for competing branches can each accept a claim for the same outpoint;
  only fork choice (outside this prototype) decides which one counts.
"""

import unittest

from bqrp.archive import ArchiveCoin, build_archive
from bqrp.claims import ProofType, SnapshotLedger, UTXOState, claim_nullifier
from bqrp.commitment import create_commitment
from bqrp.errors import DoubleClaimError, ValidationError
from bqrp.registry import (
    DEFAULT_CHALLENGE_BLOCKS,
    DEFAULT_MATURITY_BLOCKS,
    IneligibilityReason,
    claim_finalization_height,
    resolve_claim_challenge,
    select_commitment,
)
from bqrp.registry import RegistryRecord as _RegistryRecord
from bqrp.types import OutPoint
from bqrp.vectors import BITCOIN_GENESIS_HASH, TEST_ACTIVATION_ID, TEST_SNAPSHOT_ROOT


# Synthetic anchor metadata for these bookkeeping-only fixtures.
def RegistryRecord(commitment_value, *args, **kwargs):
    kwargs.setdefault("anchor_txid", commitment_value.commitment_id)
    return _RegistryRecord(commitment_value, *args, **kwargs)


DESTINATION = "cc" * 32
OTHER_DESTINATION = "dd" * 32

ALICE = OutPoint("aa" * 32, 0, 250_000)
BOB = OutPoint("bb" * 32, 1, 100_000)
DORMANT = OutPoint("ee" * 32, 0, 50_000)
COINS = (ALICE, BOB, DORMANT)


def ledger(snapshot_root=TEST_SNAPSHOT_ROOT, activation_id=TEST_ACTIVATION_ID):
    """Build a fresh ledger, as a caller rebuilding after a reorg would."""

    result = SnapshotLedger(BITCOIN_GENESIS_HASH, snapshot_root, activation_id)
    result.register_snapshot(list(COINS))
    return result


def claim(book, outpoint=ALICE, destination=DESTINATION, fee_sats=1_000):
    return book.submit_claim(
        outpoint=outpoint,
        destination_descriptor_hash=destination,
        proof_bound_destination_descriptor_hash=destination,
        proof_type=ProofType.PRECOMMITMENT,
        fee_sats=fee_sats,
    )


def commitment(destination=DESTINATION, outpoint=ALICE):
    return create_commitment(
        chain_id=BITCOIN_GENESIS_HASH,
        outpoint=outpoint,
        pq_destination_descriptor_hash=destination,
        control_proof_hash="ab" * 32,
        expiry_height=1_500_000,
        salt=b"\x09" * 32,
    )


def valid_record(anchored_height, destination=DESTINATION, **kwargs):
    kwargs.setdefault("control_proof_valid", True)
    return RegistryRecord(
        commitment(destination), anchored_height=anchored_height, **kwargs
    )


def select(records, evaluation_height, cutoff_height):
    return select_commitment(
        records,
        chain_id=BITCOIN_GENESIS_HASH,
        outpoint=ALICE,
        evaluation_height=evaluation_height,
        cutoff_height=cutoff_height,
    )


class AnchorReorgTests(unittest.TestCase):
    """Shield anchors that a reorg removes or moves before maturity."""

    def test_anchor_reorged_out_before_maturity_loses_eligibility(self):
        # Anchored at 900_000, mature by the 905_000 cutoff: eligible on
        # the branch that contains the anchor block.
        anchored = valid_record(900_000)
        result = select([anchored], evaluation_height=910_000, cutoff_height=905_000)
        self.assertIs(result.selected, anchored)

        # Reorg: the anchor block is orphaned and the anchor transaction
        # is not re-included. The surviving branch simply has no record;
        # the prototype cannot detect this itself (see module docstring).
        result = select([], evaluation_height=910_000, cutoff_height=905_000)
        self.assertFalse(result.found)
        self.assertIsNone(result.selected)

    def test_anchor_reincluded_late_is_not_mature_before_cutoff(self):
        # Same commitment, but the reorg delays re-inclusion until after
        # anchored_height + maturity would pass the cutoff. Eligibility
        # is lost even though the commitment opening is unchanged.
        cutoff = 905_000
        late_height = cutoff - DEFAULT_MATURITY_BLOCKS + 1
        reincluded = valid_record(late_height)
        result = select([reincluded], evaluation_height=910_000, cutoff_height=cutoff)
        self.assertFalse(result.found)
        self.assertIn(
            IneligibilityReason.NOT_MATURE_BEFORE_CUTOFF,
            result.evaluations[0].reasons,
        )

        # Boundary: re-inclusion exactly maturity_blocks before the
        # cutoff is still mature in time and stays eligible.
        boundary = valid_record(cutoff - DEFAULT_MATURITY_BLOCKS)
        result = select([boundary], evaluation_height=910_000, cutoff_height=cutoff)
        self.assertIs(result.selected, boundary)

    def test_reorg_removing_earliest_anchor_promotes_next_valid(self):
        # Earliest-valid priority is evaluated over surviving anchors
        # only: orphaning the earliest anchor makes the later valid
        # commitment the winner, with no change to either opening.
        early = valid_record(900_000, destination=DESTINATION)
        late = valid_record(901_000, destination=OTHER_DESTINATION)
        result = select([late, early], evaluation_height=910_000, cutoff_height=906_000)
        self.assertIs(result.selected, early)

        result = select([late], evaluation_height=910_000, cutoff_height=906_000)
        self.assertIs(result.selected, late)

    def test_reorg_moving_earliest_anchor_later_flips_priority(self):
        # If the earliest anchor is re-included after the competing
        # anchor's height, priority follows the new anchor height.
        moved = valid_record(901_500, destination=DESTINATION)
        late = valid_record(901_000, destination=OTHER_DESTINATION)
        result = select([moved, late], evaluation_height=910_000, cutoff_height=906_000)
        self.assertIs(result.selected, late)


class ClaimReorgTests(unittest.TestCase):
    """Claims accepted on a branch that is later orphaned."""

    def test_claim_then_reorg_rebuild_restores_claimable_state(self):
        orphaned = ledger()
        orphaned_claim = claim(orphaned)
        self.assertEqual(orphaned.get(ALICE).state, UTXOState.CLAIMED)

        # Gap: the orphaned object itself can never be rolled back.
        self.assertEqual(orphaned.get(ALICE).state, UTXOState.CLAIMED)

        # The surviving branch rebuilds from the snapshot; the coin is
        # claimable again and re-inclusion of the same claim reproduces
        # the identical nullifier (same snapshot root and activation).
        surviving = ledger()
        self.assertEqual(surviving.get(ALICE).state, UTXOState.AVAILABLE)
        reincluded = claim(surviving)
        self.assertEqual(reincluded.nullifier, orphaned_claim.nullifier)
        self.assertEqual(reincluded.payout_sats, orphaned_claim.payout_sats)
        self.assertEqual(surviving.get(ALICE).state, UTXOState.CLAIMED)

    def test_double_claim_after_reorg_rejected(self):
        orphaned = ledger()
        claim(orphaned)

        surviving = ledger()
        claim(surviving)  # re-included once on the surviving branch
        with self.assertRaises(DoubleClaimError):
            claim(surviving)
        # A competing destination fares no better after re-inclusion.
        with self.assertRaises(DoubleClaimError):
            claim(surviving, destination=OTHER_DESTINATION)
        self.assertEqual(len(surviving.claims), 1)

    def test_reorg_to_new_activation_changes_nullifier(self):
        # If the reorg also replaces the activation block, claims bind
        # to the new activation identifier: the orphaned claim's
        # nullifier is not the nullifier the surviving ledger derives,
        # so the old claim cannot be replayed as-is.
        orphaned = ledger()
        orphaned_claim = claim(orphaned)

        surviving = ledger(activation_id="ef" * 32)
        reincluded = claim(surviving)
        self.assertNotEqual(reincluded.nullifier, orphaned_claim.nullifier)
        self.assertEqual(
            reincluded.nullifier,
            claim_nullifier(
                BITCOIN_GENESIS_HASH, TEST_SNAPSHOT_ROOT, "ef" * 32, ALICE
            ),
        )
        with self.assertRaises(DoubleClaimError):
            claim(surviving)

    def test_reorg_to_new_snapshot_root_changes_nullifier_and_binding(self):
        # A reorg that changes the snapshot block changes the archive ID
        # (the snapshot root), hence every nullifier derived under it,
        # and an archive cannot be registered into the other branch's
        # ledger.
        coins = [
            ArchiveCoin(
                outpoint=coin,
                script_pubkey_hex="0014" + "11" * 20,
                coinbase=False,
                height=800_000,
            )
            for coin in COINS
        ]
        orphaned_archive = build_archive(
            chain_id=BITCOIN_GENESIS_HASH,
            height=800_100,
            block_hash="00" * 18 + "ab" * 14,
            coins=coins,
        )
        surviving_archive = build_archive(
            chain_id=BITCOIN_GENESIS_HASH,
            height=800_100,
            block_hash="00" * 18 + "cd" * 14,
            coins=coins,
        )
        self.assertNotEqual(
            orphaned_archive.snapshot_root, surviving_archive.snapshot_root
        )
        self.assertNotEqual(
            claim_nullifier(
                BITCOIN_GENESIS_HASH,
                orphaned_archive.snapshot_root,
                TEST_ACTIVATION_ID,
                ALICE,
            ),
            claim_nullifier(
                BITCOIN_GENESIS_HASH,
                surviving_archive.snapshot_root,
                TEST_ACTIVATION_ID,
                ALICE,
            ),
        )
        mismatched = SnapshotLedger(
            BITCOIN_GENESIS_HASH,
            orphaned_archive.snapshot_root,
            TEST_ACTIVATION_ID,
        )
        with self.assertRaises(ValidationError):
            surviving_archive.register_into_ledger(mismatched)


class ChallengeWindowReorgTests(unittest.TestCase):
    """T1 challenge-window arithmetic when a claim is re-recorded."""

    def test_claim_re_recorded_later_moves_finalization_height(self):
        # The ledger has no provisional state, so this is height
        # arithmetic only: a claim orphaned and re-recorded 100 blocks
        # later finalizes 100 blocks later, and a challenger presented
        # between the two finalization heights counts only against the
        # re-recorded claim.
        incumbent = valid_record(901_000, destination=OTHER_DESTINATION)
        challenger = valid_record(
            900_000,
            destination=DESTINATION,
            submitted_height=910_000 + DEFAULT_CHALLENGE_BLOCKS + 50,
        )
        original = resolve_claim_challenge(
            incumbent,
            [challenger],
            chain_id=BITCOIN_GENESIS_HASH,
            outpoint=ALICE,
            claim_height=910_000,
            cutoff_height=906_000,
        )
        self.assertEqual(
            original.finalization_height,
            claim_finalization_height(910_000),
        )
        self.assertIs(original.selected, incumbent)
        self.assertIn(
            IneligibilityReason.SUBMITTED_AFTER_CHALLENGE_WINDOW,
            original.evaluations[1].reasons,
        )

        re_recorded = resolve_claim_challenge(
            incumbent,
            [challenger],
            chain_id=BITCOIN_GENESIS_HASH,
            outpoint=ALICE,
            claim_height=910_100,
            cutoff_height=906_000,
        )
        self.assertEqual(
            re_recorded.finalization_height,
            original.finalization_height + 100,
        )
        # The earlier-anchored valid challenger is now inside the
        # window and supersedes the incumbent.
        self.assertIs(re_recorded.selected, challenger)


class ConservationUnderReorgTests(unittest.TestCase):
    """Satoshi conservation and mutual exclusion on each branch view."""

    def assert_conservation(self, book):
        unclaimed = sum(
            coin.amount_sats
            for coin in COINS
            if book.get(coin).state is UTXOState.AVAILABLE
        )
        finalized_gross = book.total_claimed_payout_sats + book.total_fees_sats
        self.assertEqual(
            finalized_gross + unclaimed + book.total_frozen_sats,
            book.total_snapshot_sats,
        )
        self.assertLessEqual(finalized_gross, book.total_snapshot_sats)
        # Mutual exclusion: at most one accepted claim per outpoint and
        # no repeated nullifier within the branch.
        claimed_keys = [item.outpoint.key for item in book.claims]
        self.assertEqual(len(claimed_keys), len(set(claimed_keys)))
        nullifiers = [item.nullifier for item in book.claims]
        self.assertEqual(len(nullifiers), len(set(nullifiers)))

    def test_conservation_holds_on_orphaned_and_surviving_branches(self):
        orphaned = ledger()
        claim(orphaned, ALICE, fee_sats=1_000)
        orphaned.freeze_unprovable(DORMANT, "no acceptable proof")
        self.assert_conservation(orphaned)

        # Surviving branch reaches a different state (BOB claimed
        # instead, nothing frozen yet); conservation holds there too,
        # and neither branch creates value beyond the snapshot total.
        surviving = ledger()
        claim(surviving, BOB, fee_sats=500)
        self.assert_conservation(surviving)
        self.assertEqual(
            orphaned.total_snapshot_sats, surviving.total_snapshot_sats
        )

        # Re-including the orphaned branch's ALICE claim and freeze on
        # the surviving branch still conserves, and a second claim for
        # ALICE is rejected rather than minting a duplicate payout.
        claim(surviving, ALICE, fee_sats=1_000)
        surviving.freeze_unprovable(DORMANT, "no acceptable proof")
        self.assert_conservation(surviving)
        with self.assertRaises(DoubleClaimError):
            claim(surviving, ALICE, fee_sats=0)
        self.assert_conservation(surviving)

    def test_competing_branch_claims_each_conserve_but_cannot_both_count(self):
        # Gap, asserted honestly: two branch ledgers can each accept a
        # claim for the same outpoint to different destinations. The
        # prototype has no fork choice and no merge guard, so "at most
        # one finalized claim" holds per branch view only; counting
        # both branches would double-pay ALICE.
        branch_a = ledger()
        claim_a = claim(branch_a, ALICE, destination=DESTINATION)
        branch_b = ledger()
        claim_b = claim(branch_b, ALICE, destination=OTHER_DESTINATION)

        self.assert_conservation(branch_a)
        self.assert_conservation(branch_b)
        # Same snapshot and activation: both claims even share the
        # nullifier, which is what a real nullifier set would use to
        # reject the second once one branch is chosen.
        self.assertEqual(claim_a.nullifier, claim_b.nullifier)
        self.assertGreater(
            claim_a.payout_sats + claim_b.payout_sats, ALICE.amount_sats
        )


if __name__ == "__main__":
    unittest.main()
