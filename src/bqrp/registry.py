"""Commitment registry eligibility, selection, and challenge windows.

Non-normative toy prototype: eligibility here models the *result* of
external control-proof verification (``control_proof_valid``). This module
does not verify BIP-322 or script proofs itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .commitment import Commitment
from .errors import ValidationError
from .types import OutPoint, validate_hash_hex, validate_height

DEFAULT_MATURITY_BLOCKS = 4_320  # Approximately 30 days at 10 minutes/block.
DEFAULT_CHALLENGE_BLOCKS = 2_016  # Approximately 14 days at 10 minutes/block.


class IneligibilityReason(StrEnum):
    """Reasons a registry record cannot be selected."""

    WRONG_CHAIN = "wrong_chain"
    WRONG_OUTPOINT = "wrong_outpoint"
    INVALID_CONTROL_PROOF = "invalid_control_proof"
    MISSING_ANCHOR_LOCATION = "missing_anchor_location"
    ANCHORED_AFTER_CUTOFF = "anchored_after_cutoff"
    NOT_MATURE_BEFORE_CUTOFF = "not_mature_before_cutoff"
    IMMATURE = "immature"
    EXPIRED = "expired"
    SUBMITTED_AFTER_CHALLENGE_WINDOW = "submitted_after_challenge_window"


@dataclass(frozen=True, slots=True)
class RegistryRecord:
    """A commitment opening plus its public anchoring metadata.

    ``control_proof_valid`` records whether an external verifier accepted
    the control proof whose hash is bound in the commitment. It defaults
    to ``False`` (fail closed): a record anchored by a griefer who never
    controlled the UTXO is ineligible even if it is the earliest anchor.

    ``submitted_height`` is when the record was presented for a claim or
    challenge; it defaults to ``anchored_height`` when not supplied.
    """

    commitment: Commitment
    anchored_height: int
    control_proof_valid: bool = False
    anchor_txid: str | None = None
    submitted_height: int | None = None
    anchor_position: int = 0
    leaf_index: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.commitment, Commitment):
            raise ValidationError("commitment must be a Commitment")
        validate_height(self.anchored_height, "anchored_height")
        if not isinstance(self.control_proof_valid, bool):
            raise ValidationError("control_proof_valid must be a bool")
        if self.anchor_txid is not None:
            object.__setattr__(
                self, "anchor_txid", validate_hash_hex(self.anchor_txid, "anchor_txid")
            )
        for name in ("anchor_position", "leaf_index"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value < 2**32:
                raise ValidationError(f"{name} must be a u32")
        if self.submitted_height is not None:
            validate_height(self.submitted_height, "submitted_height")

    @property
    def commitment_id(self) -> str:
        return self.commitment.commitment_id

    @property
    def effective_submitted_height(self) -> int:
        """Return the presentation height used by challenge-window rules."""

        return self.anchored_height if self.submitted_height is None else self.submitted_height

    def maturity_height(self, maturity_blocks: int = DEFAULT_MATURITY_BLOCKS) -> int:
        """Return the first height at which the commitment is mature."""

        _validate_block_count(maturity_blocks, "maturity_blocks")
        return self.anchored_height + maturity_blocks


@dataclass(frozen=True, slots=True)
class RecordEvaluation:
    """Eligibility evaluation for one registry record."""

    record: RegistryRecord
    eligible: bool
    reasons: tuple[IneligibilityReason, ...]


@dataclass(frozen=True, slots=True)
class SelectionResult:
    """The winning record, if any, plus evaluations for every candidate."""

    selected: RegistryRecord | None
    evaluations: tuple[RecordEvaluation, ...]

    @property
    def found(self) -> bool:
        return self.selected is not None


@dataclass(frozen=True, slots=True)
class ChallengeResult:
    """Outcome of resolving a claim against its challenge window."""

    selected: RegistryRecord | None
    evaluations: tuple[RecordEvaluation, ...]
    claim_height: int
    finalization_height: int

    @property
    def found(self) -> bool:
        return self.selected is not None


def _validate_block_count(value: int, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{field_name} must be an integer")
    if value < 0:
        raise ValidationError(f"{field_name} must be non-negative")
    return value


def evaluate_record(
    record: RegistryRecord,
    *,
    chain_id: str,
    outpoint: OutPoint,
    evaluation_height: int,
    cutoff_height: int,
    maturity_blocks: int = DEFAULT_MATURITY_BLOCKS,
) -> RecordEvaluation:
    """Evaluate one record at a specified claim/evaluation height.

    A record is eligible only when *all* of the following hold:

    - it matches the chain and exact outpoint (including amount);
    - its bound control proof was externally verified
      (``control_proof_valid``); an unverified or invalid proof is
      ineligible no matter how early it was anchored;
    - it was anchored no later than ``cutoff_height`` **and** matured
      before the cutoff: ``anchored_height + maturity_blocks <=
      cutoff_height``. Anchoring just before the cutoff is not enough;
      the commitment must already be buried by the cutoff so a secret
      quantum attacker cannot register targets at the last moment;
    - it is mature by ``evaluation_height``; and
    - it had not expired before the emergency cutoff: ``cutoff_height <=
      expiry_height`` (expiry is inclusive). Expiry bounds reliance, not
      claim presentation: a cutoff at or before expiry preserves the T1
      claim right with no claim deadline, so ``evaluation_height`` (when
      the claim is presented) may be arbitrarily later than expiry. Only
      expiry passing *before* any cutoff lapses the commitment.
    """

    normalized_chain = validate_hash_hex(chain_id, "chain_id")
    validate_height(evaluation_height, "evaluation_height")
    validate_height(cutoff_height, "cutoff_height")
    _validate_block_count(maturity_blocks, "maturity_blocks")
    if not isinstance(record, RegistryRecord):
        raise ValidationError("record must be a RegistryRecord")
    if not isinstance(outpoint, OutPoint):
        raise ValidationError("outpoint must be an OutPoint")

    reasons: list[IneligibilityReason] = []
    commitment = record.commitment
    if commitment.chain_id != normalized_chain:
        reasons.append(IneligibilityReason.WRONG_CHAIN)
    if commitment.outpoint != outpoint:
        reasons.append(IneligibilityReason.WRONG_OUTPOINT)
    if record.anchor_txid is None:
        reasons.append(IneligibilityReason.MISSING_ANCHOR_LOCATION)
    if not record.control_proof_valid:
        reasons.append(IneligibilityReason.INVALID_CONTROL_PROOF)
    if record.anchored_height > cutoff_height:
        reasons.append(IneligibilityReason.ANCHORED_AFTER_CUTOFF)
    if record.anchored_height + maturity_blocks > cutoff_height:
        reasons.append(IneligibilityReason.NOT_MATURE_BEFORE_CUTOFF)
    if record.anchored_height + maturity_blocks > evaluation_height:
        reasons.append(IneligibilityReason.IMMATURE)
    if cutoff_height > commitment.expiry_height:
        reasons.append(IneligibilityReason.EXPIRED)

    return RecordEvaluation(
        record=record,
        eligible=not reasons,
        reasons=tuple(reasons),
    )


def _earliest_valid(evaluations: tuple[RecordEvaluation, ...]) -> RegistryRecord | None:
    eligible = [item.record for item in evaluations if item.eligible]
    if not eligible:
        return None
    locations: dict[tuple[int, str, int, int], str] = {}
    def order(item: RegistryRecord) -> tuple[int, str, int, int]:
        if item.anchor_txid is None:
            raise ValidationError("missing anchor txid")
        return (item.anchored_height, item.anchor_txid, item.anchor_position, item.leaf_index)
    for item in eligible:
        location = order(item)
        previous = locations.setdefault(location, item.commitment_id)
        if previous != item.commitment_id:
            raise ValidationError("conflicting openings at one anchor location")
    return min(eligible, key=order)


def select_commitment(
    records: list[RegistryRecord] | tuple[RegistryRecord, ...],
    *,
    chain_id: str,
    outpoint: OutPoint,
    evaluation_height: int,
    cutoff_height: int,
    maturity_blocks: int = DEFAULT_MATURITY_BLOCKS,
) -> SelectionResult:
    """Select the earliest anchored *valid* eligible commitment.

    "Earliest valid wins": records without a verified control proof are
    skipped even when anchored first, so griefing anchors cannot block the
    legitimate owner. Later valid commitments cannot override an earlier
    valid matured one. Ties use display-order anchor txid, output position and leaf index.
    Anchor location is required even in synthetic fixtures.
    """

    evaluations = tuple(
        evaluate_record(
            record,
            chain_id=chain_id,
            outpoint=outpoint,
            evaluation_height=evaluation_height,
            cutoff_height=cutoff_height,
            maturity_blocks=maturity_blocks,
        )
        for record in records
    )
    return SelectionResult(selected=_earliest_valid(evaluations), evaluations=evaluations)


def claim_finalization_height(
    claim_height: int,
    challenge_blocks: int = DEFAULT_CHALLENGE_BLOCKS,
) -> int:
    """Return the height at which a claim finalizes if unchallenged.

    The challenge window is the half-open interval
    ``[claim_height, claim_height + challenge_blocks)``: a challenge
    presented at the finalization height itself is too late.
    """

    validate_height(claim_height, "claim_height")
    _validate_block_count(challenge_blocks, "challenge_blocks")
    return claim_height + challenge_blocks


def is_within_challenge_window(
    submitted_height: int,
    *,
    claim_height: int,
    challenge_blocks: int = DEFAULT_CHALLENGE_BLOCKS,
) -> bool:
    """Return whether a challenge presented at ``submitted_height`` counts."""

    validate_height(submitted_height, "submitted_height")
    finalization = claim_finalization_height(claim_height, challenge_blocks)
    return claim_height <= submitted_height < finalization


def resolve_claim_challenge(
    incumbent: RegistryRecord,
    challengers: list[RegistryRecord] | tuple[RegistryRecord, ...] = (),
    *,
    chain_id: str,
    outpoint: OutPoint,
    claim_height: int,
    cutoff_height: int,
    maturity_blocks: int = DEFAULT_MATURITY_BLOCKS,
    challenge_blocks: int = DEFAULT_CHALLENGE_BLOCKS,
) -> ChallengeResult:
    """Resolve a claim and any challenges presented during its window.

    The incumbent is the record backing the claim made at
    ``claim_height``. Each challenger carries the height at which it was
    presented (``submitted_height``, defaulting to its anchor height).
    Challengers presented inside the challenge window compete with the
    incumbent under the usual earliest-valid rule, so an earlier anchored
    valid commitment revealed during the window supersedes a later
    incumbent. Challengers presented at or after finalization are
    ineligible for this claim, however early they were anchored.
    """

    finalization = claim_finalization_height(claim_height, challenge_blocks)
    evaluations: list[RecordEvaluation] = []
    for index, record in enumerate((incumbent, *challengers)):
        evaluation = evaluate_record(
            record,
            chain_id=chain_id,
            outpoint=outpoint,
            evaluation_height=claim_height,
            cutoff_height=cutoff_height,
            maturity_blocks=maturity_blocks,
        )
        if index > 0 and not is_within_challenge_window(
            record.effective_submitted_height,
            claim_height=claim_height,
            challenge_blocks=challenge_blocks,
        ):
            evaluation = RecordEvaluation(
                record=record,
                eligible=False,
                reasons=(
                    *evaluation.reasons,
                    IneligibilityReason.SUBMITTED_AFTER_CHALLENGE_WINDOW,
                ),
            )
        evaluations.append(evaluation)
    frozen = tuple(evaluations)
    return ChallengeResult(
        selected=_earliest_valid(frozen),
        evaluations=frozen,
        claim_height=claim_height,
        finalization_height=finalization,
    )
