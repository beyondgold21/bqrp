# BQRP — Bitcoin Quantum Recovery Protocol

BQRP is an open research proposal for preserving provable Bitcoin ownership if
secp256k1 private keys become derivable from exposed public keys before Bitcoin
has completed a post-quantum consensus upgrade.

It is organized as two core modules plus an appendix:

1. **Shield** — a pre-commitment recovery registry that lets holders record,
   before an emergency, evidence binding legacy coins to a future
   post-quantum destination.
2. **Rescue** — an emergency freeze and snapshot-claim framework with tiered
   proofs of ownership.

**Appendix: Continuity (independent research note — not part of the core
BQRP proposal (Shield + Rescue)).** Continuity explores evidence-graded
handling of suspected quantum theft. It does **not** claim an ability to
identify general quantum theft; only canary-grade decisive evidence could
ever justify excision, and unknown or suspected transactions replay as
legitimate by default. Rejecting Continuity does not affect Shield or Rescue.

![Diagram of the two core BQRP modules, Shield pre-commitments before an emergency and Rescue snapshot claims after a proven break, plus the Continuity appendix on evidence-graded replay](assets/bqrp-overview.svg)

> **Status:** research draft. BQRP is not an activated BIP, has no Bitcoin
> network consensus, is not production software, and must not be relied on to
> protect real funds. Nothing in this repository changes Bitcoin's current
> rules.

## The core principle

After a practical key-derivation break, a legacy private key no longer proves
ownership: the legitimate owner and the attacker may both possess it.

BQRP therefore bases recovery eligibility on evidence that a quantum attacker
cannot forge after the fact, such as:

- a control-bound commitment anchored before the relevant cutoff (see Shield
  below);
- knowledge of the wallet seed from which a key was derived;
- control of a public key that had not been exposed before the emergency; or
- a tightly bounded, publicly accountable custodian attestation.

A legacy private-key signature alone is **never** sufficient for a BQRP rescue
claim.

## What “lossless” means here

“Lossless” here means only **balance-preserving before fees and recovery
costs, for owners who can present qualifying proof**. Claim fees, proof
generation, batching, and operational recovery costs can still reduce what an
owner ultimately receives. BQRP is designed to preserve qualifying balances
before those costs, Bitcoin's 21 million supply cap, and as much transaction
finality as possible.

It cannot honestly promise recovery of every coin. An exposed-key coin whose
owner has neither a prior commitment nor a usable seed proof is
cryptographically indistinguishable from a coin controlled by an attacker. Under
this proposal, such a coin would remain frozen or unspendable rather than be
reallocated, auctioned, burned for redistribution, or replaced with new supply.

That limitation is not an implementation detail. It is the central reason to
design and review recovery evidence **before** an emergency.

## Status

| Area | Current state |
| --- | --- |
| Proposal | Research draft for public review |
| BIP status | No assigned BIP number; not submitted as an activated proposal |
| Consensus | No Bitcoin network consensus or activation schedule |
| Reference code | Non-normative state-machine toy only; not consensus code |
| Release gate | **Not releasable for real funds.** Public review, byte-level specification, independent implementations, and adversarial test vectors are required first |
| Known blockers | Control-proof profiles per script class; anchor enumeration and batch data availability; Rescue state-transition rules (likely hard fork / new-chain coordination); post-quantum output and signature selection. Appendix-only Continuity theft-evidence grading and appeal process are not blockers for Shield or Rescue |
| Optional examples | `SKIP` is **not** a pass: `examples/regtest_smoke.py` and `examples/mldsa_demo.py` printing `SKIP` means they were not exercised (missing Bitcoin Core / OpenSSL 3.5+), and CI does not run them as passes (see Quickstart) |
| Cryptography | Algorithm-agile design; no post-quantum signature choice is settled |
| Security review | Independent review requested; no audit claimed |
| Production use | **Do not use with real funds** |

## Architecture at a glance

```mermaid
flowchart TD
    A[Before an emergency] --> B[Shield: anchor recovery commitments]
    A --> C[Migrate to post-quantum outputs when available]
    B --> D{Quantum break proven?}
    C --> D
    D -->|No| E[Continue normal migration and review]
    D -->|Yes| F[Rescue: freeze exposed legacy spends]
    F --> G[Snapshot UTXO set before proven theft]
    G --> H[Tiered claims into post-quantum outputs]
    H --> I[Optional appendix: Continuity excises only canary-grade decisively evidenced theft]
    I --> J[Replay unknown, suspected, and legitimate transactions as legitimate]
    J --> K[Preserve provable balances and 21M cap]
    H --> L[Unprovable exposed coins remain frozen]
```

The two core modules are deliberately separable, and the Continuity appendix
is separate from both. The community could adopt a commitment format without
adopting an emergency freeze, or adopt snapshot claims without adopting
Continuity's transaction-replay rules. Rejecting Continuity does not affect
Shield or Rescue. BQRP should be judged core module by core module, not as an
all-or-nothing package.

## Two core modules + appendix

### 1. Shield — pre-commitment recovery registry

Shield commitments **MUST be control-bound**. A commitment binds:

- `chain_id` (network/genesis identity);
- the legacy `outpoint` and amount;
- `pq_destination_descriptor_hash`, committing to the future post-quantum
  destination descriptor;
- `control_proof_hash`: the hash of a script-appropriate, pre-break proof of
  control (for example a BIP-322 full proof, or a script-specific equivalent)
  over a message binding the network/genesis, the outpoint and scriptPubKey
  hash, the amount, the PQ destination descriptor hash, the expiry, and the
  salt;
- `expiry_height`; and
- a secret `salt` retained by the holder.

At claim time the holder reveals the control proof; the anchored commitment
proves that this proof existed before the cutoff. The **earliest valid
control-bound commitment wins**. Commitments without a valid control proof —
including junk or griefing commitments naming someone else's coin — are
ineligible and confer no priority.

Anchors must be **publicly enumerable** (a standard OP_RETURN magic, or a
batch root whose leaf data is published under a data-availability
requirement), and a claim must reference its anchor. T1 claims are provisional
during a claim challenge window (provisionally 2,016 blocks from claim
recording, distinct from the anchor data-availability window) in which an
earlier valid control-bound commitment supersedes; they finalize only after the
window. Batch roots without available leaf data are ineligible. Enumerating
anchors and tracking provisional claims imposes indexing and state burden on
nodes and auditors; that cost is part of the design, not an afterthought.

Script classes are not uniform: P2PK, single-signature, multisig-threshold,
timelocked, and complex or custodial scripts may each need a separate
control-proof profile, and some may be excluded until such a profile exists.
Message-signing authority is not automatically spending authority.

Shield is related to earlier commitment and timestamping proposals. BQRP does
not claim to have invented pre-commitments. Its only claimed contribution is
integration into a common claim framework; PACTs, BQP, or ES8 may be simpler
and preferable, and BQRP should defer to them if so. See
[Prior art](docs/prior-art.md).

Draft module document: [BQRP-1: Shield](bips/bqrp-1-shield.md)

### 2. Rescue — emergency freeze and snapshot claims

Rescue addresses a sudden, proven break. Its sequence is:

1. freeze the legacy spends that would let an attacker move exposed coins;
2. select a snapshot height before the earliest decisively evidenced theft,
   with a safety margin for delayed detection;
3. convert snapshot UTXOs into claimable rights rather than spendable legacy
   outputs;
4. accept tiered ownership proofs; and
5. pay claims only to destination-bound post-quantum outputs.

#### Claim tiers

| Tier | Evidence | Intended use |
| --- | --- | --- |
| **T1** | Mature, valid control-bound Shield commitment anchored before cutoff, surviving the challenge window | Strongest general recovery path, including exposed-key coins |
| **T2** | Zero-knowledge proof of wallet-seed knowledge; initial scope limited to one HD wallet profile (BIP-39 + BIP-32/44, path `m/44'/0'/0'`; see specification §9.5) | Owners of that HD wallet profile who did not pre-commit |
| **T3 (non-normative / experimental)** | Commit-and-reveal using a previously unexposed public key | Unexposed-key coins while derivation is slower than confirmation |
| **T4 (non-normative / experimental)** | Bounded custodian or multisig attestation | Publicly identifiable custodial and threshold-script coins only |
| **T5** | No qualifying evidence | No claim; coin remains frozen/unspendable and is not reallocated |

T3 and T4 are **non-normative / experimental**: they are not settled core
claim paths and must not be relied on as if they were. T2's initial scope is
limited to the single HD wallet profile above (BIP-39 + BIP-32/44, path
`m/44'/0'/0'`; see specification §9.5); other wallet profiles are out of
initial scope unless separately specified and reviewed.

Rescue's freeze, snapshot-claim state, and nullifier set are **likely a hard
fork or new-chain social-coordination event**, not a soft fork. BQRP does not
claim soft-fork compatibility unless and until a precise soft-fork formulation
is proven. The state-transition rules remain underspecified; see the blockers
in the [specification](docs/specification.md).

Draft module document: [BQRP-2: Rescue](bips/bqrp-2-rescue.md)

### Appendix — Continuity (independent research note)

> **Appendix: independent research note — not part of the core BQRP proposal
> (Shield + Rescue).** Continuity is the least mature and most contestable
> material in this repository. It should be read as a question for reviewers —
> whether any theft-excision rule can meet an acceptable evidence standard —
> not as a settled recommendation. Rejecting Continuity does not affect
> Shield or Rescue; either or both core modules could be adopted while
> Continuity is rejected outright.

Continuity does **not** claim an ability to identify general quantum theft.
It rejects a full-chain rollback, but it also rejects the idea that theft can
usually be “proven” from chain heuristics. Suspected theft is
**evidence-graded**:

- only canary-grade decisive evidence could ever justify excision (for
  example, a spend of a properly constructed canary output, or a publicly
  verifiable key-derivation demonstration tied to the transaction);
- dormancy, address clustering, timing, and market behavior are **signals, not
  proof**, and never suffice for excision on their own;
- unknown, suspected, or unclassifiable transactions replay as legitimate by
  default: the burden of proof rests on excision, not on the spender;
- outputs of decisively excised theft cannot be claimed by the attacker; and
- transactions dependent on excised inputs fall back to snapshot claims rather
  than creating duplicate value.

False positives, appeals, and who bears the loss when classification is wrong
are open questions. If Continuity were ever adopted independently, it would
likely be a hard fork or new-chain coordination event, and its
state-transition rules are not specified tightly enough for consensus. None
of that is a prerequisite for, or a blocker to, Shield or Rescue.

Appendix research note: [BQRP-3: Continuity](bips/bqrp-3-continuity.md)

## How BQRP compares

BQRP is a modular integration draft under one evidence framework, not a claim
to have invented its ingredients; each core module can be adopted, replaced,
or rejected independently, the Continuity appendix can be rejected without
affecting Shield or Rescue, and simpler prior art should win where it covers
the same ground. See [Prior art](docs/prior-art.md) for sources and detail.

| Existing work | Approach | What it covers | BQRP delta or relationship |
| --- | --- | --- | --- |
| PACTs | Private timestamped BIP-322 address-control proof, later proven post-quantum (e.g. STARK) | Pre-break ownership evidence without moving coins | Direct prior art for Shield and likely simpler and more private; BQRP only adds destination binding, batching/priority rules, and integration with other claim tiers |
| Bitcoin Quantum Parachute (BQP) | Pre-registered post-quantum second key plus dormant emergency rule and canary trigger | Registration and emergency activation in one design | Direct prior art for Shield/Rescue and arguably a simpler complete package; BQRP separates its core modules, stays algorithm-agile, and adds tiered snapshot claims |
| ES8 | Evidence-graded settlement with escrow/challenge windows, no blanket freeze | Post-trigger spend settlement; published spec, prototype, and second implementation | More complete and implementation-tested as a settlement design; BQRP differs by freezing first and leaving unprovable coins frozen, a policy choice reviewers may reject in ES8's favor |
| BIP-361 | Scheduled migration to post-quantum outputs, then legacy-signature sunset with rescue concepts | Orderly, planned transition if there is enough warning time | If BIP-361-style migration completes in time, most of BQRP is unnecessary; BQRP only addresses a sudden break before the schedule finishes |
| Hourglass | Rate-limit spends from exposed-key (especially P2PK) outputs instead of freezing them | Slowing attacker extraction while preserving some spendability | Less disruptive and less confiscation-like than Rescue's freeze, at the cost of letting a patient attacker steal slowly; a possible complement or milder first stage |
| Waystone | P2MR-based cryptography upgrade with SHRINCS-direction and hybrid signature options | The post-quantum destination/output layer BQRP claims would pay into | Not a recovery competitor; BQRP should align its destination descriptor with Waystone if that direction wins, rather than inventing its own output type |

## Design goals

- Preserve, before fees and recovery costs, every balance whose owner can
  present attacker-unforgeable evidence.
- Avoid a full-chain rollback and minimize damage to legitimate finality.
- Preserve the 21 million cap; do not mint compensation or reallocate frozen
  coins.
- Keep recovery destination-bound so claims cannot be redirected by miners,
  relayers, fee sponsors, or front-runners.
- Support batching so exchanges, custodians, and wallet users are not forced
  into one expensive on-chain registration per coin.
- Remain algorithm-agile while Bitcoin's post-quantum signature and output-type
  work is unsettled.
- Make emergency triggers evidence-based and publicly verifiable.
- Separate consensus rules, wallet policy, custodian operations, and social
  decisions instead of hiding them inside one mechanism.

## Non-goals

BQRP does not attempt to:

- guarantee recovery of exposed-key coins with no qualifying evidence;
- identify general quantum theft (the Continuity appendix does not claim this
  ability; only canary-grade decisive evidence could ever justify excision,
  and unknown or suspected transactions replay as legitimate by default);
- decide which chain, ticker, or software release the market should recognize;
- compensate owners from new issuance, a treasury, or other users' coins;
- identify the legal owner of a coin or replace courts and custody contracts;
- protect coins after a holder has disclosed a seed or recovery artifact;
- solve quantum risks to mining, Lightning, DLCs, silent payments, or other
  protocols in this draft; or
- present a finished consensus implementation.

## Post-quantum signature agility

BQRP does not mandate ML-DSA-65 or any other single signature scheme as the
settled answer. Candidate families for evaluation include:

- **ML-DSA** — standardized lattice-based signatures with comparatively large
  keys and signatures;
- **SLH-DSA** — standardized hash-based signatures with small keys, large
  signatures, and conservative hash-function assumptions;
- **SHRINCS / Waystone-direction designs** — Bitcoin-specific hash-based and
  hybrid constructions currently under community discussion; and
- hybrid policies combining a post-quantum signature with a legacy or larger
  elliptic-curve signature during transition, where the security and size
  trade-offs justify it.

The final choice affects witness size, validation cost, hardware-wallet support,
state management, backup behavior, and denial-of-service limits. It should
follow Bitcoin's broader post-quantum output and Script work rather than be
frozen prematurely by this proposal.

## Quickstart

The Python package in this repository is a **non-normative state-machine
toy** illustrating claim logic. It is not a wallet, not consensus code, and
does not handle real keys or funds. The claim ledger approves claims on a
proof-type enum alone — no cryptographic proof verification and no
challenge-window state — so its tests exercise bookkeeping only and **do
not prove protocol security**. Where documents and code disagree, neither
is authoritative until the byte-level specification and test vectors are
frozen.

```bash
git clone https://github.com/beyondgold21/bqrp.git
cd bqrp
python -m pip install -e .
python -m bqrp demo
python -m unittest discover -s tests
```

The demo is intended to show the difference between qualifying and
non-qualifying claims, including why a legacy private key alone is rejected
after a break.

Two optional examples exercise adjacent pieces and skip gracefully when
their dependencies are missing:

```bash
python3 examples/regtest_smoke.py  # needs Bitcoin Core; anchors on regtest
python3 examples/mldsa_demo.py     # needs OpenSSL 3.5+; ML-DSA-65 demo
```

**`SKIP` is not a pass.** If `examples/regtest_smoke.py` or
`examples/mldsa_demo.py` prints `SKIP`, that example was **not** exercised
and has **not** passed: the regtest smoke test was skipped for missing
Bitcoin Core, or the ML-DSA demo was skipped for missing OpenSSL 3.5+ (or an
OpenSSL without ML-DSA-65 support). A `SKIP` exit must never be reported as a
successful run of either example, and CI does not run them as passes. The
machine-readable vectors exercised by the test suite are in
[test-vectors/bqrp-test-vectors.json](test-vectors/bqrp-test-vectors.json).

See [Implementation notes](docs/implementation-notes.md) for what these
do and do not prove.

## Documentation

- [Specification](docs/specification.md) — modular protocol design, claim
  rules, provisional parameters, and open questions.
- [State machine and invariants](docs/state-machine.md) — state transitions
  and the invariants reviewers should check them against.
- [Public review checklist](docs/review-checklist.md) — checklist for public
  reviewers, including what would falsify each claim.
- [Threat model](docs/threat-model.md) — attacker capabilities, assumptions,
  attack paths, mitigations, and residual risks.
- [Prior art](docs/prior-art.md) — relationship to BIP-360, BIP-361, PACTs,
  Bitcoin Quantum Parachute, commit-and-reveal designs, rate limits, ES8, and
  Waystone/SHRINCS.
- [FAQ](docs/faq.md) — plain-language answers and limitations.
- [Roadmap](docs/roadmap.md) — review, prototyping, and standardization gates.
- [Review guide](docs/review-guide.md) — how reviewers can challenge the design
  efficiently and what feedback is most useful.
- [Implementation notes](docs/implementation-notes.md) — snapshot archive
  design, Bitcoin Core cross-check limits, regtest anchor smoke test, and
  the ML-DSA-65 candidate-scheme demo.

Core module drafts:

- [BQRP-1: Shield](bips/bqrp-1-shield.md)
- [BQRP-2: Rescue](bips/bqrp-2-rescue.md)

Appendix (independent research note, not part of the core proposal):

- [BQRP-3: Continuity](bips/bqrp-3-continuity.md)

## Review requested

Review is especially requested from Bitcoin protocol developers,
cryptographers, wallet and hardware-wallet implementers, custodians, exchanges,
miners, Lightning developers, and researchers working on post-quantum
migration.

The most valuable criticism will identify:

- a concrete attack against a claim tier;
- a privacy leak in commitment registration or claiming;
- a denial-of-service or validation-cost problem;
- an unfair or unworkable snapshot/classification rule;
- a simpler design that achieves the same property;
- an incompatibility with existing post-quantum proposals; or
- a governance assumption that should not be embedded in consensus.

Please read the [review guide](docs/review-guide.md) before opening a detailed
technical issue, work through the
[Public review checklist](docs/review-checklist.md), and check transitions
against the [State machine and invariants](docs/state-machine.md). Review of
the Continuity appendix is optional and separate: rejecting Continuity does
not affect Shield or Rescue.

## Authorship and disclosure

BQRP is published by **Beyondgold21 Co., Ltd.**, Taiwan.

Author: **Sheng Yen Chen** &lt;<yen@beyondgold21.com>&gt;

AI-assisted research and drafting were used in preparing this proposal. That
disclosure is not a claim of correctness. Every cryptographic, consensus, and
economic claim in this repository should be treated as unproven until it has
survived independent expert review and reproducible testing.

## Safety warning

Do not send bitcoin to an address, register a commitment, disclose a seed, or
install wallet software solely because of this repository. BQRP has no
activated network rules and no production implementation. Any future real-world
registration system would need public specifications, interoperable test
vectors, reviewed wallet support, and a clearly identified activation process.
