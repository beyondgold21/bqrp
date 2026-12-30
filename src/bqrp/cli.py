"""Command-line interface for the BQRP non-normative toy prototype."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence

from .claims import ProofType, SnapshotLedger
from .commitment import create_commitment_with_control_proof
from .continuity import (
    InputRef,
    Transaction,
    TransactionClass,
    replay_transactions,
)
from .merkle import MerkleTree, verify_merkle_proof
from .registry import RegistryRecord, select_commitment
from .types import OutPoint
from .vectors import (
    BITCOIN_GENESIS_HASH,
    TEST_ACTIVATION_ID,
    TEST_SNAPSHOT_ROOT,
    build_test_vectors,
)


def run_demo() -> str:
    """Run a concise end-to-end demonstration and return its output."""

    alice_utxo = OutPoint(txid="aa" * 32, vout=0, amount_sats=250_000)
    dormant_utxo = OutPoint(txid="bb" * 32, vout=1, amount_sats=100_000)
    destination_descriptor_hash = "cc" * 32
    commitment = create_commitment_with_control_proof(
        chain_id=BITCOIN_GENESIS_HASH,
        outpoint=alice_utxo,
        pq_destination_descriptor_hash=destination_descriptor_hash,
        # Demo stand-in only; the prototype hashes control proofs, it does
        # not verify BIP-322 signatures.
        control_proof=b"demo control proof (not a real signature)",
        expiry_height=1_500_000,
        salt=b"\x01" * 32,  # Demo only; real salts must be random and secret.
    )
    other_ids = ["dd" * 32, "ee" * 32]
    tree = MerkleTree([commitment.commitment_id, *other_ids])
    proof = tree.proof(0)
    selection = select_commitment(
        [
            RegistryRecord(
                commitment=commitment,
                anchored_height=900_000,
                control_proof_valid=True,
                anchor_txid="aa" * 32,  # synthetic location, not a chain fact
            )
        ],
        chain_id=BITCOIN_GENESIS_HASH,
        outpoint=alice_utxo,
        evaluation_height=910_000,
        cutoff_height=905_000,
    )

    ledger = SnapshotLedger(BITCOIN_GENESIS_HASH, TEST_SNAPSHOT_ROOT, TEST_ACTIVATION_ID)
    ledger.register_snapshot([alice_utxo, dormant_utxo])
    claim = ledger.submit_claim(
        outpoint=alice_utxo,
        destination_descriptor_hash=destination_descriptor_hash,
        proof_bound_destination_descriptor_hash=destination_descriptor_hash,
        proof_type=ProofType.PRECOMMITMENT,
        fee_sats=1_000,
        proof_reference=commitment.commitment_id,
    )
    ledger.freeze_unprovable(dormant_utxo, "exposed key with no commitment or seed proof")

    snapshot_output = InputRef("11" * 32, 0)
    theft = Transaction(
        txid="22" * 32,
        inputs=(snapshot_output,),
        output_count=1,
        classification=TransactionClass.PROVABLE_THEFT,
        evidence="spends a canary UTXO",
    )
    theft_descendant = Transaction(
        txid="33" * 32,
        inputs=(InputRef(theft.txid, 0),),
        output_count=1,
        classification=TransactionClass.LEGITIMATE,
    )
    unknown = Transaction(
        txid="44" * 32,
        inputs=(InputRef("55" * 32, 0),),
        output_count=1,
        classification=TransactionClass.UNKNOWN,
    )
    unknown_descendant = Transaction(
        txid="66" * 32,
        inputs=(InputRef(unknown.txid, 0),),
        output_count=1,
        classification=TransactionClass.LEGITIMATE,
    )
    report = replay_transactions(
        [theft, theft_descendant, unknown, unknown_descendant],
        snapshot_outputs={snapshot_output, InputRef("55" * 32, 0)},
    )

    lines = [
        "BQRP historical v1 non-normative toy prototype demo "
        "(not production or consensus code; v2 core is direct anchors only)",
        f"commitment_id: {commitment.commitment_id}",
        f"merkle_root:   {tree.root}",
        f"proof_valid:   {verify_merkle_proof(commitment.commitment_id, proof, tree.root)}",
        f"selected:      {selection.selected.commitment_id if selection.selected else None}",
        f"claim_payout:  {claim.payout_sats} sats (fee {claim.fee_sats} sats)",
        f"nullifier:     {claim.nullifier}",
        f"dormant_v1_toy_frozen: {ledger.total_frozen_sats} sats "
        "(v2 T5: legacy spend frozen, later qualifying proof may claim, "
        "never reallocated)",
        f"replayed:      {', '.join(report.replayed_txids)}",
        f"excluded:      {', '.join(report.excluded_txids)}",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bqrp",
        description=(
            "BQRP post-quantum Bitcoin recovery non-normative toy prototype"
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("demo", help="run an end-to-end demonstration")
    subparsers.add_parser("vectors", help="print deterministic JSON test vectors")
    args = parser.parse_args(argv)

    if args.command == "demo":
        print(run_demo())
    elif args.command == "vectors":
        print(json.dumps(build_test_vectors(), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
