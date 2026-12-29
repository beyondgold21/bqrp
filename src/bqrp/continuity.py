"""Non-normative toy continuity-replay model.

After an emergency snapshot, BQRP does not roll back all history. The
burden of proof sits on excision: a transaction is replayed as legitimate
unless public, reproducible evidence proves it is quantum theft. Only
``PROVABLE_THEFT`` transactions are excised, together with descendants
spending their outputs. ``UNKNOWN`` and merely ``SUSPECTED_THEFT``
transactions (for example heuristic flags such as dormancy or clustering)
are replayed like legitimate ones, and their descendants replay too when
their inputs are valid. Heuristics can raise suspicion; they can never by
themselves produce a provable-theft classification.

This module models graph decisions only. It does not decide whether real
evidence proves theft, validate scripts/signatures, or implement consensus.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .errors import ValidationError
from .types import validate_hash_hex


class TransactionClass(StrEnum):
    """Evidence classification; only ``PROVABLE_THEFT`` justifies excision.

    ``SUSPECTED_THEFT`` is what heuristics produce. ``UNKNOWN`` is the
    default when no evidence either way exists. Both are replayed as
    legitimate: suspicion and ignorance are not proof.
    """

    LEGITIMATE = "legitimate"
    PROVABLE_THEFT = "provable_theft"
    SUSPECTED_THEFT = "suspected_theft"
    UNKNOWN = "unknown"


class ReplayDecision(StrEnum):
    REPLAYED = "replayed"
    EXCLUDED_THEFT = "excluded_theft"
    EXCLUDED_CONTAMINATED = "excluded_contaminated"
    EXCLUDED_MISSING_INPUT = "excluded_missing_input"


@dataclass(frozen=True, slots=True, order=True)
class InputRef:
    """A reference to one output of an earlier transaction."""

    txid: str
    vout: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "txid", validate_hash_hex(self.txid, "txid"))
        if isinstance(self.vout, bool) or not isinstance(self.vout, int) or self.vout < 0:
            raise ValidationError("vout must be a non-negative integer")


@dataclass(frozen=True, slots=True)
class Transaction:
    """A minimal transaction graph node for replay modelling."""

    txid: str
    inputs: tuple[InputRef, ...]
    output_count: int
    classification: TransactionClass
    evidence: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "txid", validate_hash_hex(self.txid, "txid"))
        object.__setattr__(self, "inputs", tuple(self.inputs))
        if any(not isinstance(item, InputRef) for item in self.inputs):
            raise ValidationError("inputs must be InputRef values")
        if len(set(self.inputs)) != len(self.inputs):
            raise ValidationError("a transaction cannot spend the same input twice")
        if (
            isinstance(self.output_count, bool)
            or not isinstance(self.output_count, int)
            or self.output_count <= 0
        ):
            raise ValidationError("output_count must be a positive integer")
        if not isinstance(self.classification, TransactionClass):
            raise ValidationError("classification must be a TransactionClass")
        if not isinstance(self.evidence, str):
            raise ValidationError("evidence must be a string")

    @property
    def outputs(self) -> tuple[InputRef, ...]:
        return tuple(InputRef(self.txid, index) for index in range(self.output_count))


@dataclass(frozen=True, slots=True)
class TransactionDecision:
    txid: str
    classification: TransactionClass
    decision: ReplayDecision
    reason: str


@dataclass(frozen=True, slots=True)
class ReplayReport:
    """Deterministic replay result in original transaction order."""

    decisions: tuple[TransactionDecision, ...]
    replayed_txids: tuple[str, ...]
    excluded_txids: tuple[str, ...]
    available_outputs: tuple[InputRef, ...]

    def decision_for(self, txid: str) -> TransactionDecision:
        normalized = validate_hash_hex(txid, "txid")
        for decision in self.decisions:
            if decision.txid == normalized:
                return decision
        raise KeyError(normalized)


def classify_transaction(
    txid: str,
    *,
    legitimate_txids: set[str] | frozenset[str] = frozenset(),
    provable_theft_txids: set[str] | frozenset[str] = frozenset(),
    suspected_theft_txids: set[str] | frozenset[str] = frozenset(),
) -> TransactionClass:
    """Classify a txid from public evidence sets.

    Only membership in ``provable_theft_txids`` — public, reproducible
    evidence meeting the provable-theft bar — yields
    ``PROVABLE_THEFT``. Heuristic flags belong in
    ``suspected_theft_txids`` and yield ``SUSPECTED_THEFT``, which still
    replays. Provable-theft evidence takes precedence over every other
    set; suspicion takes precedence over a legitimate label so reviewers
    can see the flag, without changing the replay outcome.
    """

    normalized = validate_hash_hex(txid, "txid")
    theft = {validate_hash_hex(item, "txid") for item in provable_theft_txids}
    suspected = {validate_hash_hex(item, "txid") for item in suspected_theft_txids}
    legitimate = {validate_hash_hex(item, "txid") for item in legitimate_txids}
    if normalized in theft:
        return TransactionClass.PROVABLE_THEFT
    if normalized in suspected:
        return TransactionClass.SUSPECTED_THEFT
    if normalized in legitimate:
        return TransactionClass.LEGITIMATE
    return TransactionClass.UNKNOWN


def replay_transactions(
    transactions: list[Transaction] | tuple[Transaction, ...],
    *,
    snapshot_outputs: set[InputRef] | frozenset[InputRef] = frozenset(),
) -> ReplayReport:
    """Replay non-provable-theft transactions in deterministic order.

    ``snapshot_outputs`` are outputs available before the replay window.
    Legitimate, unknown, and suspected-theft transactions all replay when
    every input is currently available: the burden of proof is on
    excision, so absence of proof means the transaction stands. Only
    provable theft is excised; its outputs are contaminated, and
    descendants spending them are excluded as contaminated. Descendants
    of unknown or suspected transactions replay normally. A transaction
    whose input was never available is excluded as missing-input rather
    than guessed at.
    """

    txs = tuple(transactions)
    if any(not isinstance(tx, Transaction) for tx in txs):
        raise ValidationError("transactions must be Transaction values")
    txids = [tx.txid for tx in txs]
    if len(set(txids)) != len(txids):
        raise ValidationError("transaction ids must be unique")

    available: set[InputRef] = set(snapshot_outputs)
    if any(not isinstance(item, InputRef) for item in available):
        raise ValidationError("snapshot_outputs must contain InputRef values")

    # Outputs created by excluded transactions are known but untrusted.
    # Tracking them separately distinguishes contamination from a genuinely
    # missing or out-of-order input.
    contaminated: set[InputRef] = set()
    decisions: list[TransactionDecision] = []
    replayed: list[str] = []
    excluded: list[str] = []

    for tx in txs:
        if tx.classification is TransactionClass.PROVABLE_THEFT:
            decision = ReplayDecision.EXCLUDED_THEFT
            reason = tx.evidence or "classified as provable theft"
            contaminated.update(tx.outputs)
        elif any(item in contaminated for item in tx.inputs):
            decision = ReplayDecision.EXCLUDED_CONTAMINATED
            reason = "spends an output created by an excluded transaction"
            contaminated.update(tx.outputs)
        elif any(item not in available for item in tx.inputs):
            decision = ReplayDecision.EXCLUDED_MISSING_INPUT
            reason = "one or more inputs are unavailable in replay order"
            contaminated.update(tx.outputs)
        else:
            decision = ReplayDecision.REPLAYED
            if tx.evidence:
                reason = tx.evidence
            elif tx.classification is TransactionClass.UNKNOWN:
                reason = "unknown transaction replayed as legitimate; excision needs proof"
            elif tx.classification is TransactionClass.SUSPECTED_THEFT:
                reason = "suspected theft replayed; heuristics are not proof"
            else:
                reason = "legitimate transaction with available inputs"
            available.difference_update(tx.inputs)
            available.update(tx.outputs)
            replayed.append(tx.txid)

        if decision is not ReplayDecision.REPLAYED:
            excluded.append(tx.txid)
        decisions.append(
            TransactionDecision(
                txid=tx.txid,
                classification=tx.classification,
                decision=decision,
                reason=reason,
            )
        )

    return ReplayReport(
        decisions=tuple(decisions),
        replayed_txids=tuple(replayed),
        excluded_txids=tuple(excluded),
        available_outputs=tuple(sorted(available)),
    )
