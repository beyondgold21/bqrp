# BQRP Threat Model

Status: research draft for public review. This document describes assumptions
and residual risks; it is not a security proof.

**Scope update.** The narrow v2 review profile in [state-machine.md](state-machine.md)
uses activation-parent partition, fixed competition, direct anchors only,
no standalone legacy-key revocation (a secretly derived legacy key
cannot authenticate revoking the owner's commitment), and dormant T5
rights (legacy spend frozen; a later qualifying proof may claim; never
reallocated). Historical snapshot
reconstruction, off-chain batches, T3 and T4 are deferred research.
Threat scenarios below that involve those mechanisms describe research
alternatives, not currently eligible core paths.

## 1. Purpose

BQRP addresses a specific failure: a cryptographically relevant quantum
computer, or an equivalent cryptanalytic breakthrough, lets an attacker derive
secp256k1 private keys from exposed public keys before Bitcoin has completed a
post-quantum consensus upgrade.

The threat model is intended to help reviewers attack the proposal. Where a
mitigation depends on social coordination, honest operators, or unproven
cryptography, that dependency is stated explicitly.

## 2. Assets to protect

- balances of owners who can present qualifying recovery evidence;
- Bitcoin's 21 million supply cap;
- finality of legitimate transactions;
- privacy of holders who register recovery commitments;
- availability of block validation and claim processing;
- neutrality of emergency powers; and
- the ability of users to reject a chain or rule set they consider illegitimate.

BQRP cannot protect every asset simultaneously in every scenario. In
particular, protecting exposed coins with no qualifying proof from theft
may require freezing their legacy spend (dormant T5), which conflicts
with unrestricted spendability even though a later qualifying proof may
claim and the coins are never reallocated.

## 3. Adversaries

### 3.1 Quantum thief

Can derive private keys for exposed public keys and broadcast apparently valid
legacy spends. May operate secretly for a period before public detection.

### 3.2 Mempool front-runner

Observes a legitimate spend or claim, derives the relevant key, and attempts to
redirect funds before confirmation. This becomes critical if derivation takes
minutes or less.

### 3.3 False-trigger attacker

Attempts to provoke a freeze, panic, chain split, or market crash by faking
evidence of a break, compromising a canary ceremony, or spreading misleading
claims.

### 3.4 Malicious or negligent custodian

Registers incorrect commitments, omits customers from a future batch
(batching is research only, not v2 core), claims customer
funds, becomes insolvent, or uses emergency procedures to conceal losses.

### 3.5 Malicious miner or relayer

Censors claims, reorders transactions, copies claim proofs, sponsors fees in an
attempt to redirect funds, or favors one chain during a split.

### 3.6 Privacy attacker

Correlates commitments, claims, addresses, exchange accounts, network traffic,
and timing to identify holders or link wallets.

### 3.7 Governance attacker

Uses an emergency to obtain persistent freeze, confiscation, or assignment
powers beyond the immediate cryptographic crisis.

### 3.8 Ordinary key thief

Steals seeds, recovery artifacts, devices, or backups through malware, coercion,
insider access, or poor operational security. BQRP does not solve endpoint
compromise.

## 4. Capability levels

These levels are analytical categories, not predictions.

| Level | Illustrative derivation time | Main consequence |
| --- | --- | --- |
| **Q1** | Days to weeks per key | Dormant exposed coins can be stolen selectively |
| **Q2** | Hours per key | Large-scale theft; broadcast spends may be front-run |
| **Q3** | Minutes or less per key | Legacy broadcast authorization is unsafe; commit-and-reveal may fail |

A real breakthrough may be uneven: expensive for some keys, cheap for others,
available only to a state actor, or improved rapidly after first use. Emergency
rules should not assume a clean transition from “safe” to “broken.”

## 5. Core assumptions

| Assumption | If false |
| --- | --- |
| Hash functions retain sufficient preimage resistance | Commitments, Merkle proofs, and hash-based signatures may fail |
| At least one approved post-quantum signature family remains secure | Claim destinations may become spendable by attackers |
| Shield commitments (with valid control proofs) were anchored before attacker capability or cutoff | Attacker may register stolen coins as their own |
| Direct-anchor enumeration remains available (batch leaf data would matter only for future batch research) | Earliest-valid priority cannot be verified; affected commitments are ineligible |
| Seed knowledge remains secret | T2 proof may be produced by a thief |
| Snapshot height precedes material theft | Stolen balances may be treated as legitimate |
| Enough economic nodes adopt compatible emergency rules | Chain split, replay confusion, and market fragmentation |
| Wallets preserve recovery artifacts correctly | Legitimate owners may be unable to claim |
| Proof systems and circuits are sound | Forged claims may steal snapshot balances |

No assumption should be hidden inside marketing language. Each needs a
measurable readiness criterion before any activation discussion.

## 6. Attack paths and mitigations

### 6.1 Secret theft before public detection

**Attack.** A capable attacker quietly derives keys for dormant exposed coins,
moves them through plausible-looking transactions, and sells or mixes the
proceeds before the community recognizes a break.

**Mitigations.**

- Shield maturity and earliest-valid control-bound priority with challenge window;
- canaries and monitoring for anomalous dormant-coin movement;
- snapshot safety margin before earliest canary-grade evidenced theft;
- the Appendix A Continuity research note (specification §10; not part
  of the core proposal, canary-grade evidence only, everything else
  replayed as legitimate by default); and
- freezing the legacy spend of dormant (T5) exposed coins instead of
  accepting legacy signatures, while keeping them claimable by a later
  qualifying proof and never reallocating them.

**Residual risk.** The first theft may never be identified. A snapshot that is
too late validates theft; a snapshot that is too early disrupts legitimate
activity. Cryptography cannot determine when a secret capability first
existed.

### 6.2 Attacker registers Shield commitments

**Attack.** After secretly obtaining key-derivation capability, the attacker
creates Shield commitments for target coins before public cutoff.

**Mitigations.**

- commitments must be control-bound: the hash of a script-appropriate
  pre-break proof of control is inside the commitment and revealed at claim;
- commitments must mature before qualifying;
- earliest **valid** control-bound commitment wins, enforced through a
  provisional-claim challenge window (provisionally 2,016 blocks from claim
  recording, distinct from the anchor data-availability window);
- junk/griefing commitments without a valid control proof are ineligible and
  cannot block or front-run a legitimate registration;
- anchors must be direct and publicly enumerable (batch roots are
  ineligible in the v2 core), so priority claims can be audited;
- cutoff should precede public emergency activation; and
- canaries may reveal capability earlier.

**Residual risk.** If the attacker had capability long before detection, they
could produce valid control proofs and satisfy maturity rules. Shield reduces
the window; it does not prove that the registrant was the legitimate owner at
registration time. Anchor enumeration and provisional-claim tracking also add
indexing/state burden that attackers may try to inflate with enumerable junk
anchors.

### 6.3 Legacy-key claim forgery

**Attack.** The attacker derives a private key and submits a rescue claim
signed with that key.

**Mitigation.** Legacy signatures alone are not qualifying evidence. Claims
require T1, T2, T3, or bounded T4 evidence and are destination-bound.

**Residual risk.** Any exception for convenience, customer support, or
“obvious owners” reopens the attack.

### 6.4 Claim redirection and front-running

**Attack.** A miner, relayer, or observer copies a claim proof and changes the
destination, or broadcasts a competing claim.

**Mitigations.**

- destination is inside the commitment or proof statement;
- nullifier prevents duplicate claims;
- snapshot root and activation/fork identifier binding prevents cross-fork
  replay (genesis `chain_id` alone is insufficient);
- fee sponsorship cannot alter destination; and
- T3 commits to destination before revealing the public key.

**Residual risk.** Implementation errors in sighash, proof binding, or wallet
display could still redirect funds.

### 6.5 Seed-proof forgery or leakage

**Attack.** A flawed zero-knowledge circuit accepts a proof without seed
knowledge, or the proving process leaks seed material through side channels,
logs, backups, or malicious software.

**Mitigations.**

- transparent, post-quantum-secure proof system;
- public statement and circuit review;
- independent implementations and test vectors;
- local proving where feasible;
- future proof-aggregation research to reduce repeated seed exposure
  (not v2 core anchor batching); and
- strict separation between seed handling and network submission.

**Residual risk.** Complex proof systems have a large implementation attack
surface. T2 should not activate on the basis of a prototype alone.

### 6.6 False emergency trigger

**Attack.** A canary insider, compromised ceremony, forged evidence, or social
panic triggers a freeze even though secp256k1 remains secure.

**Mitigations.**

- multiple independent canaries;
- publicly verifiable evidence standards;
- staged alert levels;
- automatic expiry or confirmation requirements for emergency rules; and
- narrow freeze scope.

**Residual risk.** Any trigger mechanism creates a target. A purely social
trigger may be slow; a mechanical trigger may be gamed.

### 6.7 Freeze abuse and governance capture

**Attack.** Emergency freeze powers are extended, made selective, or used to
punish disfavored holders.

**Mitigations.**

- rules apply by output class and evidence, not identity;
- no reallocation of dormant (T5) coins, which remain claimable by a
  later qualifying proof;
- emergency powers expire or require renewed public justification;
- T4 is limited to identifiable custodial coins; and
- users can reject the adopting chain.

**Residual risk.** Consensus rules cannot prevent social or political pressure.
The precedent of freezing may matter even if the first use is justified.

### 6.8 Custodian batch fraud (future research only; not v2 core)

Batching is excluded from the v2 core, which admits direct anchors
only. This scenario is retained so a future batch proposal cannot
ignore it.

**Attack.** A custodian anchors a Merkle root that omits customers, substitutes
destinations, or later claims pooled funds for itself.

**Mitigations.**

- any future batch rules would need leaf data published by an objective
  deadline (Clock 1, 2,016 blocks after the anchor height, specification
  §8.4, is a provisional research parameter) or the root would be
  ineligible and lose priority; late publication would not cure
  withholding, and customers would need a direct-anchor fallback;
- customers receive inclusion proofs at registration time;
- batch roots and liability commitments are public;
- claim destinations are bound in customer commitments;
- independent auditors can reconcile liabilities; and
- customers can withdraw or self-register if inclusion is not proven.

**Residual risk.** Customers who never verify inclusion remain dependent on the
custodian. Insolvency and legal process are outside consensus.

### 6.9 Privacy correlation

**Attack.** Registration timing, future batch membership, claim
openings, fee sources, or network metadata link a holder to specific
UTXOs.

**Mitigations.**

- salted commitments;
- batched anchors (future research only; not a v2 core mitigation);
- zero-knowledge openings where feasible;
- fee sponsorship separation;
- wallet warnings about linked claims if future batches are adopted; and
- no public registry of addresses.

**Residual risk.** Claim payment itself creates a public link between snapshot
value and destination unless additional privacy mechanisms are adopted.

### 6.10 Validation denial of service

**Attack.** Attackers flood nodes with large signatures, invalid proofs, or
expensive claim transactions.

**Mitigations.**

- validation-cost accounting;
- proof and witness size limits;
- per-block verification budgets;
- batch verification of proofs (distinct from anchor batching);
- mempool admission policies; and
- worst-case block testing.

**Residual risk.** Conservative limits may delay legitimate claims and make
small balances uneconomical.

### 6.11 Chain split and replay

**Attack.** Different communities adopt different snapshot heights, claim rules,
or freeze scopes. Transactions and claims are replayed across chains, and
exchanges credit incompatible balances.

**Mitigations.**

- claims/nullifiers bound to snapshot root and activation/fork identifier;
  commitments bind network/genesis and are re-bound at claim time;
- domain-separated claim sighashes;
- explicit activation criteria;
- replay protection for Continuity; and
- public test networks and activation rehearsals.

**Residual risk.** BQRP cannot force social consensus. A split may be the
legitimate outcome if users disagree about freezing or replay.

### 6.12 Lightning and timelock disruption

**Attack or accident.** A freeze prevents channel closes, HTLC resolution, or
timelocked recovery, allowing counterparties to claim funds by timeout.

**Mitigations.**

- inventory Lightning and script-policy exposure before activation;
- cooperative close paths to post-quantum destinations;
- carefully reviewed timelock extension rules; and
- exclusion or special handling for in-flight contracts.

**Residual risk.** Extending timelocks changes contract semantics and may create
new theft paths. This area needs dedicated protocol review.

### 6.13 Unobservable off-chain public-key exposure

**Attack or accident.** A public key that has never appeared on-chain
is nonetheless known to an attacker through off-chain channels: an
extended public key (xpub) or wallet descriptor shared with a service,
custodian or exchange records, backups, screenshots, or address
histories disclosed to counterparties. The holder, and every verifier,
classifies the output as "unexposed" because that is what chain data
shows, while the attacker can already derive its private key.

This is the mirror image of objective on-chain exposure — P2PK
outputs, address reuse, and public keys revealed in scripts or
witnesses — which any verifier can compute from public chain data
alone (specification §6.1). Off-chain exposure is not computable from
chain data, may be unknown to the holder, and cannot be enumerated by
any consensus rule.

**Policy and mitigations.**

- Tier eligibility and freeze scope are based **only on observable
  on-chain data plus independently provable evidence**. The protocol
  must not assume off-chain exposure is knowable, and unverifiable
  assertions about it neither expand the freeze nor grant or deny a
  claim tier.
- "Unexposed on-chain" is never treated as "safe". In particular, T3
  commit-and-reveal is non-normative/experimental and limited
  (specification §9.5): gated on derivation remaining slower than its
  commit-and-reveal process, and disabled at minute-scale derivation,
  precisely because an apparently unexposed key may already be known
  off-chain.
- Holders with uncertain exposure are guided, as operational advice
  rather than a consensus input, toward T1 Shield registration, T2
  where eligible, or migration to post-quantum outputs, instead of
  relying on Class B status.
- Wallets and services should minimize xpub/descriptor sharing and
  warn that sharing one exposes every derived public key in that
  account, including future addresses.

**Residual risk.** Some Class B coins are already compromised in ways
no rule can detect. If such a coin is claimed or spent by the attacker
through a path that assumes an unexposed key, the protocol cannot
distinguish that from legitimate use. Narrowing T3, preferring T1/T2,
and honest wallet guidance reduce the exposed population; they do not
make off-chain exposure observable, and any design that claims to
classify it from chain data should be rejected.

## 7. Scenario analysis

### 7.1 Orderly migration succeeds

Bitcoin adopts post-quantum outputs early, wallets migrate most active coins,
and Rescue is never needed. Shield commitments become unused insurance. This is
the preferred outcome.

### 7.2 Public breakthrough before migration

A canary or public demonstration proves key derivation. Rescue — likely a
hard fork or new-chain coordination event, not a claimed soft fork — freezes
exposed legacy spends, and snapshot claims proceed by tier. (The
Appendix A Continuity research note, if ever pursued separately, would
excise only canary-grade evidenced theft while replaying everything
else as legitimate by default; it makes no claim to identify general
quantum theft and is not part of the core proposal.) Losses
concentrate in dormant (T5) exposed coins with no qualifying proof
presented and in theft that cannot be
decisively evidenced.

### 7.3 Secret breakthrough and delayed detection

The attacker steals dormant coins before the community reacts. Snapshot choice
becomes contentious, and most secret theft will never be decisively
evidenced at canary grade. Shield commitments created
before the secret capability are valuable; later commitments may be attacker
controlled.

### 7.4 False alarm

A freeze is activated without a real break. Legitimate users are trapped,
markets panic, and confidence in emergency governance falls. Automatic expiry,
narrow scope, and strong evidence standards are essential.

### 7.5 Community rejects freezing

Nodes refuse Rescue because they consider any freeze a violation of Bitcoin's
property rules. Exposed coins remain spendable by whoever can derive keys.
BQRP cannot override that social choice.

## 8. Security properties sought

Under the stated assumptions, BQRP seeks:

- **Claim soundness:** an attacker without qualifying evidence cannot claim a
  snapshot coin.
- **Destination integrity:** a valid claim cannot be redirected.
- **No double claim:** each snapshot outpoint can be claimed at most once.
- **Supply preservation:** claims and replay do not create new bitcoin.
- **Finality preservation:** legitimate post-snapshot activity is disrupted as
  little as possible.
- **Privacy:** registration does not publish a list of protected addresses.
- **Bounded trust:** custodians and emergency actors cannot assign arbitrary
  personal coins.

These are goals for review, not proven properties of the current draft.

## 9. Out of scope

This threat model does not fully cover:

- quantum attacks on mining or hash functions;
- post-quantum migration for Lightning, DLCs, silent payments, or sidechains;
- legal ownership disputes;
- tax, sanctions, or regulatory compliance;
- exchange insolvency;
- endpoint malware and coercion;
- market manipulation unrelated to protocol rules; or
- recovery after seed disclosure.

Each may interact with BQRP and should be modeled before deployment.

## 10. Review questions

Reviewers are asked to identify:

1. the cheapest attack against each claim tier;
2. any path by which a legacy private key alone becomes sufficient;
3. privacy leaks in registration or claiming (and in batching, if it
   is ever proposed as future research);
4. validation-cost attacks and worst-case block construction;
5. false-trigger and governance-capture paths;
6. snapshot and replay rules that create duplicate value;
7. script types that cannot register or claim safely; and
8. assumptions that should be removed, weakened, or made explicit.

See the [review guide](review-guide.md) for suggested reporting format.
