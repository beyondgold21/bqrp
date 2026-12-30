"""BQRP v0.3 opt-in P2WSH dual authorization experiment.

Not consensus code, not a wallet, no network operations. Only one native
P2WSH input, one standard witness-v0 output, SIGHASH_ALL, version 2 and
final sequence / zero locktime are modeled. Old-rule validity is checked
for this strict subset, not for arbitrary Bitcoin transactions or blocks.
"""

from __future__ import annotations

import hashlib
import math
import struct
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .hashing import domain_hash, sha256
from .types import MAX_MONEY_SATS

PK_BYTES = 1952
SIG_BYTES = 3309
CHUNK = 80
PK_ITEMS = math.ceil(PK_BYTES / CHUNK)
SIG_ITEMS = math.ceil(SIG_BYTES / CHUNK)
DROPS = 1 + PK_ITEMS + SIG_ITEMS
MARKER = b"BQRPv003"
PQ_SPKI_PREFIX = bytes.fromhex("308207b2300b0609608648016503040312038207a100")
EC_SPKI_PREFIX = bytes.fromhex("3036301006072a8648ce3d020106052b8104000a032200")
SECP_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141


class MigrationError(ValueError):
    """Outside the supported profile or invalid evidence."""


class CryptoUnavailable(RuntimeError):
    """Required verification backend missing or unavailable."""


def fixed(raw: bytes, size: int, name: str) -> bytes:
    if not isinstance(raw, bytes) or len(raw) != size:
        raise MigrationError(f"invalid {name} length")
    return raw


def u32(n: int) -> bytes:
    if type(n) is not int or not 0 <= n < 2**32:
        raise MigrationError("invalid uint32")
    return struct.pack("<I", n)


def money(n: int) -> bytes:
    if type(n) is not int or not 0 <= n <= MAX_MONEY_SATS:
        raise MigrationError("invalid satoshi amount")
    return struct.pack("<Q", n)


def compact_size(n: int) -> bytes:
    if type(n) is not int or not 0 <= n < 2**64:
        raise MigrationError("invalid CompactSize")
    if n < 253:
        return bytes([n])
    if n <= 0xFFFF:
        return b"\xfd" + struct.pack("<H", n)
    if n <= 0xFFFFFFFF:
        return b"\xfe" + u32(n)
    return b"\xff" + struct.pack("<Q", n)


def varbytes(raw: bytes) -> bytes:
    return compact_size(len(raw)) + raw


def hash256(raw: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(raw).digest()).digest()


def chunks(raw: bytes) -> tuple[bytes, ...]:
    return tuple(raw[i : i + CHUNK] for i in range(0, len(raw), CHUNK))


def assemble(items: tuple[bytes, ...], expected: int) -> bytes:
    data = b"".join(items)
    if len(data) != expected or chunks(data) != items:
        raise MigrationError("noncanonical chunking")
    return data


def key_commitment(chain_id: bytes, ec_pub: bytes, pq_pub: bytes, salt: bytes) -> bytes:
    """Chain identifier is 32-byte genesis hash in display order."""
    fixed(chain_id, 32, "chain")
    fixed(ec_pub, 33, "EC key")
    if ec_pub[0] not in (2, 3):
        raise MigrationError("compressed secp256k1 key required")
    fixed(pq_pub, PK_BYTES, "ML-DSA-65 key")
    fixed(salt, 32, "salt")
    return domain_hash("BQRP/migration/key/v3", chain_id, ec_pub, pq_pub, salt)


def witness_script(ec_pub: bytes, commitment: bytes) -> bytes:
    fixed(ec_pub, 33, "EC key")
    if ec_pub[0] not in (2, 3):
        raise MigrationError("compressed key required")
    return (
        b"\x75" * DROPS
        + bytes([len(MARKER)])
        + MARKER
        + b"\x75\x20"
        + fixed(commitment, 32, "commitment")
        + b"\x75\x21"
        + ec_pub
        + b"\xac"
    )


def parse_script(script: bytes) -> tuple[bytes, bytes]:
    if not isinstance(script, bytes) or len(script) != DROPS + len(MARKER) + 71:
        raise MigrationError("not exact v0.3 witness script")
    ec_pub = script[-34:-1]
    commitment = script[-68:-36]
    if witness_script(ec_pub, commitment) != script:
        raise MigrationError("not exact v0.3 witness script")
    return ec_pub, commitment


def script_pubkey(script: bytes) -> bytes:
    return b"\x00\x20" + sha256(script)


def der_parts(der: bytes) -> tuple[int, int]:
    # Strict DER subset (BIP66), canonical positive integers; no sighash byte.
    if not 8 <= len(der) <= 72 or der[0] != 0x30 or der[1] != len(der) - 2:
        raise MigrationError("invalid ECDSA DER sequence")
    pos = 2
    vals = []
    for _ in range(2):
        if pos + 2 > len(der) or der[pos] != 2:
            raise MigrationError("invalid ECDSA DER integer")
        size = der[pos + 1]
        raw = der[pos + 2 : pos + 2 + size]
        if (
            size == 0
            or len(raw) != size
            or raw[0] & 128
            or (size > 1 and raw[0] == 0 and not raw[1] & 128)
        ):
            raise MigrationError("invalid ECDSA DER integer encoding")
        vals.append(int.from_bytes(raw, "big"))
        pos += 2 + size
    if pos != len(der) or not all(0 < v < SECP_N for v in vals):
        raise MigrationError("invalid ECDSA scalar")
    return vals[0], vals[1]


def low_s(der: bytes) -> bytes:
    r, s = der_parts(der)
    s = min(s, SECP_N - s)

    def enc(n: int) -> bytes:
        raw = n.to_bytes((n.bit_length() + 7) // 8, "big")
        if raw[0] & 128:
            raw = b"\x00" + raw
        return b"\x02" + bytes([len(raw)]) + raw

    body = enc(r) + enc(s)
    return b"\x30" + bytes([len(body)]) + body


@dataclass(frozen=True)
class Prevout:
    txid: bytes  # display order
    vout: int
    value: int
    script_pubkey: bytes

    def __post_init__(self) -> None:
        fixed(self.txid, 32, "txid")
        u32(self.vout)
        money(self.value)
        if self.value == 0 or not isinstance(self.script_pubkey, bytes):
            raise MigrationError("invalid prevout")

    def outpoint(self) -> bytes:
        return self.txid[::-1] + u32(self.vout)


@dataclass(frozen=True)
class Spend:
    prevout: Prevout
    output_value: int
    output_script: bytes

    def __post_init__(self) -> None:
        money(self.output_value)
        if not 0 < self.output_value <= self.prevout.value:
            raise MigrationError("invalid output value or fee")
        if not isinstance(self.output_script, bytes) or not (
            (len(self.output_script) == 22 and self.output_script[:2] == b"\x00\x14")
            or (len(self.output_script) == 34 and self.output_script[:2] == b"\x00\x20")
        ):
            raise MigrationError("only native v0 witness destinations")

    def txin(self) -> bytes:
        return self.prevout.outpoint() + b"\x00" + b"\xff" * 4

    def txout(self) -> bytes:
        return money(self.output_value) + varbytes(self.output_script)

    def stripped(self) -> bytes:
        return u32(2) + b"\x01" + self.txin() + b"\x01" + self.txout() + u32(0)

    def wire(self, stack: tuple[bytes, ...]) -> bytes:
        return (
            u32(2)
            + b"\x00\x01\x01"
            + self.txin()
            + b"\x01"
            + self.txout()
            + compact_size(len(stack))
            + b"".join(varbytes(i) for i in stack)
            + u32(0)
        )

    def txid(self) -> str:
        return hash256(self.stripped())[::-1].hex()

    def legacy_digest(self, script: bytes) -> bytes:
        # BIP143 witness-v0 SIGHASH_ALL (single input/output in this profile).
        return hash256(
            u32(2)
            + hash256(self.prevout.outpoint())
            + hash256(b"\xff" * 4)
            + self.prevout.outpoint()
            + varbytes(script)
            + money(self.prevout.value)
            + b"\xff" * 4
            + hash256(self.txout())
            + u32(0)
            + u32(1)
        )

    def pq_digest(self, chain_id: bytes, script: bytes) -> bytes:
        return domain_hash(
            "BQRP/migration/spend/v3",
            fixed(chain_id, 32, "chain"),
            self.stripped(),
            money(self.prevout.value),
            self.prevout.script_pubkey,
            script,
            u32(0),
        )


@dataclass(frozen=True)
class OpenSSLVerifier:
    """Real cryptographic verification through OpenSSL, never a boolean fixture."""

    executable: str = "openssl"

    def require(self) -> None:
        try:
            r = subprocess.run(
                [self.executable, "list", "-signature-algorithms"],
                capture_output=True,
                timeout=10,
                check=True,
            )
        except (OSError, subprocess.SubprocessError) as e:
            raise CryptoUnavailable("OpenSSL verification backend unavailable") from e
        if b"ML-DSA-65" not in r.stdout:
            raise CryptoUnavailable("OpenSSL with ML-DSA-65 support required")

    def _verify(self, key: bytes, digest: bytes, sig: bytes, *, pq: bool) -> bool:
        with tempfile.TemporaryDirectory(prefix="bqrp-v3-verify-") as dirname:
            root = Path(dirname)
            (root / "key.der").write_bytes(key)
            (root / "msg").write_bytes(digest)
            (root / "sig").write_bytes(sig)
            cmd = [
                self.executable,
                "pkeyutl",
                "-verify",
                "-pubin",
                "-keyform",
                "DER",
                "-inkey",
                str(root / "key.der"),
                "-in",
                str(root / "msg"),
                "-sigfile",
                str(root / "sig"),
            ]
            cmd += ["-rawin"] if pq else ["-pkeyopt", "digest:sha256"]
            try:
                r = subprocess.run(cmd, capture_output=True, timeout=10, check=False)
            except (OSError, subprocess.SubprocessError) as e:
                raise CryptoUnavailable("verification invocation failed") from e
            return r.returncode == 0

    def ec(self, key: bytes, digest: bytes, sig: bytes) -> bool:
        return self._verify(
            EC_SPKI_PREFIX + fixed(key, 33, "EC key"), fixed(digest, 32, "digest"), sig, pq=False
        )

    def pq(self, key: bytes, digest: bytes, sig: bytes) -> bool:
        self.require()
        return self._verify(
            PQ_SPKI_PREFIX + fixed(key, PK_BYTES, "PQ key"),
            fixed(digest, 32, "digest"),
            fixed(sig, SIG_BYTES, "signature"),
            pq=True,
        )


def stack_for(
    legacy_sig: bytes,
    script: bytes,
    *,
    salt: bytes | None = None,
    pq_pub: bytes | None = None,
    pq_sig: bytes | None = None,
) -> tuple[bytes, ...]:
    if salt is pq_pub is pq_sig is None:
        return (legacy_sig,) + (b"",) * DROPS + (script,)
    if salt is None or pq_pub is None or pq_sig is None:
        raise MigrationError("incomplete PQ witness")
    return (
        (legacy_sig, fixed(salt, 32, "salt"))
        + chunks(fixed(pq_pub, PK_BYTES, "PQ key"))
        + chunks(fixed(pq_sig, SIG_BYTES, "PQ signature"))
        + (script,)
    )


def validate(
    spend: Spend,
    stack: tuple[bytes, ...],
    chain_id: bytes,
    *,
    active: bool,
    verifier: OpenSSLVerifier = OpenSSLVerifier(),
) -> None:
    """Fail closed. Only the exact opt-in template, never arbitrary Bitcoin scripts.

    Activation is an explicit test flag, not a chain rule. Callers must obtain
    prevout and transaction fields from validated chain context; no such node
    integration is implemented. A successful return validates this subset only.
    """
    fixed(chain_id, 32, "chain")
    if type(active) is not bool:
        raise MigrationError("activation flag must be bool")
    if not isinstance(stack, tuple) or len(stack) != DROPS + 2:
        raise MigrationError("wrong witness stack count")
    if any(not isinstance(i, bytes) or len(i) > 80 for i in stack[:-1]):
        raise MigrationError("witness item exceeds profile limit")
    script = stack[-1]
    ec_pub, commitment = parse_script(script)
    if script_pubkey(script) != spend.prevout.script_pubkey:
        raise MigrationError("prevout script hash mismatch")
    legacy = stack[0]
    if not legacy or legacy[-1] != 1:
        raise MigrationError("only SIGHASH_ALL")
    _, s = der_parts(legacy[:-1])
    if s > SECP_N // 2:
        raise MigrationError("non-low-S outside profile")
    if not verifier.ec(ec_pub, spend.legacy_digest(script), legacy[:-1]):
        raise MigrationError("invalid EC signature")
    if not active:
        return  # exactly the old script's dropping semantics for this subset
    salt = fixed(stack[1], 32, "salt")
    pq_pub = assemble(stack[2 : 2 + PK_ITEMS], PK_BYTES)
    pq_sig = assemble(stack[2 + PK_ITEMS : -1], SIG_BYTES)
    if key_commitment(chain_id, ec_pub, pq_pub, salt) != commitment:
        raise MigrationError("PQ opening mismatch")
    if not verifier.pq(pq_pub, spend.pq_digest(chain_id, script), pq_sig):
        raise MigrationError("invalid ML-DSA-65 signature")
