"""Domain-separated SHA-256 helpers.

This is a research prototype, not production or consensus code.

The tagged-hash construction follows BIP-340:
``SHA256(SHA256(tag) || SHA256(tag) || message)``.
"""

from __future__ import annotations

import hashlib
import struct

from .errors import ValidationError

UINT64_MAX = (1 << 64) - 1


def sha256(data: bytes) -> bytes:
    """Return the SHA-256 digest of ``data``."""

    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise ValidationError("data must be bytes-like")
    return hashlib.sha256(bytes(data)).digest()


def tagged_hash(tag: str, message: bytes) -> bytes:
    """Return a BIP-340-style tagged SHA-256 hash.

    Tags are UTF-8 encoded. BQRP tags include a protocol name, purpose, and
    version, for example ``BQRP/commitment/v1``.
    """

    if not isinstance(tag, str) or not tag:
        raise ValidationError("tag must be a non-empty string")
    if not isinstance(message, (bytes, bytearray, memoryview)):
        raise ValidationError("message must be bytes-like")
    tag_hash = sha256(tag.encode("utf-8"))
    return sha256(tag_hash + tag_hash + bytes(message))


def domain_hash(domain: str, *fields: bytes) -> bytes:
    """Hash length-prefixed fields under a BQRP domain tag."""

    return tagged_hash(domain, b"".join(length_prefixed(field) for field in fields))


def length_prefixed(data: bytes) -> bytes:
    """Encode bytes as an 8-byte big-endian length followed by the bytes."""

    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise ValidationError("data must be bytes-like")
    raw = bytes(data)
    return struct.pack(">Q", len(raw)) + raw


def encode_u32(value: int) -> bytes:
    """Encode an unsigned 32-bit integer in big-endian form."""

    _validate_uint(value, 32)
    return struct.pack(">I", value)


def encode_u64(value: int) -> bytes:
    """Encode an unsigned 64-bit integer in big-endian form."""

    _validate_uint(value, 64)
    return struct.pack(">Q", value)


def encode_text(value: str) -> bytes:
    """Length-prefix UTF-8 text for deterministic serialization."""

    if not isinstance(value, str):
        raise ValidationError("value must be a string")
    return length_prefixed(value.encode("utf-8"))


def _validate_uint(value: int, bits: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"value must be an unsigned {bits}-bit integer")
    if value < 0 or value >= (1 << bits):
        raise ValidationError(f"value must fit in an unsigned {bits}-bit integer")
