# Contributing to BQRP

Thank you for reviewing the Bitcoin Quantum Recovery Protocol (BQRP) research
drafts. BQRP is published by Beyondgold21 Co., Ltd. to invite technical
scrutiny — especially criticism. The most valuable contributions are
counterexamples, prior art we missed, and reasons a mechanism would fail in
deployment.

Please read this document before opening an issue or pull request.

## Status and scope

- BQRP consists of three **unnumbered, BIP-style research drafts**
  (`bips/bqrp-1-shield.md`, `bips/bqrp-2-rescue.md`,
  `bips/bqrp-3-continuity.md`). They have **not** been submitted to the
  [bitcoin/bips](https://github.com/bitcoin/bips) repository, have **not**
  been assigned BIP numbers, and imply no community consensus.
- Nothing in this repository is activated on Bitcoin mainnet, and the
  reference prototype must never be used with real funds (see
  [SECURITY.md](SECURITY.md)).
- Discussion here is a pre-BIP design review. If a draft matures, the
  intended path is public discussion on the bitcoin-dev mailing list and/or
  Delving Bitcoin first, and only then a BIP submission following
  [BIP-2](https://github.com/bitcoin/bips/blob/master/bip-0002.mediawiki).
  See [GOVERNANCE.md](GOVERNANCE.md).

## Design-review process

1. **Open an issue first for design changes.** Use the *Design review*
   template. State the problem, the threat model you assume, which draft and
   section are affected, and what evidence would change your mind.
2. **Cite prior art.** Any proposal that overlaps existing work must cite it
   and explain the delta, with primary links, authors, and dates. At
   minimum, check BIP-360 (P2MR), BIP-361 (legacy signature sunset),
   PACTs (Dan Robinson, 2026-05-01), Bitcoin Quantum Parachute (Delving
   Bitcoin 3958), ES8 (Delving Bitcoin 3615), Waystone (Delving Bitcoin
   3789), Hourglass and the Delving Bitcoin 4062 rate-limit discussion,
   and the BitMEX Research canary proposal (April 2026). Use
   the *Prior art* template when you are mainly contributing a reference.
   "We were unaware of X" is a documentation bug; help us fix it.
3. **Separate mechanism from policy.** Cryptographic feasibility ("can an
   attacker forge this proof?") and social policy ("should dormant (T5)
   coins — legacy spend frozen, later qualifying proof may claim, never
   reallocated — stay claimable indefinitely?") are different questions. Label which one you are
   arguing.
4. **Mark provisional parameters.** Heights, maturities, signature choices,
   and proof-system parameters in these drafts are placeholders for
   discussion. Proposals to change them should include the trade-off, not
   just a new number.
5. **Expect slow, public iteration.** Maintainers will summarize design
   decisions in the issue or PR thread. A change is merged when the
   reasoning is recorded, not merely when the text is edited.

## Claims discipline

This repository is a technical venue, not a marketing channel.

- Do not add claims that BQRP is "quantum-proof", "guaranteed lossless",
  endorsed by Bitcoin developers, or ready for deployment. In BQRP,
  "lossless" means balance-preserving before fees and costs, and only for
  qualifying owners who can present proof a quantum attacker cannot
  forge; exposed coins with no qualifying proof presented are proposed
  to remain dormant (T5: legacy spend frozen, a later qualifying proof
  may claim, never reallocated).
- Do not use issues or PRs to promote tokens, products, or services.
- Quantitative claims (exposed supply, qubit estimates, proof sizes,
  migration timelines) must cite a primary or clearly identified secondary
  source with a date. Estimates in this field move quickly; undated numbers
  will be sent back.
- AI assistance is welcome for drafting and analysis, but the human
  contributor is responsible for verifying every citation and claim.
  Fabricated references are grounds for closing a PR without merge.

## Code and test requirements

The reference prototype exists to make the drafts concrete and falsifiable,
not to custody funds.

- Every behavioral change to prototype code needs a test. Run the suite
  before pushing:

  ```sh
  python -m unittest discover -s tests -v
  python -m compileall -q src tests examples
  ```

- New claim-tier logic must include negative tests: forged commitments,
  replayed nullifiers, destination substitution, and claims against
  outpoints outside the snapshot must all fail.
- Cryptographic primitives must come from reviewed libraries; do not
  hand-roll signature or hash constructions. If a construction is
  illustrative only, say so in code and docs.
- Test vectors that pin down serialization formats are especially welcome;
  note explicitly when a format is provisional.

## Commits and pull requests

- Keep PRs small and single-purpose. Documentation, draft-text, and code
  changes belong in separate PRs unless they are inseparable.
- Write commit messages in the imperative mood with a scoped prefix, e.g.
  `bqrp-2: clarify snapshot height selection` or
  `tests: add nullifier replay case`. Explain *why* in the body when the
  change is not obvious.
- Reference the issue your PR addresses. If there is no issue and the change
  is more than a typo, open one first.
- Markdown should pass the repository lint configuration and links must
  resolve; CI checks both.
- By contributing, you agree that your contribution is licensed under the
  repository's BSD-2-Clause license (see [LICENSE](LICENSE)).

## Conduct

Participation is governed by [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
Technical disagreement is expected and welcome; personal attacks are not.
