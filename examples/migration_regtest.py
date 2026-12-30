"""Strict local regtest: unmodified Bitcoin Core AND real PQ verification.

No connections to peers, no mainnet wallet, no persistent keys or data. Required
Bitcoin Core plus OpenSSL ML-DSA-65; missing dependencies are failure, not PASS.
This demonstrates legacy-node validity and a separate experimental validator;
it does not install a new consensus rule in Bitcoin Core.
"""

from __future__ import annotations

import json
import secrets
import subprocess
import tempfile
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

from regtest_smoke import RegtestNode, find_binary

from bqrp.migration import (
    EC_SPKI_PREFIX,
    PQ_SPKI_PREFIX,
    MigrationError,
    OpenSSLVerifier,
    Prevout,
    Spend,
    key_commitment,
    low_s,
    script_pubkey,
    stack_for,
    validate,
    witness_script,
)


def openssl(*args: str) -> bytes:
    return subprocess.run(["openssl", *args], capture_output=True, check=True, timeout=10).stdout


def check_rejected(spend: Spend, stack: tuple[bytes, ...], chain: bytes) -> None:
    try:
        validate(spend, stack, chain, active=True)
    except MigrationError:
        return
    raise RuntimeError("experimental validator accepted forbidden spend")


def main() -> int:
    OpenSSLVerifier().require()
    bitcoind, cli = find_binary("BITCOIND", "bitcoind"), find_binary("BITCOIN_CLI", "bitcoin-cli")
    if not bitcoind or not cli:
        raise RuntimeError("Bitcoin Core required for this integration test (not PASS)")
    with tempfile.TemporaryDirectory(prefix="bqrp-v3-regtest-") as tmp:
        root = Path(tmp)
        data = root / "node"
        data.mkdir()
        node = RegtestNode(bitcoind, cli, data, ("-connect=0", "-acceptnonstdtxn=0"))
        try:
            node.start()
            chain = bytes.fromhex(node.cli("getblockhash", "0"))
            if node.cli("getblockchaininfo")["chain"] != "regtest":
                raise RuntimeError("non-regtest chain")
            print("Bitcoin Core version:", node.cli("getnetworkinfo")["subversion"])
            node.cli("createwallet", "bqrp-v3")
            mining_addr = node.cli("getnewaddress", wallet="bqrp-v3")
            node.cli("generatetoaddress", "101", mining_addr)
            ec_path, pq_path = str(root / "ec.pem"), str(root / "pq.pem")
            openssl(
                "genpkey",
                "-algorithm",
                "EC",
                "-pkeyopt",
                "ec_paramgen_curve:secp256k1",
                "-out",
                ec_path,
            )
            openssl("genpkey", "-algorithm", "ML-DSA-65", "-out", pq_path)
            ec_der = openssl(
                "ec", "-in", ec_path, "-pubout", "-conv_form", "compressed", "-outform", "DER"
            )
            pq_der = openssl("pkey", "-in", pq_path, "-pubout", "-outform", "DER")
            if not (ec_der.startswith(EC_SPKI_PREFIX) and pq_der.startswith(PQ_SPKI_PREFIX)):
                raise RuntimeError("unexpected public key encoding")
            ec, pq = ec_der[len(EC_SPKI_PREFIX) :], pq_der[len(PQ_SPKI_PREFIX) :]
            salt = secrets.token_bytes(32)
            script = witness_script(ec, key_commitment(chain, ec, pq, salt))
            spk = script_pubkey(script)
            descriptor = node.cli("decodescript", script.hex())["segwit"]
            addr = descriptor["address"]
            if node.cli("validateaddress", addr)["scriptPubKey"] != spk.hex():
                raise RuntimeError("Bitcoin Core P2WSH script mismatch")
            txid = node.cli("sendtoaddress", addr, "0.01", wallet="bqrp-v3")
            node.cli("generatetoaddress", "1", mining_addr)
            funded = node.cli(
                "decoderawtransaction", node.cli("gettransaction", txid, wallet="bqrp-v3")["hex"]
            )
            matches = [o for o in funded["vout"] if o["scriptPubKey"]["hex"] == spk.hex()]
            if len(matches) != 1:
                raise RuntimeError("ambiguous funded output")
            vout = matches[0]["n"]
            value = int(Decimal(str(matches[0]["value"])) * 100_000_000)
            txout = node.cli("gettxout", txid, str(vout), "false")
            if txout["scriptPubKey"]["hex"] != spk.hex():
                raise RuntimeError("wrong actual chain prevout")
            outaddr = node.cli("getnewaddress", "", "bech32", wallet="bqrp-v3")
            destination = bytes.fromhex(node.cli("validateaddress", outaddr)["scriptPubKey"])
            spend = Spend(Prevout(bytes.fromhex(txid), vout, value, spk), value - 5000, destination)
            msg = root / "msg"

            def ec_sign(s: Spend) -> bytes:
                msg.write_bytes(s.legacy_digest(script))
                return (
                    low_s(
                        openssl(
                            "pkeyutl",
                            "-sign",
                            "-inkey",
                            ec_path,
                            "-in",
                            str(msg),
                            "-pkeyopt",
                            "digest:sha256",
                        )
                    )
                    + b"\x01"
                )

            legacy = ec_sign(spend)
            msg.write_bytes(spend.pq_digest(chain, script))
            pq_sig = openssl("pkeyutl", "-sign", "-inkey", pq_path, "-rawin", "-in", str(msg))
            empty = stack_for(legacy, script)
            dual = stack_for(legacy, script, salt=salt, pq_pub=pq, pq_sig=pq_sig)
            validate(spend, empty, chain, active=False)
            validate(spend, dual, chain, active=True)
            check_rejected(spend, empty, chain)
            wrong_addr = node.cli("getnewaddress", "", "bech32", wallet="bqrp-v3")
            wrong_dest = bytes.fromhex(node.cli("validateaddress", wrong_addr)["scriptPubKey"])
            changed = replace(spend, output_script=wrong_dest)
            attack = (ec_sign(changed), *dual[1:])
            check_rejected(changed, attack, chain)
            for label, s, w in [
                ("legacy-only", spend, empty),
                ("dual", spend, dual),
                ("redirect by EC key holder", changed, attack),
            ]:
                raw = s.wire(w).hex()
                result = node.cli("testmempoolaccept", json.dumps([raw]))[0]
                if not result.get("allowed"):
                    raise RuntimeError(f"old node rejected {label}: {result}")
                decoded = node.cli("decoderawtransaction", raw)
                if decoded["txid"] != s.txid():
                    raise RuntimeError("transaction serialization disagreement")
                print(f"old Core standard-policy acceptance: {label}; vsize={decoded['vsize']}")
            spend_id = node.cli("sendrawtransaction", spend.wire(dual).hex())
            if spend_id != spend.txid():
                raise RuntimeError("broadcast txid mismatch")
            block = node.cli("generatetoaddress", "1", mining_addr)[0]
            if spend_id not in node.cli("getblock", block)["tx"]:
                raise RuntimeError("dual spend missing from mined block")
            if node.cli("gettxout", txid, str(vout), "false") not in (None, ""):
                raise RuntimeError("spent prevout still present")
            newout = node.cli("gettxout", spend_id, "0", "false")
            if int(Decimal(str(newout["value"])) * 100_000_000) != spend.output_value:
                raise RuntimeError("wrong payout amount")
            node.cli("invalidateblock", block)
            if not node.cli("gettxout", txid, str(vout), "false"):
                raise RuntimeError("old node did not restore UTXO after block invalidation")
            node.cli("reconsiderblock", block)
            if not node.cli("gettxout", spend_id, "0", "false"):
                raise RuntimeError("old node did not restore payout after reconsideration")
            print(
                "PASS: old Core mined dual spend; legacy-only and redirected spends rejected by v3"
            )
            print(
                "PASS: ordinary UTXO reorg accounting on unmodified Core "
                "(not v3 consensus integration)"
            )
            return 0
        finally:
            node.stop()


if __name__ == "__main__":
    raise SystemExit(main())
