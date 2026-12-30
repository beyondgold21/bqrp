# BQRP-2 — Rescue: activation-parent recovery rights

Author: Sheng Yen Chen, Beyondgold21 Co., Ltd. — Taiwan

**Unassigned BIP-style research draft.** No consensus or activation.
A hard fork or new-chain coordination event may be necessary; no real funds.
This profile deliberately does not recover theft before activation.

## Atomic partition

At H_act - 1 on the validated activating branch, partition UTXOs into
ordinary outputs and a disjoint set of recovery rights. Only the latter
are removed from ordinary spendability. Historical snapshot/replay is
not part of Rescue. Coinbase maturity, timelocks, Lightning/HTLCs and
intact script paths cannot be bypassed. No consensus freeze classifier
exists. [State machine](../docs/state-machine.md) states accounting;
real transition, fee, subsidy and undo rules remain blockers.

## Candidate evidence

- T1: script-verified v2 Shield opening, authenticated mature direct anchor.
- T2: proposed quantum-sound ZK proof for BIP-39 (12/24 words, empty
  passphrase), BIP-32/BIP-44 m/44'/0'/0'/0/i, exact script and bounded
  index; no circuit or practical security proof exists.
- T3/T4: research notes, excluded from core settlement.
- T5: no qualifying proof presented yet. Dormant: legacy spend frozen,
  a later qualifying T1/T2 proof may claim, never reallocated.

Require separate claim-time authorization binding the chain, snapshot,
activation, outpoint, script, amount, tier, fee, destination and T1
anchor identity. A digest or changed nullifier alone is not authorization.
See [v2 experimental encodings](../docs/review-profile-v2.md).

## Competition

One fixed half-open [h, h+W) window from first valid presentation,
W provisionally 2,016 blocks. T1 outranks T2; T1 sorts by anchor height,
display-order txid, output position, leaf index; T2 by recording height,
claim txid, claim position. A challenger never extends the window.
Only finalization consumes the right/nullifier. No presentation deadline
for unfinalized T1/T2 rights; no later candidate can displace a finalized
one on the same branch. A hidden higher-tier proof may miss the window,
a real unresolved fairness problem. Actual reorg rollback and
cross-fork authorizations remain unimplemented; rebuild is a synthetic test.

## Prior art and unresolved work

[BIP-361](https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki)
already addresses planned migration and sunset. [ES8](https://delvingbitcoin.org/t/evidence-graded-settlement-handling-quantum-vulnerable-coins-without-a-freeze-spec-prototype-second-implementation/3615)
avoids blanket freezing, and [Hourglass](https://github.com/cryptoquick/bips/blob/hourglass/bip-hourglass.mediawiki)
offers rate limits. Compare harm, complexity and recovery coverage.
No activation before independent implementations and review of proof,
script, fee, coinbase, reorg, fairness, resource and governance rules.

See [specification §9](../docs/specification.md#9-rescue-emergency-freeze-and-snapshot-claims),
[review checklist](../docs/review-checklist.md), [prior art](../docs/prior-art.md).
Continuity remains an independent research appendix.
