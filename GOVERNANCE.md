# Governance

This document describes how the BQRP repository is run today. It is
deliberately small: BQRP is an early research proposal, and pretending to
have the governance of a mature protocol project would be misleading.

## Maintainer

- **Maintainer and author:** Sheng Yen Chen (Beyondgold21 Co., Ltd.),
  <yen@beyondgold21.com>.
- The maintainer merges pull requests, triages issues, cuts document
  releases, and is responsible for Code of Conduct enforcement
  (see [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)).
- Additional maintainers may be added by public announcement in this file
  as the project grows; commit access is granted based on sustained,
  high-quality review contributions, not affiliation.

## Decision process

1. **Design questions are decided in public.** Substantive changes to the
   drafts require a GitHub issue describing the problem, the alternatives
   considered, and the prior art (see [CONTRIBUTING.md](CONTRIBUTING.md)).
   The decision and its reasoning are recorded in the issue/PR thread and
   summarized in [CHANGELOG.md](CHANGELOG.md).
2. **Rough consensus, maintainer tie-break.** The maintainer seeks
   agreement among informed reviewers. Where consensus does not emerge —
   as is likely for policy questions such as the dormant (T5) treatment
   of coins with no qualifying proof (legacy spend frozen, a later
   qualifying proof may claim, never reallocated) — the draft records
   the disagreement in its Open
   Questions section rather than declaring a winner.
3. **No silent parameter changes.** Provisional parameters (maturity
   periods, snapshot offsets, signature candidates) may only change with a
   documented trade-off analysis.
4. **Claims discipline.** The maintainer will reject changes that overstate
   the status of the drafts (for example, implying BIP assignment,
   endorsement, or deployment readiness), regardless of source.

## Relationship to the Bitcoin BIP process

- The files in `bips/` are **unnumbered BIP-style drafts** maintained in
  this repository for discussion. They have not been submitted to
  [bitcoin/bips](https://github.com/bitcoin/bips), have no BIP numbers, and
  their `Assigned:` field is intentionally `?`.
- The intended path, if review supports it, follows
  [BIP-2](https://github.com/bitcoin/bips/blob/master/bip-0002.mediawiki):
  first public discussion on the bitcoin-dev mailing list and/or
  Delving Bitcoin, incorporation of feedback, and only then a pull request
  to bitcoin/bips requesting number assignment from the BIP editors. The
  drafts omit a `Discussion:` field until a real thread exists; a link
  will be added at that point, not before.
- Nothing in this repository can activate anything on the Bitcoin network.
  Any future consensus change would require independent implementation,
  wallet and node-operator adoption, and the usual social consensus
  process, none of which this project controls.

## Releases

Document releases will be versioned (the first planned snapshot is
`0.1.0`, still unreleased) and recorded in [CHANGELOG.md](CHANGELOG.md).
A release means "this snapshot of the drafts is the one we are asking
people to review"; it does not mean the design is final, audited, or safe
to deploy.

## Funding and conflicts

BQRP is developed by Beyondgold21 Co., Ltd. as research. Contributors
should disclose relevant financial interests (for example, employment by a
wallet, custodian, or exchange affected by migration policy) when arguing
for design or policy positions. Disclosure does not disqualify an argument;
concealment undermines it.

## Changing this document

Changes to governance follow the same public process as design changes:
issue first, reasoning recorded, maintainer merges.
