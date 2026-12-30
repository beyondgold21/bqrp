# BQRP Specification

Bitcoin Quantum Recovery Protocol — research draft

Author: Sheng Yen Chen &lt;<yen@beyondgold21.com>&gt;  
Publisher: Beyondgold21 Co., Ltd., Taiwan  
Status: Draft for public review; not an activated BIP; no network consensus

## 1. Abstract

BQRP is a modular proposal for preserving provable Bitcoin ownership if
secp256k1 private keys become derivable from exposed public keys before Bitcoin
completes a post-quantum consensus upgrade.

The proposal has three modules:

- **Shield:** pre-commitment of recovery rights before an emergency;
- **Rescue:** emergency freeze, UTXO snapshot, and tiered ownership claims;
- **Continuity:** evidence-graded handling of suspected theft — decisive
  excision only on cryptographic or canary-grade evidence — and replay of
  other transactions without a full-chain rollback.

“Lossless” in BQRP documents means only balance-preserving before fees and
recovery costs, for owners who present qualifying proof. It is not a promise
that every coin, or any coin net of costs, is recovered.

Rescue and Continuity, as sketched here, are **likely hard forks or new-chain
social-coordination events**. This draft does not claim they can be deployed
as soft forks; that claim would require a precise soft-fork formulation, which
does not yet exist. Their state-transition rules are underspecified and are
listed as blockers in §15.

The modules share a claim framework. A claim must be bound to a snapshot
outpoint, a qualifying proof, a post-quantum destination, and a unique
nullifier. A legacy private-key signature alone is not qualifying evidence
after a key-derivation break.

This document is a design specification, not consensus code. Byte-level
encodings, opcode assignments, witness formats, and activation mechanics remain
open and must be aligned with Bitcoin's broader post-quantum work.

## 2. Terminology

**CRQC** — a cryptographically relevant quantum computer capable of deriving a
secp256k1 private key from an exposed public key at a cost and speed relevant
to theft.

**Exposed public key** — a public key available to an attacker, for example in
a P2PK output, a reused address, a Taproot key-path output, an extended public
key disclosure, or a previously broadcast spend.

**Legacy output** — an output whose spending authority depends solely on
ECDSA or Schnorr over secp256k1, or on another signature scheme assumed broken
in the relevant threat model.

**Post-quantum output** — a future Bitcoin output whose spending policy
includes a signature scheme believed to resist quantum key derivation. The
exact output type and signature algorithm are not selected by this draft.

**Commitment** — a hiding and binding, control-bound hash recorded before a
cutoff (see §8.2–8.3), later opened to establish recovery eligibility.

**Control proof** — a script-appropriate, pre-break proof of control over the
committed output (for example a BIP-322 full proof or a script-specific
equivalent), whose hash is inside the commitment and which is revealed at
claim time.

**Anchor** — the publicly enumerable on-chain record of a commitment or batch
root, referenced by any claim that relies on it.

**Snapshot height (`H_snap`)** — the block height whose UTXO set defines the
initial claimable state in Rescue.

**Cutoff height (`H_cutoff`)** — the last height at which a Shield commitment
can qualify, subject to maturity rules.

**Activation height (`H_act`)** — the height at which emergency rules begin to
be enforced by nodes adopting Rescue.

**Nullifier** — a unique value derived from the claimed outpoint, the
snapshot root, and the activation/fork identifier, recorded to prevent
duplicate claims. Genesis `chain_id` alone is not sufficient domain binding
(see §9.4).

**Suspected theft (evidence-graded)** — a post-snapshot transaction suspected
of being quantum theft, graded by evidence strength. Only cryptographic or
canary-grade evidence can decisively establish theft for excision. Dormancy,
clustering, timing, and market behavior are signals, not proof. Unknown or
unclassifiable transactions are treated as legitimate for replay.

## 3. Design principles

### 3.1 Evidence must survive key derivation

Recovery eligibility must come from information or timing that an attacker
cannot reproduce after deriving a legacy private key. Qualifying sources are
prior commitments, seed knowledge, previously unexposed public keys, and
bounded institutional attestations.

### 3.2 Modularity over package deals

Shield, Rescue, and Continuity create different risks and require different
levels of consensus. They should be specified, implemented, and evaluated
separately. Adoption of one must not silently imply adoption of the others.

### 3.3 No reallocation and no replacement supply

Unclaimed or unprovable coins remain in the ledger as frozen or unspendable
value. BQRP does not authorize redistribution, auction, confiscation for public
spending, or compensating issuance.

### 3.4 Destination binding

Every proof must bind the claim destination. A relayer, miner, fee sponsor, or
front-runner who copies a claim must not be able to redirect its proceeds.

### 3.5 Algorithm agility

The claim framework should not hard-code a single post-quantum signature scheme
before Bitcoin's output-type, Script, wallet, and hardware constraints are
understood. ML-DSA, SLH-DSA, SHRINCS/Waystone-direction designs, and hybrids are
candidates for evaluation, not settled selections.

### 3.6 Public evidence for emergency action

Emergency rules should be triggered by cryptographic or on-chain evidence that
independent observers can verify. Press reports, private assurances, and
discretionary declarations are insufficient by themselves.

### 3.7 Minimize trusted parties

Custodian attestations are a bounded fallback for identifiable custodial coins.
They must not become a general power to assign personal coins.

## 4. System overview

```mermaid
flowchart LR
    subgraph Before[Before a proven break]
        S[Shield commitments]
        M[Migration to PQ outputs]
        W[Wallet recovery artifacts]
    end

    subgraph Emergency[Emergency response]
        F[Freeze exposed legacy spends]
        N[Snapshot UTXO set]
        C[Tiered claim verification]
    end

    subgraph Continuity[Ledger continuity]
        X[Excise only decisively evidenced theft]
        R[Replay legitimate transactions]
        P[Pay destination-bound PQ claims]
    end

    S --> C
    W --> C
    M --> P
    F --> N
    N --> C
    N --> X
    X --> R
    C --> P
    R --> P
```

Shield can be useful even if Rescue is never activated, provided a future
rescue rule recognizes its commitments. Rescue can operate without Shield, but
with weaker coverage. Continuity is optional and should only be considered if
the community accepts its classification and replay rules.

## 5. Threat assumptions

The detailed model is in [Threat model](threat-model.md). In summary, BQRP
assumes:

1. an attacker can derive some or all exposed secp256k1 private keys;
2. SHA-256 and related hash functions retain sufficient preimage resistance;
3. at least one approved post-quantum signature family remains secure;
4. a meaningful set of economic nodes can coordinate on emergency software if
   evidence of a break is public and convincing; and
5. holders who registered commitments or retained seeds can still access their
   recovery artifacts.

BQRP does not assume that all miners, exchanges, or users will agree. If the
network splits, BQRP can only describe the rules of the chain that adopts it.
Ticker assignment and market recognition are outside the protocol.

## 6. UTXO risk classes

| Class | Description | Preferred path |
| --- | --- | --- |
| **A** | Public key exposed before the emergency | Shield T1 or seed-proof T2; otherwise T5 |
| **B** | Public key not exposed before the emergency | Direct migration, T1, T2, or commit-and-reveal T3 |
| **C** | Multisig or script policy with an unbroken authorization path | Spend or claim through the unbroken path, subject to script rules |
| **D** | Already in a post-quantum or hybrid output | Normal spend under the new policy |
| **E** | Provably unspendable output | Excluded from claims |

Classification must consider off-chain public-key exposure where evidence
exists. Consensus cannot reliably know whether an extended public key, wallet
descriptor, or address history was shared privately. Wallets should therefore
treat uncertain exposure conservatively.

## 7. Post-quantum destination policy

A BQRP claim pays to a post-quantum destination policy rather than to a legacy
address. The destination may be represented by a hash of a public key, a script
tree root, or another commitment defined by the eventual output-type proposal.

### 7.1 Candidate signature families

| Candidate | Relevant properties | Open concerns |
| --- | --- | --- |
| ML-DSA | Standardized; multiple security levels; no signing state | Large keys/signatures; lattice assumptions; hardware support |
| SLH-DSA | Standardized; hash-based; small public keys | Very large signatures; signing cost; witness and fee impact |
| SHRINCS / Waystone direction | Designed around Bitcoin constraints; hybrid options under discussion | Maturity, state handling, standardization, review status |
| Hybrid policies | Can combine independent assumptions during transition | Size, complexity, downgrade paths, wallet UX |

No candidate is mandated by this draft. In particular, ML-DSA-65 must not be
described as the settled BQRP choice.

### 7.2 Destination requirements

A destination policy should:

- avoid exposing a reusable public key before spending where the output type
  permits;
- identify the signature algorithm and parameter set unambiguously;
- support recovery if one algorithm is weakened, without creating a silent
  downgrade to legacy-only spending;
- be representable in wallet descriptors and backups;
- have bounded verification cost; and
- be testable with public vectors across independent implementations.

### 7.3 Key derivation

Wallets may derive post-quantum keys from an existing seed using domain
separation, provided that:

- derivation is specified and testable;
- compromise of a legacy leaf private key does not reveal the post-quantum
  seed;
- passphrase and account separation are preserved;
- stateful signature schemes cannot reuse one-time state after restore; and
- users are warned when a hardware device cannot safely generate or sign with
  the selected algorithm.

The exact derivation path is an open question.

## 8. Shield: pre-commitment recovery registry

### 8.1 Purpose

Shield records recovery eligibility before legacy keys lose evidentiary value.
It is intended for holders who cannot or do not wish to move coins immediately,
including dormant holders, custodians, and users waiting for mature
post-quantum wallet support.

Registration does not move coins and does not protect them under current
Bitcoin rules. It only creates evidence that a future Rescue rule could
recognize.

### 8.2 Commitment contents

A Shield commitment **MUST be control-bound**. Its fields are:

```text
commitment = TaggedHash("BQRP/commitment/v1",
  length_prefixed(chain_id) ||
  length_prefixed(outpoint) ||
  length_prefixed(amount) ||
  length_prefixed(pq_destination_descriptor_hash) ||
  length_prefixed(control_proof_hash) ||
  length_prefixed(expiry_height) ||
  length_prefixed(salt))
```

Every field is length-prefixed under the tagged hash `BQRP/commitment/v1`.
The exact serialization is defined by the reference implementation and its
test vectors and remains **provisional**; it is not a frozen consensus
encoding. The repository prototype is a non-normative state-machine toy (see
§16).

Field roles:

- `chain_id` binds the network/genesis identity. It does **not** by itself
  prevent cross-fork replay after a split; claims re-bind to the snapshot
  root and activation/fork identifier at claim time (§9.4).
- `outpoint` and `amount` prevent substitution of a different coin.
- `pq_destination_descriptor_hash` commits to the post-quantum destination
  descriptor and prevents redirection.
- `control_proof_hash` is the hash of the control proof (§8.3); without it a
  commitment is ineligible.
- `expiry_height` supports renewal and algorithm migration. It bounds
  reliance, not claim presentation: if the emergency cutoff/snapshot
  height is at or before `expiry_height`, the T1 claim has no deadline;
  if expiry passes before any cutoff, the commitment lapses and must be
  renewed (§9.6).
- `salt` is high-entropy and prevents dictionary attacks against known
  addresses.

One commitment binds one outpoint. Batching (§8.4) is how registration cost
is amortized; multi-outpoint commitments are not part of this draft.

### 8.3 Proof of control (required)

Before anchoring, the holder creates a script-appropriate proof of control —
for example a BIP-322 full proof, or a script-specific equivalent — over a
message binding:

- the network/genesis identity;
- the outpoint and the scriptPubKey hash;
- the amount;
- the PQ destination descriptor hash;
- the expiry height; and
- the salt.

The commitment contains only `control_proof_hash`. At claim time the claimant
**reveals the control proof**; verifiers check it against the script, the
bound message, and the anchored hash. The anchor thereby proves the control
proof existed before the cutoff, which is exactly what a post-break attacker
cannot fabricate for a coin they did not control pre-break.

Consequences:

- The **earliest valid control-bound commitment wins**. “Valid” means the
  revealed control proof verifies for that outpoint, script, and bound
  message.
- Junk or griefing commitments — anyone can hash arbitrary data naming
  someone else's coin — carry no valid control proof, are **ineligible**, and
  confer no priority and no blocking effect.

Script classes must be defined honestly; message-signing authority is not
always spending authority:

| Script class | Control-proof status in this draft |
| --- | --- |
| Single-signature (P2PKH/P2WPKH/P2SH-P2WPKH, Taproot key-path) | BIP-322 full proof or equivalent; profile to be specified |
| P2PK (early outputs) | No standard address/message format; needs a dedicated profile or exclusion |
| Multisig threshold | Proof must demonstrate threshold control, not one cosigner; separate profile |
| Timelocked / HTLC / Lightning | Control is time- and state-dependent; separate profile or exclusion |
| Complex scripts, covenants, custodial omnibus | May be ineligible until a profile exists; custodial claims fall under T4 bounds |

Until a class has a specified, reviewed profile, coins in that class cannot
rely on Shield and must use another tier or remain unclaimable.

### 8.4 Anchoring, enumerability, and data availability

Earliest-valid priority is only meaningful if anchors can be enumerated and
ordered by any verifier. Therefore:

- Anchors **MUST be publicly enumerable**: either a standard OP_RETURN output
  carrying a fixed BQRP magic and the commitment (or batch root), or a batch
  root anchored the same way.
- A batch root is eligible only under a **data-availability requirement**: the
  full leaf set (or a verifiable equivalent) must be published so any auditor
  can enumerate the commitments it contains. **Batch roots without available
  leaf data are ineligible**, however early they were anchored.
- Every T1 claim **MUST include its anchor reference** (anchor transaction
  and position, plus Merkle inclusion proof for batched commitments).
- Private timestamping that cannot be enumerated from public chain data does
  not establish priority under this draft.

Enumerating anchors, retaining batch leaf data, and tracking provisional
claims (§8.5) impose real indexing and state burden on nodes, explorers, and
auditors. That burden must be measured and bounded before standardization; it
is not assumed away.

### 8.5 Maturity, priority, and challenge window

A commitment qualifies only if anchored before `H_cutoff` and matured
(provisionally 4,320 blocks). Maturity reduces the value of commitments
created by a secretly capable attacker shortly before public detection, but
cannot eliminate that risk.

Priority is **earliest valid control-bound commitment**, not earliest anchor:
an earlier anchor whose revealed control proof is invalid, or whose batch
leaf data is unavailable, does not block a later valid commitment.

Two distinct 2,016-block clocks must not be conflated. **Clock 1, the
anchor data-availability window**, starts at the anchor height: batch
leaf data must be public and anchor well-formedness challengeable within
it. **Clock 2, the claim challenge window**, starts only when a T1 claim
is recorded. Because validity is only revealed at claim time, T1 claims
are **provisional during the claim challenge window (provisionally 2,016
blocks)** after the claim is recorded. During the window, presentation of an earlier valid
control-bound commitment for the same outpoint supersedes the provisional
claim. The claim finalizes only after the window closes with no superseding
valid commitment. Challenge handling, claim-state storage during the window,
and interaction with fees and reorgs are part of the indexing/state burden in
§8.4 and remain to be specified precisely.

### 8.6 Renewal, revocation, and transfer

Open design questions include:

- how a holder rotates to a stronger post-quantum destination;
- how a commitment is revoked after a normal spend;
- whether recovery rights can be transferred without moving the coin;
- how inheritance and corporate succession are handled;
- how custodians prove that customer commitments were included in a batch; and
- what happens if the salt or recovery artifact is lost.

A normal spend of the committed outpoint should invalidate the commitment for
that outpoint. Recovery artifacts should be backed up with the same care as
wallet seeds, but must not require revealing the seed to a registration
service.

## 9. Rescue: emergency freeze and snapshot claims

### 9.1 Alert levels

| Level | Evidence | Proposed response |
| --- | --- | --- |
| **Watch** | Credible hardware or cryptanalysis milestones | Wallet warnings, migration campaigns, readiness checks |
| **Alert** | Publicly verifiable key-derivation evidence, such as a properly constructed canary spend | Prepare or activate freeze of exposed legacy spends |
| **Breach** | On-chain evidence of large-scale theft from exposed-key coins | Snapshot claims and, if adopted, Continuity classification |

Canary design is prior art and is not claimed as a BQRP invention. A canary is
only as trustworthy as its key-generation ceremony, funding, monitoring, and
resistance to insider or false-trigger attacks. Multiple independent canaries
and evidence sources should be evaluated.

### 9.2 Emergency freeze

At `H_act`, nodes adopting Rescue would reject legacy-only spends of Class A
outputs. Class B outputs could be allowed to migrate only to post-quantum
destinations, or could also be frozen if derivation is fast enough to
front-run broadcast transactions.

The freeze should be as narrow as the evidence permits. An overly broad freeze
could trap legitimate users, break Lightning channels, and create a governance
precedent for discretionary confiscation. An overly narrow freeze could allow
theft to continue.

Emergency software, test vectors, and activation criteria should be prepared
and reviewed before a crisis. A rushed implementation during a panic is itself
a security risk.

### 9.3 Snapshot selection

`H_snap` should precede the earliest decisively evidenced theft by a safety margin that
accounts for secret exploitation and delayed detection. Candidate anchors
include:

- the block before a canary spend;
- the block before the first transaction with decisive (cryptographic or
  canary-grade) theft evidence;
- a height selected by a pre-agreed evidence formula; or
- a socially coordinated height if no deterministic rule is credible.

The snapshot UTXO set should be serialized deterministically and committed to
by a Merkle root or equivalent accumulator so light clients and auditors can
verify inclusion.

Snapshot selection is partly a social decision. The specification should make
the evidence, alternatives, and distributional consequences explicit rather
than pretend that cryptography can identify the first secret theft with
certainty.

### 9.4 Claim transaction semantics

A claim consumes a snapshot claim right, not a normal legacy UTXO. It must
specify or prove:

- network/genesis identity, **snapshot root**, and **activation/fork
  identifier**;
- the claimed outpoint and amount;
- the claim tier;
- the qualifying proof (for T1, including the revealed control proof and the
  anchor reference);
- the post-quantum destination;
- the nullifier; and
- fee payment that cannot alter the destination or amount except by an
  explicit, bounded fee rule.

**Fork/domain binding.** Genesis `chain_id` alone is insufficient: competing
chains share a genesis. Every claim, nullifier, and proof statement MUST bind
the snapshot root and the activation/fork identifier of the adopting chain, so
a claim valid on one fork is not replayable on another. Shield commitments
bind network/genesis at registration and are **re-bound at claim time** by
including the snapshot root and fork identifier in the claim/nullifier
derivation; the pre-break control proof itself cannot contain fork data that
did not yet exist.

A third party may sponsor fees by adding inputs, but sponsorship must not grant
control over the claimed funds.

### 9.5 Claim tiers

#### T1 — Shield commitment claim

The claimant reveals the commitment opening **and the control proof**, proves
the commitment was anchored (anchor reference, §8.4) before cutoff and
matured, and shows it binds the snapshot outpoint to the claim destination.
The claim is provisional through the challenge window (§8.5) and finalizes
only if no earlier valid control-bound commitment supersedes it.

T1 is the preferred path for exposed-key coins because both the commitment
and the proof of control predate the break. A commitment without a valid
revealed control proof is not a T1 claim at all.

#### T2 — Seed-knowledge proof

The claimant proves in zero knowledge that they know seed material from which
the legacy key was derived, without revealing the seed. The proof must bind:

- the derivation path or an privacy-preserving equivalent;
- the legacy public-key or script commitment;
- the snapshot outpoint;
- the destination; and
- the nullifier, snapshot root, and activation/fork identifier.

A quantum attacker who derives a leaf private key should not thereby learn the
seed or hardened parent keys. This tier depends on a sound, post-quantum-secure
proof system, an audited circuit or statement, and practical proving costs.
Batching multiple outpoints from one wallet is important.

T2 may not help raw private-key wallets, early P2PK coins, some multisig
policies, or owners who lost their seed.

#### T3 — Unexposed-key commit-and-reveal

For Class B coins, the claimant first anchors a commitment to the destination,
waits for sufficient burial, and then reveals the public key and legacy
authorization. The claim must execute to the previously committed destination.

T3 is only viable while key derivation takes longer than the commitment and
confirmation process. It should be disabled if evidence shows minute-scale or
mempool-speed derivation.

#### T4 — Custodian or threshold attestation

T4 is limited to publicly identifiable custodial outputs and threshold scripts
whose governance can be audited. A custodian should publish a liability or
allocation commitment so customers can verify that claimed funds correspond to
their entitlements.

T4 must not be available for arbitrary personal coins. Otherwise it becomes a
centralized assignment mechanism.

#### T5 — No qualifying proof

Class A coins without T1 or T2 evidence, and other coins without an applicable
tier, remain frozen or unspendable. They are not reallocated.

This rule will be controversial, particularly for dormant and early coins. The
alternative—accepting a legacy private key alone—would also accept the
attacker's derived key.

### 9.6 Claim deadlines

T1 and T2 evidence does not inherently expire, so this draft does not impose a
claim deadline for those tiers. A deadline would create a confiscation-like
event and penalize heirs or slow-moving institutions. For T1 this interacts
with commitment `expiry_height` as follows: expiry is the last height at
which the commitment may be relied upon. An emergency cutoff/snapshot at
or before expiry preserves the claim right indefinitely; expiry passing
before any cutoff lapses the commitment, and the holder must renew.

T3 is naturally time-limited by attacker capability. T4 may require operational
deadlines under custody law or contract, but consensus should avoid unnecessary
forfeiture rules.

## 10. Continuity: selective excision and replay

### 10.1 Objective

Continuity seeks to preserve legitimate economic activity after `H_snap`
without validating theft. It is an alternative to discarding all post-snapshot
history.

### 10.2 Evidence-graded classification

Suspected theft is graded by evidence strength. Heuristics do not become
proof by being deterministic or reproducible:

- **Decisive evidence** — cryptographic or canary-grade: for example, a spend
  of a properly constructed canary output, or a publicly verifiable
  key-derivation demonstration cryptographically tied to the transaction.
  Only this grade can support excision.
- **Signals** — dormancy, address clustering, timing, amount patterns, and
  market behavior. Signals may justify investigation or monitoring; they are
  **not proof** and never suffice for excision, alone or combined, under this
  draft.
- **Unknown / unclassifiable** — treated as **legitimate for replay**. The
  burden of proof rests on excision, not on the spender.
- **Dependent** — spends an output created by a decisively excised
  transaction, or by a transaction that cannot be replayed.

This grading means some real theft will stand because it cannot be decisively
evidenced. That is the deliberate cost of not confiscating innocent users'
payments on heuristic suspicion. False-positive handling, an appeal process,
and loss allocation when excision or non-excision harms a third party are
open questions (§15); BQRP does not claim a universally fair classifier
exists.

### 10.3 Replay rules

A replay algorithm should:

1. start from the snapshot UTXO set;
2. process candidate transactions in original block and transaction order;
3. skip only decisively evidenced theft transactions and mark their outputs
   unclaimable by the thief; replay unknown/unclassifiable transactions as
   legitimate;
4. replay a legitimate transaction only if all inputs exist and are unspent in
   the reconstructed state;
5. prevent duplicate spends and duplicate claims through nullifiers;
6. use domain-separated sighashes or transaction versions to prevent cross-chain
   replay; and
7. publish a deterministic transcript that independent nodes can reproduce.

Fees, coinbase outputs, Lightning commitment transactions, HTLC timeouts, and
time-locked scripts require special treatment. A replay rule that changes
relative or absolute timelock semantics could transfer funds to the wrong
party.

### 10.4 Limits

Continuity cannot undo off-chain delivery of goods, exchange crediting,
derivatives settlement, or payments made in reliance on a transaction later
classified as theft. It can only define the ledger state of the adopting chain.

For that reason, Continuity should be reviewed as an emergency social and
economic intervention, not merely as a data-structure exercise. Together with
Rescue, it is likely a hard fork or new-chain coordination event; no
soft-fork formulation is claimed.

## 11. Privacy

Shield registration should reveal as little as possible. Salted commitments and
batched Merkle roots can hide which coins were registered, but claim-time
openings may link a legacy outpoint to a post-quantum destination.

Privacy goals include:

- no public list of registered addresses;
- protection against dictionary attacks using known UTXOs;
- batching that does not let an operator profile customers;
- optional zero-knowledge claim openings;
- separation between fee sponsorship and claim ownership; and
- wallet warnings when batch claims link multiple coins.

Privacy must be balanced against auditability. Custodian batches and T4 claims
require stronger public accountability than personal T1 claims.

## 12. Denial of service and validation cost

Post-quantum signatures and zero-knowledge proofs can be large and expensive to
verify. A production design needs:

- explicit weight or validation-cost accounting;
- per-block and per-transaction verification limits;
- batch verification where safe;
- proof-size limits;
- mempool policies that do not let invalid claims exhaust node resources;
- fee rules that reflect verification cost without making small balances
  unclaimable; and
- test vectors for worst-case blocks.

Small UTXOs may be worth less than the cost of claiming them. Batching, fee
sponsorship, and aggregation should be evaluated before any claim format is
standardized.

## 13. Provisional parameters

All values below are placeholders for discussion. None is a recommendation for
activation.

| Parameter | Provisional value | Purpose |
| --- | --- | --- |
| Shield maturity | 4,320 blocks | Reduce last-minute attacker registration |
| Shield default expiry | Approximately 10 years | Force periodic algorithm and destination review |
| Snapshot safety margin | 1,008 blocks before earliest decisively evidenced theft | Account for delayed detection |
| Anchor data-availability window | 2,016 blocks from anchor height | Batch leaf data public; anchor well-formedness challengeable |
| T1 claim challenge window | 2,016 blocks from claim recording | Earlier valid control-bound commitment supersedes a provisional claim |
| T3 commitment burial | At least 6 blocks | Prevent destination substitution after key reveal |
| Emergency freeze scope | Class A first; Class B by evidence | Limit unnecessary trapping of funds |
| T1/T2 claim deadline | None | Avoid forfeiture of durable evidence |
| Batch anchor | Merkle root with published leaf data | Reduce cost; roots without available leaves are ineligible |
| Signature algorithm | Undecided | Preserve algorithm agility |

Parameter selection requires simulations of registration volume, claim volume,
block space, validation time, wallet behavior, exchange operations, and
attacker speed.

## 14. Governance and activation

BQRP does not define a legitimate activation authority. Any real deployment
would need public review, interoperable implementations, wallet readiness,
miner and economic-node signaling where appropriate, and a clear process for
rejecting or revising the proposal.

Emergency powers are especially sensitive. A trigger mechanism must answer:

- who can propose activation;
- what evidence is sufficient;
- how false triggers are prevented;
- how long emergency rules last;
- whether rules expire automatically;
- how dissenting nodes and users exit; and
- how the system avoids becoming a precedent for discretionary freezes.

A design that requires trusting a small signer set must state that trust
plainly and bound the signers' power. A design that avoids signers must explain
how it obtains timely coordination during a crisis.

## 15. Blockers and open questions

The following are **blockers**: Rescue/Continuity cannot be specified for
consensus, and BQRP must not be presented as deployable, until they are
resolved. Rescue and Continuity are likely hard forks or new-chain
social-coordination events; no soft-fork claim is made.

State-transition items still underspecified:

- exact freeze scope by output/script class, and its interaction with
  timelocks, HTLCs, and Lightning commitment transactions;
- snapshot UTXO serialization, accumulator, and light-client verification;
- claim transaction format, witness/proof encoding, and validation-cost
  accounting;
- nullifier set growth, pruning, and reorg behavior, including provisional
  T1 claims inside the challenge window;
- coinbase outputs, fees, and miner incentives between `H_snap` and `H_act`
  and during replay;
- replay ordering and conflict rules when inputs are missing, dependent, or
  decisively excised;
- activation/fork identifier derivation and cross-fork replay protection;
- anchor enumeration index format and batch leaf data-availability enforcement;
- control-proof profiles per script class (§8.3), including P2PK and
  threshold multisig; and
- evidence grading operations: who grades, appeal process, false-positive
  remedy, and loss allocation.

Open questions:

1. Should Shield commitments bind individual outpoints, scripts, accounts, or
   wallet-level derivation trees?
2. Can T1 claims be made unlinkable without making custodian batches
   unauditable?
3. What proof system and statement are practical for T2 seed-knowledge claims?
4. How should multisig, timelocked, Lightning, and complex script policies
   register and claim?
5. What maturity period meaningfully reduces secret-attacker registration
   without excluding legitimate late adopters?
6. Is earliest-valid priority with a 2,016-block claim challenge window
   (from claim recording, distinct from the anchor data-availability
   window) workable,
   and can revocation/supersession (key rotation, inheritance, custody
   change) be added without letting a post-break attacker supersede?
7. What evidence should trigger a freeze, and who bears the cost of a false
   trigger?
8. How should `H_snap` be selected if theft began secretly?
9. What evidence, beyond canary-grade demonstrations, could ever be decisive
   enough for excision — and who bears the loss when grading is wrong?
10. How are coinbase rewards, fees, and miner incentives handled during replay?
11. What post-quantum signature and output type best satisfy size, validation,
    hardware, backup, and state-management constraints?
12. How can small balances be claimed economically?
13. What happens to Lightning channels and HTLCs during a freeze?
14. Should unprovable coins remain frozen forever, and is there any legitimate
    process for revisiting that decision?
15. How should the proposal interact with BIP-360, BIP-361, PACTs, BQP, ES8,
    rate-limit designs, and Waystone/SHRINCS rather than duplicate them?

## 16. Prototype status

The Python code in this repository is a **non-normative state-machine toy**.
It illustrates claim logic; it is not consensus code, not a wallet, and not
evidence that the design is implementable as specified. In particular, the
claim ledger approves claims on a proof-type enum alone, with no
cryptographic verification and no challenge-window state; its tests
exercise bookkeeping (nullifiers, double-claim rejection, payout
arithmetic) and do not prove protocol security. The commitment
serialization it uses (fields `chain_id`, `outpoint`, `amount`,
`pq_destination_descriptor_hash`, `control_proof_hash`, `expiry_height`,
`salt`, length-prefixed under tagged hash `BQRP/commitment/v1`) is defined by
that reference implementation and its test vectors and is still provisional.

## 17. Review criteria

BQRP should not advance beyond research status unless reviewers can reproduce:

- the claim-state transition rules;
- commitment and nullifier derivations;
- snapshot serialization and inclusion proofs;
- replay classification and ordering;
- worst-case validation costs;
- wallet backup and recovery behavior; and
- failure modes under false triggers, secret attacks, and chain splits.

Independent implementations and adversarial test vectors are more valuable at
this stage than additional promotional material.

## 18. Related documents

- [Threat model](threat-model.md)
- [Prior art](prior-art.md)
- [FAQ](faq.md)
- [Roadmap](roadmap.md)
- [Review guide](review-guide.md)
- [BQRP-1: Shield](../bips/bqrp-1-shield.md)
- [BQRP-2: Rescue](../bips/bqrp-2-rescue.md)
- [BQRP-3: Continuity](../bips/bqrp-3-continuity.md)
