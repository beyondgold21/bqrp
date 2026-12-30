"""BQRP: Bitcoin Quantum Recovery Protocol research prototype.

Non-normative toy model for public review: this package models protocol
data structures and state transitions only. It is not production wallet
software, not Bitcoin consensus code, does not verify BIP-322 or other
signatures/proofs, and must not be used to custody or move real funds.
"""

from .archive import ArchiveCoin, SnapshotArchive, build_archive, validate_archive
from .claims import Claim, ProofType, SnapshotLedger, SnapshotUTXO, UTXOState, claim_nullifier
from .commitment import (
    Commitment,
    build_control_message,
    control_proof_hash,
    create_commitment,
    create_commitment_with_control_proof,
    destination_descriptor_hash,
    verify_commitment,
    verify_opening,
)
from .core_rpc import BitcoinCoreRPC, CoreRPCError, CrossCheckResult, cross_check_archive
from .continuity import (
    InputRef,
    ReplayDecision,
    ReplayReport,
    Transaction,
    TransactionClass,
    TransactionDecision,
    classify_transaction,
    replay_transactions,
)
from .hashing import domain_hash, tagged_hash
from .merkle import MerkleProof, MerkleTree, verify_merkle_proof
from .registry import (
    ChallengeResult,
    IneligibilityReason,
    RecordEvaluation,
    RegistryRecord,
    SelectionResult,
    claim_finalization_height,
    evaluate_record,
    is_within_challenge_window,
    resolve_claim_challenge,
    select_commitment,
)
from .types import OutPoint

__version__ = "0.1.0"

__all__ = [
    "ArchiveCoin",
    "BitcoinCoreRPC",
    "CoreRPCError",
    "CrossCheckResult",
    "SnapshotArchive",
    "ChallengeResult",
    "Claim",
    "Commitment",
    "IneligibilityReason",
    "InputRef",
    "MerkleProof",
    "MerkleTree",
    "OutPoint",
    "ProofType",
    "RecordEvaluation",
    "RegistryRecord",
    "ReplayDecision",
    "ReplayReport",
    "SelectionResult",
    "SnapshotLedger",
    "SnapshotUTXO",
    "Transaction",
    "TransactionClass",
    "TransactionDecision",
    "UTXOState",
    "__version__",
    "build_archive",
    "build_control_message",
    "claim_finalization_height",
    "claim_nullifier",
    "cross_check_archive",
    "classify_transaction",
    "control_proof_hash",
    "create_commitment",
    "create_commitment_with_control_proof",
    "destination_descriptor_hash",
    "domain_hash",
    "evaluate_record",
    "is_within_challenge_window",
    "replay_transactions",
    "resolve_claim_challenge",
    "select_commitment",
    "tagged_hash",
    "validate_archive",
    "verify_commitment",
    "verify_merkle_proof",
    "verify_opening",
]
