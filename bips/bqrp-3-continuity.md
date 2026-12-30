> **APPENDIX — INDEPENDENT RESEARCH NOTE. NOT PART OF THE CORE BQRP
> PROPOSAL (Shield + Rescue).** This document is not a core BQRP module and
> is not a recommendation to adopt theft excision. Continuity does **not**
> claim an ability to identify general quantum theft. Only canary-grade
> decisive evidence could ever justify excision; unknown or suspected
> transactions replay as legitimate by default. Rejecting Continuity does
> not affect Shield or Rescue, and no part of Shield or Rescue depends on
> this appendix.

```
BIP: ?
Layer: Consensus (appendix research note)
Title: Appendix BQRP-3: Continuity (Independent Research Note) — Theft Excision and Transaction Replay
Authors: Sheng Yen Chen <yen@beyondgold21.com>
Status: Draft (appendix research note; not part of core BQRP)
Type: Informational
Assigned: ?
License: BSD-2-Clause
Version: 0.1.0-dev (unreleased)
```

> **Status note.** Appendix: independent research note — not part of the
> core BQRP proposal (Shield + Rescue). This is an unnumbered, BIP-style
> research note maintained by Beyondgold21 Co., Ltd. for public discussion.
> It has **not** been submitted to the bitcoin/bips repository, has **not**
> been assigned a BIP number, and must not be cited as an assigned BIP. A
> `Discussion:` field will be added only when a real bitcoin-dev or Delving
> Bitcoin thread exists. Dependencies on other proposals are explained in
> the text; listing them does not imply their authors endorse BQRP. This
> note does **not** claim soft-fork compatibility: if Continuity were ever
> adopted independently, it would likely be a hard fork / new chain
> requiring explicit social coordination, unless a soft-fork formulation
> is proven. Rejecting Continuity does not affect Shield or Rescue.

## Abstract

This appendix is an independent research note on BQRP-3 "Continuity". It is
not part of the core BQRP proposal (Shield + Rescue), does not specify a
core module, and is not a recommendation to adopt theft excision. If a
quantum break forces an emergency snapshot (BQRP-2), the period between the
snapshot height `H_snap` and emergency activation `H_act` will contain a
mixture of legitimate commerce and quantum theft, most of which will be
*suspected* rather than *proven*. Continuity does **not** claim an ability
to identify general quantum theft. It therefore grades evidence: **only
canary-grade decisive evidence could ever justify excision** (of that
transaction and its descendants), while **unknown or suspected transactions
replay as legitimate by default**. Heuristics are not proof and MUST NOT be
a basis for rewriting history. The hypothetical goals, if this appendix
were ever taken up independently, would be to preserve transaction finality
for honest users, deny the attacker the proceeds of *proven* theft, and keep
the 21 million supply cap and ownership continuity intact. "Lossless" means
balance-preserving before fees and costs, and only for qualifying owners.
Exposed coins with no qualifying proof presented are dormant under
BQRP-2 tier T5 (legacy spend frozen; a later qualifying proof may
claim; never reallocated); Continuity never reallocates them. Rejecting Continuity does not affect Shield or
Rescue.

## Copyright

This document is licensed under the BSD-2-Clause license.

## Motivation

Emergency recovery discussions often present a false binary: accept the
theft, or roll back the chain. A full rollback to a pre-attack height
would invalidate every legitimate payment, exchange settlement, Lightning
channel update, and off-chain delivery in the window, creating double-spend
disputes far beyond the theft itself — and it still would not restore
ownership, because the attacker retains derived keys on the rewound chain.

The alternative explored in this appendix is surgical — but only where
surgery is justified by proof. Continuity does not claim an ability to
identify general quantum theft. Theft by a quantum attacker may have
observable structure: it spends exposed-key outputs, often long-dormant
ones, to fresh destination clusters, in patterns correlated with the break.
That structure is *suspicion*, not proof: honest owners also move dormant
coins, especially during a public quantum scare. Heuristic classification
therefore MUST NOT decide excision. Only canary-grade decisive evidence
(defined below) could ever justify excising a transaction and its
descendants; everything else — suspected, unknown, unclassifiable — replays
as legitimate by default. This means some real theft will be replayed. That
is the stated price of not building a general history-editing power, and it
is a reason reviewers may reject this appendix outright, without affecting
Shield or Rescue.

Continuity's mechanisms are **not novel** individually, and this appendix
does not claim otherwise. It builds on the same prior art as the core
Shield and Rescue drafts: BIP-360 (P2MR; Hunter Beast, Ethan Heilman, Isabel
Foxen Duke, draft merged February 2026), BIP-361 (sunset/rescue framing;
Jameson Lopp et al., draft 2026), PACTs (Dan Robinson, 2026-05-01),
Bitcoin Quantum Parachute (Ali Mizani, Delving Bitcoin 3958, 2026-12-22),
ES8 evidence-graded settlement (Jonathan Bulkeley, Delving Bitcoin 3615,
December 2026 — the closest prior art for evidence grading, with a
different default: escrow/challenge rather than freeze/excision),
Hourglass rate-limiting (Hunter Beast and Michael Casey, 2025-04-29) and
Delving Bitcoin 4062, the BitMEX Research canary proposal (April 2026),
and Waystone/SHRINCS (Delving Bitcoin 3789) for post-recovery outputs.
Continuity's narrower claim is the evidence-graded classification-and-
replay procedure and its guardrails. Prior-art corrections are solicited;
see the repository's contributing guide.

The earlier requirement to publish a classification through the activation
block before activation was impossible. A research variant must specify a
separate fixed review boundary H_close before H_act, appeals and how later
valid transactions are handled without resurrecting spent value. That tail
transition is not specified. This appendix is not an executable proposal.

## Specification (appendix research note; hypothetical rules)

This section describes hypothetical rules for the appendix only. It is not
part of the core BQRP proposal (Shield + Rescue), imposes no requirements
on Shield or Rescue implementations, and would bind no one unless a future,
separately argued proposal adopted Continuity independently. Rejecting
Continuity does not affect Shield or Rescue.

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT",
"SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this
document are to be interpreted as described in RFC 2119, within that
hypothetical appendix scope only.

All parameters and classification thresholds are **provisional** and exist
to be argued with, not deployed as-is.

### Inputs and outputs

- Input: the canonical chain segment `(H_snap, H_act]`, the snapshot UTXO
  set at `H_snap` (BQRP-2), and the classification rules fixed by the
  activating software.
- Output: a recovered UTXO set = snapshot state with legitimate,
  suspected, and unknown post-snapshot transactions replayed and only
  decisive-theft transactions (and their contaminated descendants)
  excluded, plus a public evidence-graded classification record that any
  node can recompute deterministically.

### Evidence-graded classification

Each transaction in `(H_snap, H_act]` MUST be classified by deterministic,
public, reproducible rules into exactly one evidence grade:

- **Decisive (canary-grade decisive evidence of theft)**: the transaction
  is proven to be quantum theft by canary-grade evidence anyone can verify,
  limited to criteria such as: it spends a quantum canary output whose
  private key no party is supposed to know; it is accompanied by a verifiable
  key-derivation proof for the spent output; or it spends an output
  created by a decisive-theft transaction (contamination, below). Only
  decisive transactions may be excised. The activating rules MUST
  enumerate the decisive criteria exhaustively; criteria not enumerated
  do not exist.
- **Contaminated**: the transaction spends an output created by a decisive
  or contaminated transaction. Contaminated transactions MUST NOT be
  replayed; their honest counterparties fall back to snapshot claims
  under BQRP-2 rather than receiving tainted outputs. Contamination
  propagates only from decisive theft, never from suspicion.
- **Suspected**: heuristic indicators suggest theft — for example source
  output dormant beyond a threshold, source key exposed before `H_snap`,
  destination cluster with no prior history, temporal clustering with a
  canary spend, or absence of owner evidence. **Heuristics are not
  proof.** Suspected transactions MUST be treated as legitimate for
  replay. They MAY be publicly flagged in the classification record, and
  a separate, explicitly adopted rule set could subject *future* spends
  of their outputs to escrow/challenge (as in ES8), but Continuity itself
  does not excise, freeze, or delay them.
- **Legitimate / unknown / unclassifiable**: everything else. Unknown is
  treated as legitimate for replay, full stop. The burden of proof is on
  excision, never on the transactor.

Classification rules MUST be computable from public chain data alone. No
secret lists, no discretionary committee, no off-chain identity judgments,
and no heuristic score thresholds dressed up as proof. If reasonable
implementations of the published rules disagree on a transaction, the
rules are underspecified and MUST be fixed before activation, not patched
after.

### False positives, appeal, and loss allocation

Even decisive criteria can be wrong: a canary ceremony could be
compromised, a "derivation proof" could be staged by the key's owner, or
an enumerated criterion could capture an honest spend its authors did not
foresee. Excising an honest transaction is confiscation by algorithm, so
activation MUST include, at minimum:

- **Pre-activation publication.** The full classification record must cover a finalized, pre-activation
  segment ending at a separate H_close < H_act and be published before activation, in a form any node
  can recompute, with a challenge/appeal window (length provisional, to
  be set by the activating rules) during which affected owners can
  present counter-evidence — for example a BQRP-1 control-bound
  commitment, a seed proof, or other pre-break ownership evidence
  consistent with the spend. Owner evidence of that grade overrides a
  decisive classification.
- **Appeal outcome.** A successful appeal reclassifies the transaction
  (and only its contamination descendants that have no other decisive
  ancestor) as legitimate for replay. Appeals are decided by the
  published evidence rules, not by a committee's discretion; if the rules
  cannot decide, the transaction is treated as legitimate.
- **Loss allocation, decided in advance.** Some false positives will
  survive any appeal process, and honest recipients of contaminated
  outputs will lose positions they paid for. Who bears that loss — the
  affected user, a compensation mechanism, or no one (loss stands) — is a
  social decision that MUST be made explicitly before activation and
  written into the activating rules. This draft does not allocate the
  loss silently to honest users and call the result "lossless": for
  users harmed by false-positive excision or contamination, recovery is
  not lossless, and any activation proposal must say so.

### Replay procedure

1. Start from the snapshot UTXO set at `H_snap`.
2. Process blocks `(H_snap, H_act]` in order; within each block, process
   transactions in original order.
3. Replay a legitimate, suspected, unknown, or unclassifiable transaction
   if all its inputs exist in the recovered UTXO set (from the snapshot
   or earlier replayed transactions) and are unspent there. Apply its
   outputs, preserving amounts and scripts, except that outputs spendable
   only by legacy signatures become subject to BQRP-2 freeze/claim rules.
4. Skip decisive-theft, contaminated, and non-replayable transactions.
   Their inputs remain in the recovered set under snapshot ownership,
   claimable under BQRP-2 tiers; decisive-theft outputs MUST be
   blacklisted from claiming.
5. Commit the recovered UTXO set's Merkle root and the classification
   record hash in the activation block, so any node can verify the
   transition from snapshot to recovered state.

Replay MUST be deterministic: two correct implementations given the same
chain segment and rules MUST produce byte-identical recovered UTXO sets.

### Replay protection and chain separation

- Post-activation transactions MUST use a new sighash domain and
  transaction version so they cannot be replayed on a non-adopting chain,
  and pre-activation legacy transactions MUST NOT be replayable
  post-activation except through the claim procedure.
- BQRP-1 Shield commitments are created before any emergency and bind
  only the network/genesis hash (`chain_id`); they cannot bind a snapshot
  root or fork identifier that does not yet exist. The snapshot/fork
  binding happens at **claim time**: BQRP-2 claims, nullifiers, and proof
  statements bind the snapshot root and activation/fork identifier in
  addition to genesis, re-binding the pre-created commitment to the
  adopting chain (specification §9.4). Genesis alone is insufficient,
  because competing post-activation forks share it; claim-time
  snapshot/fork binding prevents cross-fork claim replay in a split.

### Interaction with claims and freezing

- Snapshot owners whose coins were stolen post-snapshot claim under
  BQRP-2 as if the theft never happened; the excised theft does not create
  a competing claim.
- Honest recipients of contaminated outputs do not receive those outputs;
  they retain whatever snapshot-era claim rights they had, plus any
  off-chain recourse against their counterparty. This is a real loss
  imposed on some honest users. It is counted as a cost of excision, its
  allocation must be decided explicitly before activation (see "False
  positives, appeal, and loss allocation"), and it is not hidden behind
  the word "lossless".
- T5 coins stay dormant: legacy spend frozen, a later qualifying proof
  may claim, never reallocated. Continuity MUST NOT be used to
  reallocate, auction, or "recycle" them.

### Algorithm agility

Continuity is signature-scheme neutral. Replayed outputs and claim
destinations use algorithm-tagged PQ descriptors (ML-DSA, SLH-DSA,
SHRINCS/Waystone-class schemes, or successors) as recognized by the
activating rules; hybrid classical+PQ authorization SHOULD be the
transition default. Changing the recognized scheme set is a separate
consensus decision from adopting Continuity.

## Rationale

**Why excision instead of rollback?** Rollback punishes everyone in the
window to punish the attacker, and still leaves the attacker holding
derived keys. Excision-plus-replay confines decisive rewriting to
transactions proven to be theft by canary-grade decisive evidence,
preserving finality for the honest majority of activity — and, by the
same rule, for suspected-but-unproven theft.

**Why such a high bar for "proven"?** A recovery procedure that can
rewrite merely suspicious transactions is a confiscation tool waiting for
a pretext, and heuristic classifiers will flag honest owners moving
dormant coins during a scare. Deterministic public criteria, burden of
proof on excision, treating suspected and unknown as legitimate, and a
pre-activation appeal window are guardrails against mission creep. They
also mean some real theft will be replayed as legitimate; that is the
price of not building a general history-editing power, and this appendix
pays it openly. Continuity does not claim an ability to identify general
quantum theft.

**Why replay instead of snapshot-only?** Snapshot-only recovery (BQRP-2
without Continuity) is the core-proposal default; rejecting this appendix
leaves Shield and Rescue unaffected. Snapshot-only recovery forces every
post-snapshot legitimate recipient to re-establish their position through
claims, and breaks chains of honest payments. Replay would preserve those
positions automatically where inputs are clean, which is the only benefit
this appendix claims to explore.

**Supply and neutrality.** Excision removes theft *proceeds*, not coins
from existence: stolen inputs return to snapshot ownership for claiming,
dormant (T5) coins keep their legacy spend frozen while remaining
claimable by a later qualifying proof and never reallocated, and no
new issuance is created. The 21 million
cap and the issued-supply accounting are preserved exactly.

## Backwards Compatibility

- Continuity is an appendix research note, not part of the core BQRP
  proposal (Shield + Rescue) and not part of any core emergency package.
  Rejecting Continuity does not affect Shield or Rescue. If it were ever
  adopted independently, it would restrict previously valid spends and
  redefine the UTXO set transition at activation, and would **likely be a
  hard fork / new chain requiring explicit social coordination**, unless a
  soft-fork formulation is proven; this appendix does not claim soft-fork
  compatibility.
  Non-adopting nodes follow a different chain; adoption is a
  social-consensus decision for node operators, miners, exchanges, and
  users, and ticker outcomes are outside this document's control.
- Wallets and explorers would need to display classification status for
  post-snapshot transactions during the transition; the classification
  record is public data designed for that purpose.
- Continuity is unnecessary if migration completes before any break
  (the BIP-361 path) or if a break is detected before any theft occurs.
  At most it explores insurance for the messy middle case, and should be
  reviewed — and may be rejected — as an appendix only.

## Reference Implementation

A Python reference prototype in this repository models deterministic
classification over synthetic chain segments and replay onto a snapshot
UTXO set, with tests for contamination propagation, ordering, and
determinism (identical inputs produce identical recovered sets). It uses
toy criteria, is unaudited, and must not be used with mainnet funds or
real chain data to label real transactions.

## Security Considerations

- **False-positive excision.** Misclassifying an honest spend as decisive
  theft confiscates by algorithm. Decisive criteria are therefore limited
  to canary-grade decisive evidence, enumerated exhaustively, public,
  and subject to pre-activation publication and appeal with owner
  counter-evidence. Heuristic ("suspected") classification must never be
  promoted to decisive by threshold tuning; if a future proposal wants
  heuristic excision, it is a different and much more dangerous proposal
  and must argue for itself. Residual false-positive loss allocation must
  be decided explicitly before activation (see above).
- **Attacker adaptation.** A sophisticated attacker who knows the decisive
  criteria will simply avoid them: theft that never touches a canary and
  publishes no derivation proof is at most "suspected" and replays as
  legitimate. Continuity therefore captures only proven theft and its
  descendants; it does not claim an ability to identify general quantum
  theft, does not guarantee capture of theft in general, and must not be
  sold as doing so. Claims under BQRP-2 are the backstop for
  snapshot owners, and freeze/rate-limit proposals (BIP-361, Hourglass,
  ES8) address the unproven-theft problem differently.
- **Governance capture.** Whoever writes classification criteria wields
  history-editing power. Mitigations: criteria fixed in activating
  software before use, deterministic recomputation by any node, burden of
  proof on excision, and node-operator opt-in. There is no procedural
  trick that removes this risk entirely; it is the strongest argument
  against ever activating Continuity casually.
- **Privacy.** Classification analysis may deanonymize clusters of honest
  users near theft activity. Published records SHOULD contain the minimum
  data needed for verification.
- **Economic attacks.** An attacker might deliberately contaminate honest
  counterparties (sending stolen coins to exchanges or merchants) to
  maximize disruption or extort. Contamination rules and snapshot-claim
  fallbacks bound the damage but cannot make counterparties whole.
- **Finality expectations.** Even the *existence* of an excision procedure
  weakens the social expectation that confirmed transactions are final.
  That cost is real, applies in normal times, and must be weighed against
  the emergency benefit. This appendix only asks whether a narrow,
  evidence-gated procedure could ever be preferable to an improvised
  rollback under crisis pressure — reviewers may reasonably disagree and
  reject Continuity without affecting Shield or Rescue.

## Open Questions

1. Should this appendix be retained at all, or rejected in favour of
   snapshot-only recovery (Shield + Rescue, unaffected either way)?
2. What is the exhaustive list of canary-grade decisive criteria, and can
   each be verified from public data alone? How are staged "derivation
   proofs" and compromised canary ceremonies excluded?
3. What appeal window and counter-evidence standard apply before
   activation, and who bears false-positive and contamination losses?
4. How long can the `(H_snap, H_act]` window be before replay becomes
   impractical or classification unreliable?
5. How should Lightning channel states and other off-chain contracts that
   settled during the window be treated when their on-chain anchors are
   excised or contaminated?
6. Should excision require a supermajority signaling threshold beyond
   normal activation, given its history-editing character?
7. Can classification be made privacy-preserving (e.g. proving correct
   classification without publishing cluster analysis)?
8. Is there a sunset after which Continuity rules can never be invoked,
   to bound the finality cost in normal times?

## References

Primary prior art and dependencies. BQRP's individual mechanisms build on
this work; listing a proposal here does not imply its authors endorse BQRP.

- BIP-2, "Updated BIP Process":
  <https://github.com/bitcoin/bips/blob/master/bip-0002.mediawiki>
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
- BQRP-1 (Pre-Commitment Recovery Registry) and BQRP-2 (Emergency Freeze
  and Snapshot Claims), the core Shield and Rescue drafts in this
  repository. This appendix is not part of that core proposal.
