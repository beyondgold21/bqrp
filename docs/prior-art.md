# Prior Art and Relationship to Existing Work

BQRP is a modular integration draft under one evidence framework, not a claim
to have invented pre-commitments, canaries, emergency freezes, snapshot
claims, or post-quantum signatures. Each module can be adopted, replaced, or
rejected independently, and simpler prior art should win where it covers the
same ground. Many of its ingredients appear in earlier Bitcoin research and
proposals. The README's "How BQRP compares" table summarizes this document;
where the two differ in emphasis, this document is the detailed source.

This document records the relationship honestly so reviewers can compare BQRP
with existing work, identify duplication, and decide whether any part of BQRP
adds value.

## 1. Summary

Primary sources are cited with author, date, and status where known. Status
means status at last check for this draft and must be re-verified before any
formal submission.

| Existing work | Author / date / status | Main idea | Relationship to BQRP |
| --- | --- | --- | --- |
| [BIP-360 P2MR](https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki) | Hunter Beast, Ethan Heilman, Isabel Foxen Duke; draft BIP, not activated | Output type that avoids exposing a Taproot key-path public key | BQRP destinations should align with P2MR-style hidden-key outputs |
| [BIP-361](https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki) | Jameson Lopp et al.; draft BIP, not activated | Scheduled post-quantum migration and legacy-signature sunset with rescue concepts | BQRP Rescue addresses a sudden break before an orderly sunset completes |
| [PACTs](https://www.paradigm.xyz/writing/pacts-protecting-your-bitcoin-from-a-quantum-sunset) | Dan Robinson (Paradigm), May 1, 2026; research proposal, illustrative design rather than a formal proposal (see §4) | Private timestamped proof of address control, later proven with a STARK | Direct prior art for Shield; may be simpler and preferable |
| [Bitcoin Quantum Parachute (BQP)](https://delvingbitcoin.org/t/bitcoin-quantum-parachute-bqp-a-dormant-emergency-plan-for-the-quantum-transition/3958) | Ali Mizani, Dec 22, 2026; Delving Bitcoin proposal | Pre-registered SLH-DSA second key and dormant emergency rule | Direct prior art for Shield/Rescue; may be simpler and preferable |
| [ES8 evidence-graded settlement](https://delvingbitcoin.org/t/evidence-graded-settlement-handling-quantum-vulnerable-coins-without-a-freeze-spec-prototype-second-implementation/3615) | Jonathan Bulkeley; Delving Bitcoin spec/prototype | Classify post-trigger spends by evidence; escrow/challenge settlement without a blanket freeze | Alternative settlement philosophy; may be simpler and preferable to freeze-plus-snapshot |
| [Waystone](https://delvingbitcoin.org/t/waystone-bitcoin-cryptography-upgrade-proposal/3789) | Delving Bitcoin proposal (see thread for authorship/status) | Bitcoin-oriented cryptography upgrade, incl. SHRINCS-direction signatures | Candidate destination/signature direction; BQRP remains algorithm-agile |
| [Hourglass](https://github.com/cryptoquick/bips/blob/hourglass/bip-hourglass.mediawiki) | Hunter Beast & Michael Casey; draft BIP text | Rate-limiting / delayed spends from vulnerable outputs | Alternative or complement to a hard freeze |
| [Rate-limit exposed-key coins after the sunset](https://delvingbitcoin.org/t/rate-limit-exposed-key-coins-after-the-sunset-instead-of-freezing-them/4062) | Delving Bitcoin thread (see thread for authorship/date) | Slow vulnerable-output spends instead of freezing them | Alternative or complement to Rescue's freeze |
| Quantum canary (BitMEX) | BitMEX Research, Apr 2026; primary link cited but **unverified** — it returned HTTP 404 when last fetched for this draft, so the description here rests on the existing draft text and the [qdayindex summary](https://qdayindex.com/learn/would-we-know-quantum-attack/) and must be re-verified against the primary source before any formal submission | Canary outputs whose spend evidences key derivation | Prior art for BQRP trigger evidence; not a BQRP invention; BQRP canary use should align with this framing (see §5 and §11) |
| Commit-and-reveal / Fawkescoin lineage | Long-standing protocol literature | Commit to a destination before revealing authorization data | Basis for T3 unexposed-key claims |

## 2. BIP-360: Pay-to-Merkle-Root

BIP-360 proposes a Pay-to-Merkle-Root output type that removes Taproot's
key-path spend, reducing long-term public-key exposure. It is primarily an
output-type proposal, not a complete post-quantum signature or recovery
system.

BQRP should not compete with BIP-360 by inventing an incompatible destination
format without justification. Shield destination commitments and Rescue claim
outputs should be expressible in terms of P2MR or whichever hidden-key output
type the community ultimately adopts.

Open comparison points:

- whether claim destinations need a dedicated leaf type;
- how algorithm identifiers are encoded;
- whether hybrid policies belong in the output type or wallet policy; and
- how descriptors represent recovery paths.

## 3. BIP-361: migration and legacy-signature sunset

BIP-361 addresses planned migration away from quantum-vulnerable signatures and
a later sunset of legacy spending rules, with rescue concepts for coins that
have not moved.

BQRP differs in emphasis:

- Shield focuses on recording recovery evidence before migration is complete.
- Rescue focuses on a sudden proven break and emergency snapshot claims.
- Continuity focuses on post-snapshot ledger reconstruction.

If an orderly BIP-361-style migration succeeds, much of BQRP may be
unnecessary. That would be a good outcome. BQRP is insurance for the case in
which the break arrives before the schedule completes.

Reviewers should check whether BQRP's claim tiers can be expressed as a rescue
path compatible with BIP-361 rather than as a competing sunset regime.

## 4. PACTs

Dan Robinson's Provable Address-Control Timestamps (PACTs) are described in
the primary source, [“PACTs: Protecting Your Bitcoin From a Quantum
Sunset”](https://www.paradigm.xyz/writing/pacts-protecting-your-bitcoin-from-a-quantum-sunset)
(Paradigm, May 1, 2026; contemporaneous coverage:
[The Block](https://www.theblock.co/news/ecosystems/2026-05-01-paradigm-researcher-timestamp-escape-hatch-satoshi-era-bitcoin-quantum-399738)).
The post is explicit that its construction is an illustrative example of how
the protocol could be designed, rather than a formal proposal, and that it
needs significant expert and community input.

As described there, the holder generates a 256-bit secret salt and uses
BIP-322 full message signing to prove control of the vulnerable UTXO's
scriptPubKey. The signed message commits to the PACT purpose, the Bitcoin
network, the scriptPubKey, and the salt; the timestamped commitment is
`SHA256("PACT/v1 commitment" || salt || SHA256(control_proof))`, anchored
privately with OpenTimestamps. Commitment therefore needs no Bitcoin
transaction by the holder, no on-chain cost, and no fork today, and reveals
nothing about the control proof, salt, public key, address, or which coins
are held (network metadata when using timestamping services aside). The
holder stores the salt, control proof, and OpenTimestamps proof file as a
recovery artifact.

If a future sunset or freeze is adopted with a PACT rescue path, the claimant
would present a post-quantum-secure proof, such as a STARK, that they know a
salt and BIP-322 control proof hashing to a commitment timestamped before the
PACT cutoff, that the control proof is valid for the frozen UTXO's
scriptPubKey over the message containing that salt, and that the rescue proof
is bound to the specific rescue transaction so it cannot be copied to redirect
the coins. The salt and control proof themselves are not revealed. The post is
equally explicit about the costs: verifying such a proof in consensus requires
substantial new plumbing (the proof must establish the full anchor chain from
hidden commitment through the OpenTimestamps calendar root to a block
recognized as part of the active chain before the cutoff); holders have no
guarantee the rescue hatch will ever be implemented; and multisig, complex
scripts, custodial wallets, and hardware-wallet support would need careful
standardization, as would the assumption that message-signing authority
corresponds to spending authority. The post also notes prior similar work by
Jeremy Rubin on Delving Bitcoin.

PACTs are direct prior art for the core Shield idea, and on the commitment
side they are simpler and more private than Shield as drafted: silent,
off-chain, and free to create, versus Shield's publicly enumerable anchors.
The constructions also differ in what they bind. The illustrative PACT
message binds purpose, network, scriptPubKey, and salt; it does not bind a
specific outpoint, amount, post-quantum destination, or expiry. Shield binds
all of those, at the cost of enumerability, indexing burden, and claim-time
revelation of the control proof.

BQRP's proposed differences are matters of scope and integration:

- explicit binding to a post-quantum destination policy;
- batch registration for custodians and wallet providers (future
  research only; the v2 core admits direct anchors only);
- maturity and priority rules for competing commitments;
- integration with T2 seed proofs, T3 commit-and-reveal, and T4 attestations;
- emergency snapshot semantics; and
- optional Continuity replay.

These differences do not make Shield conceptually novel by themselves, and
several are liabilities as well as features: destination binding and priority
rules only justify Shield's extra complexity if reviewers judge that PACTs'
transaction-bound rescue proof and scriptPubKey-level control proof leave a
real gap. If PACTs or a successor design provides a simpler and more private
commitment format, BQRP should adopt or interoperate with it rather than
fragment the ecosystem. Section 11 states the conditions under which Shield
should defer to PACTs outright.

## 5. Bitcoin Quantum Parachute (BQP)

Bitcoin Quantum Parachute (Ali Mizani, Dec 22, 2026,
[Delving Bitcoin](https://delvingbitcoin.org/t/bitcoin-quantum-parachute-bqp-a-dormant-emergency-plan-for-the-quantum-transition/3958))
proposes advance registration of a second,
post-quantum key—using SLH-DSA in the public draft—linked to existing
addresses through a salted, timestamped commitment. A dormant emergency rule
would require the second signature after a proven break. Trigger concepts
include a canary bounty and bounded emergency signers acting on public
evidence.

BQP is direct prior art for pre-registration, canary triggers, and dormant
emergency rules. Canary outputs themselves are earlier prior art: BitMEX
Research, [“Avoiding an Unnecessary Quantum
Freeze” (Apr 2026; primary URL returned HTTP 404 when fetched, not linked until re-verified). That primary link is cited here but **unverified**: it returned
HTTP 404 when last fetched for this draft, so the description in this document
— canary outputs whose spend evidences that a private key was derived from an
exposed public key — rests on the existing draft text and the
[qdayindex summary](https://qdayindex.com/learn/would-we-know-quantum-attack/),
not on a fresh reading of the BitMEX post. It must be re-verified against the
primary source (or a corrected URL) before any formal submission, and any
detail below that the primary source contradicts should be corrected in
BitMEX's favor.

Even on that limited basis, the alignment obligation is clear. BQRP did not
invent canaries and should not present them as a BQRP mechanism. Their role
in BQRP is the role the BitMEX title itself frames: public, checkable
evidence that a break has actually happened, so that a freeze — an
extraordinary, confiscation-adjacent intervention — is neither imposed
unnecessarily on speculation nor delayed past proven theft. Concretely, BQRP
canary use should align with that framing:

- a canary spend is trigger *evidence* for alert levels and snapshot
  selection (specification §9.1, §9.3) and, in the Continuity appendix,
  potentially decisive evidence for excision; it is never by itself a
  claim proof for any other coin;
- absence of a canary spend is not proof that no secret break exists, so
  canaries cannot be the only evidence source, and multiple independent
  canaries and evidence sources should be evaluated;
- a canary is only as trustworthy as its key-generation ceremony, funding,
  monitoring, and resistance to insider or false-trigger attacks, none of
  which BQRP specifies; and
- if the primary BitMEX design (once verified) defines canary construction
  or trigger semantics that BQRP's alert levels conflict with, BQRP should
  adopt the earlier semantics or justify the difference explicitly, rather
  than silently redefining the term.

BQRP differs by:

- separating Shield, Rescue, and Continuity into independent modules;
- remaining algorithm-agile rather than selecting SLH-DSA in the framework;
- defining multiple claim tiers, including seed-knowledge proofs;
- specifying snapshot-claim semantics; and
- adding selective theft excision and legitimate-transaction replay.

Reviewers should compare BQRP and BQP on trigger governance, registration
privacy, signature size, wallet readiness, and the treatment of unregistered
exposed coins. Duplicative registration systems would burden users and split
readiness.

## 6. Commit-and-reveal and Fawkescoin lineage

Commit-and-reveal protocols have a long history in cryptocurrency design,
including Fawkescoin-style ideas in which a participant commits to data before
revealing it, reducing front-running and substitution attacks.

BQRP T3 applies that pattern to unexposed public keys: commit to the recovery
destination first, wait for burial, then reveal the public key and legacy
authorization. The destination cannot be changed after reveal.

This is not a new cryptographic primitive. Its usefulness depends entirely on
attacker derivation time, confirmation reliability, and mempool censorship.

## 7. Ruffing, Dryja, and protocol-research discussions

Bitcoin protocol researchers, including Tim Ruffing and Tadge Dryja, have
contributed to long-running discussions about public-key exposure, commitment
schemes, recovery paths, script design, and quantum-response trade-offs. BQRP
builds on that research environment.

This draft does not attribute every individual idea to a single originator
where the lineage is diffuse. Reviewers who can identify a specific earlier
formulation are invited to provide citations so this document can be corrected
and expanded.

## 8. Rate-limit proposals (Hourglass and related threads)

Hourglass (Hunter Beast & Michael Casey,
[draft BIP text](https://github.com/cryptoquick/bips/blob/hourglass/bip-hourglass.mediawiki))
and the Delving Bitcoin thread
[“Rate-limit exposed-key coins after the sunset instead of freezing them”](https://delvingbitcoin.org/t/rate-limit-exposed-key-coins-after-the-sunset-instead-of-freezing-them/4062)
develop this family.

Rate-limit designs seek to slow spending from quantum-vulnerable outputs,
limit value movement per period, or otherwise reduce the speed at which an
attacker can extract and sell stolen coins. They may preserve some
spendability while giving owners and the community time to react.

Compared with Rescue's freeze:

- rate limits may be less disruptive and less confiscation-like;
- they may also let a patient attacker steal over time;
- they create complex rules for exchanges, custodians, and legitimate large
  holders; and
- they may interact unpredictably with fees, batching, and Lightning.

Rate limits could complement Shield or provide a less drastic first emergency
stage. BQRP should be compared against them on theft prevented, legitimate
activity disrupted, and governance risk.

## 9. ES8 evidence-graded settlement

ES8 (Jonathan Bulkeley,
[Delving Bitcoin](https://delvingbitcoin.org/t/evidence-graded-settlement-handling-quantum-vulnerable-coins-without-a-freeze-spec-prototype-second-implementation/3615))
proposes evidence-graded settlement for quantum-vulnerable coins without a
blanket freeze. Post-trigger spends are classified by the evidence they carry;
strong pre-trigger evidence can settle promptly, while weaker spends enter an
escrow or challenge process. Priority is based on evidence consensus can check.

ES8 and BQRP share the principle that evidence quality should determine
settlement rights. They differ in default outcome:

- BQRP Rescue freezes exposed legacy spends and requires a qualifying
  claim; coins with no qualifying proof presented are dormant (T5:
  legacy spend frozen, a later qualifying proof may claim, never
  reallocated).
- ES8 avoids a blanket freeze and uses escrow/challenge settlement, accepting
  that an undefended coin may eventually settle to whoever can sign for it,
  potentially an attacker.

That is a fundamental policy difference, not merely an implementation choice.
Reviewers should compare the designs on property rights, theft prevention,
complexity, validation cost, and user experience.

## 10. Waystone and SHRINCS

Waystone ([Delving Bitcoin](https://delvingbitcoin.org/t/waystone-bitcoin-cryptography-upgrade-proposal/3789))
and related work explore a P2MR output type with Bitcoin-oriented
signature options, including SHRINCS hash-based signatures and hybrid policies.
SHRINCS is designed around Bitcoin constraints and may offer smaller signatures
than generic hash-based schemes in some modes, with state-management and
maturity trade-offs.

BQRP does not select a signature scheme. Its destination policy should remain
compatible with Waystone/SHRINCS if that direction gains community support, and
with ML-DSA or SLH-DSA if reviewers prefer standardized algorithms despite size
costs.

Key comparison criteria include:

- signature and public-key size;
- verification time and worst-case block cost;
- statefulness and backup/restore safety;
- hardware-wallet feasibility;
- hybrid downgrade behavior;
- implementation maturity; and
- independence of security assumptions.

## 11. What BQRP claims as its contribution

BQRP's claimed contribution is narrow: **integration only** — a common claim
framework across pre-commitment, seed proof, commit-and-reveal, and bounded
custodian attestation, under one evidence framework and one set of
conservation/mutual-exclusion invariants (see
[state machine](state-machine.md)), with modules separable for independent
review. That is all. BQRP's value, if any, is a unified framework, not new
primitives: every ingredient — timestamped commitments, canaries, emergency
freezes, snapshot claims, seed-knowledge proofs, commit-and-reveal,
post-quantum signatures — exists in earlier work cited above. A unified
framework is only worth having if the unification itself (shared claim
semantics, nullifiers, priority and challenge rules, tier interoperability)
saves implementers and reviewers work compared with adopting the best
single-purpose design for each job. If it does not, BQRP should shrink or
disappear. In particular:

- PACTs may provide a simpler, more private Shield; BQRP should adopt or
  interoperate rather than compete.
- BQP may provide a simpler dormant-emergency design than Shield+Rescue.
- ES8 may provide a preferable settlement philosophy to freeze-plus-snapshot,
  and its evidence-grading directly informs BQRP's revised Continuity rules.
  ES8 is also more complete as a settlement design today, with a published
  specification, prototype, and second implementation.
- Continuity is BQRP's most speculative module. No cited prior art endorses
  theft excision as specified here; reviewers may reasonably reject it while
  accepting or replacing Shield and Rescue.

If reviewers judge any of those simpler or safer, BQRP should defer to them
and shrink to whatever integration value remains — possibly none.

### 11.1 Reassessment: deferring Shield to PACTs

Shield is the module most directly threatened by simpler prior art, and the
honest default is that PACTs win unless Shield's extra binding earns its
complexity. PACTs need no direct user on-chain transaction or public address registry; their timestamp service still anchors into the chain;
Shield's v2 core needs publicly enumerable direct anchors, anchor
indexing, and a challenge window (batch data availability would be an
additional burden only for future batch research, which v2 excludes). Shield should defer to PACTs — meaning
BQRP accepts a PACT as T1 evidence inside the claim framework and drops its
own registry format — if reviewers find that:

- a standardized PACT format (or successor) gains wallet and
  hardware-wallet support for the script classes that matter, including a
  credible story for multisig, complex scripts, and custodians, or an
  explicit decision to exclude them;
- the consensus verification plumbing for the rescue proof (STARK or
  equivalent, including the OpenTimestamps anchor chain) is judged
  acceptable, since that is where PACTs move their complexity;
- transaction-bound rescue proofs make Shield's destination-descriptor
  binding redundant, and scriptPubKey-level control makes outpoint/amount
  binding and earliest-valid priority unnecessary; and
- privacy and cost (silent, free commitment) are valued over Shield's
  auditability (enumerable anchors, public priority).

Conversely, Shield retains a reason to exist only if destination binding
before the break, future custodian batching with public inclusion (not
v2 core), or earliest-valid priority over enumerable direct anchors
solves a problem PACTs
demonstrably leave open. "Already drafted" is not such a reason. Running
two competing commitment registries would burden users and split readiness;
that outcome should be treated as a failure of this proposal, not a
compromise.

### 11.2 Reassessment: aligning the canary with BitMEX

BQRP's canary references should align with the BitMEX framing cited in §5
(primary link currently unverified; see the note there) rather than develop
a parallel canary doctrine. That means: canaries are prior-art trigger
evidence for deciding whether a freeze is necessary at all, not a BQRP
invention, not a claim tier, and not sufficient alone to legitimate
emergency powers. If verification of the primary source shows BitMEX
defines construction, funding, or trigger semantics differently from
specification §9.1, BQRP should adopt the earlier semantics or state the
difference and its justification. If canary evidence cannot be made
resistant to insider and false-trigger attacks, BQRP should drop canary
triggers from its alert levels and rely on other publicly verifiable
evidence, rather than keep a trigger that can be faked cheaply.

### 11.3 Conditions for dropping modules

Each module and tier should be dropped, not defended, when its condition
is met:

- **Drop Shield** if PACTs (or BQP registration) is standardized and
  simpler for the same evidence, per §11.1; keep at most an adapter that
  accepts that evidence as T1.
- **Drop Rescue's freeze** if an orderly BIP-361-style migration completes
  in time, if rate-limiting or ES8-style settlement is judged preferable on
  property-rights and complexity grounds, or if no legitimate
  trigger/activation process can be specified. An alternative using current-output rescue paths or no Rescue at all is acceptable; historical snapshot claims are not core.
- **Drop Continuity** if no decisive-evidence standard, grading process,
  appeal mechanism, and loss-allocation rule can meet an acceptable
  fairness bar. This is the expected outcome unless reviewers affirmatively
  argue otherwise; Continuity is an appendix precisely so dropping it costs
  Shield and Rescue nothing.
- **Drop T2** if no practical post-quantum-secure seed-knowledge proof
  exists for real derivation schemes at acceptable cost.
- **Drop T3** if derivation speed approaches mempool/confirmation speed,
  as the specification already requires.
- **Drop T4** if custodian attestation cannot be bounded in rules to
  publicly identifiable custodial coins.
- **Drop BQRP entirely** if the unified framework adds no integration
  value over adopting the best prior-art design for each job. Preserving
  the name is not a goal.

BQRP does **not** claim invention of:

- timestamped ownership commitments;
- canary outputs;
- emergency freezes;
- post-quantum signatures;
- zero-knowledge seed proofs;
- commit-and-reveal; or
- the idea that exposed-key coins present a recovery problem.

## 12. Attribution and correction policy

Prior-art attribution in a fast-moving research area will be incomplete.
Corrections are welcome, especially where BQRP duplicates an earlier design or
misstates its properties.

When proposing a correction, please identify:

- the earlier work and author;
- the specific mechanism that overlaps;
- whether BQRP should cite, adopt, interoperate with, or defer to that work;
  and
- any security or usability property that changes the comparison.

The goal is not to defend novelty. The goal is to help Bitcoin adopt the
simplest safe design, whether or not it carries the BQRP name.
