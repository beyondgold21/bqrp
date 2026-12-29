"""Deterministic test-vector generation from fixed public inputs.

Non-normative toy prototype vectors: they pin this model's encodings for
review and regression testing, not any consensus format.
"""

from __future__ import annotations

from typing import Any

from .claims import claim_nullifier
from .commitment import control_proof_hash, create_commitment
from .hashing import tagged_hash
from .merkle import MerkleTree
from .types import OutPoint

# Bitcoin genesis block hash, display order. Used only as a fixed chain ID.
BITCOIN_GENESIS_HASH = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
# Fixed public stand-ins for a snapshot root and an activation identifier.
TEST_SNAPSHOT_ROOT = "ab" * 32
TEST_ACTIVATION_ID = "cd" * 32
# Fixed public stand-in for a BIP-322 control-proof bundle. Test data only;
# the prototype hashes proofs, it does not verify them.
TEST_CONTROL_PROOF = b"bqrp test control proof (not a real signature)"


def build_test_vectors() -> dict[str, Any]:
    """Build the complete deterministic vector document.

    All inputs are fixed and public. The salt and control proof are test
    values only and must never be used for a real commitment.
    """

    outpoint = OutPoint(
        txid="11" * 32,
        vout=1,
        amount_sats=123_456_789,
    )
    commitment = create_commitment(
        chain_id=BITCOIN_GENESIS_HASH,
        outpoint=outpoint,
        pq_destination_descriptor_hash="22" * 32,
        control_proof_hash=control_proof_hash(TEST_CONTROL_PROOF),
        expiry_height=1_500_000,
        salt=bytes(range(32)),
    )
    second = create_commitment(
        chain_id=BITCOIN_GENESIS_HASH,
        outpoint=OutPoint(txid="33" * 32, vout=0, amount_sats=50_000),
        pq_destination_descriptor_hash="44" * 32,
        control_proof_hash=control_proof_hash(b"bqrp test control proof 2"),
        expiry_height=1_500_000,
        salt=bytes(reversed(range(32))),
    )
    third = create_commitment(
        chain_id=BITCOIN_GENESIS_HASH,
        outpoint=OutPoint(txid="55" * 32, vout=2, amount_sats=75_000),
        pq_destination_descriptor_hash="66" * 32,
        control_proof_hash=control_proof_hash(b"bqrp test control proof 3"),
        expiry_height=1_600_000,
        salt=b"\xaa" * 32,
    )
    tree = MerkleTree(
        [commitment.commitment_id, second.commitment_id, third.commitment_id]
    )
    proof = tree.proof(1)

    return {
        "schema": "bqrp-test-vectors/v2",
        "warning": (
            "Non-normative toy prototype vectors; fixed salts and control "
            "proofs are public test data only."
        ),
        "tagged_hash": {
            "tag": "BQRP/test-vector/v1",
            "message_hex": b"hello bqrp".hex(),
            "digest": tagged_hash("BQRP/test-vector/v1", b"hello bqrp").hex(),
        },
        "commitment": {
            "chain_id": commitment.chain_id,
            "txid_display": outpoint.txid,
            "txid_internal_hex": outpoint.txid_internal_bytes.hex(),
            "vout": outpoint.vout,
            "amount_sats": outpoint.amount_sats,
            "pq_destination_descriptor_hash": commitment.pq_destination_descriptor_hash,
            "control_proof_hex": TEST_CONTROL_PROOF.hex(),
            "control_proof_hash": commitment.control_proof_hash,
            "control_message_hex": commitment.control_message_hex,
            "expiry_height": commitment.expiry_height,
            "salt_hex": commitment.salt.hex(),
            "serialized_preimage_hex": commitment.serialize().hex(),
            "commitment_id": commitment.commitment_id,
        },
        "merkle": {
            "commitment_ids": list(tree.commitment_ids),
            "leaf_count": tree.leaf_count,
            "root": tree.root,
            "proof_for_leaf_index": proof.leaf_index,
            "proof_steps": [
                {"sibling_hash": step.sibling_hash, "side": step.side}
                for step in proof.steps
            ],
        },
        "claim_nullifier": {
            "chain_id": BITCOIN_GENESIS_HASH,
            "snapshot_root": TEST_SNAPSHOT_ROOT,
            "activation_id": TEST_ACTIVATION_ID,
            "txid_display": outpoint.txid,
            "vout": outpoint.vout,
            "nullifier": claim_nullifier(
                BITCOIN_GENESIS_HASH,
                TEST_SNAPSHOT_ROOT,
                TEST_ACTIVATION_ID,
                outpoint,
            ),
        },
    }
