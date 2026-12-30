"""Read-only Bitcoin Core JSON-RPC client and archive cross-check.

Non-normative toy prototype: this module talks to a *local* Bitcoin Core
node over JSON-RPC using only the standard library, and compares a BQRP
snapshot archive against the node's reported chain state. It performs no
writes, holds no wallet, and must never be pointed at mainnet funds.

Important limits, stated plainly:

- A count/amount match against ``gettxoutsetinfo`` is **not** proof that
  the archive contains the same UTXO set as the node. Different sets can
  share a count and a total.
- Core's MuHash UTXO-set commitment is a different construction from
  BQRP's Merkle ``coin_root``; the two values are not comparable and this
  module does not compare them.
- The node must be trusted to have validated consensus rules itself.
  Cross-checking detects archive/node disagreement, not node dishonesty.
"""

from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Protocol

from .archive import SnapshotArchive, validate_archive
from .errors import BQRPError, ValidationError

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8332
_SATS_PER_BTC = Decimal(100_000_000)


class CoreRPCError(BQRPError):
    """Raised when the Core RPC endpoint cannot be reached or errors."""


class CoreRPC(Protocol):
    """Structural type for anything that can answer Core RPC calls."""

    def call(self, method: str, *params: Any) -> Any:
        """Invoke one JSON-RPC method and return its ``result``."""
        ...


class BitcoinCoreRPC:
    """Minimal read-only JSON-RPC client for a local Bitcoin Core node.

    Credentials come from constructor arguments or the
    ``BQRP_CORE_RPC_USER`` / ``BQRP_CORE_RPC_PASSWORD`` environment
    variables. Cookie-file authentication is intentionally not supported
    by this toy; use ``rpcuser``/``rpcpassword`` on a local node, or pass
    a mock implementing :class:`CoreRPC` in tests.
    """

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
        user: str | None = None,
        password: str | None = None,
        timeout_seconds: float = 30.0,
    ) -> None:
        if not isinstance(host, str) or not host:
            raise ValidationError("host must be a non-empty string")
        if isinstance(port, bool) or not isinstance(port, int) or not 0 < port < 65536:
            raise ValidationError("port must be an integer between 1 and 65535")
        self._url = f"http://{host}:{port}/"
        self._user = user if user is not None else os.environ.get("BQRP_CORE_RPC_USER")
        self._password = (
            password
            if password is not None
            else os.environ.get("BQRP_CORE_RPC_PASSWORD")
        )
        self._timeout = timeout_seconds
        self._request_id = 0

    def call(self, method: str, *params: Any) -> Any:
        """Invoke one JSON-RPC method and return its ``result`` value."""

        self._request_id += 1
        payload = json.dumps(
            {
                "jsonrpc": "1.0",
                "id": f"bqrp-{self._request_id}",
                "method": method,
                "params": list(params),
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            self._url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        if self._user is not None:
            credentials = f"{self._user}:{self._password or ''}".encode()
            token = base64.b64encode(credentials).decode("ascii")
            request.add_header("Authorization", f"Basic {token}")
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise CoreRPCError(f"Core RPC call {method!r} failed: {exc}") from exc
        if not isinstance(body, dict):
            raise CoreRPCError(f"Core RPC call {method!r} returned a non-object")
        if body.get("error") is not None:
            raise CoreRPCError(f"Core RPC call {method!r} errored: {body['error']}")
        return body.get("result")

    def getblockchaininfo(self) -> dict[str, Any]:
        """Return ``getblockchaininfo`` (chain, blocks, bestblockhash, ...)."""

        return _as_dict(self.call("getblockchaininfo"), "getblockchaininfo")

    def getblockhash(self, height: int) -> str:
        """Return the display-order block hash at ``height``."""

        result = self.call("getblockhash", height)
        if not isinstance(result, str):
            raise CoreRPCError("getblockhash returned a non-string result")
        return result.lower()

    def getblock(self, block_hash: str, verbosity: int = 1) -> dict[str, Any]:
        """Return ``getblock`` for ``block_hash`` at the given verbosity."""

        return _as_dict(self.call("getblock", block_hash, verbosity), "getblock")

    def gettxoutsetinfo(self) -> dict[str, Any]:
        """Return ``gettxoutsetinfo`` (height, bestblock, txouts, total_amount).

        Note this scans the UTXO set and can be slow on a mainnet node.
        """

        return _as_dict(self.call("gettxoutsetinfo"), "gettxoutsetinfo")


def _as_dict(value: Any, method: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise CoreRPCError(f"Core RPC call {method!r} returned a non-object result")
    return value


def _btc_to_sats(value: Any) -> int:
    """Convert a Core BTC amount (JSON number) to exact integer satoshis."""

    try:
        sats = Decimal(str(value)) * _SATS_PER_BTC
    except InvalidOperation as exc:
        raise CoreRPCError(f"unparseable BTC amount from Core: {value!r}") from exc
    if sats != sats.to_integral_value():
        raise CoreRPCError(f"BTC amount is not a whole number of satoshis: {value!r}")
    return int(sats)


@dataclass(frozen=True, slots=True)
class CrossCheckResult:
    """Outcome of comparing an archive against a Core node's reports.

    ``matches`` lists the fields that agreed; ``mismatches`` maps each
    disagreeing field to ``(archive_value, node_value)``. ``ok`` is True
    only when the archive is internally valid and every compared field
    matched. Even then, see the module docstring: this is agreement with
    one node's summary statistics, not proof of UTXO-set equality.
    """

    archive_valid: bool
    matches: tuple[str, ...]
    mismatches: dict[str, tuple[Any, Any]]

    @property
    def ok(self) -> bool:
        return self.archive_valid and not self.mismatches


def cross_check_archive(archive: SnapshotArchive, rpc: CoreRPC) -> CrossCheckResult:
    """Compare ``archive`` with a Core node's height, hash, count, and total.

    The node is asked for the block hash at the archive height and for
    ``gettxoutsetinfo``. If the node's UTXO-set height differs from the
    archive height, count/total comparisons are reported as mismatches
    rather than silently compared across heights.
    """

    if not isinstance(archive, SnapshotArchive):
        raise ValidationError("archive must be a SnapshotArchive")
    matches: list[str] = []
    mismatches: dict[str, tuple[Any, Any]] = {}

    def compare(field: str, archive_value: Any, node_value: Any) -> None:
        if archive_value == node_value:
            matches.append(field)
        else:
            mismatches[field] = (archive_value, node_value)

    node_block_hash = rpc.call("getblockhash", archive.height)
    if isinstance(node_block_hash, str):
        node_block_hash = node_block_hash.lower()
    compare("block_hash", archive.block_hash, node_block_hash)

    info = _as_dict(rpc.call("gettxoutsetinfo"), "gettxoutsetinfo")
    compare("height", archive.height, info.get("height"))
    compare("bestblock", archive.block_hash, _lower_or_none(info.get("bestblock")))
    compare("coin_count", archive.coin_count, info.get("txouts"))
    node_total = info.get("total_amount")
    compare(
        "total_sats",
        archive.total_sats,
        _btc_to_sats(node_total) if node_total is not None else None,
    )

    return CrossCheckResult(
        archive_valid=validate_archive(archive),
        matches=tuple(matches),
        mismatches=mismatches,
    )


def _lower_or_none(value: Any) -> Any:
    return value.lower() if isinstance(value, str) else value
