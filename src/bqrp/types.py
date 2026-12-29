"""Core value types for the BQRP research prototype."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .errors import ValidationError
from .hashing import encode_u32, encode_u64, length_prefixed

MAX_MONEY_SATS = 21_000_000 * 100_000_000
_HEX_64 = re.compile(r"^[0-9a-fA-F]{64}$")


def validate_hash_hex(value: str, field_name: str) -> str:
    """Validate and normalize a 32-byte hash encoded as 64 hex characters."""

    if not isinstance(value, str) or _HEX_64.fullmatch(value) is None:
        raise ValidationError(f"{field_name} must be exactly 64 hexadecimal characters")
    return value.lower()


def validate_height(value: int, field_name: str) -> int:
    """Validate a non-negative block height that fits in 64 bits."""

    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{field_name} must be an integer block height")
    if value < 0 or value >= (1 << 64):
        raise ValidationError(f"{field_name} must be between 0 and 2^64 - 1")
    return value


@dataclass(frozen=True, slots=True)
class OutPoint:
    """A snapshot UTXO identified by transaction id, output index, and amount.

    ``txid`` uses Bitcoin's conventional *display* byte order: the reversed
    hex representation shown by explorers and RPC interfaces. Serialization
    converts it to Bitcoin's internal byte order by reversing the 32 bytes.
    Keeping both representations explicit avoids a common source of
    interoperability errors.
    """

    txid: str
    vout: int
    amount_sats: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "txid", validate_hash_hex(self.txid, "txid"))
        if isinstance(self.vout, bool) or not isinstance(self.vout, int):
            raise ValidationError("vout must be an integer")
        if self.vout < 0 or self.vout >= (1 << 32):
            raise ValidationError("vout must fit in an unsigned 32-bit integer")
        if isinstance(self.amount_sats, bool) or not isinstance(self.amount_sats, int):
            raise ValidationError("amount_sats must be an integer")
        if self.amount_sats <= 0 or self.amount_sats > MAX_MONEY_SATS:
            raise ValidationError("amount_sats must be positive and no greater than 21M BTC")

    @property
    def txid_display_bytes(self) -> bytes:
        """Return the 32 bytes obtained directly from the display-order hex."""

        return bytes.fromhex(self.txid)

    @property
    def txid_internal_bytes(self) -> bytes:
        """Return the txid in Bitcoin's internal (reversed) byte order."""

        return self.txid_display_bytes[::-1]

    @property
    def key(self) -> tuple[str, int]:
        """Return the amount-independent identity of this outpoint."""

        return (self.txid, self.vout)

    def serialize(self) -> bytes:
        """Serialize deterministically with explicit field lengths.

        Layout: length-prefixed internal-order txid, length-prefixed
        big-endian u32 vout, and length-prefixed big-endian u64 amount.
        """

        return b"".join(
            (
                length_prefixed(self.txid_internal_bytes),
                length_prefixed(encode_u32(self.vout)),
                length_prefixed(encode_u64(self.amount_sats)),
            )
        )
