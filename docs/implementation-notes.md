# Implementation notes

Status: research draft. Nothing here is consensus code, a wallet, or a
reason to register a real commitment. The Python package is a
non-normative model of the claim logic; the examples below exercise
adjacent pieces (a regtest anchor, a candidate signature scheme) so
reviewers can see where the design meets real software and where it
does not yet.

## Narrow v2 synthetic model

The initial review profile now partitions the validated activation-parent
inventory; prior theft cannot be recovered. See [review-profile-v2.md](review-profile-v2.md)
and [state-machine.md](state-machine.md). The v1 archive, commitment format,
regtest smoke and ML-DSA example below are historical/adjacent experiments.
They do not implement the v2 proof or state-transition rules.
The v2 encodings are separate from the preserved v1 vectors.
No actual on-chain verification, script authorization or fork choice exists.

## Snapshot archive and root design

Rescue claims are made against a snapshot of the UTXO set at a chosen
height. For that snapshot to be usable by independent implementations,
it needs a canonical, reproducible commitment:

- **Archive contents.** For each UTXO in the snapshot: outpoint,
  amount in satoshis, scriptPubKey (or its hash, with the full script
  available for claim verification), coin height, and coinbase flag.
  Timelocks, maturity, and other script conditions must be preserved
  or explicitly handled by the claim rules; a snapshot that drops them
  silently changes who can claim what.
- **Canonical encoding.** Leaves are serialized with explicit
  length-prefixed fields and domain-separated tagged hashes (the same
  style as the commitment format), never ad-hoc JSON. Leaf order is
  sorted by outpoint so independent builders converge on the same
  root.
- **Archive root.** A Merkle root over the leaves, bound together
  with the network/genesis identity, snapshot height, and snapshot
  block hash into a single archive identifier. Claims and nullifiers
  additionally bind the snapshot root and the activation/fork
  identifier, because competing forks share a genesis block and a
  genesis-only domain separator does not prevent cross-fork replay.
- **Independent reconstruction.** Any full node must be able to
  rebuild the archive from block data and arrive at the same root.
  The root is only as trustworthy as that reconstruction; a
  self-consistent snapshot file proves nothing by itself.

The reference package's archive module models this construction at toy
scale. It is not a mainnet UTXO exporter and has not been benchmarked
against a full mainnet UTXO set (tens of millions of coins); resource
bounds, incremental updates, and proof sizes at that scale are open
work.

## Cross-checking against Bitcoin Core, and its limits

A locally built archive can be sanity-checked against a Bitcoin Core
node the operator already trusts to have validated consensus rules:

- `gettxoutsetinfo` reports the UTXO count, total amount, best block,
  and a MuHash of the UTXO set at the node's tip (or at a requested
  height in recent versions).
- Matching count and total amount against the archive is a useful
  smoke check, but it is **not** proof of set equality: different sets
  can share a count and a total.
- Core's MuHash and a BQRP archive root are different commitments over
  differently encoded data; they cannot be compared directly. A real
  cross-check requires either reimplementing MuHash over the archive
  contents or rebuilding the archive root from Core-served block data
  and comparing roots.
- Historical snapshots need the node to serve old blocks (not pruned
  away) and, for UTXO-set queries at past heights, an index or a
  replay from genesis. The replay path must handle historical special
  cases (for example BIP-30 duplicate coinbases) that a regtest-only
  exercise never sees.

In short: Core cross-checks catch gross construction bugs. They do not
replace independent reconstruction, and they do not make a snapshot
canonical — only the social/consensus process that adopts a snapshot
height does that.

## Regtest anchor smoke test

`examples/regtest_smoke.py` exercises the Shield anchor format against
a real Bitcoin Core node, in isolation:

```bash
python3 examples/regtest_smoke.py
```

- Finds `bitcoind`/`bitcoin-cli` via `$BITCOIND`/`$BITCOIN_CLI` or
  `PATH`. If Bitcoin Core is not installed it prints `SKIP` and exits
  0; a SKIP means the path was not exercised, not that it passed.
- Starts a regtest node in a temporary data directory on a free local
  port, hard-asserts the chain is `regtest` before any wallet or
  transaction action, mines 101 blocks, and anchors a 36-byte
  OP_RETURN payload (`BQRP` magic + 32-byte commitment hash) in a real
  regtest transaction.
- Mines one more block, verifies the anchor transaction is confirmed
  in that block, sanity-checks `gettxoutsetinfo`, then stops the node
  and deletes the data directory (`--keep-datadir` preserves it for
  debugging).

Honest limits: this script has **not** been run against a real Bitcoin
Core node in CI (the CI environment has no `bitcoind`), and the control
proof inside the demo commitment is a placeholder, not a BIP-322
proof. It validates anchor transaction construction and confirmation
plumbing only. It never touches mainnet and must never be pointed at
real funds.

## ML-DSA-65 candidate-scheme demo

`examples/mldsa_demo.py` signs and verifies a BQRP-style claim message
with real ML-DSA-65 (FIPS 204) through the OpenSSL command line:

```bash
python3 examples/mldsa_demo.py
```

- Requires OpenSSL 3.5+ with ML-DSA support. On older OpenSSL it
  prints `SKIP` with the version found and exits 0.
- Generates a throwaway keypair in a temporary directory, signs a
  domain-separated claim message binding snapshot root, activation
  identifier, outpoint, amount, and destination descriptor hash,
  verifies it, and confirms a tampered amount is rejected.
- Prints measured sizes. ML-DSA-65 raw public keys are 1,952 bytes
  and signatures are 3,309 bytes — roughly two orders of magnitude
  larger than a Schnorr signature. At claim scale that means witness
  weight, fee, and validation-cost questions that a consensus design
  must budget explicitly; it is one reason BQRP does not mandate
  ML-DSA-65.

ML-DSA-65 is a candidate, not the answer. BQRP commitments bind a
destination *descriptor* hash so the algorithm/policy choice (ML-DSA,
SLH-DSA, SHRINCS/Waystone-direction hash-based designs, or hybrids)
can follow Bitcoin's broader post-quantum output work instead of being
frozen by this proposal. Demo keys are deleted with the temporary
directory and must never hold real funds.

## Design choices: no key revelation, no global fail-closed

Two failure modes in envelope-style recovery designs are worth calling
out explicitly, because BQRP deliberately avoids both:

1. **Commitments must not reveal legacy public keys.** For
   hash-hidden outputs (P2PKH, P2WPKH, and similar), the public key
   is protected by a hash until spend time. A registration scheme
   that publishes a signed envelope containing the legacy public key
   converts a hash-hidden coin into an exposed-key coin — the
   registration itself creates the quantum target it was meant to
   protect against. BQRP Shield commitments are salted hashes binding
   the outpoint, amount, destination descriptor hash, expiry, and the
   *hash* of a control proof. The proof (for example a BIP-322
   message signature) is revealed only at claim time, after the
   emergency, when the anchored commitment already proves it existed
   before the cutoff. Registration reveals neither the public key nor
   which UTXO was registered.
2. **Missing data must not block everyone.** If recovery requires
   *every* identified anchor's off-chain data to be available, anyone
   can halt recovery for the whole system by anchoring junk whose
   data is never published — a cheap, permanent denial of service.
   BQRP instead treats each claim independently: v2 core anchors are
   direct and publicly enumerable (batch roots are historical v1 /
   future research and are ineligible in v2), and a challenge window
   lets an earlier valid control-bound commitment prevail over a later
   one in competition. That competition outcome is not revocation:
   there is no standalone legacy-key revocation in the core, because a
   secretly derived legacy key cannot authenticate it. An unavailable or
   invalid registration harms only itself; it cannot freeze other
   owners' claims.

Both properties are load-bearing. A future revision that weakens
either one — for example by publishing control proofs at registration
time, or by making claim finalization depend on global data
availability — should be treated as a breaking design change and
reviewed as such.

## SKIP is not PASS

The two optional examples above can exit 0 without exercising anything.
This is deliberate — casual readers and CI without Bitcoin Core or a
new OpenSSL should not be blocked — but it must never be reported as
success:

- `examples/regtest_smoke.py` prints `SKIP` and exits 0 when Bitcoin
  Core is not found. A `SKIP` means no regtest node was started, no
  anchor transaction was constructed, and nothing about the anchor
  format was validated in that run.
- `examples/mldsa_demo.py` prints `SKIP` and exits 0 when OpenSSL is
  missing, older than 3.5, or unable to generate ML-DSA-65 keys. A
  `SKIP` means no ML-DSA signature was produced or verified in that
  run.
- Exit code 0 from either script therefore means only "did not fail".
  A pass is the script's real success output in an environment that
  has the dependency. CI does not run these examples as passes, and
  neither should a reviewer, a release note, or a status table.
- When reporting results, write `SKIP` explicitly with the missing
  dependency (and version, where the script prints one), or quote the
  real output. "All examples pass" based on `SKIP` output is a false
  claim about this repository.

The unit test suite (`make check`) has no equivalent skip path for its
core assertions: a green run means those toy-model tests actually ran.
It still proves bookkeeping only, for the reasons in the
[state machine](state-machine.md) and [review profile v2](review-profile-v2.md). Reproduction steps for
reviewers are collected in the [review checklist](review-checklist.md).

## Test vectors

Deterministic test vectors live at
[`test-vectors/bqrp-test-vectors.json`](../test-vectors/bqrp-test-vectors.json)
(schema `bqrp-test-vectors/v2`), generated from fixed public inputs by
`src/bqrp/vectors.py`:

```bash
make vectors
git diff -- test-vectors/bqrp-test-vectors.json
```

- `make vectors` regenerates the file; on an unmodified checkout the
  diff must be empty. The test suite enforces this
  (`test_vector_file_matches_generator`), so an encoding change that
  is not accompanied by regenerated vectors fails `make check`.
- Coverage is narrow: one tagged hash, one commitment (including
  control-message and serialized-preimage hex), one three-leaf Merkle
  tree with an inclusion proof, and one claim nullifier. There are no
  vectors for the snapshot archive, registry selection, claim-ledger
  transitions, or Continuity replay, and no invalid/adversarial
  vectors. Independent implementations can check byte-level agreement
  for the covered encodings and nothing more.
- All salts and control proofs in the vectors are fixed public test
  data. They must never be used for a real commitment.
- The vectors pin this toy model's provisional encodings for review
  and regression testing. They are not a frozen consensus format, and
  matching them does not make an implementation consensus-compatible,
  because no consensus format exists yet.

## Encoding versions are frozen for this draft

Every domain-separation tag and format string in the prototype carries
an explicit version, and those versions are **frozen for this draft**:
changing any byte layout, field order, or tag meaning under the same
version string is a breaking change that must instead introduce a new
version, regenerate the test vectors, and be called out in the
changelog. Silent redefinition would make previously anchored
commitments and published vectors ambiguous — exactly the failure the
version strings exist to prevent.

| Encoding | Version string |
| --- | --- |
| Commitment | `BQRP/commitment/v1` (commitment version 1) |
| Control message | `BQRP/control-message/v1` |
| Control-proof hash | `BQRP/control-proof/v1` |
| Destination descriptor hash | `BQRP/pq-destination-descriptor/v1` |
| Claim nullifier | `BQRP/claim-nullifier/v1` |
| Merkle leaf / node / root (historical v1 batching; not v2 core) | `BQRP/merkle-leaf/v1`, `BQRP/merkle-node/v1`, `BQRP/merkle-root/v1` |
| Archive coin / empty root / archive ID | `BQRP/archive-coin/v1`, `BQRP/archive-empty/v1`, `BQRP/archive/v1` |
| Snapshot archive format | `bqrp-snapshot-archive/v1` |
| Test-vector schema | `bqrp-test-vectors/v2` |

"Frozen for this draft" is not "frozen as a standard". These encodings
remain provisional, non-normative, and unreviewed as consensus formats
(specification §8.2, §16); a future byte-level specification may
replace all of them, under new version strings, before any activation.
What the freeze guarantees is narrower: within this repository, a
given version string always means the same bytes, so reviewers,
vectors, and any independent implementation of the toy model are
talking about the same thing.
