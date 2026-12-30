# BQRP Review Guide

Thank you for reviewing BQRP. This guide explains what feedback is most useful,
how to structure a technical critique, and which claims the proposal does not
make.

BQRP is a research draft. It is not an activated BIP, has no network consensus,
and is not production software. Critical review is more valuable than
endorsement.

## 1. Recommended reading order

For a first pass:

1. [README](../README.md) — scope, modules, and limitations.
2. [FAQ](faq.md) — plain-language model.
3. [Prior art](prior-art.md) — relationship to existing proposals.
4. [Specification](specification.md) — detailed design.
5. [Threat model](threat-model.md) — attacks and residual risks.
6. Module drafts:
   - [Shield](../bips/bqrp-1-shield.md)
   - [Rescue](../bips/bqrp-2-rescue.md)
   - [Continuity](../bips/bqrp-3-continuity.md)

Reviewers with limited time should focus on one module and state that scope in
their feedback.

## 2. Claims to test

Please test these claims adversarially:

1. A legacy private key alone cannot produce a valid Rescue claim.
2. A Shield commitment is control-bound and cannot be redirected to a
   different coin or destination; junk commitments without a valid control
   proof are ineligible and cannot block a legitimate claim.
3. Earliest-valid priority is provable from publicly enumerable direct
   anchors (batch roots are ineligible in the v2 core; batching is
   future research), and the fixed challenge window correctly lets an
   earlier valid commitment prevail in competition. There is no
   standalone legacy-key revocation to test as a core feature, because a
   secretly derived legacy key cannot authenticate revocation.
4. A claim cannot be replayed across forks, snapshots, or outpoints
   (snapshot root + activation/fork identifier binding, not genesis alone).
5. T2 seed proofs do not leak seed material and cannot be forged by an attacker
   who only derived a leaf key.
6. T3 commit-and-reveal is safe only under stated attacker-speed assumptions.
7. T4 cannot be expanded into centralized assignment of personal coins.
8. Continuity excises only decisively evidenced theft, replays unknown
   transactions as legitimate, and cannot create duplicate value.
9. Emergency triggers cannot be cheaply faked or captured.
10. Registration and claiming do not create unacceptable privacy leaks.
11. Validation and mempool costs can be bounded under adversarial load,
    including anchor enumeration and provisional-claim state.

If any claim fails, a concrete counterexample is the most useful response.

## 3. High-value review areas

### Cryptography

- commitment construction, salt length, and domain separation;
- Merkle batching and inclusion proofs (historical v1 / future
  research only, not v2 core);
- zero-knowledge statement for seed knowledge;
- proof-system soundness, setup, and post-quantum security;
- nullifier derivation and unlinkability;
- signature algorithm agility and hybrid downgrade paths;
- stateful signature backup and restore risks.

### Consensus and validation

- snapshot serialization and accumulator design;
- claim-state transition rules;
- freeze scope and activation evidence;
- replay ordering, fees, coinbase, and timelocks;
- worst-case block construction;
- mempool admission and denial-of-service limits;
- interaction with existing script and witness rules.

### Wallets and hardware

- registration user experience;
- recovery-artifact backup and inheritance;
- seed handling during T2 proving;
- hardware signing constraints;
- descriptor representation;
- address/script classes that cannot participate;
- small-balance economics.

### Custodians and exchanges

- batch inclusion proofs for customers (future batch research only;
  v2 core is direct anchors only);
- liability reconciliation;
- omnibus wallet claim allocation;
- insolvency and legal-process interaction;
- deposit, withdrawal, and freeze operations;
- insider fraud controls.

### Economics and governance

- property-rights effects of dormant (T5) coins: legacy spend frozen,
  a later qualifying proof may claim, never reallocated;
- false-trigger and panic costs;
- snapshot-height distributional effects;
- emergency-power expiry;
- chain-split incentives;
- whether rate limits or ES8-style settlement dominate Rescue.

### Adjacent protocols

- Lightning channels, HTLCs, and watchtowers;
- multisig and timelocked scripts;
- DLCs and other secp256k1-dependent contracts;
- silent payments and public-key exposure;
- sidechains, bridges, and wrapped bitcoin.

## 4. How to write a useful issue

A strong technical issue includes:

```text
Title: [Shield|Rescue|Continuity|Cross-cutting] Short statement of the problem

Scope:
- Document and section reviewed
- Module and claim tier affected

Problem:
- Concrete attack, ambiguity, incompatibility, or operational failure

Assumptions:
- Attacker capability
- Timing, cost, and access required
- Honest-party behavior assumed

Impact:
- Funds at risk
- Privacy, finality, validation, or governance harm
- Who is affected

Evidence:
- Counterexample, calculation, test vector, citation, or prototype result

Suggested direction:
- Fix, simplification, alternative design, or reason to remove the mechanism

Open question:
- What decision or measurement would resolve the issue?
```

Please separate:

- **fatal flaw** — the mechanism cannot achieve its stated property;
- **fixable flaw** — the property may hold with a design change;
- **parameter concern** — the mechanism works only within a measurable range;
- **policy disagreement** — the mechanism works but should not be adopted; and
- **editorial issue** — wording, attribution, or clarity.

All five are useful, but they require different responses.

## 5. Prior-art corrections

BQRP explicitly builds on earlier work, including BIP-360, BIP-361, PACTs,
Bitcoin Quantum Parachute, commit-and-reveal designs, rate-limit proposals,
ES8, and Waystone/SHRINCS.

If BQRP duplicates or misstates earlier work, please provide:

- author and title;
- date or venue if known;
- the overlapping mechanism;
- the property that differs; and
- whether BQRP should cite, adopt, interoperate with, or defer to that work.

Attribution corrections will be treated as substantive review, not as
reputational attacks.

## 6. Prototype review

The Python model is a non-normative state-machine toy. It is not consensus
code, not a wallet, and does not handle real keys or funds. Its commitment
serialization (length-prefixed fields under `BQRP/commitment/v1`) is defined
by the reference implementation and test vectors and remains provisional.

Useful prototype feedback includes:

- a failing test case;
- an invalid claim accepted by the model;
- a valid claim rejected by the model;
- ambiguity that prevents an independent implementation;
- performance or memory measurements;
- missing invalid vectors; and
- differences between the documents and the model.

To run the toy model and its tests:

```bash
python -m pip install -e .
python -m bqrp demo
python -m unittest discover -s tests
```

Do not use the prototype with real seeds, private keys, or funds.

## 7. Security-sensitive findings

If you find a flaw that could affect real funds in a future implementation,
please describe the affected module, assumptions, and impact clearly. Because
BQRP is not deployed, public discussion is generally appropriate; however, do
not publish anyone's private keys, seeds, personal data, or credentials in an
issue.

For sensitive coordination, contact Sheng Yen Chen at
<yen@beyondgold21.com>.

## 8. What not to assume

Reviewers should not assume that BQRP claims:

- a BIP number or BIP-editor approval;
- Bitcoin Core, miner, exchange, custodian, or wallet support;
- independent cryptographic audit;
- production readiness;
- recovery of every exposed coin;
- selection of ML-DSA-65 or any single signature scheme;
- invention of commitments, canaries, freezes, or snapshot claims; or
- authority to decide which chain is “Bitcoin.”

If any document appears to claim one of these, please flag the wording.

## 9. Review outcomes

Possible outcomes include:

- revise a mechanism;
- narrow a module;
- merge BQRP work into an existing proposal;
- keep Shield but reject Rescue or Continuity;
- retain the documents as a negative result; or
- advance one module to byte-level specification and independent prototypes.

The objective is not to preserve the BQRP name. The objective is to help
Bitcoin prepare for a post-quantum transition with the simplest safe design
available.
