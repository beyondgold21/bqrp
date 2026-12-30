"""Real-signature and encoding tests; keys are randomly generated synthetic fixtures."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from bqrp.migration import (
    CHUNK,
    DROPS,
    EC_SPKI_PREFIX,
    MARKER,
    PK_BYTES,
    PK_ITEMS,
    PQ_SPKI_PREFIX,
    SIG_BYTES,
    SIG_ITEMS,
    CryptoUnavailable,
    MigrationError,
    OpenSSLVerifier,
    Prevout,
    Spend,
    assemble,
    chunks,
    compact_size,
    key_commitment,
    low_s,
    parse_script,
    script_pubkey,
    stack_for,
    validate,
    witness_script,
)

CHAIN = bytes.fromhex("11" * 32)
SALT = bytes.fromhex("22" * 32)
DEST = bytes.fromhex("0014" + "33" * 20)


def run(*args: str) -> bytes:
    return subprocess.run(["openssl", *args], capture_output=True, check=True, timeout=10).stdout


class EncodingTests(unittest.TestCase):
    def test_compact_size_boundaries(self) -> None:
        self.assertEqual(compact_size(252).hex(), "fc")
        self.assertEqual(compact_size(253).hex(), "fdfd00")
        self.assertEqual(compact_size(65536).hex(), "fe00000100")
        for value in (-1, True, 2**64):
            with self.assertRaises(MigrationError):
                compact_size(value)

    def test_chunks(self) -> None:
        for n, count in [(PK_BYTES, PK_ITEMS), (SIG_BYTES, SIG_ITEMS)]:
            data = b"x" * n
            parts = chunks(data)
            self.assertEqual(len(parts), count)
            self.assertEqual(assemble(parts, n), data)
            self.assertTrue(all(len(p) <= CHUNK for p in parts))
            altered = (parts[0][:-1], b"x" + parts[1], *parts[2:])
            with self.assertRaises(MigrationError):
                assemble(altered, n)

    def test_template(self) -> None:
        self.assertEqual(DROPS, 68)
        ec, pq = b"\x02" + b"x" * 32, b"z" * PK_BYTES
        commitment = key_commitment(CHAIN, ec, pq, SALT)
        script = witness_script(ec, commitment)
        self.assertEqual(len(script), 147)
        self.assertEqual(parse_script(script), (ec, commitment))
        self.assertEqual(script_pubkey(script), b"\x00\x20" + hashlib.sha256(script).digest())
        for bad in [
            script[:-1],
            script + b"\x00",
            script.replace(MARKER, b"NOTBQRP!"),
            b"\x76" + script[1:],
        ]:
            with self.assertRaises(MigrationError):
                parse_script(bad)

    def test_fixed_vector(self) -> None:
        path = Path(__file__).resolve().parents[1] / "test-vectors/migration-v3.json"
        row = json.loads(path.read_text())
        chain, ec, salt = map(bytes.fromhex, [row["chain"], row["ec_pub"], row["salt"]])
        pq = bytes([row["pq_pub_repeated_byte"]]) * PK_BYTES
        commit = key_commitment(chain, ec, pq, salt)
        script = witness_script(ec, commit)
        prev = Prevout(
            bytes.fromhex(row["txid_display"]), row["vout"], row["value"], script_pubkey(script)
        )
        spend = Spend(prev, row["output_value"], bytes.fromhex(row["output_script"]))
        result = {
            "commitment": commit.hex(),
            "script": script.hex(),
            "script_pubkey": prev.script_pubkey.hex(),
            "stripped_tx": spend.stripped().hex(),
            "spend_txid": spend.txid(),
            "legacy_digest": spend.legacy_digest(script).hex(),
            "pq_digest": spend.pq_digest(chain, script).hex(),
        }
        for key, value in result.items():
            self.assertEqual(value, row[key], key)

    def test_money_bounds(self) -> None:
        p = Prevout(b"x" * 32, 0, 1000, b"\x00\x20" + b"z" * 32)
        for value in [-1, 0, 1001, True]:
            with self.assertRaises(MigrationError):
                Spend(p, value, DEST)
        with self.assertRaises(MigrationError):
            Spend(p, 900, b"\x51")

    def test_partial_stack(self) -> None:
        with self.assertRaises(MigrationError):
            stack_for(b"x", b"y", salt=SALT)

    def test_missing_backend_fails_closed(self) -> None:
        with self.assertRaises(CryptoUnavailable):
            OpenSSLVerifier("/missing-bqrp-openssl").require()


class SignatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        try:
            OpenSSLVerifier().require()
        except CryptoUnavailable as e:
            if os.environ.get("BQRP_REQUIRE_PQ") == "1":
                raise
            raise unittest.SkipTest(str(e)) from e
        cls.tmp = tempfile.TemporaryDirectory(prefix="bqrp-v3-fixture-")
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name)
        cls.ec_key = str(cls.root / "ec.pem")
        cls.pq_key = str(cls.root / "pq.pem")
        run(
            "genpkey",
            "-algorithm",
            "EC",
            "-pkeyopt",
            "ec_paramgen_curve:secp256k1",
            "-out",
            cls.ec_key,
        )
        run("genpkey", "-algorithm", "ML-DSA-65", "-out", cls.pq_key)
        ec_der = run(
            "ec", "-in", cls.ec_key, "-pubout", "-conv_form", "compressed", "-outform", "DER"
        )
        pq_der = run("pkey", "-in", cls.pq_key, "-pubout", "-outform", "DER")
        assert ec_der.startswith(EC_SPKI_PREFIX) and pq_der.startswith(PQ_SPKI_PREFIX)
        cls.ec = ec_der[len(EC_SPKI_PREFIX) :]
        cls.pq = pq_der[len(PQ_SPKI_PREFIX) :]
        cls.script = witness_script(cls.ec, key_commitment(CHAIN, cls.ec, cls.pq, SALT))
        cls.prev = Prevout(b"\xab" * 32, 1, 100_000, script_pubkey(cls.script))
        cls.spend = Spend(cls.prev, 98_000, DEST)
        cls.legacy = cls.sign_ec(cls.spend)
        cls.signature = cls.sign_pq(cls.spend)
        cls.stack = stack_for(
            cls.legacy, cls.script, salt=SALT, pq_pub=cls.pq, pq_sig=cls.signature
        )

    @classmethod
    def sign_ec(cls, spend: Spend) -> bytes:
        msg = cls.root / "ec-msg"
        msg.write_bytes(spend.legacy_digest(cls.script))
        return (
            low_s(
                run(
                    "pkeyutl",
                    "-sign",
                    "-inkey",
                    cls.ec_key,
                    "-in",
                    str(msg),
                    "-pkeyopt",
                    "digest:sha256",
                )
            )
            + b"\x01"
        )

    @classmethod
    def sign_pq(cls, spend: Spend) -> bytes:
        msg = cls.root / "pq-msg"
        msg.write_bytes(spend.pq_digest(CHAIN, cls.script))
        return run("pkeyutl", "-sign", "-inkey", cls.pq_key, "-rawin", "-in", str(msg))

    def test_valid_both_rules(self) -> None:
        validate(self.spend, self.stack, CHAIN, active=False)
        validate(self.spend, self.stack, CHAIN, active=True)

    def test_old_accepts_empty_after_activation_rejected(self) -> None:
        empty = stack_for(self.legacy, self.script)
        validate(self.spend, empty, CHAIN, active=False)
        with self.assertRaises(MigrationError):
            validate(self.spend, empty, CHAIN, active=True)

    def test_compromised_ec_key_cannot_redirect(self) -> None:
        changed = replace(self.spend, output_script=b"\x00\x14" + b"\x44" * 20)
        # Simulates attacker with full EC key; valid new legacy signature, copied PQ witness.
        stack = (self.sign_ec(changed), *self.stack[1:])
        validate(changed, stack, CHAIN, active=False)
        with self.assertRaisesRegex(MigrationError, "ML-DSA"):
            validate(changed, stack, CHAIN, active=True)

    def test_fee_mutation(self) -> None:
        changed = replace(self.spend, output_value=self.spend.output_value - 1)
        stack = (self.sign_ec(changed), *self.stack[1:])
        with self.assertRaisesRegex(MigrationError, "ML-DSA"):
            validate(changed, stack, CHAIN, active=True)

    def test_prevout_replay(self) -> None:
        changed = replace(self.spend, prevout=replace(self.prev, txid=b"\xcd" * 32))
        stack = (self.sign_ec(changed), *self.stack[1:])
        with self.assertRaisesRegex(MigrationError, "ML-DSA"):
            validate(changed, stack, CHAIN, active=True)

    def test_amount_mismatch(self) -> None:
        changed = replace(self.spend, prevout=replace(self.prev, value=self.prev.value + 1))
        stack = (self.sign_ec(changed), *self.stack[1:])
        with self.assertRaisesRegex(MigrationError, "ML-DSA"):
            validate(changed, stack, CHAIN, active=True)

    def test_ec_required(self) -> None:
        with self.assertRaises(MigrationError):
            validate(self.spend, (b"", *self.stack[1:]), CHAIN, active=True)
        with self.assertRaises(MigrationError):
            validate(self.spend, (self.legacy[:-1] + b"\x02", *self.stack[1:]), CHAIN, active=True)

    def test_pq_sig_tamper(self) -> None:
        offset = 2 + PK_ITEMS
        row = list(self.stack)
        row[offset] = bytes([row[offset][0] ^ 1]) + row[offset][1:]
        validate(self.spend, tuple(row), CHAIN, active=False)
        with self.assertRaisesRegex(MigrationError, "ML-DSA"):
            validate(self.spend, tuple(row), CHAIN, active=True)

    def test_wrong_pq_key_and_salt(self) -> None:
        for offset in [1, 2]:
            row = list(self.stack)
            row[offset] = bytes([row[offset][0] ^ 1]) + row[offset][1:]
            with self.assertRaisesRegex(MigrationError, "opening"):
                validate(self.spend, tuple(row), CHAIN, active=True)

    def test_cross_chain(self) -> None:
        with self.assertRaisesRegex(MigrationError, "opening"):
            validate(self.spend, self.stack, b"\x99" * 32, active=True)

    def test_stack_shape(self) -> None:
        with self.assertRaises(MigrationError):
            validate(self.spend, self.stack[:-1], CHAIN, active=True)
        with self.assertRaises(MigrationError):
            validate(self.spend, (self.legacy, b"z" * 81, *self.stack[2:]), CHAIN, active=True)
        row = list(self.stack)
        row[2], row[3] = row[2][:-1], row[2][-1:] + row[3]
        with self.assertRaises(MigrationError):
            validate(self.spend, tuple(row), CHAIN, active=True)

    def test_witness_script_hash(self) -> None:
        changed = replace(
            self.spend, prevout=replace(self.prev, script_pubkey=b"\x00\x20" + b"x" * 32)
        )
        with self.assertRaisesRegex(MigrationError, "script hash"):
            validate(changed, self.stack, CHAIN, active=True)

    def test_wire_stripped_same_txid_different_witness(self) -> None:
        empty = stack_for(self.legacy, self.script)
        old, upgraded = self.spend.wire(empty), self.spend.wire(self.stack)
        self.assertNotEqual(old, upgraded)
        self.assertEqual(old[:6], bytes.fromhex("020000000001"))
        self.assertEqual(upgraded[:6], old[:6])
        self.assertLess(DROPS + 1, 100)
        self.assertGreater(len(upgraded) - len(old), PK_BYTES + SIG_BYTES)
        self.assertEqual(
            sum([self.spend.output_value, self.prev.value - self.spend.output_value]),
            self.prev.value,
        )

    def test_wrong_activation_type(self) -> None:
        with self.assertRaises(MigrationError):
            validate(self.spend, self.stack, CHAIN, active="yes")  # type: ignore[arg-type]
