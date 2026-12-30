"""Historical v1 snapshot claim ledger and nullifier derivation.

This is not the v2 state machine (see ``hardened.py``): its ``FROZEN``
toy state is a v1 bookkeeping fixture, whereas v2 T5 is dormant —
legacy spend frozen, a later qualifying proof may claim, never
reallocated.

Non-normative toy prototype: the ledger is an in-memory state-machine
model. It deliberately does not verify zero-knowledge proofs, BIP-322 or
other legacy signatures, or custodian attestations; callers represent a
verified proof by its type and by the destination descriptor hash bound
inside that proof. In other words, the prototype *approves a claim on the
basis of a proof-type enum alone*, with no cryptographic verification and
no challenge-window state. Its tests therefore exercise bookkeeping
(nullifiers, double-claim rejection, payout arithmetic) and **do not
prove protocol security**. Production consensus code would need to verify
the actual proof, and run the claim challenge window, before applying
this transition.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from .errors import (
    ClaimError,
    DoubleClaimError,
    FrozenUTXOError,
    UnknownUTXOError,
    ValidationError,
)
from .hashing import encode_u32, length_prefixed, tagged_hash
from .types import OutPoint, validate_hash_hex

NULLIFIER_TAG = "BQRP/claim-nullifier/v1"


def claim_nullifier(
    chain_id: str,
    snapshot_root: str,
    activation_id: str,
    outpoint: OutPoint,
) -> str:
    """Derive the unique nullifier for one snapshot claim.

    The nullifier binds the chain, the snapshot root, and the activation
    identifier (for example the activation block hash) in addition to the
    outpoint, so the same UTXO claimed under a different snapshot or a
    different activation produces a different nullifier and claims cannot
    be replayed across emergency activations. ``snapshot_root`` and
    ``activation_id`` are 32-byte hashes in hex.

    The amount is intentionally excluded: identity is the outpoint itself,
    and including value would allow inconsistent amount claims to produce
    different nullifiers for the same UTXO.
    """

    normalized_chain = validate_hash_hex(chain_id, "chain_id")
    normalized_snapshot = validate_hash_hex(snapshot_root, "snapshot_root")
    normalized_activation = validate_hash_hex(activation_id, "activation_id")
    if not isinstance(outpoint, OutPoint):
        raise ValidationError("outpoint must be an OutPoint")
    preimage = b"".join(
        (
            length_prefixed(bytes.fromhex(normalized_chain)[::-1]),
            length_prefixed(bytes.fromhex(normalized_snapshot)),
            length_prefixed(bytes.fromhex(normalized_activation)),
            length_prefixed(outpoint.txid_internal_bytes),
            length_prefixed(encode_u32(outpoint.vout)),
        )
    )
    return tagged_hash(NULLIFIER_TAG, preimage).hex()


class ProofType(StrEnum):
    """Claim proof categories in descending strength order."""

    PRECOMMITMENT = "precommitment"
    ZK_SEED = "zk_seed"
    COMMIT_REVEAL = "commit_reveal"
    CUSTODIAN = "custodian"
    NONE = "none"


class UTXOState(StrEnum):
    AVAILABLE = "available"
    CLAIMED = "claimed"
    FROZEN = "frozen"


@dataclass(frozen=True, slots=True)
class SnapshotUTXO:
    """A UTXO in the emergency snapshot."""

    outpoint: OutPoint
    state: UTXOState = UTXOState.AVAILABLE
    freeze_reason: str | None = None


@dataclass(frozen=True, slots=True)
class Claim:
    """An accepted claim and its value-preserving payout calculation."""

    chain_id: str
    snapshot_root: str
    activation_id: str
    outpoint: OutPoint
    destination_descriptor_hash: str
    proof_type: ProofType
    nullifier: str
    fee_sats: int
    payout_sats: int
    proof_reference: str | None = None


@dataclass(slots=True)
class _LedgerEntry:
    outpoint: OutPoint
    state: UTXOState = UTXOState.AVAILABLE
    freeze_reason: str | None = None
    claim: Claim | None = None


@dataclass(slots=True)
class SnapshotLedger:
    """Deterministic in-memory model of claims for one snapshot activation.

    A ledger is scoped to exactly one ``snapshot_root`` and one
    ``activation_id``; nullifiers derived here are therefore bound to that
    snapshot and activation and cannot collide with another activation's.
    """

    chain_id: str
    snapshot_root: str
    activation_id: str
    _entries: dict[tuple[str, int], _LedgerEntry] = field(default_factory=dict)
    _nullifiers: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        self.chain_id = validate_hash_hex(self.chain_id, "chain_id")
        self.snapshot_root = validate_hash_hex(self.snapshot_root, "snapshot_root")
        self.activation_id = validate_hash_hex(self.activation_id, "activation_id")

    def register_snapshot(self, outpoints: list[OutPoint] | tuple[OutPoint, ...]) -> None:
        """Register snapshot UTXOs, rejecting duplicates atomically."""

        staged: dict[tuple[str, int], _LedgerEntry] = {}
        for outpoint in outpoints:
            if not isinstance(outpoint, OutPoint):
                raise ValidationError("snapshot entries must be OutPoint values")
            if outpoint.key in self._entries or outpoint.key in staged:
                raise ValidationError(f"duplicate snapshot outpoint: {outpoint.key}")
            staged[outpoint.key] = _LedgerEntry(outpoint=outpoint)
        self._entries.update(staged)

    def get(self, outpoint: OutPoint) -> SnapshotUTXO:
        """Return a public snapshot view for ``outpoint``."""

        entry = self._entry_for(outpoint)
        return SnapshotUTXO(
            outpoint=entry.outpoint,
            state=entry.state,
            freeze_reason=entry.freeze_reason,
        )

    def freeze_unprovable(self, outpoint: OutPoint, reason: str) -> SnapshotUTXO:
        """Freeze an available UTXO that has no acceptable ownership proof.

        Frozen coins remain accounted for; they are neither claimed nor
        reallocated. Freezing an already claimed UTXO is invalid.
        """

        if not isinstance(reason, str) or not reason.strip():
            raise ValidationError("freeze reason must be a non-empty string")
        entry = self._entry_for(outpoint)
        if entry.state is UTXOState.CLAIMED:
            raise ClaimError("a claimed UTXO cannot be frozen")
        if entry.state is UTXOState.FROZEN:
            raise FrozenUTXOError("UTXO is already frozen")
        entry.state = UTXOState.FROZEN
        entry.freeze_reason = reason.strip()
        return self.get(outpoint)

    def submit_claim(
        self,
        *,
        outpoint: OutPoint,
        destination_descriptor_hash: str,
        proof_bound_destination_descriptor_hash: str,
        proof_type: ProofType,
        fee_sats: int = 0,
        proof_reference: str | None = None,
    ) -> Claim:
        """Accept a claim if state, destination binding, and fee are valid.

        ``proof_bound_destination_descriptor_hash`` represents the destination
        cryptographically bound inside the verified proof. It must exactly
        match the requested destination, so a miner, relayer, or fee payer
        cannot redirect the payout. The payout is snapshot amount minus the
        explicit fee; no value is created or silently retained.
        """

        entry = self._entry_for(outpoint)
        if entry.outpoint.amount_sats != outpoint.amount_sats:
            raise ClaimError("claim amount does not match the snapshot amount")
        if entry.state is UTXOState.CLAIMED:
            raise DoubleClaimError("UTXO has already been claimed")
        if entry.state is UTXOState.FROZEN:
            raise FrozenUTXOError("UTXO is frozen as unprovable")
        if not isinstance(proof_type, ProofType):
            raise ValidationError("proof_type must be a ProofType")
        if proof_type is ProofType.NONE:
            raise ClaimError("an ownership proof is required; freeze unprovable UTXOs")

        destination = validate_hash_hex(
            destination_descriptor_hash, "destination_descriptor_hash"
        )
        bound_destination = validate_hash_hex(
            proof_bound_destination_descriptor_hash,
            "proof_bound_destination_descriptor_hash",
        )
        if destination != bound_destination:
            raise ClaimError("destination does not match the proof-bound destination")
        if isinstance(fee_sats, bool) or not isinstance(fee_sats, int):
            raise ValidationError("fee_sats must be an integer")
        if fee_sats < 0 or fee_sats >= entry.outpoint.amount_sats:
            raise ClaimError("fee_sats must be non-negative and less than the UTXO amount")
        if proof_reference is not None and (
            not isinstance(proof_reference, str) or not proof_reference.strip()
        ):
            raise ValidationError("proof_reference must be non-empty when supplied")

        nullifier = claim_nullifier(
            self.chain_id, self.snapshot_root, self.activation_id, entry.outpoint
        )
        if nullifier in self._nullifiers:
            raise DoubleClaimError("claim nullifier has already been used")

        claim = Claim(
            chain_id=self.chain_id,
            snapshot_root=self.snapshot_root,
            activation_id=self.activation_id,
            outpoint=entry.outpoint,
            destination_descriptor_hash=destination,
            proof_type=proof_type,
            nullifier=nullifier,
            fee_sats=fee_sats,
            payout_sats=entry.outpoint.amount_sats - fee_sats,
            proof_reference=proof_reference.strip() if proof_reference else None,
        )
        entry.state = UTXOState.CLAIMED
        entry.claim = claim
        self._nullifiers.add(nullifier)
        return claim

    @property
    def claims(self) -> tuple[Claim, ...]:
        """Return accepted claims in deterministic outpoint order."""

        accepted = [entry.claim for entry in self._entries.values() if entry.claim]
        return tuple(
            sorted(
                (claim for claim in accepted if claim is not None),
                key=lambda claim: claim.outpoint.key,
            )
        )

    @property
    def total_snapshot_sats(self) -> int:
        return sum(entry.outpoint.amount_sats for entry in self._entries.values())

    @property
    def total_claimed_payout_sats(self) -> int:
        return sum(claim.payout_sats for claim in self.claims)

    @property
    def total_fees_sats(self) -> int:
        return sum(claim.fee_sats for claim in self.claims)

    @property
    def total_frozen_sats(self) -> int:
        return sum(
            entry.outpoint.amount_sats
            for entry in self._entries.values()
            if entry.state is UTXOState.FROZEN
        )

    def _entry_for(self, outpoint: OutPoint) -> _LedgerEntry:
        if not isinstance(outpoint, OutPoint):
            raise ValidationError("outpoint must be an OutPoint")
        try:
            return self._entries[outpoint.key]
        except KeyError as exc:
            raise UnknownUTXOError("outpoint is not in the snapshot") from exc
