# BQRP review profile v2: state machine and invariants

**Research draft only. No deployment, activation, wallet, registration service,
or protection for real funds.** This is a narrowed alternative to the earlier
historical snapshot sketch. The model in `src/bqrp/hardened.py` exercises
synthetic transitions; it verifies no real Bitcoin or post-quantum signatures,
zero-knowledge proofs, activation, anchor inclusion, or scripts. A verifier
result is a test fixture, not an authenticator. No claim is made that these
rules are acceptable to Bitcoin consensus.

## 1. Snapshot boundary and disjoint partition

Use the UTXO set of the validated parent of the first activating block
(`H_snap = H_act - 1`), not a historical pre-theft snapshot.
The activation rules must deterministically partition this set:

- **Ordinary:** outputs that remain in the ordinary UTXO set, including
  outputs outside the freeze scope and outputs protected by supported intact
  authorization paths.
- **Recovery:** explicitly eligible frozen legacy outputs. Remove these
  from ordinary spendability atomically and represent each as exactly one
  claim right of the same amount, bound to its complete locking script and
  originating metadata.

The partition must be derived from a consensus-computable rule over validated
data; the model takes it as an explicit fixture and does not determine freeze
eligibility. A script class with no reviewed treatment of applicable
conditions (including coinbase maturity, script timelocks, threshold paths,
and Lightning/HTLCs) cannot be silently converted. Resolving the freeze
coverage is a blocker, not a delegation to an operator or custodian.
There is no historical rollback or transaction replay in the core.
The cost of this narrow profile is that prior theft is not undone:
a coin spent before activation is absent from the parent snapshot and
cannot be restored. The optional Continuity note is not a core rule.

## 2. Accounting

For the fixed activation inventory, in integer satoshis:

```text
ordinary balance + ordinary fees
+ unfinalized recovery balance
+ finalized recovery gross (payout + fee)
= activation-parent inventory
```

Unfinalized includes pending and dormant (no qualifying proof presented).
The synthetic model segregates finalized payouts and fees; it does not model
their subsequent ordinary spending or the block subsidy.

**Fee-allocation gap.** Conservation in the model is *gross*: a finalized
right is counted once at its full amount (payout + fee) in the
`finalized recovery gross` bucket. The model does not allocate the fee
to a miner/coinbase, does not place the payout into the ordinary UTXO
set, and does not check that a real implementation credits the fee
exactly once, pays the payout exactly once, or handles subsidy and
coinbase maturity correctly. A fee destination that is wrong, missing,
or double-counted in a real implementation would not be caught by this
gross conservation check; fee allocation remains an open consensus
design item, not a modeled invariant. A real consensus
implementation must transfer the payout into the ordinary UTXO set and the
fee into that block's fee accounting exactly once, enforce coinbase subsidy
and maturation, and never count the already-consumed right again.
On the live chain the corresponding invariant is that disjoint current
ordinary UTXOs and unconsumed rights conserve value across transition,
transactions, fee collection, permitted subsidy and provable burns.
It is not a global proof to sum entries in a single isolated claim object.

## 3. Per-outpoint states

| State | Meaning and permitted next state |
| --- | --- |
| Ordinary | Normal spend only; never a claim right |
| Dormant (T5) | Legacy spend frozen; a later qualifying T1/T2 proof may claim by starting a competition; never reallocated |
| Pending | Candidate evidence verified; no payout or consumed nullifier yet |
| Finalized | Exactly one payout + fee; absorbed on this branch only |

T5 means dormant without a currently qualifying proof: legacy spend
frozen, a later qualifying proof may claim, never reallocated. Hidden
historical evidence cannot be proven absent. Dormant is **not
terminal**, and no lack of
a presentation deadline implies that a previously finalized right can be
reopened. Invalid evidence changes no state. A rejected or superseded request
is not a new coin state. There is no T3/T4 settlement in this core profile.

## 4. Competition and priority

The first qualifying presentation for an unfinalized right in block h
opens one half-open interval [h, h + W). W = 2,016 blocks is illustrative,
not a recommendation. Higher-ranked valid presentations within that
interval replace the provisional winner **without moving the end**.
Duplicate valid evidence is idempotent. Invalid evidence cannot create,
restart, or extend a window. At height h + W, finalize the winner before
processing new presentations; a candidate at that boundary is late.
If a future real verifier invalidates a pending candidate under a branch
change, reconstruct the pending set from the surviving block sequence.
No perpetual competition or cross-branch merge is permitted.

T1 ranks before T2. T1 ordering key is (anchor height, display-order
anchor txid in lexicographic order, output position, leaf index).
In the narrow direct-anchor profile leaf index is 0. T2 ordering key is
(recording height, display-order claim txid, claim position). Identical
locations with conflicting evidence are invalid metadata, not grounds for
an arbitrary tie. A valid but unrevealed earlier T1 cannot be detected.
Priority is **only among verified, timely presented proofs**. A later T1
cannot displace a finalized T2, even if the earlier commitment was genuine;
this is an explicit unresolved fairness risk, not a guarantee for dormant
owners. No real-fund activation until that risk is resolved or explicitly
accepted through review. Tie-breaking is deterministic, not proof of
ownership; txid grinding and censorship remain risks.

## 5. Proof and identity requirements

T1 uses a v2 control message with explicit script hash, outpoint, amount,
chain and the destination commitment. Require an authenticated pre-cutoff
anchor and proof against the actual coin script. In the narrow profile
only direct anchors are in scope; off-chain availability is not a consensus
predicate. T2 is still a proposed proof statement, limited to the profile
in specification §9.5. A separate claim-time authorization from the
destination policy must bind chain, snapshot, activation, amount, script,
tier, destination, fee and T1 anchor identity (when applicable).
The final post-quantum proof system and script remain unspecified.
A claim context hash or a changed nullifier alone is not authorization.

Only the original control-bound evidence is durable. **No legacy-key-only
revocation, replacement or priority reset** is recognized in the narrow
profile, including before public detection. An attacker may have secretly
derived the legacy key earlier. Rotation before the emergency can use a
normal valid spend into a new UTXO (which does not prove safety if the key
was already compromised). A future independently authenticated rotation
design is a separate research problem.

## 6. Reorganizations and scope of proof

Finalized is absorbing on one surviving branch, not global irreversible
finality. All state changes, fees and consumed nullifiers require
ordinary consensus-defined rollback and revalidation on reorg, including
reorgs across activation. If activation identity or snapshot changes,
recompute and reauthorize proof contexts. Replaying branch-specific
events from the parent is a synthetic test, not an implemented Bitcoin
undo or fork-choice protocol. Deep reorg risk cannot be solved by declaring
a social finality exception.

## 7. Invariants and coverage

| ID | Invariant | Review-profile evidence |
| --- | --- | --- |
| I1 | Integer satoshi conservation across partition | Synthetic model tests; real subsidy and fee integration open |
| I2 | No new claim supply; cap on initial inventory | Model checks; no chain supply proof |
| I3 | Ordinary spend and recovery right mutually exclusive | Synthetic ordinary/recovery tests |
| I4 | One finalized claim per outpoint per branch | Model; real nullifier state open |
| I5 | Claim destination context bound | Digest mutation tests; no real signatures |
| I6 | Exact amount, script and fee bound | Synthetic tests |
| I7 | Verified qualifying T1/T2 required; T3/T4 excluded | Explicit fixture result only; proof security unproven |
| I8 | Priority among timely verified candidates | Same-height counterexample regression; fixed deadline |
| I9 | Snapshot/activation domain separation | Digest tests; cross-fork authorization open |
| I10 | Dormant (T5) remains claimable by later qualifying proof and is never reallocated; finalized terminal on branch | Synthetic late-proof and reorg rebuild tests |
| I11 | Direct anchors only in v2 core (batching future research); mature before cutoff, expiry bounds reliance | Synthetic fixture; real anchor inclusion open |
| I12 | Historical replay excluded from core | Continuity isolated; no historical recovery claim |
| I13 | Deterministic ordering; contradictory location rejected | Registry and hardened model tests |

Legacy `SnapshotLedger`, v1 commitment/claim encodings, and Continuity
graph fixtures remain for regression/history, not the review profile and
not consensus code. They do not implement the competition ledger. v1
test vectors are preserved byte-for-byte; v2 has a separate domain and
fixture. None of these results establishes an activation-ready protocol.
