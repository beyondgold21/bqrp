import unittest

from bqrp.claims import ProofType, SnapshotLedger, UTXOState, claim_nullifier
from bqrp.continuity import (
    InputRef,
    ReplayDecision,
    Transaction,
    TransactionClass,
    classify_transaction,
    replay_transactions,
)
from bqrp.errors import (
    ClaimError,
    DoubleClaimError,
    FrozenUTXOError,
    UnknownUTXOError,
    ValidationError,
)
from bqrp.types import OutPoint
from bqrp.vectors import BITCOIN_GENESIS_HASH, TEST_ACTIVATION_ID, TEST_SNAPSHOT_ROOT

DESTINATION = "cc" * 32
ALICE = OutPoint("aa" * 32, 0, 250_000)
DORMANT = OutPoint("bb" * 32, 1, 100_000)


def ledger():
    result = SnapshotLedger(BITCOIN_GENESIS_HASH, TEST_SNAPSHOT_ROOT, TEST_ACTIVATION_ID)
    result.register_snapshot([ALICE, DORMANT])
    return result


def claim(book, **overrides):
    values = {
        "outpoint": ALICE,
        "destination_descriptor_hash": DESTINATION,
        "proof_bound_destination_descriptor_hash": DESTINATION,
        "proof_type": ProofType.PRECOMMITMENT,
        "fee_sats": 1_000,
    }
    values.update(overrides)
    return book.submit_claim(**values)


def nullifier(chain=BITCOIN_GENESIS_HASH, snapshot=TEST_SNAPSHOT_ROOT,
              activation=TEST_ACTIVATION_ID, outpoint=ALICE):
    return claim_nullifier(chain, snapshot, activation, outpoint)


class NullifierTests(unittest.TestCase):
    def test_nullifier_is_deterministic(self):
        self.assertEqual(nullifier(), nullifier())

    def test_nullifier_binds_chain_snapshot_activation_and_outpoint(self):
        base = nullifier()
        self.assertNotEqual(base, nullifier(chain="ff" * 32))
        self.assertNotEqual(base, nullifier(snapshot="ef" * 32))
        self.assertNotEqual(base, nullifier(activation="ef" * 32))
        self.assertNotEqual(
            base,
            nullifier(outpoint=OutPoint(ALICE.txid, 1, ALICE.amount_sats)),
        )

    def test_nullifier_excludes_amount(self):
        self.assertEqual(
            nullifier(),
            nullifier(outpoint=OutPoint(ALICE.txid, 0, 1)),
        )

    def test_ledger_claim_nullifier_uses_its_snapshot_and_activation(self):
        result = claim(ledger())
        self.assertEqual(result.nullifier, nullifier())
        self.assertEqual(result.snapshot_root, TEST_SNAPSHOT_ROOT)
        self.assertEqual(result.activation_id, TEST_ACTIVATION_ID)


class SnapshotLedgerTests(unittest.TestCase):
    def test_successful_claim_preserves_amount_minus_fee(self):
        book = ledger()
        result = claim(book)
        self.assertEqual(result.payout_sats, 249_000)
        self.assertEqual(book.get(ALICE).state, UTXOState.CLAIMED)
        self.assertEqual(book.total_claimed_payout_sats + book.total_fees_sats, 250_000)

    def test_double_claim_rejected(self):
        book = ledger()
        claim(book)
        with self.assertRaises(DoubleClaimError):
            claim(book)

    def test_destination_must_match_proof_binding(self):
        with self.assertRaises(ClaimError):
            claim(ledger(), destination_descriptor_hash="dd" * 32)

    def test_unknown_utxo_rejected(self):
        with self.assertRaises(UnknownUTXOError):
            claim(ledger(), outpoint=OutPoint("ee" * 32, 0, 1))

    def test_amount_mismatch_rejected(self):
        with self.assertRaises(ClaimError):
            claim(ledger(), outpoint=OutPoint(ALICE.txid, 0, ALICE.amount_sats - 1))

    def test_fee_bounds(self):
        for fee in (-1, ALICE.amount_sats, ALICE.amount_sats + 1):
            with self.subTest(fee=fee), self.assertRaises(ClaimError):
                claim(ledger(), fee_sats=fee)
        self.assertEqual(claim(ledger(), fee_sats=0).payout_sats, ALICE.amount_sats)

    def test_no_proof_cannot_claim(self):
        with self.assertRaises(ClaimError):
            claim(ledger(), proof_type=ProofType.NONE)

    def test_frozen_utxo_cannot_claim_or_be_reallocated(self):
        book = ledger()
        frozen = book.freeze_unprovable(DORMANT, "no acceptable proof")
        self.assertEqual(frozen.state, UTXOState.FROZEN)
        self.assertEqual(book.total_frozen_sats, DORMANT.amount_sats)
        with self.assertRaises(FrozenUTXOError):
            claim(book, outpoint=DORMANT)

    def test_claimed_utxo_cannot_be_frozen(self):
        book = ledger()
        claim(book)
        with self.assertRaises(ClaimError):
            book.freeze_unprovable(ALICE, "too late")

    def test_duplicate_snapshot_registration_is_atomic(self):
        book = SnapshotLedger(BITCOIN_GENESIS_HASH, TEST_SNAPSHOT_ROOT, TEST_ACTIVATION_ID)
        with self.assertRaises(ValidationError):
            book.register_snapshot([ALICE, ALICE])
        with self.assertRaises(UnknownUTXOError):
            book.get(ALICE)


def tx(number, inputs, classification, outputs=1):
    return Transaction(
        txid=f"{number:064x}",
        inputs=tuple(inputs),
        output_count=outputs,
        classification=classification,
    )


class ContinuityTests(unittest.TestCase):
    def test_legitimate_transactions_replay_in_order(self):
        snapshot = InputRef("f0" * 32, 0)
        first = tx(1, [snapshot], TransactionClass.LEGITIMATE)
        second = tx(2, [InputRef(first.txid, 0)], TransactionClass.LEGITIMATE)
        report = replay_transactions([first, second], snapshot_outputs={snapshot})
        self.assertEqual(report.replayed_txids, (first.txid, second.txid))
        self.assertEqual(report.available_outputs, (InputRef(second.txid, 0),))

    def test_theft_and_descendants_are_excluded(self):
        snapshot = InputRef("f0" * 32, 0)
        theft = tx(1, [snapshot], TransactionClass.PROVABLE_THEFT)
        child = tx(2, [InputRef(theft.txid, 0)], TransactionClass.LEGITIMATE)
        grandchild = tx(3, [InputRef(child.txid, 0)], TransactionClass.LEGITIMATE)
        report = replay_transactions(
            [theft, child, grandchild], snapshot_outputs={snapshot}
        )
        self.assertEqual(report.replayed_txids, ())
        self.assertEqual(
            report.decision_for(theft.txid).decision,
            ReplayDecision.EXCLUDED_THEFT,
        )
        self.assertEqual(
            report.decision_for(child.txid).decision,
            ReplayDecision.EXCLUDED_CONTAMINATED,
        )
        self.assertEqual(
            report.decision_for(grandchild.txid).decision,
            ReplayDecision.EXCLUDED_CONTAMINATED,
        )

    def test_unknown_transaction_and_descendants_replay_as_legitimate(self):
        # Burden of proof is on excision: unknown is not provable theft.
        snapshot = InputRef("f0" * 32, 0)
        unknown = tx(1, [snapshot], TransactionClass.UNKNOWN)
        child = tx(2, [InputRef(unknown.txid, 0)], TransactionClass.LEGITIMATE)
        grandchild = tx(3, [InputRef(child.txid, 0)], TransactionClass.UNKNOWN)
        report = replay_transactions(
            [unknown, child, grandchild], snapshot_outputs={snapshot}
        )
        self.assertEqual(
            report.replayed_txids, (unknown.txid, child.txid, grandchild.txid)
        )
        self.assertEqual(report.excluded_txids, ())

    def test_suspected_theft_replays_because_heuristics_are_not_proof(self):
        snapshot = InputRef("f0" * 32, 0)
        suspected = tx(1, [snapshot], TransactionClass.SUSPECTED_THEFT)
        child = tx(2, [InputRef(suspected.txid, 0)], TransactionClass.UNKNOWN)
        report = replay_transactions([suspected, child], snapshot_outputs={snapshot})
        self.assertEqual(report.replayed_txids, (suspected.txid, child.txid))

    def test_unknown_descendant_of_theft_is_still_contaminated(self):
        snapshot = InputRef("f0" * 32, 0)
        theft = tx(1, [snapshot], TransactionClass.PROVABLE_THEFT)
        child = tx(2, [InputRef(theft.txid, 0)], TransactionClass.UNKNOWN)
        report = replay_transactions([theft, child], snapshot_outputs={snapshot})
        self.assertEqual(report.replayed_txids, ())
        self.assertEqual(
            report.decision_for(child.txid).decision,
            ReplayDecision.EXCLUDED_CONTAMINATED,
        )

    def test_missing_input_and_double_spend_are_excluded(self):
        snapshot = InputRef("f0" * 32, 0)
        first = tx(1, [snapshot], TransactionClass.LEGITIMATE)
        double_spend = tx(2, [snapshot], TransactionClass.LEGITIMATE)
        missing = tx(3, [InputRef("f1" * 32, 0)], TransactionClass.LEGITIMATE)
        report = replay_transactions(
            [first, double_spend, missing], snapshot_outputs={snapshot}
        )
        self.assertEqual(report.replayed_txids, (first.txid,))
        self.assertEqual(
            report.decision_for(double_spend.txid).decision,
            ReplayDecision.EXCLUDED_MISSING_INPUT,
        )
        self.assertEqual(
            report.decision_for(missing.txid).decision,
            ReplayDecision.EXCLUDED_MISSING_INPUT,
        )

    def test_unrelated_legitimate_branch_survives_theft_exclusion(self):
        theft_input = InputRef("f0" * 32, 0)
        good_input = InputRef("f1" * 32, 0)
        theft = tx(1, [theft_input], TransactionClass.PROVABLE_THEFT)
        good = tx(2, [good_input], TransactionClass.LEGITIMATE)
        report = replay_transactions(
            [theft, good], snapshot_outputs={theft_input, good_input}
        )
        self.assertEqual(report.replayed_txids, (good.txid,))

    def test_classification_defaults_unknown_and_theft_wins_conflicts(self):
        txid = "ab" * 32
        self.assertEqual(classify_transaction(txid), TransactionClass.UNKNOWN)
        self.assertEqual(
            classify_transaction(
                txid,
                legitimate_txids={txid},
                provable_theft_txids={txid},
            ),
            TransactionClass.PROVABLE_THEFT,
        )

    def test_heuristics_produce_suspected_not_provable(self):
        txid = "ab" * 32
        self.assertEqual(
            classify_transaction(txid, suspected_theft_txids={txid}),
            TransactionClass.SUSPECTED_THEFT,
        )
        self.assertEqual(
            classify_transaction(
                txid,
                suspected_theft_txids={txid},
                provable_theft_txids={txid},
            ),
            TransactionClass.PROVABLE_THEFT,
        )

    def test_duplicate_txids_rejected(self):
        snapshot = InputRef("f0" * 32, 0)
        first = tx(1, [snapshot], TransactionClass.LEGITIMATE)
        with self.assertRaises(ValidationError):
            replay_transactions([first, first], snapshot_outputs={snapshot})


if __name__ == "__main__":
    unittest.main()
