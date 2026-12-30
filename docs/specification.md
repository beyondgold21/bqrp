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

**Anchor** — in the v2 core, the publicly enumerable on-chain record of a
single commitment (a direct anchor), referenced by any claim that relies
on it. Batch Merkle roots appeared in the historical v1 prototype and
remain future research only; they are not v2 core anchors.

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

A coin with no qualifying proof presented is dormant (T5): its legacy
spend is frozen, a later qualifying proof may still claim it, and it is
never reallocated. BQRP does not authorize redistribution, auction,
confiscation for public spending, or compensating issuance.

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
| **A** | Public key exposed before the emergency | Shield T1 or seed-proof T2; otherwise dormant T5 (legacy spend frozen; later qualifying proof may claim; never reallocated) |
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

The narrowed review profile uses **v2** control-bound commitments. Historical
v1 bytes and test vectors remain frozen as prototype fixtures only; they
lack the explicit script hash in the signed control message and are not
eligible in this profile. No format is consensus-ready.

For the exact ordered length-prefixed fields, tags and widths see
[Review profile encodings](review-profile-v2.md). The control message binds
chain/genesis, transaction id, output index, amount, SHA-256 of scriptPubKey,
PQ destination descriptor hash, expiry and salt. The commitment binds the
control-message digest and separately tagged hash of the proof bytes.
At claim time the verifier opens and verifies both against the actual
snapshot coin, including its script and amount. The digest is not a
signature and the prototype does not verify the actual proof.

Expiry bounds reliance: `H_cutoff <= expiry_height` is required. A qualifying
unfinalized right has no presentation deadline; late evidence cannot
displace a finalized right. One commitment binds one outpoint.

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

- The **earliest valid timely presented control-bound commitment wins**. “Valid” means the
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

The initial review profile admits direct, publicly enumerable anchors only.
The anchor reference must identify a validated on-chain output containing the
commitment identifier. No off-chain operator assertion, missing batch,
or Merkle root without objectively available leaf data is eligible.
The precise anchor wire encoding and chain inclusion verification remain
open; the v2 model takes explicit synthetic direct-anchor metadata.

Batching remains a roadmap/future research path, not a core claim path:
v2 core is direct anchors only.
Clock 1 (2,016 blocks from anchor) is retained as a provisional design
parameter for any future batch rules; saying data was publicly retrievable
does not prove it. An on-chain publication rule or independently verifiable
data-availability mechanism is required before adding batches. The
initial profile has no batch state or dependency on an archiver.
See §12 for costs and DoS risks.

### 8.5 Maturity, priority, and challenge window

A direct anchor must mature before cutoff (provisionally 4,320 blocks):
`anchor_height + maturity <= H_cutoff <= expiry_height`.
This mitigates late registrations but cannot exclude a secret attacker
who was capable earlier than the cutoff. An invalid opening has no rights.

Priority is earliest qualifying T1 **presented within the competition
window**, not proven globally earliest. A hidden earlier opening cannot be
shown absent. The first valid candidate opens Clock 2, `[h, h + W)`,
with provisional W = 2,016 blocks. Successful challenges replace the
provisional winner but do not renew the window. Invalid or duplicate
presentations do not delay finalization. The finalization block excludes
new presentations for that right. Clock 1 for future batches is separate
and not used in the initial direct-anchor profile. Neither parameter
has been validated as safe.

### 8.6 Renewal, transfer, and absence of revocation

No standalone legacy-key revocation or supersession is recognized in the
core, before or after public detection. Rationale: a secret
key-derivation break may already have given an attacker the legacy key,
so that key cannot authenticate revoking or superseding the legitimate
owner's commitment. The narrowed profile therefore has no independent
revocation operation at all; higher-ranked timely evidence prevailing in
a claim competition (§9.7) is not revocation.
A new commitment does not invalidate an older qualifying opening. Spending
the UTXO under ordinary rules before activation removes it from the
activation-parent inventory; the new outpoint may be registered independently.
This is not a guarantee if the legacy key was already compromised.
Independent PQ-authorized rotation, backup, inheritance, transfer and
algorithm replacement remain open and must not be simulated as secure.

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

The activation must partition the validated activation-parent UTXO inventory
into disjoint ordinary outputs and recovery rights, as defined in
[state-machine.md](state-machine.md). Only the assigned recovery outputs
lose ordinary spendability; all other UTXOs retain their normal rules.
The partition must use a reviewed deterministic script and exposure
classification, not secret information or discretionary operator lists.
Coinbase maturity, timelocks, multisig and Lightning/HTLC treatment must not
be bypassed by the claim process. Any unsupported class remains a blocker
for activation of a freeze that would affect it.

### 9.3 Snapshot selection

The core review profile uses `H_snap = H_act - 1` on the validated
activating branch; cutoff must be no later than that parent height.
No historical snapshot, rollback or transaction replay in the core.
Already-spent coins, including undetected theft before activation, are
not recoverable under this profile. This limitation is intentional to
avoid creating both ordinary spendable outputs and historical claim rights
for the same value. The separate Continuity research appendix explores
historical reconstruction and cannot be treated as a deployed mitigation.

The archive commitment must include validated branch identity and canonical
UTXO metadata. A node must independently reconstruct the partition from
validated chain data. Neither the Python archive nor an externally
supplied root establishes consensus validity.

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

**Fork/domain binding.** Historical proof bytes do not contain a future
fork ID. Require a separate claim-time authorization under the destination
policy covering the complete claim context, including snapshot, activation,
outpoint, amount, script, tier, fee and T1 anchor identity. Changing a
nullifier or recomputing a digest is not proof of authorization. The exact
PQ authorization and transaction sighash remain open. The prototype
provides the v2 context digest only and compares a synthetic verifier
result; it performs no cryptographic verification.

A third party may sponsor fees only under a separately specified rule
that cannot alter the authorized payout. Fee accounting and miner subsidy
integration remain activation blockers.

### 9.5 Claim tiers

#### T1 — Shield commitment claim

The claimant reveals a v2 commitment opening, proof and authenticated
direct anchor. Require actual script verification at the appropriate
historical state, maturity and expiry at cutoff, and separate claim-time
destination authorization (§9.4). The initial toy models those verifier
outputs only. A T1 candidate competes under the fixed window in §9.7;
earliest-valid means earliest valid timely presented candidate.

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
Aggregating proofs over multiple outpoints from one wallet is an
important future-research question; it is not part of the v2 core.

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

#### T5 — No qualifying proof presented

The right is dormant: its legacy spend is frozen, its satoshis remain
accounted for, and it is never reallocated. A subsequently presented
qualifying T1 or T2 proof may claim it by starting a competition. No
absence-of-proof oracle exists, and dormant does not mean terminal.

### 9.6 Claim deadlines

No presentation deadline for T1 or T2 on an unfinalized recovery right.
Expiry applies to reliance at cutoff, not presentation. There is no
promise that late evidence can challenge a finalized competing claim.

### 9.7 Claim competition and re-claim (no revocation)

Only T1 and T2 are supported in the narrowed core profile. T3/T4 are
research only and cannot participate. T1 outranks T2. Among T1 candidates
use the ordering tuple (anchor height, normalized display-order anchor
txid, output position, leaf index [0 for direct anchors]); among T2
use (recording height, normalized display-order claim txid, claim
position). Conflicting records at the same exact location are invalid.
A deterministic ordering is not a fairness or anti-grinding proof.

A first valid claim opens one fixed window as in §8.5. The best valid
candidate at the end finalizes; the nullifier is consumed only then.
A valid challenger never restarts the clock. An invalid candidate cannot
consume a nullifier. Rejected claims do not prevent another qualifying
candidate while a right remains unfinalized. No later claim can displace
a finalized right on the same branch. A hidden higher-ranked proof may
arrive too late, including under censorship: the choice of competition
policy and safe W remains an activation blocker.

There is no standalone legacy-key revocation or supersession in the core
(§8.6): because the legacy key may already be secretly derived, it
cannot authenticate revoking an earlier commitment, and a newer
commitment does not cancel an older qualifying one. A higher-ranked
candidate prevailing inside the fixed competition window is competition,
not revocation. Reorgs require undo
and revalidation on the surviving branch, including activation reorgs.
The synthetic model rebuilds branch state; it is not a chain implementation.
See [state-machine.md](state-machine.md) for accounting and invariants.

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

Shield registration should reveal as little as possible. Salted direct
anchors hide which coin was registered until opening; batched Merkle
roots (historical v1 / future research only, not v2 core) could hide
more, but claim-time openings may link a legacy outpoint to a
post-quantum destination.

Privacy goals include:

- no public list of registered addresses;
- protection against dictionary attacks using known UTXOs;
- if batching is ever adopted as future research, batching that does not
  let an operator profile customers;
- optional zero-knowledge claim openings;
- separation between fee sponsorship and claim ownership; and
- wallet warnings if future batch claims would link multiple coins.

Privacy must be balanced against auditability. Future custodian batches
(not v2 core) and T4 claims would require stronger public accountability
than personal T1 claims.

## 12. Denial of service and validation cost

Post-quantum signatures and zero-knowledge proofs can be large and expensive to
verify. A production design needs:

- explicit weight or validation-cost accounting;
- per-block and per-transaction verification limits;
- batch verification of proofs where safe (distinct from anchor
  batching, which is not in the v2 core);
- proof-size limits;
- mempool policies that do not let invalid claims exhaust node resources;
- fee rules that reflect verification cost without making small balances
  unclaimable; and
- test vectors for worst-case blocks.

Small UTXOs may be worth less than the cost of claiming them. Future
batching research, fee sponsorship, and aggregation should be evaluated
before any claim format is standardized; none is assumed by the v2 core.

### 12.1 Shield registry denial-of-service vectors

The Shield registry (§8) has its own denial-of-service surface, distinct
from claim verification cost. Control binding makes junk commitments
*ineligible*, but ineligibility is only known at claim time, when the
control proof is revealed or fails to appear; it does not make junk
free to process in the meantime.

| Vector | Mechanism | Mitigations | Residual risk |
| --- | --- | --- | --- |
| Junk anchors | Anyone anchors enumerable hashes naming other people's coins, or pure noise, forcing indexers to scan and store them | Anchor transaction fees are the primary anti-spam price; the fixed magic/format lets indexers filter cheaply; junk confers no priority and blocks nothing (§8.3) | Fees price spam but do not eliminate it; a wealthy attacker can still inflate every indexer's state, and fee levels that deter spam may price out small holders |
| Batch leaf withholding (future batch research only; not v2 core) | If batches were ever adopted, an operator could anchor a root, then withhold or delay leaf data, stranding registrants or holding priority hostage | Any future batch rules would need an objective publication deadline (Clock 1, 2,016 blocks, §8.4, is only a provisional research parameter); withheld batches would lose priority and late publication would not cure; registrants would need inclusion data at registration and a direct-anchor fallback | Fallback re-anchoring must still mature before `H_cutoff`, so late-discovered withholding may be unrecoverable; availability after timely publication would depend on archivers. This is why batching is excluded from the v2 core |
| Challenge-window flooding | Attackers file many invalid challenges against provisional claims, forcing repeated verification during Clock 2 | A challenge must present a full earlier commitment opening, control proof, and authenticated direct-anchor reference to prevail in competition (not revocation; §8.5, §9.7); cheap checks (anchor height, direct-anchor inclusion, hash match) run before expensive proof verification; deduplication by commitment identity; fee/weight pricing of challenge transactions | Verification of plausible-looking challenges still costs nodes and indexers; pricing that is too high deters legitimate challengers, which is itself a security failure |
| Indexer burden | Enumerating all direct anchors and tracking provisional claims and expiries indefinitely (the v2 core has no revocations to track; future batches would add leaf-data archiving) | Standard direct-anchor format for cheap enumeration; specialized indexers with auditable data rather than mandatory full-node indexing. Future batching could amortize on-chain cost only if its data-availability problem is solved first | Somebody must track precedence for decades; if only a few indexers do, precedence verification centralizes in practice even though the rules are permissionless |

Honest residual position: anti-spam here is economic, not absolute.
Anchor fees, the control-proof requirement, and challenge pricing raise
the cost of each core vector (Clock 1 concerns only future batch
research) and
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
| Snapshot | Activation parent | No historical recovery in core |
| Anchor data-availability window (deferred batches) | 2,016 blocks from anchor height | Research only; not core |
| Fixed T1/T2 competition window | 2,016 blocks from first valid recording | Higher-ranked timely evidence supersedes without restarting |
| T3 commitment burial | Deferred research | T3 excluded from core |
| Emergency freeze scope | Class A first; Class B by evidence | Limit unnecessary trapping of funds |
| T1/T2 claim deadline | None | Avoid forfeiture of durable evidence |
| Batch anchor | Not in initial review profile | Independent data-availability research only |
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
- direct-anchor enumeration index format and inclusion verification
  (batch leaf data-availability enforcement only if batching is ever
  proposed as future research, not for the v2 core);
- control-proof profiles per script class (§8.3), including P2PK and
  threshold multisig; and
- evidence grading operations: who grades, appeal process, false-positive
  remedy, and loss allocation.

Open questions:

1. Should Shield commitments bind individual outpoints, scripts, accounts, or
   wallet-level derivation trees?
2. Can T1 claims be made unlinkable, and could future custodian batches
   (not v2 core) ever be made auditable enough to adopt?
3. What proof system and statement are practical for T2 seed-knowledge claims?
4. How should multisig, timelocked, Lightning, and complex script policies
   register and claim?
5. What maturity period meaningfully reduces secret-attacker registration
   without excluding legitimate late adopters?
6. Is earliest-valid priority with a 2,016-block claim challenge window
   (from claim recording; the Clock 1 data-availability window applies
   only to future batch research) workable,
   and can independently authorized rotation (key rotation, inheritance, custody
   change) be added without letting a post-break attacker supersede?
7. What evidence should trigger a freeze, and who bears the cost of a false
   trigger?
8. What damage is left unrecovered by the activation-parent boundary if theft began secretly?
9. What evidence, beyond canary-grade demonstrations, could ever be decisive
   enough for excision — and who bears the loss when grading is wrong?
10. How are coinbase rewards, fees, and miner incentives handled during replay?
11. What post-quantum signature and output type best satisfy size, validation,
    hardware, backup, and state-management constraints?
12. How can small balances be claimed economically?
13. What happens to Lightning channels and HTLCs during a freeze?
14. How should dormant (T5) rights — legacy spend frozen, later
    qualifying proof may claim, never reallocated — remain available to
    later valid evidence, and is there any legitimate process for
    revisiting that decision?
15. How should the proposal interact with BIP-360, BIP-361, PACTs, BQP, ES8,
    rate-limit designs, and Waystone/SHRINCS rather than duplicate them?

## 16. Prototype status

The v2 narrowed synthetic model is in `src/bqrp/hardened.py` and is separately
described in [review-profile-v2.md](review-profile-v2.md). The following v1
encoding table describes **historical fixtures only**; v1 must not be
accepted as v2 and neither version is a consensus encoding.

The historical v1 Python code is a **non-normative state-machine toy**.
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
`src/bqrp/archive.py` (with `src/bqrp/merkle.py` for the historical v1
batch roots), are:

| Encoding | Tag / version | Definition |
| --- | --- | --- |
| Commitment | `BQRP/commitment/v1` (`COMMITMENT_VERSION = 1`) | Tagged hash over the length-prefixed fields of §8.2, preceded by the text field `BQRP commitment` and the u64 version |
| Control proof hash | `BQRP/control-proof/v1` | Tagged hash over the length-prefixed control-proof bytes |
| PQ destination descriptor hash | `BQRP/pq-destination-descriptor/v1` | Tagged hash over the length-prefixed descriptor bytes |
| Claim nullifier | `BQRP/claim-nullifier/v1` | Tagged hash over length-prefixed `chain_id` (internal byte order), snapshot root, activation/fork identifier, txid (internal byte order), and u32 vout; amount excluded (§9.4) |
| Snapshot archive coin leaf | `BQRP/archive-coin/v1` | Tagged hash over the length-prefixed serialized outpoint, scriptPubKey, coinbase flag, and u64 creation height |
| Snapshot archive empty root | `BQRP/archive-empty/v1` | Tagged hash of the empty message, for an archive with no coins |
| Snapshot archive identifier | `BQRP/archive/v1`, format `bqrp-snapshot-archive/v1` | Tagged hash over length-prefixed `chain_id` (internal byte order), u64 height, block hash (internal byte order), u64 coin count, u64 total satoshis, and coin root |
| Historical v1 batch Merkle leaf / node / root (not v2 core) | `BQRP/merkle-leaf/v1`, `BQRP/merkle-node/v1`, `BQRP/merkle-root/v1` | Leaf-count-bound root: the root tag binds the u64 leaf count with the tree root |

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
