# BQRP Claim State Machine and Invariants

Status: research draft. This document states the claim state machine
that Shield and Rescue are *intended* to implement, the invariants it
must preserve, and — separately — the much smaller subset the Python
prototype in this repository actually implements. Nothing here is
consensus code, an activated rule, or a reason to rely on BQRP for real
funds. Where this document and the
[specification](specification.md) disagree, neither is authoritative
until a byte-level specification and adversarial test vectors are
frozen and independently reviewed.

Two uses of the word "replay" must not be conflated:

- **Claim replay** (Shield/Rescue): presenting the same claim, proof,
  or nullifier again — on the same chain, a competing fork, a different
  snapshot, or a different activation — to obtain a second payout.
  Claim replay must always be rejected.
- **Transaction replay** (Continuity appendix only): re-executing
  post-snapshot transactions onto the reconstructed ledger. There the
  default is the opposite: unknown or merely suspected transactions
  replay as legitimate, and only decisively evidenced theft is
  excised. See §5.

## 1. Scope and accounting unit

The state machine is per coin. A "coin" is one snapshot outpoint
(txid, vout) with its snapshot amount in satoshis. The snapshot is the
UTXO set at `H_snap`, committed to by a snapshot root; claims are made
under one activation/fork identifier of the adopting chain
(specification §9.3–§9.4).

All accounting is in integer satoshis. The gross amount of a finalized
claim is its payout plus its explicit fee. Fees are the only permitted
difference between a coin's snapshot amount and what its claimant
receives, and a fee rule must be explicit and bounded; no value may be
silently retained, redirected, or created.

## 2. Satoshi conservation invariant

At every height, for the adopted snapshot and activation:

```text
finalized claims (gross: payout + fee)
  + unclaimed
  + frozen
  == snapshot total
```

Definitions that make the equation exact rather than approximate:

- **Finalized claims (gross)** is the sum of snapshot amounts of coins
  whose claim has finalized. Equivalently, total payout plus total
  fees of finalized claims.
- **Unclaimed** is the sum of snapshot amounts of coins that are
  neither finalized nor frozen. Coins with a provisional, challenged,
  or rejected claim are still counted here, exactly once, until a
  claim for them finalizes. A provisional claim is a pending request,
  not yet a payout, and must never be counted in both terms.
- **Frozen** is the sum of snapshot amounts of T5 coins (no qualifying
  proof) and any coin whose claim right has terminally lapsed under
  §3. Frozen value stays in the equation: it is neither reallocated,
  auctioned, burned for redistribution, nor replaced.
- **Snapshot total** is the sum of amounts in the snapshot UTXO set.
  It can never exceed Bitcoin's 21 million BTC supply cap, and the
  claim process creates no new supply: compensation is never minted,
  and no treasury or other users' coins fund a claim.

Consequences that any implementation must enforce, not merely intend:

- Finalized gross claims can never exceed the snapshot total, at any
  intermediate height, not only at the end.
- A claim pays at most its coin's snapshot amount (payout) plus at
  most its snapshot amount in total (payout + fee); over-claiming an
  amount, claiming a non-snapshot outpoint, or claiming the same coin
  twice each break the equation and must be rejected.
- Rejecting, superseding, or reorging out a claim moves no satoshis:
  the coin remains in the unclaimed term until a claim finalizes or
  the coin is frozen.

## 3. Per-coin states

```text
registered -> snapshotted -> claim-provisional -> challenged
                                  |                    |
                                  +-------> finalized  |
                                  +-------> rejected --+ (re-claimable)
snapshotted -> frozen (T5, terminal)
snapshotted -> unclaimed-terminal (only where a deadline applies)
```

- **Registered.** A control-bound Shield commitment naming this coin
  has been anchored before the cutoff (specification §8). Registration
  does not move the coin, encumber it under current Bitcoin rules, or
  guarantee a claim: the commitment must still be valid, mature,
  unexpired at the cutoff, and earliest-valid among competitors. A
  coin may have several registered commitments (including ineligible
  junk commitments, which confer no priority and no blocking effect)
  or none at all; coins without any registration enter the machine at
  the snapshot if another tier (T2–T4) may apply.
- **Snapshotted.** The coin is in the snapshot UTXO set and its legacy
  spend path is frozen by the Rescue rules. It is now a claim right,
  not a spendable legacy output. This is the initial state for every
  snapshot coin, registered or not.
- **Claim-provisional.** A claim with a qualifying proof (T1–T4) has
  been recorded but has not finalized. For T1 this state lasts for the
  claim challenge window (provisionally 2,016 blocks from claim
  recording, specification §8.5), during which an earlier valid
  control-bound commitment can supersede it. Whether other tiers need
  an equivalent provisional period is an open design question; a tier
  with no challenge mechanism must still not finalize before its proof
  is fully verified.
- **Challenged.** A competing claim or earlier valid commitment for
  the same coin has been presented inside the challenge window. The
  coin has exactly one eventual winner under the priority rules
  (earliest valid control-bound commitment for T1); all other
  provisional claims for the coin are rejected.
- **Finalized.** The challenge window closed with this claim as the
  winner (or the tier's finalization rule was met), the nullifier is
  spent, and the payout is made to the proof-bound post-quantum
  destination. Terminal: no transition out of finalized exists,
  including on reorg deeper than the finalization depth the adopting
  chain treats as settled (see §6).
- **Rejected.** This *claim* failed: invalid or ineligible proof,
  superseded by an earlier valid commitment, wrong amount, wrong
  destination binding, or presentation outside its window. Rejection
  is a property of the claim, not the coin: the coin returns to
  snapshotted/unclaimed and remains **re-claimable** by a qualifying
  claim, unless it independently becomes frozen or terminally
  unclaimed. A rejected claim must not consume the coin's nullifier in
  a way that blocks the legitimate claim.
- **Frozen (T5).** No qualifying evidence exists (for example an
  exposed-key coin with neither a valid pre-commitment nor a seed
  proof). Terminal: the coin is unspendable, is not reallocated, and
  no later legacy-private-key signature can unfreeze it, because after
  a break that signature no longer distinguishes owner from attacker.
- **Unclaimed-terminal.** The coin was claimable in principle but a
  deadline that applies to its tier passed with no finalized claim.
  Terminal. Note the deliberate asymmetry in the current draft: T1 and
  T2 have **no claim deadline** (specification §9.6), so a T1/T2 coin
  never reaches this state merely through the passage of time; T3 is
  naturally time-limited by attacker derivation speed, and T4 may
  carry operational deadlines. Any future deadline for T1/T2 would be
  a confiscation-like policy change, not a state-machine detail, and
  must be reviewed as such.

## 4. Transitions and guards

| From | To | Guard (all must hold) |
| --- | --- | --- |
| (none) | registered | Control-bound commitment anchored in a publicly enumerable anchor (or eligible batch root with available leaf data); commitment binds chain, outpoint, amount, destination descriptor hash, control-proof hash, expiry, salt |
| registered | snapshotted | Coin is in the snapshot UTXO set at `H_snap`; Rescue freeze/activation adopted. Registration alone never skips the snapshot |
| (none) | snapshotted | Coin is in the snapshot UTXO set at `H_snap`, with or without any registration |
| snapshotted | claim-provisional | Qualifying T1–T4 proof presented; proof binds snapshot root, activation/fork identifier, outpoint, amount, and destination; for T1, anchor reference shown, anchored before cutoff, matured before cutoff, cutoff at or before expiry, revealed control proof valid; nullifier not previously spent; destination equals the proof-bound destination; fee explicit and bounded |
| claim-provisional | challenged | Competing claim or earlier valid control-bound commitment for the same outpoint presented inside the challenge window |
| claim-provisional | finalized | Challenge window closed with no superseding valid claim; proof re-verified under final rules; nullifier unspent; payout = amount − fee to the bound destination |
| challenged | finalized | This claim wins under the priority rules (T1: earliest valid control-bound commitment; ties broken deterministically) and the window closes |
| claim-provisional / challenged | rejected | Proof invalid or ineligible, superseded, wrong amount/destination binding, or presented outside its window; coin returns to snapshotted and stays re-claimable |
| snapshotted | frozen | No qualifying tier applies (T5). A legacy private-key signature alone never qualifies |
| snapshotted | unclaimed-terminal | A deadline applicable to the coin's tier (T3/T4 in this draft) passes with no finalized claim. Never applies to T1/T2 by time alone |
| finalized / frozen / unclaimed-terminal | (none) | Terminal states are absorbing; any further claim for the coin is rejected |

Guards that apply to every claim transition, regardless of tier:

- the outpoint exists in the snapshot with exactly the claimed amount;
- the nullifier derived from chain, snapshot root, activation/fork
  identifier, and outpoint has not been spent by a finalized claim;
- the destination is the one bound inside the proof, so miners,
  relayers, and fee sponsors cannot redirect the payout; and
- the transition preserves the conservation equation in §2.

## 5. Mutual exclusion and replay rules

### 5.1 Claim mutual exclusion

- One outpoint yields **at most one finalized claim**, ever, under one
  snapshot and activation. Competing provisional claims are resolved
  to exactly one winner; the rest are rejected.
- **Nullifier uniqueness:** each finalized claim spends exactly one
  nullifier, no nullifier is spent twice, and the nullifier set is
  part of consensus state. The nullifier binds the chain, snapshot
  root, activation/fork identifier, and outpoint. It deliberately
  excludes the amount: identity is the outpoint, and including value
  would let inconsistent amount claims mint distinct nullifiers for
  the same coin.
- A second claim for a finalized coin is rejected even if it carries a
  stronger proof, a different destination, or a different fee. Priority
  disputes are settled inside the challenge window, not after
  finalization.

### 5.2 Claim replay prevention

- **Cross-fork:** genesis `chain_id` alone is insufficient because
  competing forks share a genesis block. Every claim, nullifier, and
  proof statement must bind the snapshot root **and** the
  activation/fork identifier of the adopting chain, so a claim valid
  on one fork is not replayable on another. Shield commitments bind
  network/genesis at registration and are re-bound at claim time,
  because the pre-break control proof cannot contain fork data that
  did not yet exist (specification §9.4).
- **Cross-snapshot / cross-activation:** a different snapshot root or
  activation identifier yields a different nullifier and a different
  proof statement; a claim from one emergency activation must not
  validate under another.
- **Same-chain replay:** re-presenting a finalized claim, its proof,
  or its nullifier is a double claim and is rejected by mutual
  exclusion.
- **Substitution:** changing the outpoint, amount, destination, tier,
  or expiry after the proof was made must invalidate the claim; each
  is bound inside the relevant commitment or proof statement.
- **Reorg re-inclusion is not replay:** if a claim is reorged out
  before finalization and re-included on the surviving branch under
  the same snapshot root and activation, it is the same claim
  reaching finalization once, with the same nullifier. If the reorg
  changes the snapshot root or activation identifier, the old claim
  must not validate as-is; it must be re-derived under the new
  binding. See §6.

### 5.3 Continuity appendix: replay-as-legitimate default

Continuity is an independent research appendix, not part of the core
Shield + Rescue proposal, and rejecting it does not affect the states
above. Its transaction-replay default is intentionally the reverse of
claim replay:

- Unknown, unclassifiable, or merely suspected post-snapshot
  transactions **replay as legitimate**. Dormancy, clustering, timing,
  and market behavior are signals, not proof, and never suffice for
  excision alone or combined.
- Only decisively evidenced theft (cryptographic or canary-grade
  evidence tied to the transaction) may be excised; outputs of excised
  theft cannot be claimed by the attacker, and dependent transactions
  fall back to snapshot claims rather than creating duplicate value.
- Replay must still respect conservation and mutual exclusion: a
  transaction replays only if all inputs exist and are unspent in the
  reconstructed state, and no coin is both replayed-spent and
  snapshot-claimed.

The burden of proof rests on excision, not on the spender. Some real
theft will therefore stand; that is the deliberate cost of not
confiscating innocent payments on heuristic suspicion.

## 6. Reorganizations

A reorg can remove or move anchors, provisional claims, and — if deep
enough — finalized claims. The intended rules are:

- An anchor reorged out before maturity, or re-included too late to
  mature before the cutoff, loses T1 eligibility; priority is
  evaluated over surviving anchors only.
- A provisional claim reorged out returns the coin to snapshotted; if
  re-recorded later, its challenge window runs from the new recording
  height, so finalization moves later with it.
- A claim that finalized and is then reorged out is a finality failure
  of the adopting chain, not a state-machine transition: the design
  must state a finalization depth and treat deeper reorgs as a social
  / consensus emergency, exactly as with ordinary payments.
- Conservation and mutual exclusion must hold on every branch view
  individually, and exactly one branch's view counts after fork
  choice. Counting two branches' finalized claims together would
  double-pay and break §2.

Nullifier-set growth, pruning, and reorg behavior — including
provisional claims inside the challenge window — remain underspecified
blockers (specification §15).

## 7. Numbered invariants

- **I1 (Conservation).** Finalized gross claims + unclaimed + frozen
  == snapshot total, at every height, with provisional/challenged/
  rejected coins counted once in unclaimed.
- **I2 (No new supply).** Finalized gross claims never exceed the
  snapshot total; the snapshot total never exceeds the 21M BTC cap; no
  compensation is minted or taken from other coins.
- **I3 (Mutual exclusion).** One outpoint yields at most one finalized
  claim per snapshot and activation.
- **I4 (Nullifier uniqueness).** Each finalized claim spends one
  nullifier; no nullifier is spent twice; the nullifier binds chain,
  snapshot root, activation/fork identifier, and outpoint, and
  excludes amount.
- **I5 (Destination binding).** A finalized claim pays only the
  destination bound inside its proof; relayers, miners, and fee
  sponsors cannot redirect it.
- **I6 (Amount binding).** A claim's amount equals the snapshot amount
  for its outpoint; payout = amount − explicit bounded fee.
- **I7 (Proof required).** No claim finalizes without a qualifying
  T1–T4 proof; a legacy private-key signature alone never qualifies,
  and T5 coins stay frozen and unreallocated.
- **I8 (Earliest-valid priority).** Among T1 claims, the earliest
  valid control-bound commitment wins; ineligible or junk commitments
  confer no priority and cannot block a legitimate claim; challenges
  inside the window supersede, challenges at or after finalization do
  not.
- **I9 (Fork/snapshot/activation binding).** Claims, nullifiers, and
  proof statements bind snapshot root and activation/fork identifier,
  not genesis alone, preventing cross-fork, cross-snapshot, and
  cross-activation replay.
- **I10 (Terminal absorption).** Finalized, frozen, and
  unclaimed-terminal coins never transition again; rejected claims
  leave the coin re-claimable and do not consume its claim right.
- **I11 (Anchor eligibility).** T1 requires a publicly enumerable
  anchor (batch roots without available leaf data are ineligible),
  anchored and matured before the cutoff, with cutoff at or before
  expiry; expiry bounds reliance, not claim presentation.
- **I12 (Continuity default).** Appendix only: unknown or suspected
  transactions replay as legitimate; only decisive evidence excises;
  replay creates no duplicate value.
- **I13 (Determinism).** The same snapshot, anchors, claims, and
  heights produce the same winner, nullifiers, and totals in every
  implementation, including deterministic tie-breaking.

## 8. What the prototype implements — and what it does not

Honest subset statement: the Python package is a non-normative
state-machine toy. It implements bookkeeping for a subset of the
machine above and **no cryptographic verification**.

Implemented, at toy scale:

- `SnapshotLedger` with three states only — `available` (snapshotted),
  `claimed` (finalized immediately on acceptance), and `frozen` —
  plus payout/fee arithmetic, destination-binding comparison, amount
  checking, double-claim rejection, and a per-ledger nullifier set
  (`src/bqrp/claims.py`).
- Nullifier derivation binding chain, snapshot root, activation
  identifier, and outpoint, excluding amount.
- Registry eligibility and selection: earliest-valid priority,
  maturity-before-cutoff, expiry semantics, and challenge-window
  height arithmetic with supersession (`src/bqrp/registry.py`) —
  as a standalone evaluation over caller-supplied records, not
  integrated into the ledger as provisional/challenged states.
- A deterministic snapshot archive whose ID serves as the snapshot
  root and binds chain, height, block hash, coin count, total, and
  coin Merkle root, with duplicate-outpoint and supply-cap rejection
  (`src/bqrp/archive.py`).
- Continuity transaction-graph replay with the
  replay-as-legitimate default for unknown/suspected transactions
  (`src/bqrp/continuity.py`), without amounts or fees.

Not implemented, and therefore not proven by any test here:

- **Proof verification of any kind.** The ledger approves a claim on a
  proof-type enum alone (`ProofType`); the registry takes a
  caller-supplied `control_proof_valid` boolean. No BIP-322 or script
  proof, zero-knowledge seed proof, commit-and-reveal opening,
  custodian attestation, or post-quantum signature is verified.
- **Registered, claim-provisional, challenged, rejected, and
  unclaimed-terminal as ledger states.** There is no challenge-window
  state in the ledger, no claim deadlines, and no re-claim path after
  a superseded provisional claim, because provisional claims do not
  exist in the ledger.
- **Anchor enumeration and data availability.** Anchor heights and
  existence are caller assertions; nothing reads a chain, enumerates
  OP_RETURN anchors, or enforces batch leaf availability.
- **Reorg handling.** There is no rollback, fork-choice, or
  confirmation tracking. `tests/test_reorg.py` simulates reorgs by
  rebuilding state from surviving-branch inputs and documents the
  gaps; it does not demonstrate consensus reorg safety.
- **Freeze scope, snapshot selection, activation, and governance.**
  Which outputs freeze, how `H_snap` is chosen, and who may activate
  Rescue are specification-level open questions (§15 blockers), not
  code.
- **Validation cost, privacy, and wallet behavior.** No witness-size,
  DoS, unlinkability, backup, or hardware-wallet property is modeled.

## 9. Invariants checked by tests vs unproven

Checked by the current test suite, at toy-model level only:

| Invariant | Checked by |
| --- | --- |
| I1, I2 | Payout + fee arithmetic, fee bounds, archive supply-cap and duplicate rejection, conservation assertions in `tests/test_reorg.py` |
| I3, I4 | Double-claim rejection, nullifier determinism and binding (chain/snapshot/activation/outpoint, amount excluded), reorg double-claim cases |
| I5, I6 | Destination-must-match-proof-binding, amount-mismatch rejection |
| I7 (bookkeeping only) | `ProofType.NONE` rejected; frozen coin cannot claim or be reallocated; claimed coin cannot be frozen |
| I8, I11 (evaluation only) | Earliest-valid selection, junk-commitment ineligibility, maturity/cutoff/expiry boundaries, challenge-window supersession and late-challenge rejection, anchor-reorg simulations |
| I9 (derivation only) | Nullifier changes with snapshot root and activation; archive/ledger root mismatch rejected |
| I12 (graph only) | Unknown/suspected replay as legitimate; decisive theft and descendants excluded; double-spend/missing-input exclusion |
| I13 | Deterministic archive/root/vector generation, same-height tie-breaking |

Unproven — no test in this repository establishes these:

- I7 as a security property: that a real proof of any tier is
  unforgeable by a post-break attacker (no proof is verified).
- I5/I9 against real adversaries: front-running, mempool censorship,
  miner/relayer redirection, and cross-fork replay on live chains.
- I8/I11 on a real chain: anchor enumeration completeness, batch data
  availability enforcement, and priority under reorgs and censorship.
- I1/I3 under consensus conditions: competing branches, deep reorgs,
  nullifier-set pruning, and finalization depth.
- I10 deadline behavior: T3/T4 deadlines and any future T1/T2 deadline
  are unspecified and unimplemented.
- I12 classification fairness: what counts as decisive evidence, who
  grades it, appeals, and loss allocation.
- Every cryptographic, consensus, economic, and governance claim in
  the specification. Passing tests exercise bookkeeping; they do not
  prove protocol security.

## Related documents

- [Specification](specification.md) — §8 Shield, §9 Rescue, §10
  Continuity, §15 blockers.
- [Implementation notes](implementation-notes.md) — archive design,
  example limits, encoding versions.
- [Review checklist](review-checklist.md) — reproduction steps and
  unverified claims.
- [Prior art](prior-art.md) — simpler designs that may replace parts
  of this machine.
