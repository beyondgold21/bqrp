import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from bqrp.claims import claim_nullifier
from bqrp.cli import main, run_demo
from bqrp.commitment import control_proof_hash, create_commitment
from bqrp.hashing import tagged_hash
from bqrp.merkle import MerkleProof, MerkleProofStep, MerkleTree, verify_merkle_proof
from bqrp.types import OutPoint
from bqrp.vectors import build_test_vectors

VECTOR_PATH = (
    Path(__file__).resolve().parents[1]
    / "test-vectors"
    / "bqrp-test-vectors.json"
)


class VectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vectors = json.loads(VECTOR_PATH.read_text(encoding="utf-8"))

    def test_vector_file_matches_generator(self):
        self.assertEqual(self.vectors, build_test_vectors())

    def test_commitment_vector(self):
        data = self.vectors["commitment"]
        commitment = create_commitment(
            chain_id=data["chain_id"],
            outpoint=OutPoint(data["txid_display"], data["vout"], data["amount_sats"]),
            pq_destination_descriptor_hash=data["pq_destination_descriptor_hash"],
            control_proof_hash=data["control_proof_hash"],
            expiry_height=data["expiry_height"],
            salt=bytes.fromhex(data["salt_hex"]),
        )
        self.assertEqual(commitment.serialize().hex(), data["serialized_preimage_hex"])
        self.assertEqual(commitment.commitment_id, data["commitment_id"])
        self.assertEqual(
            control_proof_hash(bytes.fromhex(data["control_proof_hex"])),
            data["control_proof_hash"],
        )
        self.assertEqual(commitment.control_message_hex, data["control_message_hex"])

    def test_merkle_vector_and_proof(self):
        data = self.vectors["merkle"]
        tree = MerkleTree(data["commitment_ids"])
        self.assertEqual(tree.root, data["root"])
        proof = MerkleProof(
            leaf_index=data["proof_for_leaf_index"],
            leaf_count=data["leaf_count"],
            steps=tuple(
                MerkleProofStep(step["sibling_hash"], step["side"])
                for step in data["proof_steps"]
            ),
        )
        self.assertTrue(
            verify_merkle_proof(
                data["commitment_ids"][data["proof_for_leaf_index"]],
                proof,
                data["root"],
            )
        )

    def test_nullifier_vector(self):
        data = self.vectors["claim_nullifier"]
        commitment = self.vectors["commitment"]
        outpoint = OutPoint(
            data["txid_display"], data["vout"], commitment["amount_sats"]
        )
        self.assertEqual(
            claim_nullifier(
                data["chain_id"],
                data["snapshot_root"],
                data["activation_id"],
                outpoint,
            ),
            data["nullifier"],
        )

    def test_tagged_hash_vector(self):
        data = self.vectors["tagged_hash"]
        self.assertEqual(
            tagged_hash(data["tag"], bytes.fromhex(data["message_hex"])).hex(),
            data["digest"],
        )


class CliTests(unittest.TestCase):
    def test_demo_output_covers_end_to_end_flow(self):
        output = run_demo()
        for expected in (
            "non-normative toy prototype",
            "commitment_id:",
            "proof_valid:   True",
            "claim_payout:  249000 sats",
            "dormant_v1_toy_frozen: 100000 sats",
            "replayed:",
            "excluded:",
        ):
            self.assertIn(expected, output)

    def test_vectors_command_prints_json(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            exit_code = main(["vectors"])
        self.assertEqual(exit_code, 0)
        self.assertEqual(json.loads(stdout.getvalue())["schema"], "bqrp-test-vectors/v2")


if __name__ == "__main__":
    unittest.main()
