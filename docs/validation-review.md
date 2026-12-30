# Review-hardening validation record

Attribution and date: prepared for Beyondgold21 Co., Ltd. during
AI-assisted maintainer review, with the local results below re-observed
on 2026-12-30 after the v2 narrow-profile cleanup. This is a validation
record, not an external or independent security audit, and it must not
be cited as one. (The v2 digest check in the test suite does use an
independently written `hashlib` reimplementation; that is a test
technique, not an independent audit of the design.)

Base commit: `39ff0c486e948084a42d06dc5418d1f04fc21223`
(beyondgold21/bqrp), plus the uncommitted, unreleased v2 narrow-profile
changes in the working tree at the time of the run. This is an
unreleased research revision. Do not describe the model as safe or
activated. No private keys, funds, mainnet or actual ownership proof
were involved. The v2 security claims remain unproven.

## Observed local results — 2026-12-30

- Python 3.12.3: `make check`, **114 tests PASS**, including the v2
  review regression tests and tests that the hardened public symbols
  are exported from the package and that `Coin` rejects an empty
  `script_pubkey`. Same-height rank uses anchor txid/position rather
  than commitment id. Missing/conflicting locations fail closed.
- `make demo`: historical v1 synthetic demonstration PASS. It is not
  the v2 profile.
- `make vectors`: historical v1 fixture unchanged byte-for-byte.
- v2 static control/commitment/context digests: separately reproduced
  by an independent `hashlib` implementation in
  `../tests/test_hardened.py`.
- `git diff --check`: PASS.
- ML-DSA example: **SKIP** in this environment (OpenSSL 3.0.13 found;
  ML-DSA-65 requires OpenSSL 3.5+). SKIP is not a pass; the example was
  not exercised in this run.
- Bitcoin Core regtest: **SKIP**; `bitcoind`/`bitcoin-cli` absent.
  SKIP is not a pass.
- markdownlint-cli2 0.25.0 with `.markdownlint-cli2.jsonc`: PASS
  (22 Markdown files, 0 issues).
- Ruff and mypy were not available in this environment and were
  **not** run for this record; CI configuration exists for them, but
  no local pass is claimed here.
- No BIP-322, T2 ZK, real anchor, destination signature, Bitcoin
  consensus or actual reorg proof verified. The classifier and proof
  verifier inputs are explicitly synthetic, not security primitives.
  Fee allocation is also unmodeled: conservation is gross
  (payout + fee), with no fee destination checked (see
  [state-machine.md](state-machine.md) §2).

## Public research release gate

Ready for critique only after the maintainer reviews this narrowed
scope and the explicit tradeoff: historical pre-activation theft is
outside core, v2 core is direct anchors only (batching is future
research), there is no standalone legacy-key revocation, and T5 is
dormant (legacy spend frozen; a later qualifying proof may claim;
never reallocated). Scope and all remaining P0 security claims are
listed in [review-profile-v2.md](review-profile-v2.md) and
[state-machine.md](state-machine.md). No institutional endorsement,
BIP assignment, wallet availability or protection is claimed.
