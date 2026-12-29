"""Exceptions raised by the BQRP research prototype."""

from __future__ import annotations


class BQRPError(Exception):
    """Base class for all BQRP prototype errors."""


class ValidationError(BQRPError, ValueError):
    """Raised when caller-supplied data fails validation."""


class ClaimError(BQRPError):
    """Raised when a snapshot claim cannot be accepted."""


class UnknownUTXOError(ClaimError):
    """Raised when a claim references a UTXO outside the snapshot."""


class DoubleClaimError(ClaimError):
    """Raised when a UTXO or nullifier has already been claimed."""


class FrozenUTXOError(ClaimError):
    """Raised when a claim references a frozen, unprovable UTXO."""
