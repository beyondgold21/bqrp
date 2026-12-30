# BQRP Review Checklist

Status: research draft, independent review requested, no audit
claimed. BQRP is not an activated BIP, has no Bitcoin network
consensus, and must not be relied on to protect real funds. This
checklist is for reviewers who want to reproduce what exists, see
plainly what is unverified, and aim criticism where it is most useful.
The [review guide](review-guide.md) covers reading order and how to
structure a critique; the [state machine](state-machine.md) states the
invariants a critique can target.

Critical review is more valuable than endorsement. A concrete
counterexample, a simpler design that achieves the same property, or a
demonstration that a module should be dropped are all successful
review outcomes.

## Narrow v2 scope

Read [review profile v2](review-profile-v2.md) and [state machine](state-machine.md)
first. Direct anchors only (batching is roadmap/future research); no
standalone legacy-key revocation, because a secretly derived legacy key
cannot authenticate revoking the owner's commitment; no core historical
replay, no core T3/T4. T5 is dormant: legacy spend frozen, a later
qualifying proof may claim, never reallocated. The activation
partition and candidate verification outcomes in the model are synthetic.
The 14 unverified security and comparative claims below remain open;
batch, T3/T4 and Continuity are deferred research, not core deployment paths.

## 1. Reproduction steps

Requirements: Python 3.11 or newer and `make`. No third-party Python
dependencies are needed for the package, demo, or tests.

```bash
git clone https://github.com/beyondgold21/bqrp.git
cd bqrp
make check
make demo
make vectors
git diff -- test-vectors/bqrp-test-vectors.json
```

What each step does, and what it does not prove:

- `make check` byte-compiles `src`, `tests`, and `examples`, then runs
  the full `unittest` suite. Passing tests exercise toy-model
  bookkeeping only: nullifiers, double-claim rejection, registry
  eligibility arithmetic, archive determinism, Continuity graph
  replay, simulated reorgs, and test-vector stability. They do not
  prove protocol security, because the prototype verifies no
  cryptographic proof (see §2).
- `make demo` runs the non-normative demo contrasting qualifying and
  non-qualifying claims, including why a legacy private key alone is
  rejected after a break. It uses fixed test data, no real keys.
- `make vectors` regenerates `test-vectors/bqrp-test-vectors.json`
  from fixed public inputs. On an unmodified checkout the following
  `git diff` should be empty; a non-empty diff means an encoding
  changed, which is a breaking change to review explicitly, not to
  commit silently. The vectors pin this toy model's provisional
  encodings for regression testing; they are not a frozen consensus
  format. See [implementation notes](implementation-notes.md).

Equivalent commands without `make` are in the
[README](../README.md) quickstart.

### Optional examples: SKIP is not a pass

```bash
python3 examples/regtest_smoke.py
python3 examples/mldsa_demo.py
```

- `examples/regtest_smoke.py` needs Bitcoin Core (`bitcoind` /
  `bitcoin-cli` via `$BITCOIND` / `$BITCOIN_CLI` or `PATH`) and anchors
  a commitment hash on regtest. Without Bitcoin Core it prints `SKIP`
  and exits 0.
- `examples/mldsa_demo.py` needs OpenSSL 3.5+ with ML-DSA support and
  signs/verifies a claim message with ML-DSA-65. On older OpenSSL it
  prints `SKIP` with the version found and exits 0.

**`SKIP` means the path was not exercised. It is not a pass, not
partial credit, and not evidence the example works.** CI does not run
these examples as passes. When reporting results, state `SKIP`
explicitly with the missing dependency and version, or state the real
output from an environment that has the dependency. A review that
reports "all examples pass" based on `SKIP` output is incorrect and
will be asked to rerun.

Even when they run, both examples are narrow: the regtest script
validates anchor transaction plumbing with a placeholder control
proof, and the ML-DSA script measures one candidate scheme that BQRP
does not mandate. Neither validates a claim end to end.

## 2. Unverified security claims

Treat every item below as **unproven** until independent expert review
and reproducible testing establish it. The prototype approves claims
on a proof-type enum and a caller-supplied validity flag, with no
cryptographic verification, so no test result upgrades any item here.

- **T1 unforgeability.** That a control-bound Shield commitment cannot
  be forged, backdated, griefed, or redirected after a break, for any
  script class. Control-proof profiles per script class (P2PK,
  multisig threshold, timelocked, complex/custodial) are unspecified,
  and message-signing authority is not always spending authority.
- **Earliest-valid priority on a real chain.** That direct anchors can
  be enumerated completely and priority survives reorgs, censorship,
  and fee pressure within the challenge window. (Batch leaf data
  availability is a future-research question; batches are ineligible in
  the v2 core.)
- **T2 seed proofs.** That a practical, post-quantum-secure
  zero-knowledge statement proves seed knowledge without leaking seed
  material, at acceptable proving cost, for real wallet derivation
  schemes. No circuit, statement, or proof system is specified.
- **T3 commit-and-reveal.** That attacker derivation stays slower than
  commitment burial plus confirmation for long enough to matter, under
  mempool censorship and fee spikes. The disabling condition is
  stated, not measured.
- **T4 containment.** That custodian/threshold attestation can be
  bounded to publicly identifiable custodial coins and cannot expand
  into centralized assignment of personal coins.
- **Freeze and snapshot legitimacy.** That an emergency freeze scope,
  snapshot height, and activation process can be chosen fairly under
  panic, false triggers, secret prior exploitation, and chain splits.
  Rescue/Continuity are likely hard-fork or new-chain coordination
  events; no soft-fork formulation is claimed or proven.
- **Cross-fork replay protection in deployment.** Snapshot-root plus
  activation binding is specified and modeled in nullifier derivation,
  but no live fork, wallet, or consensus implementation has tested it.
- **Conservation and mutual exclusion under consensus.** The
  invariants in the [state machine](state-machine.md) are checked only
  as toy bookkeeping, including simulated (rebuilt-state) reorgs.
  Nullifier-set growth/pruning, finalization depth, and deep-reorg
  behavior are unspecified blockers.
- **Continuity classification.** That decisive-evidence grading,
  excision, appeals, and loss allocation can be operated fairly.
  Continuity is the most speculative module; no cited prior art
  endorses theft excision as specified.
- **Trigger evidence.** That canary outputs or other evidence can
  prove a break without insider, false-trigger, or capture risk.
  Canaries are prior art, and their ceremony/monitoring requirements
  are not specified here.
- **Privacy.** That registration and claiming do not leak which coins
  were registered, link legacy outpoints to post-quantum destinations
  unacceptably, or (for future batch research) let batch operators
  profile customers.
- **Validation cost and DoS bounds.** That anchor enumeration,
  provisional-claim state, large post-quantum signatures, and proof
  verification can be bounded under adversarial load, and that small
  balances remain economically claimable.
- **Post-quantum destination choice.** No signature scheme or output
  type is selected or validated for size, verification cost, hardware
  wallets, backup/restore, or hybrid downgrade behavior.
- **Comparative value.** That BQRP's integration adds anything over
  simpler prior art (PACTs, BQP, ES8, BIP-361 migration, rate limits).
  See [prior art](prior-art.md); deferring to a simpler design is an
  acceptable conclusion.

## 3. Reviewer questions

Answering any one of these with evidence is useful; reviewers with
limited time should pick one module and state that scope.

### Shield (T1)

- Can a junk or griefing commitment block, delay, or outrank a
  legitimate claim under the earliest-valid and challenge-window
  rules? (Batch roots are ineligible in the v2 core; is that exclusion
  actually enforced everywhere, including historical v1 paths?)
- Is the maturity period (provisionally 4,320 blocks) and challenge
  window (provisionally 2,016 blocks from claim recording) workable
  under reorgs, censorship, and registration volume? What breaks
  first?
- Which script classes can produce a sound control proof, and which
  must be excluded? Where does message-signing authority diverge from
  spending authority in a way that endangers coins?
- Does registration or claim-time opening leak the public key, the
  registered outpoint set, or the destination link beyond what the
  design admits?

### Rescue (freeze, snapshot, T2–T5)

- Is freezing exposed legacy spends justified versus rate-limiting
  (Hourglass-style) or ES8-style evidence-graded settlement without a
  blanket freeze? Who is harmed in each design, and how badly?
- How should `H_snap` be selected if theft began secretly, and what
  distributional consequences follow from each candidate rule?
- Is there a T2 statement and proof system that is practical for real
  HD wallets, including future proof aggregation, hardware constraints,
  and seed handling during proving?
- Under what measured attacker speed must T3 be disabled, and who
  decides, on what evidence?
- Can T4 be bounded in consensus rules, or does it inevitably become
  discretionary assignment? What liability proof should customers be
  able to verify?
- Can dormant (T5) rights — legacy spend frozen, a later qualifying
  proof may claim, never reallocated — with no presentation deadline
  remain practically claimable, and how should state growth and eventual
  finalization be handled?

### Continuity (appendix)

- What evidence, beyond canary-grade demonstrations, could ever be
  decisive enough for excision? Who grades it, and what appeal or
  false-positive remedy exists?
- Can replay ordering, fees, coinbase outputs, Lightning/HTLC state,
  and timelocks be specified without transferring funds to the wrong
  party?
- Should Continuity be dropped outright while keeping Shield/Rescue?

### Cross-cutting

- Where do the documents, state machine, prototype, and test vectors
  disagree? Each disagreement is a finding.
- What is the worst-case block: claim count, witness size,
  verification time, anchor-index and nullifier-set growth?
- What activation/governance process could legitimate an emergency
  rule, bound emergency power, and let dissenters exit?
- Which existing proposal should replace which BQRP module, and what
  integration value, if any, remains afterward?

## 4. Reporting findings

- **Design-level issues** (the specification is wrong, ambiguous, or
  duplicative): open a public issue at
  <https://github.com/beyondgold21/bqrp/issues>, using the *Design
  review* template where available. Public discussion is preferred for
  protocol design. Broader questions and prior-art corrections can
  also go to GitHub Discussions at
  <https://github.com/beyondgold21/bqrp/discussions>.
- **Implementation vulnerabilities** in prototype code, or anything
  that could put users of experimental software at immediate risk:
  email <yen@beyondgold21.com> with the subject line
  `[BQRP security]`, including reproduction steps or a proof of
  concept, affected files/versions, and suggested severity. This
  matches [SECURITY.md](../SECURITY.md), which is the authoritative
  reporting policy.
- Please do **not** include private keys, seed phrases, or personal
  data in any report. Use throwaway test keys for proofs of concept.
- Design criticism needs no embargo and is welcome in the open at any
  time. For implementation vulnerabilities, please allow reasonable
  time for analysis before public disclosure; reports are aimed to be
  acknowledged within 7 days. There is no bug-bounty program and no
  promise of payment; reporters are credited unless they ask not to
  be.

A strong report states scope (document/section, module, tier),
assumptions (attacker capability, timing, cost), impact (funds,
privacy, finality, governance), evidence (counterexample, calculation,
test vector, or prototype result), and whether the flaw is fatal,
fixable, a parameter concern, a policy disagreement, or editorial.

## 5. Independent-review invitation

Review is especially requested from Bitcoin protocol developers,
cryptographers, wallet and hardware-wallet implementers, custodians,
exchanges, miners, Lightning developers, and researchers working on
post-quantum migration — including authors of the prior art BQRP
builds on, whose corrections to [prior art](prior-art.md) are
substantive review, not reputational attacks.

Independent implementations and adversarial test vectors are more
valuable at this stage than additional promotional material. If you
implement any part of BQRP independently, please report where the
documents were insufficient to do so; that ambiguity list is itself a
primary review deliverable. Possible outcomes include revising a
mechanism, narrowing or dropping a module, merging work into an
existing proposal, keeping Shield but rejecting Rescue or Continuity,
or retaining the documents as a negative result. The objective is not
to preserve the BQRP name.

## 6. Authorship and AI-assisted disclosure

BQRP is published by **Beyondgold21 Co., Ltd.**, Taiwan. Author:
**Sheng Yen Chen** <yen@beyondgold21.com>.

AI-assisted research and drafting were used in preparing this
proposal, including its documents and prototype code. That disclosure
is not a claim of correctness, originality, or review. Every
cryptographic, consensus, and economic claim in this repository should
be treated as unproven until it has survived independent expert review
and reproducible testing, and reviewers should feel free to discount
any claim that rests only on the authors' assertion.

## Related documents

- [README](../README.md) — scope, modules, and limitations.
- [Specification](specification.md) — design, parameters, blockers.
- [State machine](state-machine.md) — states, transitions, invariants,
  and what tests do and do not check.
- [Prior art](prior-art.md) — relationship to existing work and
  conditions for deferring to it.
- [Review guide](review-guide.md) — reading order and critique format.
- [Implementation notes](implementation-notes.md) — archive, examples,
  and encoding versions.
- [SECURITY.md](../SECURITY.md) — authoritative reporting policy.
