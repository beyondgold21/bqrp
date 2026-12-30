# BQRP Roadmap

BQRP is a research proposal. This roadmap is organized by evidence gates, not
by promotional milestones. A later phase should not begin merely because an
earlier document exists; it should begin when the relevant review questions
have been answered well enough to justify the work.

No phase implies Bitcoin network consensus, BIP assignment, or activation.

The v2 milestone is independent reproduction of the narrowed profile,
then actual proof verification on synthetic keys. Historical reconstruction,
T3/T4 and batching are separate research tracks. The state machine remains
a toy; see [review profile v2](review-profile-v2.md).

## Guiding principles

- Prefer orderly post-quantum migration over emergency recovery.
- Keep the two core modules, Shield and Rescue, independently reviewable.
  Continuity is an appendix (independent research note — not part of the core
  BQRP proposal (Shield + Rescue)): it does not claim an ability to identify
  general quantum theft, only canary-grade decisive evidence could ever
  justify excision, unknown or suspected transactions replay as legitimate by
  default, and rejecting Continuity does not affect Shield or Rescue. No
  Continuity milestone gates Shield or Rescue.
- Reuse or interoperate with existing proposals where they are simpler or
  safer.
- Publish test vectors and failure cases, not only success demonstrations.
- Treat wallet, hardware, custodian, and Lightning constraints as protocol
  constraints.
- Do not encourage real-fund use before independent review and interoperable
  implementations exist.

## Phase 0 — Public research draft

**Goal:** make the problem, core modules, appendix, assumptions, and
limitations reviewable.

Deliverables:

- README and plain-language FAQ;
- modular specification;
- threat model;
- prior-art comparison;
- separate Shield and Rescue core module drafts, plus the Continuity
  appendix research note (not part of the core proposal);
- non-normative state-machine toy and tests; and
- explicit list of open questions.

Exit criteria:

- reviewers can identify the exact claims BQRP makes and does not make;
- prior-art omissions can be corrected publicly; and
- each core module can be criticized without accepting the other, and the
  Continuity appendix can be rejected without affecting Shield or Rescue.

## Phase 1 — Adversarial design review

**Goal:** find fatal flaws before byte-level standardization.

Review tracks:

1. **Cryptography**
   - commitment binding and hiding;
   - seed-proof statement and proof-system choice;
   - destination binding and nullifier derivation;
   - post-quantum signature candidates and hybrid policies.

2. **Consensus and validation**
   - snapshot serialization;
   - claim-state transitions;
   - appendix-only Continuity replay classification and ordering (not a gate
     for Shield or Rescue);
   - worst-case block validation cost;
   - mempool denial-of-service resistance.

3. **Wallet and custody operations**
   - registration and recovery-artifact backup;
   - hardware-wallet feasibility;
   - custodian batch inclusion proofs (future batch research only;
     v2 core is direct anchors only);
   - inheritance, key rotation, and account recovery;
   - small-balance claim economics.

4. **Economics and governance**
   - freeze scope and false-trigger cost;
   - snapshot-height selection;
   - treatment of dormant (T5) coins: legacy spend frozen, a later
     qualifying proof may claim, never reallocated;
   - emergency-power expiry;
   - chain-split and ticker-recognition risks.

5. **Adjacent protocols**
   - Lightning channels and HTLCs;
   - multisig and timelocked scripts;
   - DLCs and other secp256k1-dependent contracts;
   - exchange deposit and withdrawal operations.

Exit criteria:

- major attacks are documented with mitigations or accepted residual risk;
- duplicative mechanisms are removed or aligned with prior art; and
- at least one core module is judged worth prototyping in greater detail, or
  the proposal is narrowed or abandoned. Continuity appendix review is
  optional and never gates this exit criterion.

## Phase 2 — Byte-level specification and test vectors

**Goal:** remove ambiguity from any core module that survives Phase 1. The
Continuity appendix is not byte-level standardized as part of the core
proposal.

Work items:

- canonical encodings for commitments, claims, nullifiers, and destinations;
- domain-separation tags;
- Merkle tree and inclusion-proof formats;
- snapshot UTXO serialization and accumulator;
- claim-tier proof statements;
- error cases and invalid-vector suite;
- privacy analysis for registration and claim openings; and
- compatibility analysis with BIP-360, BIP-361, PACTs, BQP, ES8, and
  Waystone/SHRINCS directions.

Exit criteria:

- independent implementers can produce identical outputs from the specification;
- invalid claims fail for specified reasons; and
- parameter choices are supported by measurements rather than intuition.

## Phase 3 — Independent prototypes

**Goal:** test whether the design can be implemented safely and efficiently.

Prototype tracks:

- Shield registration and direct-anchor verification (batch-anchor
  verification only as future research, not v2 core);
- wallet recovery-artifact creation, backup, and restore;
- T1 commitment claims;
- T2 seed-proof proving and verification benchmarks, initially for the single
  HD wallet profile in specification §9.5 (BIP-39 + BIP-32/44, path
  `m/44'/0'/0'`);
- T3 (non-normative / experimental) commit-and-reveal under different
  attacker-speed assumptions;
- Rescue snapshot and claim-state simulation;
- optionally, appendix-only Continuity replay over synthetic and historical
  transaction graphs (not a gate for Shield or Rescue); and
- worst-case validation and mempool simulations.

At least two independent implementations should be developed for any format
proposed for standardization. A single reference implementation is not enough
to prove that a specification is unambiguous.

Exit criteria:

- cross-implementation test vectors pass;
- performance and block-space costs are measured;
- wallet restore does not create state-reuse or seed-leakage hazards; and
- failure modes are documented in user-facing language.

## Phase 4 — Ecosystem readiness

**Goal:** determine whether real users could use the system without unacceptable
operational risk.

Readiness areas:

- software and hardware wallet support;
- custodian and exchange batch registration (future research only,
  if its data-availability problem is solved; not v2 core);
- customer inclusion-proof verification;
- inheritance and corporate-succession procedures;
- Lightning migration and emergency-close behavior;
- miner and node-operator validation capacity;
- block-explorer and auditor tooling;
- incident-response communications; and
- education that does not overstate protection.

Exit criteria:

- readiness is measured by supported balances and user coverage, not press
  releases;
- unsupported script types and user groups are named explicitly; and
- emergency procedures have been rehearsed on test networks.

## Phase 5 — Formal proposal process

**Goal:** submit only mature, narrowly scoped changes through Bitcoin's open
proposal process.

Possible core submissions could include:

- a Shield commitment format (control-bound, enumerable direct anchors,
  challenge window; batch data availability only if batching is ever
  proposed separately as future research);
- a rescue-claim framework; or
- an emergency-freeze specification.

Continuity is not a core submission candidate: it remains an appendix
independent research note unless a future, separately argued proposal takes
it up on its own. Rejecting Continuity does not affect Shield or Rescue.

Each core submission should be submitted separately with rationale,
backward-compatibility analysis, security considerations, reference
implementation, and test vectors.

BIP numbers are assigned through the BIP process. This repository must not
claim a number before assignment.

Exit criteria:

- public discussion has addressed major objections;
- independent implementations exist;
- activation risks and dissent paths are documented; and
- the proposal remains worthwhile compared with simpler alternatives.

## Phase 6 — Activation discussion

Activation is not a roadmap commitment. It would require a separate community
decision based on evidence available at that time.

Minimum questions before activation:

1. Is there a proven or credibly imminent key-derivation threat?
2. Has orderly post-quantum migration failed or become impossible in time?
3. Are wallets, custodians, miners, and economic nodes ready?
4. Are emergency powers narrow, evidence-based, and time-bounded?
5. What happens to users who reject the rules?
6. Can the system be rehearsed without risking real funds?
7. Is the expected theft prevented greater than the finality and governance
   harm caused?

If those questions cannot be answered, BQRP should remain dormant research.

## Core-module and appendix priorities

### Shield

- Compare directly with PACTs and BQP registration; defer if simpler.
- Define control-proof profiles and eligibility per script class (P2PK,
  single-sig, multisig threshold, timelock, complex/custodial).
- Specify direct-anchor enumeration, earliest-valid priority, and the
  challenge window; measure indexing/state burden. Batch leaf data
  availability is a future-research question only, not a v2 core gate.
- Solve renewal and inheritance without standalone legacy-key
  revocation: the core recognizes no legacy-key-only revocation or
  supersession, because a secretly derived legacy key could revoke the
  legitimate owner's commitment. Any future rotation needs independent
  authentication, researched separately.
- Measure privacy against dictionary and correlation attacks.

### Rescue

- Resolve the underspecified state-transition blockers (specification §15);
  treat Rescue as a likely hard fork / new-chain coordination event unless a
  precise soft-fork formulation is proven.
- Define trigger evidence and false-trigger handling.
- Specify snapshot selection and serialization.
- Benchmark T2 proving and verification for its initial single HD wallet
  profile (BIP-39 + BIP-32/44, path `m/44'/0'/0'`; see specification §9.5).
- Keep T3 and T4 marked non-normative / experimental; bound T4 so it cannot
  become centralized assignment if it is ever pursued.
- Model claim volume, fees, and small balances.

### Appendix — Continuity (independent research note)

Appendix: independent research note — not part of the core BQRP proposal
(Shield + Rescue). Nothing in this subsection gates Shield or Rescue, and
rejecting Continuity does not affect either core module.

- Keep the scope honest: Continuity does not claim an ability to identify
  general quantum theft; only canary-grade decisive evidence could ever
  justify excision; dormancy/clustering are signals, not proof; unknown or
  suspected transactions replay as legitimate by default.
- Define false-positive, appeal, and loss-allocation rules.
- Prove replay cannot create duplicate value.
- Handle coinbase, fees, timelocks, Lightning, and dependent transactions.
- Quantify harm from classification errors in both directions.
- Decide whether the appendix is legitimate enough to retain at all, versus
  ES8-style settlement or outright rejection.

## Stop conditions

BQRP should be narrowed, merged into another proposal, or abandoned if review
shows that:

- an existing design achieves the same properties more simply;
- claim soundness depends on unrealistic cryptography or operations;
- privacy loss is unacceptable;
- validation costs cannot be bounded;
- emergency governance cannot be constrained; or
- the proposal distracts from more urgent orderly migration work.

Separately, the Continuity appendix should be dropped if its classification
is too subjective for consensus; dropping it does not affect Shield or
Rescue and is not by itself a reason to abandon the core proposal.

Publishing a negative result is a successful research outcome if it prevents an
unsafe design from being adopted.
