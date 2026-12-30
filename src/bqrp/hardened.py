"""Review profile v2: synthetic state-transition model, NOT consensus code.

No cryptographic proof, chain inclusion, script, or PQ signature verifier is
provided. Only explicit synthetic verifier outcomes may enter the model.
The v1 commitment/vector bytes remain historical; v2 never accepts v1.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from .errors import ClaimError, ValidationError
from .hashing import domain_hash, encode_u32, encode_u64, sha256
from .types import MAX_MONEY_SATS, OutPoint, validate_hash_hex, validate_height

Tier = Literal["T1", "T2"]
Key = tuple[str, int]

__all__ = [
    "ActivationModel",
    "ClaimCandidate",
    "Coin",
    "DirectAnchor",
    "Key",
    "Pending",
    "ShieldV2",
    "Tier",
]


def _hash(value: str, name: str) -> bytes:
    return bytes.fromhex(validate_hash_hex(value, name))


@dataclass(frozen=True)
class ShieldV2:
    chain_id: str
    outpoint: OutPoint
    script_pubkey: bytes
    pq_destination: str
    expiry: int
    salt: bytes

    def __post_init__(self) -> None:
        _hash(self.chain_id, "chain")
        _hash(self.pq_destination, "destination")
        if not isinstance(self.outpoint, OutPoint):
            raise ValidationError("invalid outpoint")
        if not isinstance(self.script_pubkey, bytes) or not 0 < len(self.script_pubkey) <= 10_000:
            raise ValidationError("invalid script")
        if not isinstance(self.salt, bytes) or len(self.salt) != 32:
            raise ValidationError("salt must be 32 bytes")
        validate_height(self.expiry, "expiry")

    def control_message(self) -> bytes:
        # New domain and explicit script hash. v1's bytes are preserved.
        return domain_hash(
            "BQRP/control-message/v2",
            _hash(self.chain_id, "chain")[::-1],
            self.outpoint.txid_internal_bytes,
            encode_u32(self.outpoint.vout),
            encode_u64(self.outpoint.amount_sats),
            sha256(self.script_pubkey),
            _hash(self.pq_destination, "destination"),
            encode_u64(self.expiry),
            self.salt,
        )

    def commitment_id(self, proof: bytes) -> str:
        if not isinstance(proof, bytes) or not 0 < len(proof) <= 100_000:
            raise ValidationError("invalid proof bytes")
        return domain_hash(
            "BQRP/commitment/v2",
            self.control_message(),
            domain_hash("BQRP/control-proof/v2", proof),
        ).hex()


@dataclass(frozen=True)
class DirectAnchor:
    """Synthetic direct-anchor evidence. No off-chain batches in this profile."""

    opening: ShieldV2
    proof: bytes
    commitment_id: str
    height: int
    txid: str
    position: int
    verified: bool = False

    def order(self) -> tuple[int, str, int, int]:
        return (self.height, validate_hash_hex(self.txid, "anchor txid"), self.position, 0)

    def valid(self, cutoff: int, maturity: int) -> bool:
        validate_height(self.height, "anchor height")
        encode_u32(self.position)
        _hash(self.txid, "anchor txid")
        return (
            self.verified is True
            and self.height + maturity <= cutoff <= self.opening.expiry
            and self.commitment_id == self.opening.commitment_id(self.proof)
        )


@dataclass(frozen=True)
class ClaimCandidate:
    """Synthetic candidate and verifier outcome over the complete claim digest."""

    chain_id: str
    snapshot: str
    activation: str
    outpoint: OutPoint
    script_pubkey: bytes
    tier: Tier
    destination: str
    fee: int
    claim_txid: str
    position: int = 0
    verified_digest: str | None = None
    anchor: DirectAnchor | None = None

    def digest(self) -> str:
        if self.tier not in ("T1", "T2"):
            raise ClaimError("unsupported tier")
        if not isinstance(self.script_pubkey, bytes):
            raise ValidationError("invalid script")
        # Bind evidence identity, claim purpose, fee, and adopting branch.
        cid = (
            b""
            if self.anchor is None
            else domain_hash(
                "BQRP/direct-anchor-reference/v2",
                _hash(self.anchor.commitment_id, "commitment"),
                encode_u64(self.anchor.height),
                _hash(self.anchor.txid, "anchor txid")[::-1],
                encode_u32(self.anchor.position),
            )
        )
        return domain_hash(
            "BQRP/claim-context/v2",
            _hash(self.chain_id, "chain")[::-1],
            _hash(self.snapshot, "snapshot"),
            _hash(self.activation, "activation"),
            self.outpoint.serialize(),
            sha256(self.script_pubkey),
            self.tier.encode("ascii"),
            _hash(self.destination, "destination"),
            encode_u64(self.fee),
            cid,
        ).hex()


@dataclass(frozen=True)
class Coin:
    outpoint: OutPoint
    script_pubkey: bytes

    def __post_init__(self) -> None:
        if not isinstance(self.outpoint, OutPoint):
            raise ValidationError("invalid coin")
        if not isinstance(self.script_pubkey, bytes) or not 0 < len(self.script_pubkey) <= 10_000:
            raise ValidationError("invalid script")


@dataclass
class Pending:
    deadline: int
    winner: ClaimCandidate
    rank: tuple[int, int, str, int, int]
    seen: set[str] = field(default_factory=set)


@dataclass
class ActivationModel:
    """Single branch, activation-parent partition and fixed competition windows.

    The partition is an explicit fixture, NOT a classifier. No subsidy,
    post-claim spending, scripts, actual wallet signatures, or chain state.
    Ordinary toy transfers and their fees are counted alongside finalized
    recovery payouts. Reorgs require reconstructing a fresh branch model.
    """

    chain_id: str
    snapshot: str
    activation: str
    height: int
    cutoff: int
    coins: tuple[Coin, ...]
    recovery_keys: frozenset[Key]
    maturity: int = 4320
    window: int = 2016
    _normal: dict[Key, Coin] = field(init=False, repr=False)
    _recovery: dict[Key, Coin] = field(init=False, repr=False)
    _initial_keys: set[Key] = field(init=False, repr=False)
    _known: set[Key] = field(init=False, repr=False)
    _pending: dict[Key, Pending] = field(default_factory=dict, init=False, repr=False)
    _final: dict[Key, ClaimCandidate] = field(default_factory=dict, init=False, repr=False)
    _normal_fees: int = field(default=0, init=False)
    _total: int = field(init=False, repr=False)

    def __post_init__(self) -> None:
        for value in (self.chain_id, self.snapshot, self.activation):
            _hash(value, "domain")
        for name in ("height", "cutoff", "maturity", "window"):
            validate_height(getattr(self, name), name)
        if self.height == 0 or self.cutoff >= self.height or not self.window:
            raise ValidationError("cutoff must precede activation and window be positive")
        inventory = {coin.outpoint.key: coin for coin in self.coins}
        if len(inventory) != len(self.coins) or not self.recovery_keys <= inventory.keys():
            raise ValidationError("invalid activation partition")
        self._initial_keys = set(inventory)
        self._known = set(inventory)
        self._total = sum(coin.outpoint.amount_sats for coin in inventory.values())
        if self._total > MAX_MONEY_SATS:
            raise ValidationError("supply cap")
        self._recovery = {k: inventory[k] for k in self.recovery_keys}
        self._normal = {k: v for k, v in inventory.items() if k not in self.recovery_keys}
        self.check_conservation()

    def advance(self, height: int) -> None:
        validate_height(height, "height")
        if height < self.height:
            raise ClaimError("branch rewind requires replay from surviving inputs")
        self.height = height
        for key in sorted(tuple(self._pending)):
            pending = self._pending[key]
            if pending.deadline <= height:
                self._final[key] = pending.winner
                del self._pending[key]
        self.check_conservation()

    def submit(self, claim: ClaimCandidate) -> bool:
        key = claim.outpoint.key
        coin = self._recovery.get(key)
        if coin is None or key in self._final:
            raise ClaimError("not an unfinalized recovery right")
        if (claim.chain_id, claim.snapshot, claim.activation) != (
            self.chain_id,
            self.snapshot,
            self.activation,
        ):
            raise ClaimError("wrong branch context")
        if coin.outpoint != claim.outpoint or coin.script_pubkey != claim.script_pubkey:
            raise ClaimError("wrong amount or script")
        if (
            isinstance(claim.fee, bool)
            or not isinstance(claim.fee, int)
            or not 0 <= claim.fee < coin.outpoint.amount_sats
        ):
            raise ClaimError("invalid fee")
        _hash(claim.claim_txid, "claim txid")
        encode_u32(claim.position)
        digest = claim.digest()
        if claim.verified_digest != digest:
            raise ClaimError("no matching synthetic full-context verifier result")
        if claim.tier == "T1":
            a = claim.anchor
            if a is None or not a.valid(self.cutoff, self.maturity):
                raise ClaimError("no qualifying direct anchor")
            o = a.opening
            if (o.chain_id, o.outpoint, o.script_pubkey, o.pq_destination) != (
                self.chain_id,
                coin.outpoint,
                coin.script_pubkey,
                claim.destination,
            ):
                raise ClaimError("opening is not bound to claim")
            rank = (0, *a.order())
        else:
            if claim.anchor is not None:
                raise ClaimError("T2 must not carry a T1 anchor")
            rank = (1, self.height, claim.claim_txid.lower(), claim.position, 0)
        pending = self._pending.get(key)
        if pending is None:
            deadline = validate_height(self.height + self.window, "deadline")
            self._pending[key] = Pending(deadline, claim, rank, {digest})
        elif digest in pending.seen:
            return False
        else:
            if rank == pending.rank and digest != pending.winner.digest():
                raise ClaimError("ambiguous same-location claimant")
            pending.seen.add(digest)
            if rank < pending.rank:
                pending.winner, pending.rank = claim, rank
        self.check_conservation()
        return True

    def pending_deadline(self, key: Key) -> int | None:
        pending = self._pending.get(key)
        return None if pending is None else pending.deadline

    def finalized(self, key: Key) -> ClaimCandidate | None:
        return self._final.get(key)

    def spend_normal(self, inputs: tuple[Key, ...], outputs: tuple[Coin, ...]) -> int:
        if (
            not inputs
            or len(set(inputs)) != len(inputs)
            or any(k not in self._normal for k in inputs)
        ):
            raise ClaimError("missing or non-normal input")
        keys = {c.outpoint.key for c in outputs}
        if len(keys) != len(outputs) or keys & self._known:
            raise ClaimError("duplicate or reused output")
        total_in = sum(self._normal[key].outpoint.amount_sats for key in inputs)
        total_out = sum(c.outpoint.amount_sats for c in outputs)
        if total_out > total_in:
            raise ClaimError("value creation")
        for key in inputs:
            del self._normal[key]
        self._normal.update({c.outpoint.key: c for c in outputs})
        self._known.update(keys)
        fee = total_in - total_out
        self._normal_fees += fee
        self.check_conservation()
        return fee

    def check_conservation(self) -> None:
        ordinary = sum(c.outpoint.amount_sats for c in self._normal.values())
        pending_or_frozen = sum(
            c.outpoint.amount_sats for key, c in self._recovery.items() if key not in self._final
        )
        finalized_gross = sum(c.outpoint.amount_sats for c in self._final.values())
        if ordinary + self._normal_fees + pending_or_frozen + finalized_gross != self._total:
            raise AssertionError("activation partition conservation failed")
        if set(self._normal) & self.recovery_keys or set(self._pending) & set(self._final):
            raise AssertionError("mutual exclusion failed")
