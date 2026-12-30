"""Historical v1 Merkle batching for commitment identifiers.

Batching is not part of the v2 narrow core (direct anchors only); this
module is preserved for v1 regression and future batch research.

Leaves and internal nodes use different domain tags. When a level has an odd
number of nodes, the final node is duplicated, as in Bitcoin's Merkle tree.
To avoid the ambiguity that duplication can create, the published root also
binds the exact leaf count. Inclusion proofs therefore carry ``leaf_count``
and verification checks it as part of the root calculation.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .errors import ValidationError
from .hashing import encode_u64, length_prefixed, tagged_hash
from .types import validate_hash_hex

LEAF_TAG = "BQRP/merkle-leaf/v1"
NODE_TAG = "BQRP/merkle-node/v1"
ROOT_TAG = "BQRP/merkle-root/v1"

Side = Literal["left", "right"]


def leaf_hash(commitment_id: str) -> bytes:
    """Hash a commitment identifier as a domain-separated Merkle leaf."""

    normalized = validate_hash_hex(commitment_id, "commitment_id")
    return tagged_hash(LEAF_TAG, length_prefixed(bytes.fromhex(normalized)))


def node_hash(left: bytes, right: bytes) -> bytes:
    """Hash two child nodes under the internal-node domain."""

    if len(left) != 32 or len(right) != 32:
        raise ValidationError("Merkle child hashes must be 32 bytes")
    return tagged_hash(
        NODE_TAG,
        length_prefixed(left) + length_prefixed(right),
    )


def _bind_root(tree_root: bytes, leaf_count: int) -> bytes:
    return tagged_hash(
        ROOT_TAG,
        length_prefixed(encode_u64(leaf_count)) + length_prefixed(tree_root),
    )


@dataclass(frozen=True, slots=True)
class MerkleProofStep:
    """One sibling hash and the side on which it appears."""

    sibling_hash: str
    side: Side

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "sibling_hash", validate_hash_hex(self.sibling_hash, "sibling_hash")
        )
        if self.side not in ("left", "right"):
            raise ValidationError("proof step side must be 'left' or 'right'")


@dataclass(frozen=True, slots=True)
class MerkleProof:
    """An inclusion proof for one commitment identifier."""

    leaf_index: int
    leaf_count: int
    steps: tuple[MerkleProofStep, ...]

    def __post_init__(self) -> None:
        if isinstance(self.leaf_count, bool) or not isinstance(self.leaf_count, int):
            raise ValidationError("leaf_count must be an integer")
        if isinstance(self.leaf_index, bool) or not isinstance(self.leaf_index, int):
            raise ValidationError("leaf_index must be an integer")
        if self.leaf_count <= 0:
            raise ValidationError("leaf_count must be positive")
        if not 0 <= self.leaf_index < self.leaf_count:
            raise ValidationError("leaf_index must be within the leaf count")
        object.__setattr__(self, "steps", tuple(self.steps))


class MerkleTree:
    """An immutable Merkle tree over commitment identifiers."""

    def __init__(self, commitment_ids: list[str] | tuple[str, ...]) -> None:
        if not commitment_ids:
            raise ValidationError("a Merkle tree requires at least one leaf")
        self._commitment_ids = tuple(
            validate_hash_hex(item, "commitment_id") for item in commitment_ids
        )
        levels: list[tuple[bytes, ...]] = [
            tuple(leaf_hash(item) for item in self._commitment_ids)
        ]
        while len(levels[-1]) > 1:
            current = levels[-1]
            parents: list[bytes] = []
            for index in range(0, len(current), 2):
                left = current[index]
                # Odd final node: duplicate it. The leaf count bound into
                # the published root prevents treating this as a real leaf.
                right = current[index + 1] if index + 1 < len(current) else left
                parents.append(node_hash(left, right))
            levels.append(tuple(parents))
        self._levels = tuple(levels)

    @property
    def commitment_ids(self) -> tuple[str, ...]:
        return self._commitment_ids

    @property
    def leaf_count(self) -> int:
        return len(self._commitment_ids)

    @property
    def root(self) -> str:
        """Return the leaf-count-bound Merkle root as hex."""

        return _bind_root(self._levels[-1][0], self.leaf_count).hex()

    def proof(self, leaf_index: int) -> MerkleProof:
        """Generate an inclusion proof for ``leaf_index``."""

        if isinstance(leaf_index, bool) or not isinstance(leaf_index, int):
            raise ValidationError("leaf_index must be an integer")
        if not 0 <= leaf_index < self.leaf_count:
            raise ValidationError("leaf_index is out of range")

        steps: list[MerkleProofStep] = []
        index = leaf_index
        for level in self._levels[:-1]:
            if index % 2 == 0:
                sibling_index = index + 1 if index + 1 < len(level) else index
                side: Side = "right"
            else:
                sibling_index = index - 1
                side = "left"
            steps.append(
                MerkleProofStep(
                    sibling_hash=level[sibling_index].hex(),
                    side=side,
                )
            )
            index //= 2
        return MerkleProof(
            leaf_index=leaf_index,
            leaf_count=self.leaf_count,
            steps=tuple(steps),
        )


def verify_merkle_proof(
    commitment_id: str,
    proof: MerkleProof,
    expected_root: str,
) -> bool:
    """Verify an inclusion proof against a leaf-count-bound root."""

    try:
        normalized_root = validate_hash_hex(expected_root, "merkle_root")
        current = leaf_hash(commitment_id)
    except ValidationError:
        return False
    if not isinstance(proof, MerkleProof):
        return False

    # The number of levels is determined by leaf_count under duplicate-last
    # handling. Reject truncated or padded proofs rather than accepting a
    # root computed for a different tree shape.
    expected_steps = 0
    width = proof.leaf_count
    while width > 1:
        expected_steps += 1
        width = (width + 1) // 2
    if len(proof.steps) != expected_steps:
        return False

    index = proof.leaf_index
    width = proof.leaf_count
    for step in proof.steps:
        expected_side: Side = "right" if index % 2 == 0 else "left"
        if step.side != expected_side:
            return False
        sibling = bytes.fromhex(step.sibling_hash)
        if step.side == "left":
            current = node_hash(sibling, current)
        else:
            current = node_hash(current, sibling)
        index //= 2
        width = (width + 1) // 2

    return _bind_root(current, proof.leaf_count).hex() == normalized_root
