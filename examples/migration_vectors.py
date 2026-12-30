"""Byte-level fixture independent of the prototype implementation, not a valid keypair."""

import hashlib
import json
import struct


def h(x: bytes) -> bytes:
    return hashlib.sha256(x).digest()


def d(x: bytes) -> bytes:
    return h(h(x))


def tagged(tag: str, fields: list[bytes]) -> bytes:
    t = h(tag.encode())
    return h(t + t + b"".join(struct.pack(">Q", len(f)) + f for f in fields))


def main() -> None:
    chain, ec, salt = b"\x11" * 32, b"\x02" + b"\x42" * 32, b"\x22" * 32
    pq = b"\x67" * 1952
    txid = bytes(range(32))
    vout, value, output_value = 7, 100000, 98000
    output_script = b"\x00\x14" + b"\x33" * 20
    commitment = tagged("BQRP/migration/key/v3", [chain, ec, pq, salt])
    script = b"\x75" * 68 + b"\x08BQRPv003\x75\x20" + commitment + b"\x75\x21" + ec + b"\xac"
    spk = b"\x00\x20" + h(script)
    outpoint = txid[::-1] + struct.pack("<I", vout)
    amount = struct.pack("<Q", value)
    output = struct.pack("<Q", output_value) + bytes([len(output_script)]) + output_script
    version, sequence, locktime = b"\x02\x00\x00\x00", b"\xff" * 4, b"\x00" * 4
    tx = version + b"\x01" + outpoint + b"\x00" + sequence + b"\x01" + output + locktime
    ec_digest = d(
        version
        + d(outpoint)
        + d(sequence)
        + outpoint
        + bytes([len(script)])
        + script
        + amount
        + sequence
        + d(output)
        + locktime
        + b"\x01\x00\x00\x00"
    )
    pq_digest = tagged("BQRP/migration/spend/v3", [chain, tx, amount, spk, script, b"\x00" * 4])
    row = dict(
        chain=chain.hex(),
        ec_pub=ec.hex(),
        salt=salt.hex(),
        pq_pub_repeated_byte=103,
        txid_display=txid.hex(),
        vout=vout,
        value=value,
        output_value=output_value,
        output_script=output_script.hex(),
        commitment=commitment.hex(),
        script=script.hex(),
        script_pubkey=spk.hex(),
        stripped_tx=tx.hex(),
        spend_txid=d(tx)[::-1].hex(),
        legacy_digest=ec_digest.hex(),
        pq_digest=pq_digest.hex(),
    )
    print(json.dumps(row, indent=2))


if __name__ == "__main__":
    main()
