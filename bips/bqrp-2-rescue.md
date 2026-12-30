```
BIP: ?
Layer: Consensus (research draft)
Title: BQRP-2: Emergency Freeze and Snapshot Claims
Authors: Sheng Yen Chen <yen@beyondgold21.com>
Status: Draft
Type: Specification
Assigned: ?
License: BSD-2-Clause
Version: 0.1.0-dev (unreleased)
```

> **Status note.** This is an unnumbered, BIP-style research draft maintained
> by Beyondgold21 Co., Ltd. for public discussion. It has **not** been
> submitted to the bitcoin/bips repository, has **not** been assigned a BIP
> number, and must not be cited as an assigned BIP. A `Discussion:` field
> will be added only when a real bitcoin-dev or Delving Bitcoin thread
> exists. Dependencies on other proposals are explained in the text;
> listing them does not imply their authors endorse BQRP. This draft does
> **not** claim soft-fork compatibility: as specified, Rescue is likely a
> hard fork / new chain requiring explicit social coordination, unless a
> soft-fork formulation is proven.

## Abstract

This document specifies BQRP-2 "Rescue", an emergency procedure for the
case where a cryptographically relevant quantum computer (CRQC) can derive
secp256k1 private keys from exposed public keys *before* Bitcoin has
completed a post-quantum (PQ) consensus upgrade and migration. Rescue has
three phases: (1) an evidence-triggered **freeze** of the most exposed
legacy outputs to stop theft from expanding; (2) a **snapshot** of the
UTXO set at a pre-attack height; and (3) **tiered claims** that let owners
move snapshot balances into PQ outputs using proof a quantum attacker
cannot forge — a pre-registered commitment (BQRP-1), a zero-knowledge
proof of wallet-seed knowledge, a commit-reveal procedure for unexposed
public keys, or tightly limited custodian attestation.

Coins that cannot be proven by any tier — exposed-key coins with no
pre-commitment and no usable seed proof — remain frozen. They are not
reallocated and not replaced by new issuance. "Lossless" in BQRP means
**balance-preserving before fees and costs, and only for qualifying
owners**; claim fees and migration costs are real. That scope limit is
stated explicitly throughout.

## Copyright

This document is licensed under the BSD-2-Clause license.

## Motivation

The planned-migration path (PQ output type, voluntary migration, legacy
sunset as in BIP-361) is the right primary strategy. Its weakness is
timing: it assumes the community gets years of warning and completes
migration before a CRQC exists. If a break arrives suddenly — or is
achieved secretly and used against dormant exposed coins before discovery
— legacy signatures become forgeable while most coins still sit in legacy
outputs.

In that world, three naive responses all fail:

- **Do nothing**: the attacker drains exposed outputs and can dump
  millions of dormant coins, including early P2PK outputs.
- **Full-chain rollback**: rewinding to a pre-attack state destroys
  finality for every legitimate transaction in the window, and does not
  even solve ownership — the attacker still holds derived keys on the
  rewound chain.
- **Claim by legacy private key**: indistinguishable from the attacker,
  who holds the same key.

Rescue is the middle path: freeze first, then restore balances from a
pre-attack snapshot to owners who can prove ownership with evidence the
attacker cannot compute. Its individual mechanisms are **not novel**, and
this draft does not claim otherwise. Direct prior art includes BIP-360
(P2MR hidden-key outputs; Hunter Beast, Ethan Heilman, Isabel Foxen Duke,
draft merged February 2026), BIP-361 (sunset and rescue concepts; Jameson
Lopp et al., draft 2026), PACTs (Dan Robinson, 2026-05-01), Bitcoin
Quantum Parachute (Ali Mizani, Delving Bitcoin 3958, 2026-12-22), ES8
evidence-graded settlement (Jonathan Bulkeley, Delving Bitcoin 3615,
December 2026), Hourglass rate-limiting (Hunter Beast and Michael Casey,
2025-04-29) and the Delving Bitcoin 4062 rate-limit discussion, the
BitMEX Research canary proposal (April 2026), and Waystone/SHRINCS
(Delving Bitcoin 3789) for the PQ destination. Rescue's narrower claim is
the composition: evidence-triggered freeze, snapshot, and tiered claims
bound to the snapshot and activation, with BQRP-1's control-bound
commitment registry as the strongest tier. Where Rescue overlaps prior
proposals, the intent is composition or interoperability, not
replacement; prior-art corrections are solicited.

## Specification

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT",
"SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this
document are to be interpreted as described in RFC 2119.

All numeric parameters are **provisional** placeholders for review.

### Threat model and alert levels

Attacker capability is graded by key-derivation time: **Q1** (days to
weeks per key; dormant exposed coins at risk), **Q2** (hours; mass theft
of exposed coins, spend-time exposure races), **Q3** (minutes; mempool
front-running of any legacy spend). Claim tiers valid at Q1/Q2 may be
unsafe at Q3 and MUST be gated accordingly.

Alert levels MUST be triggered by verifiable cryptographic evidence, not
by declarations or media reports:

- **WATCH**: hardware milestones or sharply revised resource estimates.
  Wallets warn; custodians publish migration timelines. No consensus
  action.
- **ALERT**: a quantum canary is spent, or a verifiable key-derivation
  proof is published. Emergency freeze activation begins (below).
- **BREACH**: cryptographic/canary-grade evidence of theft on-chain (for
  example a canary spend or a verifiable key-derivation proof tied to
  actual spends). Heuristic patterns — clustered movement of long-dormant
  exposed outputs, behavior inconsistent with past owners — are suspicion,
  not proof, and MUST NOT by themselves trigger BREACH or snapshot
  selection. Snapshot claims open.

**Quantum canaries** are community-maintained exposed-key UTXOs whose
private keys are generated by multi-party ceremony so no single party
knows them, funded with a bounty-sized amount. Spending a canary, or
signing a public challenge with its key, is evidence that derivation has
been achieved (or that a ceremony was compromised; multiple independent
canaries cross-check this). The canary-spend height `H_canary` anchors
snapshot selection. Canary triggers are prior art, not a BQRP invention:
BitMEX Research proposed a canary-fund soft fork in April 2026 (see
References), and BQP (Delving Bitcoin 3958) also uses a canary trigger.
Known weakness, noted by BitMEX's authors: a capable attacker can ignore
the canary and steal other coins first, so a canary detects only an
attacker who chooses to be seen; BREACH evidence must not depend on the
canary alone.

### Emergency freeze

At activation height `H_act` of the emergency rules. As specified, these
rules are **likely a hard fork / new chain requiring explicit social
coordination** — they redefine which spends are valid and introduce a
snapshot state transition that non-adopting nodes will not follow —
unless a soft-fork formulation is proven. This draft does not claim
soft-fork compatibility:

- Exposed-key legacy outputs (P2PK, reused-address balances, Taproot
  key-path outputs) MUST NOT be spendable by legacy signatures alone.
  Freeze first; claims open later. Stopping theft takes priority over
  restoring liquidity.
- Unexposed-key legacy outputs (never-spent hashed addresses) MAY remain
  spendable only into PQ outputs, subject to the Q-level: at Q3 this
  exception MUST be disabled, because spend-time key exposure can be
  front-run.
- PQ and hybrid outputs are unaffected.
- Lightning and other time-locked contracts: HTLC and similar deadlines
  that would expire during the freeze SHOULD be extended by consensus
  rule so the freeze itself does not cause forfeiture. The exact
  mechanism needs dedicated review and is an open question.

Emergency software SHOULD be written, reviewed, and shipped *before* it is
needed, so activation is a configuration decision by node operators rather
than crisis programming.

### Snapshot

- The snapshot height defaults to
  `H_snap = min(H_canary, first decisive-theft height) - 1,008`
  (provisional ~1-week safety margin for detection delay), where
  "decisive theft" means cryptographic/canary-grade proven theft as
  defined in BQRP-3 — not heuristic suspicion. The margin and the
  decisive-evidence definition are governance-sensitive parameters and
  MUST be fixed by the activating rules, not adjusted ad hoc.
- The UTXO set at `H_snap` is serialized canonically; its Merkle root is
  committed in the activation block so light clients can verify claim
  eligibility.
- Transactions between `H_snap` and `H_act` are outside Rescue proper.
  BQRP-3 (selective excision and replay) is an independent research
  note (specification Appendix A, §10), **not part of the core
  proposal**: it makes no claim to identify general quantum theft,
  treats only canary-grade evidence as decisive, and replays
  everything else as legitimate by default. Rescue alone treats the
  snapshot as authoritative and leaves post-snapshot legitimate
  activity to be re-established by claims.

### Claim tiers

Every claim MUST bind its full claim context inside the proof, so neither
miners, relayers, nor fee sponsors can redirect funds or replay a claim
in a different recovery. The bound context includes, at minimum: the
snapshot Merkle root, the **activation/fork identifier** (a hash of the
activating rule set and activation block), the chain genesis hash, the
outpoint, the snapshot amount, a hash of the snapshot `scriptPubKey`, the
PQ destination descriptor hash, and the claim tier. Genesis hash alone
is **not sufficient**: competing post-activation forks share the same
genesis, so claims and nullifiers that bind only genesis could be
replayed across forks with different snapshots or rules.

Each outpoint yields a unique nullifier derived as a tagged hash over
length-prefixed fields in exactly this order (matching the reference
prototype in `src/bqrp/claims.py`):
`TaggedHash("BQRP/claim-nullifier/v1", len(chain_id_internal) ||
chain_id_internal || len(snapshot_root) || snapshot_root ||
len(activation_id) || activation_id || len(txid_internal) ||
txid_internal || len(vout_u32) || vout_u32)`, where `chain_id_internal`
and `txid_internal` are internal byte order (display hex reversed) and
`vout_u32` is the 4-byte big-endian output index. The amount is
excluded so inconsistent amount claims cannot mint distinct nullifiers
for the same outpoint. The nullifier is recorded on
claim to prevent double-claims. Claim amount equals snapshot amount minus
fees ("lossless" is balance-preserving *before* fees and costs); fee
sponsorship by third parties MUST NOT be able to alter the destination.
Batch claims of many UTXOs under one proof SHOULD be supported.

- **T1 — Pre-commitment claim.** The claimant reveals a BQRP-1 commitment
  preimage (salt, PQ destination, expiry, and the control proof whose
  hash is bound in the commitment), its anchor proof (direct or Merkle
  path, with batch data publicly available), and shows it is the earliest
  **valid control-bound** matured commitment for the outpoint
  (`anchor_height + maturity <= H_cutoff`). Non-control-bound griefing
  commitments are ineligible and do not block this claim. This is the
  only trustless tier that works for exposed-key coins without seed
  knowledge.
- **T2 — Zero-knowledge seed proof.** The claimant proves knowledge of
  seed material deriving the key controlling the snapshot output, bound
  to the PQ destination and nullifier — without revealing the seed. An
  attacker who derived only the leaf private key cannot produce this
  proof. **Initial scope is exactly one verifiable HD profile:** a
  **BIP-39 mnemonic of 12 or 24 words**, with the **optional BIP-39
  passphrase explicitly excluded** (the seed is derived with the empty
  passphrase), and **BIP-32 derivation at the BIP-44 legacy path
  `m/44'/0'/0'/0/i`**, where `i` is the non-hardened address index
  (permitted range a provisional circuit parameter). Everything else
  is out of initial scope, however common: 15-, 18-, and 21-word
  mnemonics; passphrase-protected seeds; other accounts or the change
  branch (`m/44'/0'/0'/1/i`); SegWit and Taproot derivation paths;
  other wallet seed formats (for example Electrum or SLIP-39); raw
  private keys; and multisig policies. Such holders must use another
  tier or remain unclaimable under initial T2. Additional profiles may
  be added only as separately specified, separately audited
  statements; a generic "any HD wallet" T2 claim MUST NOT be accepted.
  The proof system MUST have transparent setup and post-quantum
  soundness (hash-based/STARK-class). Current prototypes are expensive
  (tens of seconds, megabyte-scale proofs), so batch aggregation and
  per-block verification weight limits are REQUIRED to prevent DoS. T2
  needs years of public circuit review before activation; a circuit
  bug would allow forged claims.
- **T3 — Commit-reveal for unexposed keys (non-normative /
  experimental).** For outputs whose public key
  was never revealed: first anchor a commitment binding the **full claim
  context** — snapshot root, activation/fork identifier, genesis hash,
  outpoint, snapshot amount, snapshot `scriptPubKey` hash, PQ destination
  descriptor hash, tier, and salt — as a tagged hash over length-prefixed
  fields; wait a provisional 6 blocks; then reveal the public key, legacy
  signature, and salt. The claim executes only to the pre-committed
  destination and only for the bound outpoint/snapshot/fork; a commitment
  that binds only the destination is invalid, because it could be
  replayed or re-pointed across outpoints, snapshots, or forks. An
  attacker who derives the key after reveal cannot change the buried
  destination. T3 is valid only while derivation is slower than
  confirmation (Q1/Q2) and MUST be disabled at Q3. "Unexposed" here can
  only mean unexposed on-chain: off-chain exposure (shared xpubs,
  custodian records, backups, screenshots) is unobservable, tier
  eligibility and freeze scope MUST rest only on observable on-chain
  data plus independently provable evidence, and unexposed-on-chain
  MUST NOT be treated as safe (specification §6.1). That is a further
  reason T3 is non-normative and experimental, not a core tier.
- **T4 — Custodian / multisig attestation (non-normative /
  experimental; restricted fallback).** Only
  for publicly identifiable custodial UTXOs (exchanges, ETF custodians)
  and multisig outputs with at least one uncompromised key. The custodian
  signs the claim with a PQ key and publishes liability proofs (e.g. a
  Merkle sum tree) so customers can verify their share. T4 MUST NOT be
  available for ordinary individual UTXOs; a general attestation path
  would become a centralized confiscation/allocation power. Stated
  plainly: **T4 is a trusted-gatekeeper mechanism, not a trustless
  proof.** Whoever defines the eligible custodian set, and each custodian
  attesting for its customers, must be trusted not to attest falsely,
  favor some customers, or be coerced. Liability proofs bound that trust;
  they do not remove it. Any activation including T4 is making an
  explicit social decision to trust those gatekeepers for that slice of
  supply.
- **T5 — Unprovable: frozen.** Exposed-key outputs with no T1/T2
  eligibility, and outputs whose owners lost all proof material, remain
  frozen: counted in issued supply, never reallocated, never replaced.
  Any "claim by legacy key" opening would hand these coins to the
  attacker; reallocation would create a political allocation authority
  and break monetary neutrality.

T1 and T2 claims SHOULD have no claim deadline; their security does not
decay, and there MUST NOT be a "claim by deadline or forfeit" rule. This
is distinct from a Shield commitment's `expiry_height`: expiry bounds how
long a commitment may be *relied upon*. If the emergency cutoff/snapshot
height is at or before `expiry_height`, the T1 claim may be presented at
any later height with no deadline. If `expiry_height` passes before any
emergency cutoff, the commitment lapses and the holder must renew it;
an expired-before-cutoff commitment confers no T1 rights.

**Claim competition.** When multiple tiers claim the same outpoint,
precedence is T1 (earliest valid control-bound commitment with
publicly available data) over T2 over T3 over T4, and within a tier
the earliest valid claim wins; invalid claims block nothing. Claims
are provisional during a competition window (the T1 claim challenge
window; provisionally the same 2,016 blocks from recording for
T2–T4), during which a higher-precedence valid claim supersedes. The
nullifier is consumed only at finalization, exactly one claim per
outpoint/snapshot/fork ever finalizes, and a finalized claim cannot
be superseded. Rejected or superseded claims release their pending
nullifier and eligible re-claim is permitted; revocation of a Shield
commitment is recognized only before `H_cutoff` and never after the
snapshot, and a destination change is a new commitment. Tie-breaking
(earlier anchor height, then anchor txid lexicographic) and full
deadline/re-claim rules are specified in specification §9.7 and are
provisional.

### Underspecified state transition

This draft does **not** yet specify a complete consensus state
transition, and it cannot be implemented as consensus rules as written.
The following are explicitly underspecified and MUST be specified and
reviewed before any activation is contemplated:

- canonical snapshot serialization and UTXO-set commitment format
  (tree structure, leaf encoding, proof format for light clients);
- claim transaction format: inputs, witness structure, any new opcodes
  or script versions, and how each tier's proof is encoded and verified;
- the PQ output script/descriptor format claims pay to, including hybrid
  authorization rules;
- fee, weight, and per-block verification-cost accounting for large PQ
  signatures and T2 proofs, including fee-sponsorship mechanics;
- nullifier-set storage, pruning, and reorg handling;
- the precise, deterministic classification of "exposed-key" outputs for
  the freeze, computable from public chain data alone;
- activation mechanism and signalling, reorg rules around `H_snap` and
  `H_act`, and replay protection between adopting and non-adopting
  chains;
- treatment of Lightning channels and other time-locked contracts during
  the freeze;
- mempool and relay policy for claims, and wallet/explorer display of
  claim status.

Reviewers should treat any claim that Rescue is "ready" as false until
these are specified with test vectors and at least one independent
implementation.

### Algorithm agility

PQ destinations are identified by algorithm-tagged descriptors (see
BQRP-1). Candidate signature families include ML-DSA (FIPS 204), SLH-DSA
(FIPS 205), and hash-based designs such as SHRINCS/Waystone; hybrid
classical+PQ authorization SHOULD be the transition default. Rescue does
not mandate a scheme; it mandates that claim proofs bind whatever
destination descriptor the activating rules recognize.

## Rationale

**Freeze before claims.** Claims machinery (especially T2) will not be
ready on day one. A freeze that ships first caps the damage; claims can
open weeks or months later without additional loss.

**Snapshot over rollback.** A snapshot restores *balances* without
pretending history did not happen. Whether legitimate post-snapshot
transactions could additionally be replayed is the subject of the
BQRP-3 research note (Appendix A), which is not part of this core
proposal and on which Rescue does not depend.

**Tiered proof instead of one mechanism.** No single proof covers exposed
P2PK coins, HD-wallet coins, unexposed hashed addresses, and custodial
balances. Tiers let each class use the strongest evidence available, and
make the residual unprovable class (T5) explicit instead of hiding it.

**Why permanent freeze for T5 is on the table.** It is the most
controversial choice here. The alternatives — letting the attacker take
the coins, or reallocating them by committee — are worse for neutrality
and market overhang. Whether freeze must be *permanent*, or should leave
room for future proof techniques, is an open question this draft does not
pretend to settle.

## Backwards Compatibility

- Rescue as specified is **likely a hard fork / new chain**, not a soft
  fork: it invalidates previously valid spends, introduces a snapshot
  state transition, and adds claim rules non-adopting nodes will not
  follow. Unless a soft-fork formulation is proven, activation requires
  explicit social coordination among node operators, miners, exchanges,
  and users. Non-adopting nodes would follow a chain where legacy spends
  (including theft) remain valid. Ticker assignment in a split is a
  market/social outcome outside this document's control. This draft does
  not claim otherwise.
- Replay protection between pre- and post-activation rules is REQUIRED:
  new sighash domain and transaction versioning, so claims and legacy
  transactions cannot be replayed across chains.
- Rescue composes with BIP-361's sunset if migration is already underway:
  the sunset schedule defines `H_cutoff` for T1 eligibility, and Rescue
  accelerates the end state under emergency conditions.

## Reference Implementation

A Python reference prototype in this repository models snapshot
construction, nullifiers, and T1/T3 claim validation with negative tests
(forgery, replay, redirection, out-of-snapshot claims). T2 is modeled only
as an interface; no production ZK circuit is included. The prototype is
unaudited and must not be used with mainnet funds.

## Security Considerations

- **False-alarm freeze.** A fake breach claim must not be able to freeze
  the network. Hence evidence-based triggers (canaries, decisive-grade proven theft)
  and pre-shipped, opt-in activation by node operators. Residual risk:
  canary ceremony compromise; mitigated by multiple independent canaries.
- **Secret theft before detection.** The snapshot margin (provisional
  1,008 blocks) may be too small if theft was disguised for months.
  Larger margins harm more legitimate post-snapshot activity. This
  trade-off is inherent; BQRP-3's classification rules carry much of the
  weight.
- **Claim front-running and cross-fork replay.** Binding the full claim
  context (snapshot root, activation/fork identifier, outpoint, amount,
  script hash, destination) inside every proof and nullifier makes
  redirection and cross-fork/cross-snapshot replay cryptographically
  infeasible; binding only the genesis hash would not, because competing
  forks share it. Relayers can only censor, not steal. Censorship
  resistance relies on permissionless relay and miner inclusion, as
  usual.
- **T2 circuit soundness.** A bug in the seed-proof circuit could allow
  claiming arbitrary snapshot outputs. Transparent setup, public test
  vectors, long review, and verification weight caps are mandatory
  mitigations, not optional hardening.
- **T4 abuse and gatekeeper trust.** Custodian attestation is the
  centralization risk, and T4 is a trusted-gatekeeper tier by design:
  the eligible-set definer and each attesting custodian must be trusted.
  Restricting T4 to publicly identifiable custodial outputs with published
  liability proofs bounds, but does not eliminate, custodian dishonesty
  or coercion. Customer recourse there is legal, not cryptographic.
- **Privacy.** Claims publicly link snapshot UTXOs to PQ destinations, as
  migration transactions do. Batch claims link a wallet's UTXOs together;
  wallets SHOULD offer split claims with linkage warnings. T2 proofs MUST
  NOT leak seed material or unnecessary derivation-path information.
- **DoS via large PQ signatures and proofs.** PQ witnesses are kilobytes,
  T2 proofs potentially megabytes. Weight accounting MUST price
  verification cost, with per-block caps, or the claim period becomes a
  denial-of-service vector.

## Open Questions

1. What evidence standard and snapshot margin should the activating rules
   fix, and who bears the cost if the margin is wrong?
2. Is permanent T5 freeze acceptable, or should the rules preserve a path
   for future proof techniques to unfreeze?
3. Can T2 seed proofs be made practical (proof size, verification cost,
   hardware-wallet proving) on a realistic timeline?
4. How are Lightning channels and other time-locked contracts treated
   during a freeze without creating forfeiture or theft vectors?
5. What identifies a "publicly identifiable custodial UTXO" for T4, and
   who maintains that set? (This draft's position: whoever does so *is*
   a trusted gatekeeper for that slice of supply; the question is whether
   that trust is acceptable and how it is bounded, not whether it
   exists.)
6. At Q3, is any legacy-spend exception survivable, or must the freeze be
   total for all legacy outputs?

## References

Primary prior art and dependencies. BQRP's individual mechanisms build on
this work; listing a proposal here does not imply its authors endorse BQRP.

- BIP-2, "Updated BIP Process":
  <https://github.com/bitcoin/bips/blob/master/bip-0002.mediawiki>
- BIP-32, "Hierarchical Deterministic Wallets":
  <https://github.com/bitcoin/bips/blob/master/bip-0032.mediawiki>
- BIP-39, "Mnemonic code for generating deterministic keys":
  <https://github.com/bitcoin/bips/blob/master/bip-0039.mediawiki>
- BIP-44, "Multi-Account Hierarchy for Deterministic Wallets":
  <https://github.com/bitcoin/bips/blob/master/bip-0044.mediawiki>
- BIP-322, "Generic Signed Message Format":
  <https://github.com/bitcoin/bips/blob/master/bip-0322.mediawiki>
- BIP-340, "Schnorr Signatures for secp256k1" (tagged hashes):
  <https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki>
- BIP-360, "Pay-to-Merkle-Root" — Hunter Beast, Ethan Heilman, and Isabel
  Foxen Duke; draft merged into bitcoin/bips in February 2026:
  <https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki>
- BIP-361, "Post Quantum Migration and Legacy Signature Sunset" — Jameson
  Lopp et al.; draft, 2026:
  <https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki>
- PACTs, "Provable Address-Control Timestamps" — Dan Robinson (Paradigm),
  2026-05-01; reported by The Block, "Paradigm researcher proposes
  timestamp 'escape hatch' to protect Satoshi-era bitcoin from quantum
  threats":
  <https://www.theblock.co/news/ecosystems/2026-05-01-paradigm-researcher-timestamp-escape-hatch-satoshi-era-bitcoin-quantum-399738>
- Bitcoin Quantum Parachute (BQP) — Ali Mizani, Delving Bitcoin topic
  3958, 2026-12-22:
  <https://delvingbitcoin.org/t/bitcoin-quantum-parachute-bqp-a-dormant-emergency-plan-for-the-quantum-transition/3958>
- ES8, "Evidence-graded settlement: handling quantum-vulnerable coins
  without a freeze" — Jonathan Bulkeley, Delving Bitcoin topic 3615,
  December 2026 (revision 8.5, 2026-12-24):
  <https://delvingbitcoin.org/t/evidence-graded-settlement-handling-quantum-vulnerable-coins-without-a-freeze-spec-prototype-second-implementation/3615>
- Waystone, "Bitcoin cryptography upgrade proposal" — Delving Bitcoin
  topic 3789, December 2026:
  <https://delvingbitcoin.org/t/waystone-bitcoin-cryptography-upgrade-proposal/3789>
- Hourglass spending rules (rate-limiting P2PK spends) — Hunter Beast and
  Michael Casey, draft created 2025-04-29, `hourglass` branch:
  <https://github.com/cryptoquick/bips/blob/hourglass/bip-hourglass.mediawiki>
- "Rate-limit exposed-key coins after the sunset instead of freezing
  them" — Delving Bitcoin topic 4062, December 2026:
  <https://delvingbitcoin.org/t/rate-limit-exposed-key-coins-after-the-sunset-instead-of-freezing-them/4062>
- BitMEX Research quantum canary / canary-fund proposal, April 2026,
  summarized in John Ho, "Would We Know If a Quantum Computer Stole
  Bitcoin?", QDay Index, updated 2026-12-10:
  <https://qdayindex.com/learn/would-we-know-quantum-attack/>
- NIST FIPS 204, "Module-Lattice-Based Digital Signature Standard"
  (ML-DSA); FIPS 205, "Stateless Hash-Based Digital Signature Standard"
  (SLH-DSA).
- RFC 2119, "Key words for use in RFCs to Indicate Requirement Levels":
  <https://www.rfc-editor.org/rfc/rfc2119>
- BQRP-1 (Pre-Commitment Recovery Registry) and BQRP-3 (Theft Excision
  and Transaction Replay), companion drafts in this repository.
