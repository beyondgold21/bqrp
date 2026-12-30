# BQRP Specification

Bitcoin Quantum Recovery Protocol — research draft

Author: Sheng Yen Chen &lt;<yen@beyondgold21.com>&gt;  
Publisher: Beyondgold21 Co., Ltd., Taiwan  
Status: Draft for public review; not an activated BIP; no network consensus

## 1. Abstract

BQRP is a modular proposal for preserving provable Bitcoin ownership if
secp256k1 private keys become derivable from exposed public keys before Bitcoin
completes a post-quantum consensus upgrade.

The core proposal has two modules:

- **Shield:** pre-commitment of recovery rights before an emergency; and
- **Rescue:** emergency freeze, UTXO snapshot, and tiered ownership claims.

Continuity (selective excision and replay) is **not part of the core
proposal**. It is retained only as an independent research note in
Appendix A (§10), downgraded as described there: it makes no claim to
identify general quantum theft, treats only canary-grade evidence as
decisive, and replays everything else as legitimate by default.

“Lossless” in BQRP documents means only balance-preserving before fees and
recovery costs, for owners who present qualifying proof. It is not a promise
that every coin, or any coin net of costs, is recovered.

Rescue, as sketched here, is **likely a hard fork or new-chain
social-coordination event** (as would the Appendix A Continuity note be,
if it were ever pursued). This draft does not claim they can be deployed
as a soft fork; that claim would require a precise soft-fork formulation,
which does not yet exist. Its state-transition rules are underspecified and
are listed as blockers in §15.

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
of being quantum theft, graded by evidence strength. In the Appendix A
research note (§10), only canary-grade evidence can decisively establish
theft for excision. Dormancy, clustering, timing, and market behavior are
signals, not proof. Unknown or unclassifiable transactions are treated as
legitimate for replay by default.

## 3. Design principles

### 3.1 Evidence must survive key derivation

Recovery eligibility must come from information or timing that an attacker
cannot reproduce after deriving a legacy private key. Qualifying sources are
prior commitments, seed knowledge, previously unexposed public keys, and
bounded institutional attestations.

### 3.2 Modularity over package deals

Shield and Rescue create different risks and require different levels of
consensus. They should be specified, implemented, and evaluated
separately. Adoption of one must not silently imply adoption of the other,
and neither implies adoption of the Appendix A Continuity research note
(§10), which is not part of the core proposal.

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

    subgraph Continuity[Appendix A research note only]
        X[Excise only canary-grade evidenced theft]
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
with weaker coverage. The Continuity subgraph above corresponds only to
the Appendix A research note (§10); it is not part of the core proposal
and should only ever be considered separately, on its own merits.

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

### 6.1 Objective on-chain exposure vs. unobservable off-chain exposure

Exposure comes in two kinds that must not be conflated:

- **Objective on-chain exposure** is computable by any verifier from
  public chain data alone: P2PK outputs that carry the public key
  directly, address reuse after a spend has revealed the key, and public
  keys revealed in scripts or witnesses (including Taproot key-path
  outputs, whose output key is on-chain). Whether an output is exposed
  in this sense is a deterministic function of the chain, once the
  classification rules are fixed precisely (§15).
- **Unobservable off-chain exposure** is real but not computable from
  chain data: extended public keys (xpubs) or wallet descriptors shared
  with a service, custodian or exchange records, backups, screenshots,
  address histories disclosed to counterparties, and similar leaks. No
  consensus rule can enumerate these, and the affected holder may not
  know about them either.

Policy:

- **Tier eligibility and freeze scope MUST be based only on observable
  on-chain data plus independently provable evidence.** A claim, freeze
  rule, or classification that depends on knowing whether off-chain
  exposure occurred is not implementable as a consensus rule.
- The protocol **MUST NOT assume off-chain exposure is knowable**, by
  the holder, by verifiers, or by whoever sets emergency parameters.
  Unverifiable assertions about off-chain exposure neither expand the
  freeze nor grant or deny a claim tier; only evidence a verifier can
  check independently may be taken into account, and the burden of
  presenting it rests on whoever invokes it.
- Consequently, **"unexposed on-chain" (Class B) does not mean safe**.
  A Class B key may already be derivable by an attacker who obtained
  the public key off-chain. This is why T3 (§9.5) is limited rather
  than general: it is non-normative/experimental, gated on derivation
  remaining slower than its commit-and-reveal process, and disabled at
  minute-scale derivation. Class B holders who want stronger assurance
  should use T1 or T2, or migrate.
- Wallets and holders should still treat uncertain exposure
  conservatively as a matter of operational guidance — for example by
  registering Shield commitments — but that guidance is not a consensus
  input and must not be presented as one.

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
- The batch operator **MUST publish the leaf data by a deadline**: the
  complete, ordered leaf set — sufficient for any third party to
  recompute the anchored root and derive every inclusion path — must be
  publicly retrievable no later than the close of the Clock 1 anchor
  data-availability window, i.e. within **2,016 blocks after the anchor
  height** (§8.5). Publication after that deadline does not cure the
  failure retroactively: the batch is ineligible and its leaves acquire
  no priority from that anchor, however early it was anchored.
  Operators SHOULD publish at or before anchoring, and MUST give each
  registrant their inclusion proof and enough leaf data to verify
  inclusion and to re-publish or fall back (below) without the
  operator's further cooperation.
- Leaf data must remain retrievable, or archived by independent
  parties, at least until the commitments it contains can no longer be
  relied upon. A batch whose data was published on time but later
  becomes unobtainable, with no archived copy, cannot be audited and
  its claims cannot be verified; who archives batch data, and how
  availability is challenged and evidenced, remain open (§15).
- **Fallback individual anchor path.** A holder whose batch operator
  withholds leaf data, or whose batch misses the publication deadline,
  MAY anchor the same commitment individually. The individual anchor
  has its own anchor height: maturity and priority run from that later
  height, not from the failed batch anchor, and the commitment must
  still mature before `H_cutoff` to qualify. The fallback therefore
  protects against operator failure only if exercised early enough;
  wallets SHOULD monitor batch publication and warn holders while
  re-anchoring can still mature.
- Every T1 claim **MUST include its anchor reference** (anchor transaction
  and position, plus Merkle inclusion proof for batched commitments).
- Private timestamping that cannot be enumerated from public chain data does
  not establish priority under this draft.

Priority (§8.5) is therefore **earliest valid control-bound commitment
with publicly available data**: an anchored commitment whose leaf data
was withheld past the Clock 1 deadline never held priority, and a later
valid commitment with available data is not blocked by it.

Enumerating anchors, retaining batch leaf data, and tracking provisional
claims (§8.5) impose real indexing and state burden on nodes, explorers, and
auditors. That burden must be measured and bounded before standardization; it
is not assumed away. See §12 for the associated denial-of-service vectors.

### 8.5 Maturity, priority, and challenge window

A commitment qualifies only if anchored before `H_cutoff` and matured
(provisionally 4,320 blocks). Maturity reduces the value of commitments
created by a secretly capable attacker shortly before public detection, but
cannot eliminate that risk.

Priority is **earliest valid control-bound commitment with publicly
available data**, not earliest anchor: an earlier anchor whose revealed
control proof is invalid, or whose batch leaf data was not published by
the Clock 1 deadline (§8.4), does not block a later valid commitment.
A withheld batch loses priority entirely; late publication does not
restore it.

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

The competition rules in §9.7 fix the following boundaries, within which
the questions above must be answered:

- A commitment may be **superseded, renewed, or revoked only before
  `H_cutoff`**, by an anchored, control-bound record referencing the
  commitment it replaces. **No revocation is recognized after the
  snapshot** (or after `H_cutoff`, whichever the activating rules make
  decisive): after a break, a revocation signed with a legacy key is
  indistinguishable from an attacker's attempt to cancel the owner's
  registration.
- A **destination change is a new commitment**. It does not amend the
  old one, and without a valid pre-cutoff revocation of the old
  commitment, the old commitment retains its priority under
  earliest-valid precedence (§8.5).
- Renewal is likewise a new commitment with a later `expiry_height`; it
  does not extend the original commitment's expiry or priority.

## 9. Rescue: emergency freeze and snapshot claims

### 9.1 Alert levels

| Level | Evidence | Proposed response |
| --- | --- | --- |
| **Watch** | Credible hardware or cryptanalysis milestones | Wallet warnings, migration campaigns, readiness checks |
| **Alert** | Publicly verifiable key-derivation evidence, such as a properly constructed canary spend | Prepare or activate freeze of exposed legacy spends |
| **Breach** | Canary-grade evidence of theft from exposed-key coins | Snapshot claims (Appendix A classification is a separate research note, not core) |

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

`H_snap` should precede the earliest canary-grade evidenced theft by a safety margin that
accounts for secret exploitation and delayed detection. Candidate anchors
include:

- the block before a canary spend;
- the block before the first transaction with decisive (canary-grade)
  theft evidence;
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

- the derivation path or a privacy-preserving equivalent;
- the legacy public-key or script commitment;
- the snapshot outpoint;
- the destination; and
- the nullifier, snapshot root, and activation/fork identifier.

A quantum attacker who derives a leaf private key should not thereby learn the
seed or hardened parent keys. This tier depends on a sound, post-quantum-secure
proof system, an audited circuit or statement, and practical proving costs.
Batching multiple outpoints from one wallet is important.

**Initial scope: one verifiable HD profile only.** To keep the statement
auditable, the initial T2 profile is limited to exactly one derivation
profile:

- a **BIP-39 mnemonic of 12 or 24 words**;
- **no BIP-39 passphrase**: the optional passphrase is explicitly
  excluded from the initial profile, so the seed is derived with the
  empty passphrase. Wallets that used a passphrase cannot use initial
  T2;
- **BIP-32 derivation at the BIP-44 legacy path
  `m/44'/0'/0'/0/i`**, where `i` is the non-hardened address index
  (its permitted range is a circuit parameter, still provisional).

Everything else is **out of initial scope**, however common: 15-, 18-,
and 21-word mnemonics; passphrase-protected seeds; other accounts or
the change branch (`m/44'/0'/0'/1/i`); SegWit and Taproot derivation
paths; other wallet seed formats (for example Electrum or SLIP-39);
raw private keys; and multisig policies. Such holders must use another
tier (T1 where available) or remain unclaimable under initial T2.
Additional profiles may be added only as separately specified,
separately audited statements; a generic "any HD wallet" T2 claim MUST
NOT be accepted. This narrowness is deliberate: one profile can be
reviewed, test-vectored, and costed, whereas an open-ended family of
derivations cannot.

T2 may not help raw private-key wallets, early P2PK coins, some multisig
policies, or owners who lost their seed.

#### T3 — Unexposed-key commit-and-reveal (non-normative / experimental)

For Class B coins, the claimant first anchors a commitment to the destination,
waits for sufficient burial, and then reveals the public key and legacy
authorization. The claim must execute to the previously committed destination.

T3 is only viable while key derivation takes longer than the commitment and
confirmation process. It should be disabled if evidence shows minute-scale or
mempool-speed derivation. Because "unexposed" can only mean unexposed
on-chain (§6.1) — off-chain exposure is unobservable — T3 can never
rest on an assumption that the key is actually unknown to an attacker;
that is a further reason it is non-normative and experimental, not a
core tier.

#### T4 — Custodian or threshold attestation (non-normative / experimental)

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

### 9.7 Claim competition, revocation, and re-claim

Multiple claims can target the same snapshot outpoint: an owner may hold
evidence under several tiers, a custodian and a customer may both claim,
or an attacker may present weaker evidence than the owner. This section
fixes how such competition resolves. Parameters marked provisional are
placeholders for review, like those in §13.

#### Precedence

Claims for the same outpoint rank first by tier, then within a tier by
earliest valid claim:

1. **T1** — earliest valid control-bound commitment with publicly
   available data (§8.4–§8.5) outranks every other tier;
2. **T2** — seed-knowledge proof under the initial profile (§9.5);
3. **T3** — unexposed-key commit-and-reveal (non-normative /
   experimental); and
4. **T4** — custodian or threshold attestation (non-normative /
   experimental).

T5 is not a claim and never competes. Within a tier, the earliest
valid claim wins, where "earliest" is measured by the tier's ordering
key: for T1, the anchor height of the qualifying commitment; for T3,
the height at which the destination commitment was anchored; for T2
and T4, which have no pre-break anchor, the height at which the claim
was recorded. An invalid claim (bad proof, unavailable batch data,
expired commitment, wrong snapshot/fork binding) has no precedence at
any height and blocks nothing.

A claim does not finalize the moment it is recorded. It is
**provisional** during a competition window — for T1, the Clock 2
claim challenge window (§8.5); provisionally the same 2,016 blocks from
recording for T2–T4, so that a higher-precedence claim can still
surface. During the window, a higher-precedence valid claim supersedes
a provisional claim. When the window closes, the highest-precedence
valid claim then pending finalizes and consumes the nullifier (§9.4).
**A finalized claim cannot be superseded**, even by a later
higher-tier claim: exactly one claim per outpoint, snapshot, and fork
ever finalizes (no double-finalize). A T1 claim presented after a
competing claim has already finalized is therefore rejected; the
absence of a T1 claim deadline (§9.6) preserves the right to claim an
unclaimed outpoint indefinitely, not a right to displace a finalized
claim. This tension is inherent to combining no-deadline tiers with
finality, and the window length is a key provisional parameter.

#### Deadlines by tier

| Tier | Claim deadline | Status |
| --- | --- | --- |
| T1 | None, once the cutoff/snapshot height is at or before the commitment's `expiry_height`; a commitment that expired before any cutoff has lapsed and cannot claim | Existing semantics (§8.2, §9.6) |
| T2 | None proposed; seed evidence does not decay | Provisional policy (§9.6) |
| T3 | Bounded by attacker capability: commit-and-reveal must complete while derivation is slower than the process; disabled at minute-scale derivation. Any fixed height deadline is for the activating rules to set | Provisional |
| T4 | Operational deadlines may apply under custody law or contract; consensus should avoid forfeiture deadlines | Provisional |
| T5 | Not applicable; no claim exists | — |

Deadlines bound presentation, not precedence: a claim presented after
its tier deadline is invalid and cannot supersede a provisional claim,
whatever its tier.

#### Revocation, supersession, and renewal

As fixed in §8.6: a Shield commitment may be superseded, renewed, or
revoked only before `H_cutoff`, by an anchored, control-bound record
referencing the commitment it replaces; no revocation is recognized
after the snapshot; a destination change is a new commitment that does
not amend the old one; and renewal is a new commitment with a later
expiry that does not extend the original's expiry or priority. For
precedence, a validly revoked commitment is treated as never having
qualified, and the earliest remaining valid commitment with available
data holds T1 precedence. A revocation record that is not
control-bound, not anchored before `H_cutoff`, or not itself matured
under the activating rules has no effect and cannot be used to cancel
another holder's registration.

#### Rejection, failed challenges, and re-claim

- **Nullifier handling.** The nullifier is consumed only at
  finalization. A provisional claim records a pending nullifier so
  competing claims are visible as competition for the same outpoint,
  but rejection, supersession, or expiry of a provisional claim
  releases the pending nullifier; it does not burn the outpoint.
- **Who may re-claim.** After a claim is rejected or superseded, any
  claimant with qualifying evidence may claim the still-unfinalized
  outpoint: the same owner with a corrected claim or a higher tier, or
  a different eligible claimant. Re-presenting the identical rejected
  or superseded claim must not restart a competition window or delay
  finalization of a valid pending claim; implementations should
  deduplicate by claim and commitment identity, and fee/weight rules
  (§12) price repeated invalid submissions.
- **Failed challenge.** If a challenge to a provisional claim is itself
  invalid (for example, the challenger's commitment lacks a valid
  control proof or its batch data was withheld past the Clock 1
  deadline), the provisional claim continues toward finalization
  undisturbed; the failed challenge consumes nothing and creates no
  precedence for the challenger.
- **Successful challenge.** The superseding claim becomes the
  provisional claim and runs its own competition window. The
  superseded claimant may re-claim only on the basis of other
  qualifying evidence (an earlier commitment, or another tier) that
  outranks the superseding claim under the precedence rules.
- **No double-finalize.** Finalization checks the consumed-nullifier
  set for the snapshot root and activation/fork identifier (§9.4).
  Reorgs that unwind a provisional claim return the outpoint to
  unclaimed; a reorg must not resurrect a superseded claim over a
  finalized one. Precise reorg semantics remain a blocker (§15).

#### Tie-breaking

If two valid claims of the same tier share the same ordering height,
the tie is broken deterministically: first by **earlier anchor height**
(for T2/T4, earlier claim-recording height), then by **anchor
transaction id in lexicographic order** (for T2/T4, the claim
transaction id), then by anchor position within the transaction and,
for batched commitments, leaf index. This tie-break is **provisional**:
it is a determinism requirement, not a fairness claim, and any
replacement must remain a pure function of public chain data.

#### Summary

| Situation | Outcome |
| --- | --- |
| Valid T1 vs. valid T2/T3/T4, all pending | T1 wins; lower tiers superseded |
| Two valid claims, same tier | Earliest valid wins; ties by anchor height, then txid lexicographic (provisional) |
| Invalid or data-withheld claim vs. any valid claim | Invalid claim ignored; blocks nothing |
| Higher-tier claim during competition window | Supersedes the provisional claim |
| Higher-tier claim after finalization | Rejected; finalized claim stands (no double-finalize) |
| Claim rejected or superseded | Pending nullifier released; eligible re-claim permitted |
| Challenge invalid | Provisional claim continues; challenger gains nothing |
| Revocation after snapshot | Not recognized |
| Destination change | New commitment; old priority stands absent valid pre-cutoff revocation |

## 10. Appendix A — Continuity: independent research note (not part of core proposal)

> **Status.** This appendix is an independent research note. Continuity
> is **not part of the core BQRP proposal** (Shield and Rescue), is not
> required by it, and must not be cited as a BQRP commitment. The
> section number §10 is retained only so existing cross-references do
> not break. The companion draft BQRP-3 carries the same research-note
> status.
>
> **No general theft-identification claim.** This note makes **no claim
> to identify general quantum theft**. There is no known method —
> cryptographic, heuristic, or statistical — that can reliably
> distinguish a quantum thief's spend from a legitimate owner's spend
> in general, and this note does not propose one. Only
> **canary-grade evidence** (a spend of, or signed challenge by, a
> properly constructed canary output, under its ceremony assumptions)
> is treated as decisive. **Everything else is replayed as legitimate
> by default**, including transactions that were in fact theft but
> cannot be decisively evidenced. That default is the design, not an
> oversight: the alternative is confiscating innocent users' payments
> on suspicion.

### 10.1 Objective

Continuity, as a research question, asks whether legitimate economic
activity after `H_snap` could be preserved without validating theft
that is decisively evidenced at canary grade. It is an alternative to
discarding all post-snapshot history. It does not ask — and does not
claim to answer — how general quantum theft could be identified.

### 10.2 Evidence-graded classification

Suspected theft is graded by evidence strength. Heuristics do not become
proof by being deterministic or reproducible:

- **Decisive evidence** — canary-grade only: a spend of a properly
  constructed canary output, or a signed challenge answered with a
  canary key, under the canary's key-generation ceremony assumptions.
  Only this grade can support excision. A key-derivation demonstration
  untied to a canary, however impressive, does not by itself prove that
  any particular non-canary transaction was theft, and is not decisive
  evidence against that transaction under this note.
- **Signals** — dormancy, address clustering, timing, amount patterns, and
  market behavior. Signals may justify investigation or monitoring; they are
  **not proof** and never suffice for excision, alone or combined, under this
  draft.
- **Unknown / unclassifiable** — treated as **legitimate for replay by
  default**. This is the default for every transaction without
  canary-grade evidence against it, not a residual category. The burden
  of proof rests on excision, not on the spender.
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
3. skip only canary-grade decisively evidenced theft transactions and mark
   their outputs unclaimable by the thief; replay all other transactions —
   unknown, unclassifiable, or merely signal-flagged — as legitimate by
   default;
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
economic intervention, not merely as a data-structure exercise. If it
were ever pursued, it would likely be a hard fork or new-chain
coordination event; no soft-fork formulation is claimed. None of this
is part of the core proposal, and Shield/Rescue review should not be
held hostage to it.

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

### 12.1 Shield registry denial-of-service vectors

The Shield registry (§8) has its own denial-of-service surface, distinct
from claim verification cost. Control binding makes junk commitments
*ineligible*, but ineligibility is only known at claim time, when the
control proof is revealed or fails to appear; it does not make junk
free to process in the meantime.

| Vector | Mechanism | Mitigations | Residual risk |
| --- | --- | --- | --- |
| Junk anchors | Anyone anchors enumerable hashes naming other people's coins, or pure noise, forcing indexers to scan and store them | Anchor transaction fees are the primary anti-spam price; the fixed magic/format lets indexers filter cheaply; junk confers no priority and blocks nothing (§8.3) | Fees price spam but do not eliminate it; a wealthy attacker can still inflate every indexer's state, and fee levels that deter spam may price out small holders |
| Batch leaf withholding | An operator anchors a root, then withholds or delays leaf data, stranding registrants or holding priority hostage | Operator MUST publish by the Clock 1 deadline (2,016 blocks, §8.4); withheld batches lose priority and late publication does not cure; registrants receive inclusion data at registration and may fall back to an individual anchor | Fallback re-anchoring must still mature before `H_cutoff`, so late-discovered withholding may be unrecoverable; availability after timely publication depends on archivers |
| Challenge-window flooding | Attackers file many invalid challenges against provisional claims, forcing repeated verification during Clock 2 | A challenge must present a full earlier commitment opening, control proof, and anchor reference with available data to supersede (§8.5, §9.7); cheap checks (anchor height, data availability, hash match) run before expensive proof verification; deduplication by commitment identity; fee/weight pricing of challenge transactions | Verification of plausible-looking challenges still costs nodes and indexers; pricing that is too high deters legitimate challengers, which is itself a security failure |
| Indexer burden | Enumerating all anchors, archiving batch leaf data, and tracking provisional claims, revocations, and expiries indefinitely | Standard anchor format for cheap enumeration; batching amortizes on-chain cost; bounded batch sizes and leaf-data formats (to be specified); specialized indexers with auditable data rather than mandatory full-node indexing | Somebody must archive leaf data and track precedence for decades; if only a few indexers do, precedence verification centralizes in practice even though the rules are permissionless |

Honest residual position: anti-spam here is economic, not absolute.
Anchor fees, the control-proof requirement, the Clock 1 publication
deadline, and challenge pricing raise the cost of each vector and
ensure junk cannot win precedence, but they do not bound total indexer
state, guarantee leaf-data archiving, or make challenge verification
free. These costs must be measured with realistic registration and
attack volumes before standardization (§15); a design that assumes
them away should not be trusted.

## 13. Provisional parameters

All values below are placeholders for discussion. None is a recommendation for
activation.

| Parameter | Provisional value | Purpose |
| --- | --- | --- |
| Shield maturity | 4,320 blocks | Reduce last-minute attacker registration |
| Shield default expiry | Approximately 10 years | Force periodic algorithm and destination review |
| Snapshot safety margin | 1,008 blocks before earliest canary-grade evidenced theft | Account for delayed detection |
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

The following are **blockers**: Rescue cannot be specified for
consensus, and BQRP must not be presented as deployable, until they are
resolved. Rescue is likely a hard fork or new-chain
social-coordination event; no soft-fork claim is made. (The Appendix A
Continuity note has its own additional blockers and is not part of the
core proposal.)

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
that reference implementation and its test vectors and is still provisional
as a consensus encoding.

### 16.1 Frozen canonical encoding versions (prototype)

Within the prototype, the v1 encodings are **frozen**: they are the
canonical byte-level definitions that independent implementations of the
prototype must reproduce exactly, even though they are not frozen — or
proposed — as consensus encodings. Changing any tag, field order, field
width, or byte order requires a new version tag and regenerated test
vectors; v1 vectors must keep passing unchanged. The frozen tags, as
defined in `src/bqrp/commitment.py`, `src/bqrp/claims.py`, and
`src/bqrp/archive.py` (with `src/bqrp/merkle.py` for batch roots), are:

| Encoding | Tag / version | Definition |
| --- | --- | --- |
| Commitment | `BQRP/commitment/v1` (`COMMITMENT_VERSION = 1`) | Tagged hash over the length-prefixed fields of §8.2, preceded by the text field `BQRP commitment` and the u64 version |
| Control proof hash | `BQRP/control-proof/v1` | Tagged hash over the length-prefixed control-proof bytes |
| PQ destination descriptor hash | `BQRP/pq-destination-descriptor/v1` | Tagged hash over the length-prefixed descriptor bytes |
| Claim nullifier | `BQRP/claim-nullifier/v1` | Tagged hash over length-prefixed `chain_id` (internal byte order), snapshot root, activation/fork identifier, txid (internal byte order), and u32 vout; amount excluded (§9.4) |
| Snapshot archive coin leaf | `BQRP/archive-coin/v1` | Tagged hash over the length-prefixed serialized outpoint, scriptPubKey, coinbase flag, and u64 creation height |
| Snapshot archive empty root | `BQRP/archive-empty/v1` | Tagged hash of the empty message, for an archive with no coins |
| Snapshot archive identifier | `BQRP/archive/v1`, format `bqrp-snapshot-archive/v1` | Tagged hash over length-prefixed `chain_id` (internal byte order), u64 height, block hash (internal byte order), u64 coin count, u64 total satoshis, and coin root |
| Batch Merkle leaf / node / root | `BQRP/merkle-leaf/v1`, `BQRP/merkle-node/v1`, `BQRP/merkle-root/v1` | Leaf-count-bound root: the root tag binds the u64 leaf count with the tree root |

Common encoding rules for all of the above: tagged hashes follow the
BIP-340 construction `SHA256(SHA256(tag) || SHA256(tag) || message)`
with UTF-8 tags; every field is length-prefixed with an 8-byte
big-endian length; integers are big-endian (`u32`/`u64`); an outpoint
serializes as length-prefixed internal-order txid, length-prefixed
big-endian u32 vout, and length-prefixed big-endian u64 amount. (The
constant `BQRP/control-message/v1` exists in the code but the v1 control
message itself is the length-prefixed field sequence beginning with the
text `BQRP control message`; implementers must reproduce the message
bytes, not assume a tagged hash.)

The test vectors at `test-vectors/bqrp-test-vectors.json` (schema
`bqrp-test-vectors/v2`) are **normative for the prototype encoding**:
an implementation that does not reproduce them byte-for-byte is not
implementing v1, and a disagreement between code and vectors is a bug
to be fixed explicitly — never by silently regenerating vectors to
match changed code. Normative here means normative for the toy
prototype's encodings only; the vectors prove nothing about protocol
security and do not make the encodings consensus-ready.

Finally, example output must be read honestly: the regtest smoke
example and the ML-DSA example print `SKIP` and exit 0 when Bitcoin
Core or a suitable OpenSSL is unavailable. **SKIP is not PASS.** A
skipped run means that path was not exercised at all, and must never be
reported — in CI, release notes, or review — as a passing regtest or
ML-DSA check.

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
- [State machine](state-machine.md)
- [Review checklist](review-checklist.md)
- [Prior art](prior-art.md)
- [FAQ](faq.md)
- [Roadmap](roadmap.md)
- [Review guide](review-guide.md)
- [BQRP-1: Shield](../bips/bqrp-1-shield.md)
- [BQRP-2: Rescue](../bips/bqrp-2-rescue.md)
- [BQRP-3: Continuity](../bips/bqrp-3-continuity.md) (Appendix A research
  note; not part of the core proposal)
