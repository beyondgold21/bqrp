"""Independent regression counterexamples over public synthetic fixtures only."""

import hashlib
import json
import unittest
from dataclasses import replace
from pathlib import Path

from bqrp.commitment import create_commitment
from bqrp.errors import ClaimError, ValidationError
from bqrp.hardened import ActivationModel, ClaimCandidate, Coin, DirectAnchor, ShieldV2
from bqrp.registry import RegistryRecord, select_commitment
from bqrp.types import OutPoint

CHAIN, SNAP, ACT = "ab" * 32, "cd" * 32, "ef" * 32
DEST, OTHER = "22" * 32, "33" * 32
A, B = OutPoint("aa" * 32, 0, 100_000), OutPoint("bb" * 32, 0, 200_000)
SCRIPT = b"synthetic script bytes"
COINS = (Coin(A, SCRIPT), Coin(B, SCRIPT))


def model():
    return ActivationModel(CHAIN, SNAP, ACT, 910000, 905000, COINS, frozenset({A.key}))


def anchor(destination=DEST, height=900000, txid="11" * 32, position=0):
    opening = ShieldV2(CHAIN, A, SCRIPT, destination, 1000000, b"\x01" * 32)
    proof = b"fixture, not a signature"
    return DirectAnchor(opening, proof, opening.commitment_id(proof), height, txid, position, True)


def candidate(tier="T1", destination=DEST, a=None, **kwargs):
    if tier == "T1" and a is None:
        a = anchor(destination)
    c = ClaimCandidate(CHAIN, SNAP, ACT, A, SCRIPT, tier, destination, 1000, "44" * 32, anchor=a)
    c = replace(c, **kwargs)
    return replace(c, verified_digest=c.digest())


class HardenedTests(unittest.TestCase):
    def test_v2_static_vector_independent_encoder(self):
        vector = json.loads(
            (Path(__file__).parents[1] / "test-vectors/review-profile-v2.json").read_text()
        )
        v = vector["input"]

        def dh(tag, *fields):
            t = hashlib.sha256(tag.encode()).digest()
            raw = b"".join(len(f).to_bytes(8, "big") + f for f in fields)
            return hashlib.sha256(t + t + raw).digest()

        def u32(n):
            return n.to_bytes(4, "big")

        def u64(n):
            return n.to_bytes(8, "big")

        def lp(b):
            return u64(len(b)) + b

        chain = bytes.fromhex(v["chain_id"])[::-1]
        txid = bytes.fromhex(v["txid"])[::-1]
        script = hashlib.sha256(bytes.fromhex(v["script_hex"])).digest()
        dest = bytes.fromhex(v["destination"])
        control = dh(
            "BQRP/control-message/v2",
            chain,
            txid,
            u32(v["vout"]),
            u64(v["amount_sats"]),
            script,
            dest,
            u64(v["expiry"]),
            bytes.fromhex(v["salt_hex"]),
        )
        commitment = dh(
            "BQRP/commitment/v2",
            control,
            dh("BQRP/control-proof/v2", bytes.fromhex(v["proof_hex"])),
        )
        anchor_ref = dh(
            "BQRP/direct-anchor-reference/v2",
            commitment,
            u64(v["anchor_height"]),
            bytes.fromhex(v["anchor_txid"])[::-1],
            u32(v["anchor_position"]),
        )
        outpoint = lp(txid) + lp(u32(v["vout"])) + lp(u64(v["amount_sats"]))
        context = dh(
            "BQRP/claim-context/v2",
            chain,
            bytes.fromhex(v["snapshot"]),
            bytes.fromhex(v["activation"]),
            outpoint,
            script,
            v["tier"].encode(),
            dest,
            u64(v["fee"]),
            anchor_ref,
        )
        self.assertEqual(vector["control_message_digest"], control.hex())
        self.assertEqual(vector["commitment_id"], commitment.hex())
        self.assertEqual(vector["claim_context_digest"], context.hex())
        self.assertEqual(anchor().opening.control_message(), control)
        self.assertEqual(anchor().commitment_id, commitment.hex())
        self.assertEqual(candidate().digest(), context.hex())

    def test_actual_prior_counterexample(self):
        def commitment(dest):
            return create_commitment(
                chain_id=CHAIN,
                outpoint=A,
                pq_destination_descriptor_hash=dest,
                control_proof_hash="12" * 32,
                expiry_height=1000000,
                salt=b"\x01" * 32,
            )

        low, high = sorted([commitment(DEST), commitment(OTHER)], key=lambda x: x.commitment_id)
        a = RegistryRecord(low, 900000, True, "ff" * 32)
        b = RegistryRecord(high, 900000, True, "00" * 32)
        for records in ([a, b], [b, a]):
            result = select_commitment(
                records, chain_id=CHAIN, outpoint=A, evaluation_height=910000, cutoff_height=905000
            )
            self.assertEqual(result.selected, b)
        missing = replace(a, anchor_txid=None)
        self.assertFalse(
            select_commitment(
                [missing],
                chain_id=CHAIN,
                outpoint=A,
                evaluation_height=910000,
                cutoff_height=905000,
            ).found
        )
        with self.assertRaises(ValidationError):
            select_commitment(
                [a, replace(b, anchor_txid=a.anchor_txid)],
                chain_id=CHAIN,
                outpoint=A,
                evaluation_height=910000,
                cutoff_height=905000,
            )

    def test_v2_binds_script_and_proof(self):
        a = anchor()
        self.assertNotEqual(
            a.opening.control_message(),
            replace(a.opening, script_pubkey=b"other").control_message(),
        )
        self.assertNotEqual(a.commitment_id, a.opening.commitment_id(b"not the same"))
        self.assertFalse(replace(a, proof=b"wrong").valid(905000, 4320))
        self.assertFalse(replace(a, verified=False).valid(905000, 4320))

    def test_t5_late_qualifying_proof_not_permanently_barred(self):
        m = model()
        m.advance(1_800_000)
        self.assertTrue(m.submit(candidate()))
        m.advance(1_802_016)
        self.assertEqual(m.finalized(A.key).tier, "T1")
        with self.assertRaises(ClaimError):
            m.submit(candidate())
        m.check_conservation()

    def test_ordinary_and_recovery_mutual_exclusion(self):
        m = model()
        with self.assertRaises(ClaimError):
            m.spend_normal((A.key,), ())
        with self.assertRaises(ClaimError):
            m.submit(candidate("T2", outpoint=B))
        output = Coin(OutPoint("99" * 32, 0, 199_000), SCRIPT)
        self.assertEqual(m.spend_normal((B.key,), (output,)), 1000)
        with self.assertRaises(ClaimError):
            m.spend_normal((B.key,), ())
        m.submit(candidate())
        m.advance(912016)
        m.check_conservation()

    def test_value_creation_and_reused_key_rejected_atomically(self):
        m = model()
        with self.assertRaises(ClaimError):
            m.spend_normal((B.key,), (Coin(OutPoint("99" * 32, 0, 200001), SCRIPT),))
        with self.assertRaises(ClaimError):
            m.spend_normal((B.key,), (Coin(A, SCRIPT),))
        self.assertEqual(
            m.spend_normal((B.key,), (Coin(OutPoint("99" * 32, 0, 199000), SCRIPT),)), 1000
        )
        m.check_conservation()

    def test_fixed_deadline_does_not_restart_on_higher_tier(self):
        m = model()
        low = candidate("T2", OTHER)
        m.submit(low)
        self.assertEqual(m.pending_deadline(A.key), 912016)
        m.advance(912015)
        high = candidate()
        m.submit(high)
        self.assertFalse(m.submit(high))
        self.assertEqual(m.pending_deadline(A.key), 912016)
        m.advance(912016)
        self.assertEqual(m.finalized(A.key), high)

    def test_late_superior_claim_rejected(self):
        m = model()
        low = candidate("T2", OTHER)
        m.submit(low)
        m.advance(912016)
        with self.assertRaises(ClaimError):
            m.submit(candidate())
        self.assertEqual(m.finalized(A.key), low)

    def test_tie_uses_anchor_location_not_commitment_hash(self):
        m = model()
        a = anchor(DEST, txid="ff" * 32)
        b = anchor(OTHER, txid="00" * 32)
        m.submit(candidate(a=a, destination=DEST))
        winner = candidate(a=b, destination=OTHER)
        m.submit(winner)
        m.advance(912016)
        self.assertEqual(m.finalized(A.key), winner)

    def test_claim_context_binds_fee_destination_and_branch(self):
        m = model()
        c = candidate()
        for altered in (
            replace(c, fee=999),
            replace(c, activation="00" * 32),
            replace(c, snapshot="00" * 32),
            replace(c, destination=OTHER),
            replace(c, verified_digest=None),
            replace(c, script_pubkey=b"wrong"),
        ):
            with self.assertRaises(ClaimError):
                m.submit(altered)
        self.assertIsNone(m.pending_deadline(A.key))
        self.assertTrue(m.submit(c))

    def test_direct_anchor_not_valid_when_late_unverified_or_wrong(self):
        m = model()
        for a in (
            anchor(height=904000),
            replace(anchor(), verified=False),
            replace(anchor(), commitment_id="00" * 32),
            anchor(OTHER),
        ):
            with self.assertRaises(ClaimError):
                m.submit(candidate(a=a))
        self.assertIsNone(m.pending_deadline(A.key))

    def test_branch_rebuild_not_an_undo_claim(self):
        first = model()
        first.submit(candidate())
        first.advance(912016)
        with self.assertRaises(ClaimError):
            first.advance(912015)
        rebuilt = model()
        self.assertIsNone(rebuilt.finalized(A.key))
        rebuilt.submit(candidate())
        rebuilt.advance(912016)
        rebuilt.check_conservation()

    def test_cutoff_not_presentation_controls_expiry(self):
        self.assertTrue(anchor().valid(905000, 4320))
        self.assertFalse(anchor().valid(1_000_001, 4320))
        self.assertFalse(anchor().valid(904319, 4320))

    def test_coin_rejects_empty_or_oversized_script(self):
        for script in (b"", b"x" * 10_001, "not bytes"):
            with self.assertRaises(ValidationError):
                Coin(A, script)

    def test_hardened_public_symbols_exported_from_package(self):
        import bqrp
        from bqrp import hardened

        for name in hardened.__all__:
            self.assertIn(name, bqrp.__all__)
            self.assertIs(getattr(bqrp, name), getattr(hardened, name))

    def test_t3_t4_are_not_core_supported(self):
        m = model()
        for tier in ("T3", "T4"):
            with self.assertRaises(ClaimError):
                candidate(tier=tier)
        self.assertIsNone(m.pending_deadline(A.key))


if __name__ == "__main__":
    unittest.main()
