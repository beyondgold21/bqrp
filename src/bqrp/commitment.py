"""Control-bound pre-commitment creation and verification.

A commitment binds one snapshot UTXO to a post-quantum destination *and* to
a proof that the registrant controlled the legacy UTXO at registration
time. Only the commitment hash needs to be anchored publicly; the salt,
opening data, and control proof remain with the owner until claim time.

Why control binding matters: without it, anyone could anchor a commitment
naming somebody else's UTXO and a destination they control, and an
"earliest commitment wins" rule would reward the griefer. The commitment
therefore includes ``control_proof_hash``, the domain-separated hash of a
BIP-322-style (or script-path) control proof over
:func:`build_control_message`.

Non-normative toy prototype: this module does **not** verify BIP-322 or any
other legacy Bitcoin signatures. It only binds the hash of a proof that an
external verifier must check; the registry models that external result with
an explicit validity flag. Nothing here is consensus code.
"""

from __future__ import annotations

import hmac
from dataclasses import dataclass

from .errors import ValidationError
from .hashing import encode_text, encode_u64, length_prefixed, tagged_hash
from .types import OutPoint, validate_hash_hex, validate_height

COMMITMENT_TAG = "BQRP/commitment/v1"
CONTROL_MESSAGE_TAG = "BQRP/control-message/v1"
CONTROL_PROOF_TAG = "BQRP/control-proof/v1"
DESTINATION_DESCRIPTOR_TAG = "BQRP/pq-destination-descriptor/v1"
COMMITMENT_VERSION = 1


def _validate_salt(salt: bytes | bytearray | memoryview | str) -> bytes:
    """Normalize a 32-byte salt supplied as bytes-like or 64-char hex."""

    if isinstance(salt, str):
        normalized = validate_hash_hex(salt, "salt")
        return bytes.fromhex(normalized)
    if not isinstance(salt, (bytes, bytearray, memoryview)):
        raise ValidationError("salt must be bytes-like or a 64-character hex string")
    raw = bytes(salt)
    if len(raw) != 32:
        raise ValidationError("salt must be exactly 32 bytes")
    return raw


def _validate_proof_bytes(proof: bytes | bytearray | memoryview, field_name: str) -> bytes:
    if not isinstance(proof, (bytes, bytearray, memoryview)):
        raise ValidationError(f"{field_name} must be bytes-like")
    raw = bytes(proof)
    if not raw:
        raise ValidationError(f"{field_name} must not be empty")
    return raw


def control_proof_hash(control_proof: bytes | bytearray | memoryview) -> str:
    """Return the domain-separated hash of a control proof, as hex.

    The proof itself (for example a BIP-322 signature bundle) is *not*
    verified here; this helper only produces the value a commitment binds
    so the proof revealed at claim time cannot be swapped afterwards.
    """

    raw = _validate_proof_bytes(control_proof, "control_proof")
    return tagged_hash(CONTROL_PROOF_TAG, length_prefixed(raw)).hex()


def destination_descriptor_hash(descriptor: bytes | bytearray | memoryview) -> str:
    """Hash an algorithm-tagged PQ destination descriptor/policy, as hex.

    The descriptor bytes are expected to carry their own algorithm
    identifier (for example ML-DSA vs SLH-DSA, single-key vs threshold
    policy), which keeps the commitment format algorithm-agile: consensus
    would recognize descriptors, not bare public keys.
    """

    raw = _validate_proof_bytes(descriptor, "pq_destination_descriptor")
    return tagged_hash(DESTINATION_DESCRIPTOR_TAG, length_prefixed(raw)).hex()


def build_control_message(
    *,
    chain_id: str,
    outpoint: OutPoint,
    pq_destination_descriptor_hash: str,
    expiry_height: int,
    salt: bytes | bytearray | memoryview | str,
) -> bytes:
    """Build the exact message a wallet's control proof must sign.

    The message binds the chain, the outpoint (including amount, repeated
    as a top-level field), the PQ destination descriptor hash, the expiry
    height, and the salt, so a proof made for one commitment cannot be
    replayed for another UTXO, destination, or expiry. ``salt`` may be raw
    32 bytes or its 64-character hex encoding; both produce identical
    messages.

    A wallet would sign these bytes with the legacy key/script controlling
    ``outpoint`` (BIP-322 message signing or an equivalent script proof).
    This prototype does not verify that signature.
    """

    normalized_chain = validate_hash_hex(chain_id, "chain_id")
    if not isinstance(outpoint, OutPoint):
        raise ValidationError("outpoint must be an OutPoint")
    descriptor_hash = validate_hash_hex(
        pq_destination_descriptor_hash, "pq_destination_descriptor_hash"
    )
    validate_height(expiry_height, "expiry_height")
    salt_bytes = _validate_salt(salt)
    fields = (
        encode_text("BQRP control message"),
        length_prefixed(encode_u64(COMMITMENT_VERSION)),
        length_prefixed(bytes.fromhex(normalized_chain)[::-1]),
        length_prefixed(outpoint.serialize()),
        length_prefixed(encode_u64(outpoint.amount_sats)),
        length_prefixed(bytes.fromhex(descriptor_hash)),
        length_prefixed(encode_u64(expiry_height)),
        length_prefixed(salt_bytes),
    )
    return b"".join(fields)


@dataclass(frozen=True, slots=True)
class Commitment:
    """Opening data for a control-bound BQRP pre-commitment.

    ``chain_id`` is the genesis-block hash in display-order hex; it prevents
    replay on another chain or fork. ``pq_destination_descriptor_hash`` is
    the 32-byte hash of an algorithm-tagged destination descriptor/policy
    (see :func:`destination_descriptor_hash`), not of a bare public key.
    ``control_proof_hash`` is the required 32-byte hash of the control
    proof over :meth:`control_message` (see :func:`control_proof_hash`).
    ``salt`` must be exactly 32 bytes.
    """

    chain_id: str
    outpoint: OutPoint
    pq_destination_descriptor_hash: str
    control_proof_hash: str
    expiry_height: int
    salt: bytes
    version: int = COMMITMENT_VERSION

    def __post_init__(self) -> None:
        object.__setattr__(self, "chain_id", validate_hash_hex(self.chain_id, "chain_id"))
        object.__setattr__(
            self,
            "pq_destination_descriptor_hash",
            validate_hash_hex(
                self.pq_destination_descriptor_hash, "pq_destination_descriptor_hash"
            ),
        )
        object.__setattr__(
            self,
            "control_proof_hash",
            validate_hash_hex(self.control_proof_hash, "control_proof_hash"),
        )
        validate_height(self.expiry_height, "expiry_height")
        if not isinstance(self.outpoint, OutPoint):
            raise ValidationError("outpoint must be an OutPoint")
        if isinstance(self.salt, str):
            raise ValidationError("salt must be bytes-like; hex is only for message building")
        object.__setattr__(self, "salt", _validate_salt(self.salt))
        if self.version != COMMITMENT_VERSION:
            raise ValidationError(f"unsupported commitment version: {self.version}")

    @property
    def amount_sats(self) -> int:
        """Return the amount bound through the outpoint."""

        return self.outpoint.amount_sats

    def control_message(self) -> bytes:
        """Return the message the bound control proof must have signed."""

        return build_control_message(
            chain_id=self.chain_id,
            outpoint=self.outpoint,
            pq_destination_descriptor_hash=self.pq_destination_descriptor_hash,
            expiry_height=self.expiry_height,
            salt=self.salt,
        )

    @property
    def control_message_hex(self) -> str:
        """Return :meth:`control_message` as lowercase hex."""

        return self.control_message().hex()

    def serialize(self) -> bytes:
        """Return the deterministic commitment preimage.

        Every field is length-prefixed. The amount is included both inside
        the serialized outpoint and as a separate top-level field, and both
        the destination descriptor hash and the control-proof hash are
        bound, so neither the destination nor the control evidence can be
        substituted after anchoring.
        """

        fields = (
            encode_text("BQRP commitment"),
            length_prefixed(encode_u64(self.version)),
            length_prefixed(bytes.fromhex(self.chain_id)[::-1]),
            length_prefixed(self.outpoint.serialize()),
            length_prefixed(encode_u64(self.outpoint.amount_sats)),
            length_prefixed(bytes.fromhex(self.pq_destination_descriptor_hash)),
            length_prefixed(bytes.fromhex(self.control_proof_hash)),
            length_prefixed(encode_u64(self.expiry_height)),
            length_prefixed(self.salt),
        )
        return b"".join(fields)

    @property
    def commitment_id(self) -> str:
        """Return the tagged-hash commitment identifier as lowercase hex."""

        return tagged_hash(COMMITMENT_TAG, self.serialize()).hex()

    def verify(self, expected_commitment_id: str) -> bool:
        """Check this opening against an anchored commitment identifier."""

        try:
            expected = validate_hash_hex(expected_commitment_id, "commitment_id")
        except ValidationError:
            return False
        return hmac.compare_digest(self.commitment_id, expected)


def create_commitment(
    *,
    chain_id: str,
    outpoint: OutPoint,
    pq_destination_descriptor_hash: str,
    control_proof_hash: str,
    expiry_height: int,
    salt: bytes,
) -> Commitment:
    """Create and validate a control-bound commitment opening."""

    return Commitment(
        chain_id=chain_id,
        outpoint=outpoint,
        pq_destination_descriptor_hash=pq_destination_descriptor_hash,
        control_proof_hash=control_proof_hash,
        expiry_height=expiry_height,
        salt=salt,
    )


def create_commitment_with_control_proof(
    *,
    chain_id: str,
    outpoint: OutPoint,
    pq_destination_descriptor_hash: str,
    control_proof: bytes | bytearray | memoryview,
    expiry_height: int,
    salt: bytes,
) -> Commitment:
    """Create a commitment, deriving ``control_proof_hash`` from proof bytes.

    The proof is hashed, not verified; callers must verify the BIP-322 or
    script proof against :func:`build_control_message` themselves.
    """

    return create_commitment(
        chain_id=chain_id,
        outpoint=outpoint,
        pq_destination_descriptor_hash=pq_destination_descriptor_hash,
        control_proof_hash=control_proof_hash(control_proof),
        expiry_height=expiry_height,
        salt=salt,
    )


def verify_commitment(commitment: Commitment, expected_commitment_id: str) -> bool:
    """Return whether ``commitment`` opens ``expected_commitment_id``."""

    if not isinstance(commitment, Commitment):
        raise ValidationError("commitment must be a Commitment")
    return commitment.verify(expected_commitment_id)


def verify_opening(
    *,
    expected_commitment_id: str,
    chain_id: str,
    outpoint: OutPoint,
    pq_destination_descriptor_hash: str,
    control_proof_hash: str,
    expiry_height: int,
    salt: bytes,
) -> bool:
    """Verify raw opening fields without exposing a partially valid object."""

    try:
        commitment = create_commitment(
            chain_id=chain_id,
            outpoint=outpoint,
            pq_destination_descriptor_hash=pq_destination_descriptor_hash,
            control_proof_hash=control_proof_hash,
            expiry_height=expiry_height,
            salt=salt,
        )
    except ValidationError:
        return False
    return commitment.verify(expected_commitment_id)
