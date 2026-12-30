"""Isolated Bitcoin Core regtest smoke test for a BQRP Shield anchor.

Usage from the repository root:

    python3 examples/regtest_smoke.py [--keep-datadir]

What it does, entirely inside a throwaway regtest node:

1. Finds ``bitcoind`` / ``bitcoin-cli`` (``$BITCOIND`` / ``$BITCOIN_CLI``
   environment variables, else ``PATH``).
2. Starts a regtest node in a temporary data directory on a free local
   port and hard-asserts the chain is ``regtest`` before any wallet or
   transaction action. This script never touches mainnet.
3. Creates a wallet, mines 101 blocks, and anchors a 36-byte Shield-style
   OP_RETURN payload (``BQRP`` magic + 32-byte commitment hash) in a real
   regtest transaction.
4. Mines one more block, verifies the anchor transaction is confirmed in
   that block, and sanity-checks ``gettxoutsetinfo``.
5. Stops the node and deletes the temporary data directory.

If Bitcoin Core is not installed, the script prints ``SKIP`` and exits 0
so CI and casual readers are not blocked. A SKIP is not a pass: it means
the regtest path was not exercised. See docs/implementation-notes.md.

The commitment is built with the ``bqrp`` package when importable
(``src/`` is added to ``sys.path``); the control proof and destination
descriptor are fixed smoke-test placeholders, not real proofs or keys.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

REGTEST_GENESIS_HASH = (
    "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206"
)
ANCHOR_MAGIC = b"BQRP"
RPC_TIMEOUT_SECONDS = 30
NODE_START_TIMEOUT_SECONDS = 60


def find_binary(env_var: str, default_name: str) -> str | None:
    override = os.environ.get(env_var)
    if override:
        return override if Path(override).is_file() else None
    return shutil.which(default_name)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def build_anchor_payload(height: int, txid: str, vout: int, amount_sats: int) -> bytes:
    """Return the 36-byte OP_RETURN payload: magic + commitment hash."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
    try:
        from bqrp.commitment import (
            create_commitment_with_control_proof,
            destination_descriptor_hash,
        )
        from bqrp.types import OutPoint

        commitment = create_commitment_with_control_proof(
            chain_id=REGTEST_GENESIS_HASH,
            outpoint=OutPoint(txid, vout, amount_sats),
            pq_destination_descriptor_hash=destination_descriptor_hash(
                b"regtest-smoke-pq-destination-descriptor"
            ),
            control_proof=b"regtest-smoke-placeholder-not-a-real-proof",
            expiry_height=height + 1000,
            salt=os.urandom(32),
        )
        commitment_hash = bytes.fromhex(commitment.commitment_id)
    except Exception:  # pragma: no cover - fallback if package unavailable
        commitment_hash = hashlib.sha256(
            b"BQRP regtest smoke" + bytes.fromhex(txid) + vout.to_bytes(4, "little")
        ).digest()
    payload = ANCHOR_MAGIC + commitment_hash
    assert len(payload) == 36
    return payload


class RegtestNode:
    def __init__(self, bitcoind: str, bitcoin_cli: str, datadir: Path,
                 extra_args: tuple[str, ...] = ()) -> None:
        self.bitcoind = bitcoind
        self.bitcoin_cli = bitcoin_cli
        self.datadir = datadir
        self.extra_args = extra_args
        self.rpc_port = free_port()
        self.process: subprocess.Popen[bytes] | None = None

    def cli(self, *args: str, wallet: str | None = None) -> Any:
        command = [
            self.bitcoin_cli,
            "-regtest",
            f"-datadir={self.datadir}",
            f"-rpcport={self.rpc_port}",
        ]
        if wallet:
            command.append(f"-rpcwallet={wallet}")
        command.extend(args)
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=RPC_TIMEOUT_SECONDS
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"bitcoin-cli {' '.join(args)} failed: {result.stderr.strip()}"
            )
        output = result.stdout.strip()
        try:
            return json.loads(output)
        except json.JSONDecodeError:
            return output

    def start(self) -> None:
        self.process = subprocess.Popen(
            [
                self.bitcoind,
                "-regtest",
                f"-datadir={self.datadir}",
                "-server=1",
                "-listen=0",
                "-discover=0",
                "-dnsseed=0",
                f"-rpcport={self.rpc_port}",
                "-fallbackfee=0.0002",
                *self.extra_args,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + NODE_START_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError("bitcoind exited during startup")
            try:
                info = self.cli("getblockchaininfo")
            except (RuntimeError, subprocess.TimeoutExpired):
                time.sleep(0.5)
                continue
            chain = info.get("chain") if isinstance(info, dict) else None
            if chain != "regtest":
                raise RuntimeError(f"refusing to continue: chain is {chain!r}")
            return
        raise RuntimeError("bitcoind did not become ready in time")

    def stop(self) -> None:
        if self.process is None:
            return
        with contextlib.suppress(Exception):
            self.cli("stop")
        try:
            self.process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=10)
        self.process = None


def run_smoke(bitcoind: str, bitcoin_cli: str, keep_datadir: bool) -> int:
    datadir = Path(tempfile.mkdtemp(prefix="bqrp-regtest-"))
    node = RegtestNode(bitcoind, bitcoin_cli, datadir)
    try:
        node.start()
        print(f"node: regtest on rpc port {node.rpc_port}, datadir {datadir}")

        node.cli("createwallet", "bqrp-smoke")
        address = node.cli("getnewaddress", wallet="bqrp-smoke")
        node.cli("generatetoaddress", "101", address, wallet="bqrp-smoke")
        height = int(node.cli("getblockcount"))
        print(f"mined to height {height}")

        unspent = node.cli("listunspent", wallet="bqrp-smoke")
        if not unspent:
            raise RuntimeError("wallet has no spendable UTXO after mining")
        coin = unspent[0]
        amount_sats = round(float(coin["amount"]) * 100_000_000)
        payload = build_anchor_payload(
            height, coin["txid"], int(coin["vout"]), amount_sats
        )
        print(f"anchor payload: {payload.hex()} ({len(payload)} bytes)")

        raw = node.cli(
            "createrawtransaction",
            "[]",
            json.dumps([{"data": payload.hex()}]),
            wallet="bqrp-smoke",
        )
        funded = node.cli("fundrawtransaction", raw, wallet="bqrp-smoke")
        signed = node.cli(
            "signrawtransactionwithwallet", funded["hex"], wallet="bqrp-smoke"
        )
        if not signed.get("complete"):
            raise RuntimeError("anchor transaction signing incomplete")
        anchor_txid = node.cli("sendrawtransaction", signed["hex"])
        print(f"anchor txid: {anchor_txid}")

        node.cli("generatetoaddress", "1", address, wallet="bqrp-smoke")
        tx = node.cli("gettransaction", anchor_txid, wallet="bqrp-smoke")
        if int(tx.get("confirmations", 0)) < 1:
            raise RuntimeError("anchor transaction not confirmed")
        block = node.cli("getblock", tx["blockhash"])
        if anchor_txid not in block.get("tx", []):
            raise RuntimeError("anchor txid not found in its block")
        print(f"anchor confirmed in block {tx['blockhash']}")

        utxo_info = node.cli("gettxoutsetinfo")
        if int(utxo_info.get("txouts", 0)) <= 0:
            raise RuntimeError("gettxoutsetinfo reports no UTXOs")
        if float(utxo_info.get("total_amount", 0)) <= 0:
            raise RuntimeError("gettxoutsetinfo reports zero total amount")
        print(
            "gettxoutsetinfo: "
            f"height={utxo_info.get('height')} txouts={utxo_info.get('txouts')} "
            f"total_amount={utxo_info.get('total_amount')} BTC"
        )
        print("PASS: regtest anchor smoke test")
        return 0
    finally:
        node.stop()
        if keep_datadir:
            print(f"datadir kept at {datadir}")
        else:
            shutil.rmtree(datadir, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--keep-datadir",
        action="store_true",
        help="keep the temporary regtest data directory for debugging",
    )
    args = parser.parse_args()

    bitcoind = find_binary("BITCOIND", "bitcoind")
    bitcoin_cli = find_binary("BITCOIN_CLI", "bitcoin-cli")
    if not bitcoind or not bitcoin_cli:
        print(
            "SKIP: Bitcoin Core not found (looked for $BITCOIND/$BITCOIN_CLI "
            "and PATH). Install Bitcoin Core to run the regtest anchor "
            "smoke test; a SKIP means this path was not exercised."
        )
        return 0
    return run_smoke(bitcoind, bitcoin_cli, args.keep_datadir)


if __name__ == "__main__":
    raise SystemExit(main())
