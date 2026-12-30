"""UTXO snapshot archive for the BQRP research prototype.

Non-normative toy model: an archive is a deterministic, self-describing
commitment to a UTXO set at one block height. It is not a consensus data
structure, not a Bitcoin Core UTXO-set serialization, and its root is not
Core's MuHash. Anyone can recompute an archive from fabricated coins, so
an archive only means something when its ``archive_id`` is pinned from a
trusted source and cross-checked against an independently validated node
(see :mod:`bqrp.core_rpc`). Must not be used to custody or move real funds.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .claims import SnapshotLedger
from .errors import ValidationError
from .hashing import encode_u64, length_prefixed, tagged_hash
from .merkle import MerkleTree
from .types import MAX_MONEY_SATS, OutPoint, validate_hash_hex, validate_height

COIN_TAG = "BQRP/archive-coin/v1"
EMPTY_ROOT_TAG = "BQRP/archive-empty/v1"
ARCHIVE_TAG = "BQRP/archive/v1"
ARCHIVE_FORMAT = "bqrp-snapshot-archive/v1"

_HEX = re.compile(r"^(?:[0-9a-fA-F]{2})*$")
_MAX_SCRIPT_BYTES = 10_000


def _validate_script_hex(value: str) -> str:
    if not isinstance(value, str) or _HEX.fullmatch(value) is None:
        raise ValidationError("script_pubkey_hex must be even-length hexadecimal")
    if len(value) // 2 > _MAX_SCRIPT_BYTES:
        raise ValidationError("script_pubkey_hex exceeds the prototype size bound")
    return value.lower()


@dataclass(frozen=True, slots=True)
class ArchiveCoin:
    """One UTXO in a snapshot archive, with its locking script and origin.

    ``height`` is the height at which the coin was created; ``coinbase``
    records whether it came from a coinbase transaction, so maturity rules
    can be evaluated by a future consensus design. This toy records the
    metadata but does not enforce maturity or script conditions.
    """

    outpoint: OutPoint
    script_pubkey_hex: str
    coinbase: bool
    height: int

    def __post_init__(self) -> None:
        if not isinstance(self.outpoint, OutPoint):
            raise ValidationError("outpoint must be an OutPoint")
        object.__setattr__(
            self, "script_pubkey_hex", _validate_script_hex(self.script_pubkey_hex)
        )
        if not isinstance(self.coinbase, bool):
            raise ValidationError("coinbase must be a boolean")
        object.__setattr__(self, "height", validate_height(self.height, "height"))

    def serialize(self) -> bytes:
        """Serialize deterministically with explicit field lengths."""

        return b"".join(
            (
                length_prefixed(self.outpoint.serialize()),
                length_prefixed(bytes.fromhex(self.script_pubkey_hex)),
                length_prefixed(b"\x01" if self.coinbase else b"\x00"),
                length_prefixed(encode_u64(self.height)),
            )
        )

    @property
    def leaf_hash(self) -> str:
        """Return the domain-separated leaf hash of this coin, as hex."""

        return tagged_hash(COIN_TAG, self.serialize()).hex()

    def to_dict(self) -> dict[str, Any]:
        return {
            "txid": self.outpoint.txid,
            "vout": self.outpoint.vout,
            "amount_sats": self.outpoint.amount_sats,
            "script_pubkey_hex": self.script_pubkey_hex,
            "coinbase": self.coinbase,
            "height": self.height,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ArchiveCoin:
        if not isinstance(data, dict):
            raise ValidationError("archive coin must be an object")
        try:
            return cls(
                outpoint=OutPoint(
                    txid=data["txid"],
                    vout=data["vout"],
                    amount_sats=data["amount_sats"],
                ),
                script_pubkey_hex=data["script_pubkey_hex"],
                coinbase=data["coinbase"],
                height=data["height"],
            )
        except KeyError as exc:
            raise ValidationError(f"archive coin is missing field {exc}") from exc


def _canonical_coins(coins: tuple[ArchiveCoin, ...]) -> tuple[ArchiveCoin, ...]:
    """Sort coins into canonical order, rejecting duplicates and overflow.

    Input order is deliberately not significant: ``build_archive`` accepts
    coins in any order and normalizes them by ``(txid, vout)`` so two
    honest builders of the same UTXO set derive the same archive. The
    stored archive always carries the canonical order, and
    ``validate_archive`` rejects a non-canonical stored order.
    """

    seen: set[tuple[str, int]] = set()
    total = 0
    for coin in coins:
        if not isinstance(coin, ArchiveCoin):
            raise ValidationError("archive coins must be ArchiveCoin values")
        if coin.outpoint.key in seen:
            raise ValidationError(f"duplicate archive outpoint: {coin.outpoint.key}")
        seen.add(coin.outpoint.key)
        total += coin.outpoint.amount_sats
        if total > MAX_MONEY_SATS:
            raise ValidationError("archive total exceeds the 21M BTC supply cap")
    return tuple(sorted(coins, key=lambda coin: coin.outpoint.key))


def _coin_root(coins: tuple[ArchiveCoin, ...]) -> str:
    if not coins:
        return tagged_hash(EMPTY_ROOT_TAG, b"").hex()
    return MerkleTree([coin.leaf_hash for coin in coins]).root


def _archive_id(
    chain_id: str,
    height: int,
    block_hash: str,
    coin_count: int,
    total_sats: int,
    coin_root: str,
) -> str:
    preimage = b"".join(
        (
            length_prefixed(bytes.fromhex(chain_id)[::-1]),
            length_prefixed(encode_u64(height)),
            length_prefixed(bytes.fromhex(block_hash)[::-1]),
            length_prefixed(encode_u64(coin_count)),
            length_prefixed(encode_u64(total_sats)),
            length_prefixed(bytes.fromhex(coin_root)),
        )
    )
    return tagged_hash(ARCHIVE_TAG, preimage).hex()


@dataclass(frozen=True, slots=True)
class SnapshotArchive:
    """A deterministic commitment to a UTXO set at one block height.

    ``chain_id`` is the genesis block hash in display-order hex, matching
    the convention used by claims and commitments. ``coins`` is stored in
    canonical ``(txid, vout)`` order. ``coin_root`` and ``archive_id`` are
    derived values; construct archives with :func:`build_archive` rather
    than by hand.
    """

    chain_id: str
    height: int
    block_hash: str
    coins: tuple[ArchiveCoin, ...]
    coin_root: str
    archive_id: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "chain_id", validate_hash_hex(self.chain_id, "chain_id"))
        object.__setattr__(self, "height", validate_height(self.height, "height"))
        object.__setattr__(
            self, "block_hash", validate_hash_hex(self.block_hash, "block_hash")
        )
        object.__setattr__(self, "coins", tuple(self.coins))
        object.__setattr__(
            self, "coin_root", validate_hash_hex(self.coin_root, "coin_root")
        )
        object.__setattr__(
            self, "archive_id", validate_hash_hex(self.archive_id, "archive_id")
        )

    @property
    def coin_count(self) -> int:
        return len(self.coins)

    @property
    def total_sats(self) -> int:
        return sum(coin.outpoint.amount_sats for coin in self.coins)

    @property
    def snapshot_root(self) -> str:
        """Root to pass as ``SnapshotLedger``'s ``snapshot_root``.

        The archive ID already binds chain, height, block hash, coin
        count, total value, and the coin Merkle root, so claims and
        nullifiers derived under it are bound to this exact snapshot.
        """

        return self.archive_id

    def register_into_ledger(self, ledger: SnapshotLedger) -> None:
        """Register every archive coin into a matching claim ledger."""

        if not isinstance(ledger, SnapshotLedger):
            raise ValidationError("ledger must be a SnapshotLedger")
        if ledger.chain_id != self.chain_id:
            raise ValidationError("ledger chain_id does not match the archive")
        if ledger.snapshot_root != self.snapshot_root:
            raise ValidationError("ledger snapshot_root does not match the archive")
        ledger.register_snapshot([coin.outpoint for coin in self.coins])

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": ARCHIVE_FORMAT,
            "chain_id": self.chain_id,
            "height": self.height,
            "block_hash": self.block_hash,
            "coin_count": self.coin_count,
            "total_sats": self.total_sats,
            "coin_root": self.coin_root,
            "archive_id": self.archive_id,
            "coins": [coin.to_dict() for coin in self.coins],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SnapshotArchive:
        """Rebuild an archive from :meth:`to_dict` output, verifying roots."""

        if not isinstance(data, dict):
            raise ValidationError("archive must be an object")
        if data.get("format") != ARCHIVE_FORMAT:
            raise ValidationError(f"archive format must be {ARCHIVE_FORMAT!r}")
        try:
            raw_coins = data["coins"]
            if not isinstance(raw_coins, list):
                raise ValidationError("archive coins must be a list")
            archive = build_archive(
                chain_id=data["chain_id"],
                height=data["height"],
                block_hash=data["block_hash"],
                coins=[ArchiveCoin.from_dict(item) for item in raw_coins],
            )
            expected_root = validate_hash_hex(data["coin_root"], "coin_root")
            expected_id = validate_hash_hex(data["archive_id"], "archive_id")
        except KeyError as exc:
            raise ValidationError(f"archive is missing field {exc}") from exc
        if archive.coin_root != expected_root or archive.archive_id != expected_id:
            raise ValidationError("archive roots do not match the coin set")
        if data.get("coin_count") != archive.coin_count:
            raise ValidationError("archive coin_count does not match the coin set")
        if data.get("total_sats") != archive.total_sats:
            raise ValidationError("archive total_sats does not match the coin set")
        return archive


def build_archive(
    *,
    chain_id: str,
    height: int,
    block_hash: str,
    coins: list[ArchiveCoin] | tuple[ArchiveCoin, ...],
) -> SnapshotArchive:
    """Build a canonical archive from coins supplied in any order.

    Raises :class:`ValidationError` for duplicate outpoints, a total above
    the 21M BTC cap, or malformed fields. Amounts are validated by
    :class:`~bqrp.types.OutPoint` (positive, at most 21M BTC each).
    """

    normalized_chain = validate_hash_hex(chain_id, "chain_id")
    normalized_height = validate_height(height, "height")
    normalized_block = validate_hash_hex(block_hash, "block_hash")
    canonical = _canonical_coins(tuple(coins))
    root = _coin_root(canonical)
    total = sum(coin.outpoint.amount_sats for coin in canonical)
    return SnapshotArchive(
        chain_id=normalized_chain,
        height=normalized_height,
        block_hash=normalized_block,
        coins=canonical,
        coin_root=root,
        archive_id=_archive_id(
            normalized_chain,
            normalized_height,
            normalized_block,
            len(canonical),
            total,
            root,
        ),
    )


def validate_archive(archive: SnapshotArchive) -> bool:
    """Return True iff stored roots/ID recompute from the stored coins.

    This checks internal consistency only. A fabricated archive validates
    against itself; authenticity requires pinning ``archive_id`` from a
    trusted source and cross-checking against a validated node.
    """

    if not isinstance(archive, SnapshotArchive):
        return False
    try:
        canonical = _canonical_coins(archive.coins)
    except ValidationError:
        return False
    if canonical != archive.coins:
        return False
    root = _coin_root(canonical)
    if root != archive.coin_root:
        return False
    expected = _archive_id(
        archive.chain_id,
        archive.height,
        archive.block_hash,
        len(canonical),
        archive.total_sats,
        root,
    )
    return expected == archive.archive_id
