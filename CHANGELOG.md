# Changelog

All notable changes to the BQRP research drafts and reference prototype are
documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
for its document and prototype releases. Version numbers here describe this
repository only; they do not imply BIP assignment, network activation, or
community consensus.

## [Unreleased]

### v0.3.0-alpha.1 (unreleased engineering candidate)

- Add voluntary native P2WSH dual-authorization spend experiment with
  independent ML-DSA-65 key commitment and actual OpenSSL verification.
- Keep ordinary UTXO semantics; no snapshot ledger or emergency freeze
  enters the v0.3 candidate. Add independent byte fixture, adversarial
  unit tests and isolated real Bitcoin Core regtest.
- The v0.3 validator is not Bitcoin Core or activated consensus code.
  The v0.2.0 pre-release remains unchanged.

## [0.2.0] — 2026-12-30 (pre-release)

### Changed in narrow review profile v2

- Fix anchor location tie-breaking and fail closed on missing or contradictory metadata.
- Introduce script-bound v2 control and full-context claim digests; preserve v1 bytes.
- Model the activation-parent partition, fixed competition and dormant late-proof rights.
- Exclude standalone legacy-key revocation/supersession (a secretly
  derived legacy key cannot authenticate revocation), off-chain batches
  (batching is roadmap/future research; v2 core is direct anchors only),
  T3/T4 and historical replay. T5 is dormant: legacy spend frozen, a
  later qualifying proof may claim, never reallocated.
- Actual script/PQ proof checks, classifier, real consensus and rollback remain unimplemented.

### Added

- BQRP-1 "Shield": pre-commitment recovery registry draft
  (`bips/bqrp-1-shield.md`), with mandatory control-bound commitments so
  third-party griefing registrations are ineligible.
- BQRP-2 "Rescue": emergency freeze and snapshot-claim draft with tiered
  claim proofs (`bips/bqrp-2-rescue.md`).
- BQRP-3 "Continuity": evidence-graded theft excision and
  legitimate-transaction replay draft (`bips/bqrp-3-continuity.md`).
- Algorithm-agile post-quantum output sketch (hybrid classical + PQ
  signatures during transition; ML-DSA and SLH-DSA as provisional
  candidates, with SHRINCS/Waystone-class hash-based schemes noted as
  alternatives under active community discussion).
- Explicit scope statement: "lossless" means balance-preserving before
  fees and costs, and only for qualifying owners who can present proof a
  quantum attacker cannot forge. Exposed-key coins with no pre-commitment
  and no usable seed proof cannot be distinguished from
  attacker-controlled coins and are proposed to remain dormant (T5:
  legacy spend frozen, a later qualifying proof may claim), never
  reallocated and never replaced by new issuance.
- Community process documents: contribution, governance, security, and
  support policies.
- GitHub issue templates for design review, bug reports, prior-art
  submissions, and general questions.
- Continuous integration for the Python reference prototype (tests across
  Python 3.11–3.13, plus ruff and mypy) and Markdown linting / link
  checking.
- Implementation notes (`docs/implementation-notes.md`): snapshot archive
  root design, Bitcoin Core cross-check limits, and explicit design
  choices that commitments never reveal legacy public keys and missing
  registration data never blocks other owners' claims.
- Regtest anchor smoke test (`examples/regtest_smoke.py`): anchors a
  36-byte Shield-style OP_RETURN payload on an isolated Bitcoin Core
  regtest node; prints SKIP and exits 0 when Bitcoin Core is not
  installed. Not yet run against a real node in CI.
- ML-DSA-65 candidate-scheme demo (`examples/mldsa_demo.py`): real
  sign/verify of a BQRP-style claim message via OpenSSL 3.5+, with
  measured key/signature sizes; prints SKIP on older OpenSSL. ML-DSA-65
  remains a candidate only — BQRP stays algorithm-agile.
