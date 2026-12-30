"""Real ML-DSA-65 sign/verify demo via the OpenSSL command line.

Usage from the repository root:

    python3 examples/mldsa_demo.py

ML-DSA-65 (FIPS 204) is one *candidate* post-quantum signature scheme.
BQRP is algorithm-agile: the destination descriptor hash in a Shield
commitment binds an algorithm/policy descriptor, and the final choice
(ML-DSA, SLH-DSA, SHRINCS/Waystone-direction designs, hybrids) should
follow Bitcoin's broader post-quantum output work. This demo only shows
that a real candidate scheme can sign and verify a BQRP-style claim
message today, and what its keys and signatures cost in bytes.

Requires OpenSSL 3.5+ with ML-DSA support (``openssl genpkey -algorithm
ML-DSA-65``). If OpenSSL is older or lacks ML-DSA, the script prints
``SKIP`` with the version found and exits 0 so CI and casual readers are
not blocked. A SKIP is not a pass.

All keys are generated in a temporary directory and deleted afterwards.
Never use demo keys for real funds.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MINIMUM_OPENSSL = (3, 5)

# Fixed demo values; a real claim binds the actual snapshot, activation,
# outpoint, and destination descriptor chosen by the claimant's wallet.
CLAIM_MESSAGE = "\n".join(
    [
        "BQRP claim message v1 (demo)",
        "snapshot_root: " + "11" * 32,
        "activation_id: " + "22" * 32,
        "outpoint: " + "aa" * 32 + ":0",
        "amount_sats: 250000",
        "destination_descriptor_hash: "
        + hashlib.sha256(b"demo-pq-destination-descriptor").hexdigest(),
        "",
    ]
).encode("utf-8")


def openssl_version(openssl: str) -> tuple[int, ...] | None:
    result = subprocess.run(
        [openssl, "version"], capture_output=True, text=True, timeout=30
    )
    match = re.search(r"OpenSSL\s+(\d+)\.(\d+)(?:\.(\d+))?", result.stdout)
    if not match:
        return None
    return tuple(int(part) for part in match.groups() if part is not None)


def run(openssl: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [openssl, *args], capture_output=True, text=True, timeout=60
    )


def main() -> int:
    openssl = shutil.which("openssl")
    if not openssl:
        print("SKIP: openssl not found on PATH; ML-DSA-65 demo requires "
              "OpenSSL 3.5+.")
        return 0
    version = openssl_version(openssl)
    version_text = ".".join(str(part) for part in version) if version else "unknown"
    if version is None or version < MINIMUM_OPENSSL:
        print(
            f"SKIP: OpenSSL {version_text} found; ML-DSA-65 requires "
            "OpenSSL 3.5+. The demo was not exercised."
        )
        return 0

    with tempfile.TemporaryDirectory(prefix="bqrp-mldsa-") as tmp:
        work = Path(tmp)
        private_key = work / "mldsa65-private.pem"
        public_key = work / "mldsa65-public.pem"
        public_der = work / "mldsa65-public.der"
        message = work / "claim-message.txt"
        tampered = work / "claim-message-tampered.txt"
        signature = work / "claim-signature.bin"
        message.write_bytes(CLAIM_MESSAGE)
        tampered.write_bytes(CLAIM_MESSAGE.replace(b"250000", b"250001"))

        generated = run(
            openssl, "genpkey", "-algorithm", "ML-DSA-65",
            "-out", str(private_key),
        )
        if generated.returncode != 0:
            print(
                f"SKIP: OpenSSL {version_text} cannot generate ML-DSA-65 "
                f"keys ({generated.stderr.strip().splitlines()[-1:]})"
            )
            return 0
        run(openssl, "pkey", "-in", str(private_key),
            "-pubout", "-out", str(public_key))
        run(openssl, "pkey", "-in", str(private_key), "-pubout",
            "-outform", "DER", "-out", str(public_der))

        signed = run(
            openssl, "pkeyutl", "-sign", "-inkey", str(private_key),
            "-rawin", "-in", str(message), "-out", str(signature),
        )
        if signed.returncode != 0:
            print(f"FAIL: signing failed: {signed.stderr.strip()}")
            return 1

        verified = run(
            openssl, "pkeyutl", "-verify", "-pubin",
            "-inkey", str(public_key), "-rawin",
            "-in", str(message), "-sigfile", str(signature),
        )
        rejected = run(
            openssl, "pkeyutl", "-verify", "-pubin",
            "-inkey", str(public_key), "-rawin",
            "-in", str(tampered), "-sigfile", str(signature),
        )

        print("ML-DSA-65 (FIPS 204) candidate-scheme demo")
        print(f"  OpenSSL version:        {version_text}")
        print(f"  public key (DER):       {public_der.stat().st_size} bytes "
              "(raw key is 1,952 bytes)")
        print(f"  signature:              {signature.stat().st_size} bytes")
        print(f"  claim message:          {len(CLAIM_MESSAGE)} bytes")
        print(f"  verify original:        "
              f"{'OK' if verified.returncode == 0 else 'FAILED'}")
        print(f"  verify tampered amount: "
              f"{'rejected as expected' if rejected.returncode != 0 else 'ACCEPTED (BUG)'}")
        if verified.returncode != 0 or rejected.returncode == 0:
            print("FAIL: ML-DSA-65 demo checks did not behave as expected")
            return 1
        print("PASS: ML-DSA-65 sign/verify demo "
              "(candidate scheme only; BQRP remains algorithm-agile)")
        return 0


if __name__ == "__main__":
    sys.exit(main())
