```
BIP: ?
Layer: Wallet / Consensus (research draft)
Title: BQRP-1: Pre-Commitment Recovery Registry
Authors: Sheng Yen Chen <yen@beyondgold21.com>
Status: Draft
Type: Specification
Assigned: ?
License: BSD-2-Clause
Version: 0.1.0-dev (unreleased)
```

> **Status note.** This is an unnumbered, BIP-style research draft maintained
> by Beyondgold21 Co., Ltd. for public discussion. It has **not** been
> submitted to the bitcoin/bips repository, has **not** been assigned a BIP
> number, and must not be cited as an assigned BIP. A `Discussion:` field
> will be added only when a real bitcoin-dev or Delving Bitcoin thread
> exists.

## Abstract

This document specifies BQRP-1 "Shield", a pre-commitment recovery registry
for Bitcoin. Before any quantum emergency, a holder anchors on-chain a
salted hash that binds a legacy UTXO to a future post-quantum (PQ)
destination key. Every commitment is **control-bound**: it incorporates a
hash of a proof, made before any break, that the registrant controlled the
legacy output. If a cryptographically relevant quantum computer (CRQC)
later makes legacy ECDSA/Schnorr signatures forgeable from exposed public
keys, the earliest **valid** control-bound matured commitment for a UTXO
determines who may claim it under the emergency procedure of BQRP-2, and
to which PQ destination. Commitments registered by third parties for
outputs they do not control are invalid and never block the owner.

The registry exists because of a simple asymmetry: a commitment recorded
*before* a quantum break cannot be forged *after* it, whereas a legacy
private key proves nothing once an attacker can derive it. Shield is the
preventive layer of the Bitcoin Quantum Recovery Protocol (BQRP); it is
designed to compose with, not replace, migration to PQ outputs.

## Copyright

This document is licensed under the BSD-2-Clause license.

## Motivation

Shor's algorithm lets a sufficiently large quantum computer derive a
secp256k1 private key from its public key. Outputs whose public keys are
already exposed on-chain — early P2PK outputs, reused addresses, and
Taproot key-path outputs — would become spendable by the first operator of
such a machine. A substantial fraction of supply (estimates in 2026
generally exceed one third, depending on definitions) sits in outputs with
revealed public keys; contributors should cite a dated source for any
specific figure.

The core idea here is **not novel**, and this draft does not claim
otherwise. Direct prior art includes:

- **PACTs** (Dan Robinson, Paradigm, 2026-05-01): privately timestamped,
  salted BIP-322 proofs of address control, anchored via OpenTimestamps,
  later proven with a STARK. This is the closest prior art for Shield's
  control-bound commitment.
- **Bitcoin Quantum Parachute (BQP)** (Ali Mizani, Delving Bitcoin topic
  3958, 2026-12-22): advance registration of a second, post-quantum key
  linked to existing addresses by a BIP-322 statement, with a dormant
  emergency rule.
- **BIP-360 (Pay-to-Merkle-Root, P2MR)** (Hunter Beast, Ethan Heilman,
  Isabel Foxen Duke; draft merged into bitcoin/bips in February 2026)
  removes the Taproot key-path spend so public keys stay hidden until
  spend time. It adds no PQ signature scheme and does not, by itself,
  migrate or protect already-exposed coins.
- **BIP-361** (Jameson Lopp et al., draft, 2026) proposes a phased sunset
  of legacy signatures, after which unmigrated coins would be restricted
  or frozen. It depends on a PQ output type existing first, and the
  treatment of coins that never move remains contested.
- **ES8 evidence-graded settlement** (Jonathan Bulkeley, Delving Bitcoin
  topic 3615, December 2026), **Hourglass** rate-limiting (Hunter Beast
  and Michael Casey, draft created 2025-04-29), and the Delving Bitcoin
  topic 4062 rate-limit discussion (December 2026) cover alternative
  post-trigger settlement philosophies.
- **Waystone** (Delving Bitcoin topic 3789, December 2026) and related
  SHRINCS hash-based signature work address the PQ output/signature layer,
  which Shield deliberately treats as an external, algorithm-agile
  dependency.

Shield's narrower claim is only this: a specified, publicly enumerable
registry format — mandatory control binding, earliest-valid precedence,
batch data-availability rules, and maturity/challenge parameters — that
composes with a tiered snapshot-claim procedure (BQRP-2). If PACTs, BQP,
or a successor provides a simpler or more private commitment format, BQRP
should adopt or interoperate with it rather than fragment the ecosystem.
Corrections with prior-art citations are explicitly solicited; see the
repository's contributing guide.

Shield also serves holders who *can* migrate but want a fallback: a
commitment costs one small anchor transaction (or a share of a batched
Merkle root) and remains valid even if migration is later interrupted by a
sudden break.

## Specification

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT",
"SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this
document are to be interpreted as described in RFC 2119.

All numeric parameters below are **provisional** and marked as such; they
are placeholders for review, not deployment recommendations.

### Definitions

- **Legacy UTXO**: an unspent output spendable by ECDSA or Schnorr
  signatures alone, including P2PK, P2PKH, P2SH, P2WPKH, P2WSH, and P2TR
  outputs.
- **PQ destination**: a post-quantum output descriptor or public-key hash
  to which recovered funds must be sent. The concrete PQ output type is
  out of scope for this document (see "Algorithm agility").
- **Control proof**: a proof, produced at registration time, that the
  registrant controls the legacy output — a BIP-322 signed message where
  BIP-322 applies, or an equivalent script-appropriate proof for script
  types BIP-322 does not cover (see "Control binding").
- **Commitment**: a tagged hash binding a legacy outpoint, a PQ
  destination, and the hash of a control proof, defined below. A
  commitment without a valid control proof is **invalid** and confers no
  rights.
- **Anchor**: a publicly enumerable on-chain record of a commitment hash,
  either directly or as a leaf of a batched Merkle tree whose root is
  anchored and whose contents are publicly available (see "Anchoring").
- **Anchor height**: the height of the block containing the anchor.
- **Maturity**: the number of blocks an anchor must be buried before it is
  eligible. Provisional value: 4,320 blocks (~30 days). A commitment is
  mature at cutoff `H_cutoff` only if
  `anchor_height + maturity <= H_cutoff`.
- **Anchor data-availability window** (clock 1, starts at anchoring): a
  provisional 2,016-block period after the anchor height during which
  batch data must be published and anchor well-formedness can be
  challenged (see "Anchoring"). This is **not** the claim challenge
  window below; the two clocks have different start points.
- **Claim challenge window** (clock 2, starts at claim): a provisional
  2,016-block period after a T1 claim is recorded, during which an
  earlier valid control-bound commitment can supersede the provisional
  claim (see BQRP-2 and specification §8.5). It does not start at
  anchoring.

### Control binding (mandatory)

A commitment is valid only if it is **control-bound**. At registration
time the holder MUST produce a control proof over a message that binds,
at minimum:

- the network / genesis block hash (`chain_id`);
- the outpoint and a hash of the legacy output's `scriptPubKey`;
- the output amount in satoshis;
- the hash of the PQ destination descriptor;
- the commitment expiry height; and
- the commitment salt.

The proof mechanism is script-appropriate:

- Where BIP-322 applies, the proof is a BIP-322 signed message over the
  binding message above (the construction PACTs also uses).
- For script types BIP-322 does not cover (for example bare P2PK,
  bare multisig, or complex timelocked scripts), an equivalent proof
  format MUST be specified per script type before commitments for that
  type can be considered valid. Until such a format exists and is
  reviewed, outputs of that type have **no valid Shield registration
  path**; this draft does not pretend otherwise.
- A proof that does not bind every field above is invalid. In
  particular, a bare signature over an unstructured message, or a proof
  replayable across networks, outpoints, amounts, or destinations, MUST
  be rejected.

The control proof itself is kept off-chain by the holder until claim
time; only its hash enters the commitment. Control binding is what makes
third-party griefing registrations ineligible: a griefer who does not
control the output cannot produce a valid proof, so their commitment can
never take precedence over, or block, the owner's. Note the residual
limit: anyone who *does* hold (or has secretly derived) the legacy key
before the cutoff can produce a valid proof, which is why maturity and
earliest-valid precedence still matter (see Security Considerations).

### Commitment format

A commitment is computed as a tagged hash over length-prefixed fields, in
exactly this order:

```
commitment = TaggedHash("BQRP/commitment/v1",
    len(chain_id) || chain_id ||
    len(outpoint) || outpoint ||
    len(amount) || amount ||
    len(pq_destination_descriptor_hash) || pq_destination_descriptor_hash ||
    len(control_proof_hash) || control_proof_hash ||
    len(expiry_height) || expiry_height ||
    len(salt) || salt)
```

where every field is length-prefixed so field boundaries are unambiguous,
and:

- `chain_id` is the genesis block hash of the chain, preventing
  cross-chain replay of commitments. (Genesis alone does not distinguish
  competing post-activation forks; claim-time binding to the snapshot
  root and activation/fork identifier is specified in BQRP-2.)
- `outpoint` is the 36-byte serialization (txid || vout) of the legacy
  UTXO being registered.
- `amount` is the UTXO value in satoshis, binding the commitment to the
  exact output.
- `pq_destination_descriptor_hash` is a 32-byte hash of the PQ
  destination descriptor. The destination itself is not revealed until
  claim time.
- `control_proof_hash` is a 32-byte hash of the control proof defined
  above. At claim time the claimant reveals the proof; verifiers check
  both the hash and the proof's validity against the snapshot output.
- `expiry_height` is the last height at which the commitment may be
  relied upon: if the emergency cutoff/snapshot height is at or before
  `expiry_height`, the resulting T1 claim has **no claim deadline** and
  may be presented at any later height; if expiry passes before any
  emergency cutoff, the commitment lapses and must be renewed. Wallets
  SHOULD default to a long horizon (provisional: ~10 years) and remind
  holders to renew before expiry.
- `salt` is 32 bytes of fresh randomness generated by the holder and kept
  secret until claim time. The salt prevents third parties from testing
  whether a given UTXO has a commitment to a guessed destination.

`TaggedHash` follows the BIP-340 tagged-hash construction. The tag
string, field order, and length-prefix encoding above match the
repository's reference prototype; exact integer widths remain provisional
pending reviewed test vectors.

### Anchoring

Anchors MUST be **publicly enumerable**: the anchor format carries a
recognizable magic prefix and version (provisional: the ASCII bytes
`BQRP` plus a version byte) so that any indexer can enumerate every
anchor from public chain data alone, without trusting a registry
operator's list. A commitment whose anchor cannot be enumerated this way
is not eligible.

- **Individual anchoring**: a holder MAY anchor a single commitment in an
  `OP_RETURN` output carrying the magic prefix followed by the 32-byte
  commitment, or in an equivalent data-carrying output defined by a
  future PQ output specification.
- **Batched anchoring**: exchanges, custodians, and wallet providers MAY
  collect many commitments into a Merkle tree and anchor only the root.
  A claim then includes a Merkle inclusion path. Batching reduces the
  per-holder on-chain cost and hides individual registration times within
  the batch — but a root alone is **not sufficient**:
  - **Data availability.** The full batch contents (the commitment list,
    or data sufficient to reconstruct every leaf and inclusion path)
    MUST be publicly available, in a form any third party can fetch and
    archive. If batch data is withheld or becomes unavailable,
    commitments in that batch are ineligible: a claim path that depends
    on a custodian's continued cooperation is not a recovery guarantee.
  - **Publication deadline (clock 1).** The batch operator MUST publish
    the complete, ordered leaf set — sufficient for any third party to
    recompute the anchored root and derive every inclusion path — no
    later than the close of the anchor data-availability window: within
    a provisional **2,016 blocks (~2 weeks) after the anchor height**.
    Clock 1 is distinct from the claim challenge window (clock 2),
    which starts only when a T1 claim is recorded. Publication after
    the deadline does not cure withholding retroactively: the batch is
    ineligible and its leaves acquire no priority from that anchor,
    however early it was anchored. Operators SHOULD publish at or
    before anchoring, and MUST give each registrant their inclusion
    proof and enough leaf data to verify inclusion and to re-publish
    or fall back without the operator's further cooperation. Leaf data
    must remain retrievable, or archived by independent parties, at
    least until the commitments it contains can no longer be relied
    upon.
  - **Data-availability challenges.** During clock 1, anyone may
    challenge an anchor's well-formedness or a batch's data
    availability. Anchors under a sustained, unresolved
    data-availability challenge MUST NOT be treated as eligible. The
    challenge mechanism itself (on-chain, social, or purely evidentiary
    at claim time) is an open question; the requirement that batch
    data be public, on time, and checkable is not.
  - **Fallback individual anchor path.** A holder whose batch operator
    withholds leaf data, or whose batch misses the publication
    deadline, MAY anchor the same commitment individually (above). The
    individual anchor has its own anchor height: maturity and priority
    run from that later height, not from the failed batch anchor, and
    the commitment must still mature before `H_cutoff`. Wallets SHOULD
    monitor batch publication and warn holders while re-anchoring can
    still mature.
- Anchoring MUST NOT move the legacy UTXO itself; registration is
  non-custodial and does not change spendability under current rules.
  Shield therefore requires **no consensus change to start using** as a
  registry — consensus rules are needed only later, if and when claims
  are honored under BQRP-2, and that step is likely a hard fork / new
  chain requiring explicit social coordination unless a soft-fork
  formulation is proven (see BQRP-2).
- **Indexing burden and anti-spam.** Public enumerability has a real
  cost that this draft does not hide: every indexer that wants to
  verify precedence must scan all anchors, store every commitment
  (and, for batches, the batch data), and track expiry and precedence
  per outpoint indefinitely. The control-proof requirement makes junk
  commitments ineligible, but ineligibility is only established at
  claim time; junk still costs indexers scanning and storage in the
  meantime. The anti-spam price is therefore the anchor transaction
  fee, aided by the fixed magic/format that lets indexers filter
  cheaply — economic pricing, not elimination. Whether full nodes
  should index the registry, or only specialized indexers with
  fraud-proof-style challenges, and how anchor fees price this
  externality, are open questions. Designs that pretend the registry
  is free to track should not be trusted. See "Denial of service" under
  Security Considerations.

### Eligibility and precedence

- A commitment is eligible only if it is valid (control-bound, per
  "Control binding"), its anchor is publicly enumerable, any batch data
  was published by the clock 1 deadline (within 2,016 blocks after the
  anchor height) and remains available or archived, its
  data-availability window has elapsed without a sustained challenge,
  and it is mature at the applicable cutoff height
  `H_cutoff` defined by the activating rules (for example, a sunset phase
  boundary as in BIP-361, or an emergency activation height as in
  BQRP-2): `anchor_height + maturity <= H_cutoff`.
- If multiple eligible commitments exist for the same outpoint, the
  **earliest valid control-bound commitment with publicly available
  data** takes precedence; later commitments for that outpoint MUST be
  ignored for claim purposes, and invalid (non-control-bound)
  commitments, and commitments in batches whose leaf data was withheld
  past the clock 1 deadline, MUST be ignored entirely — they neither
  win nor block, and late publication does not restore a withheld
  batch's priority. This is the core anti-front-running and
  anti-griefing rule: a griefer cannot register for outputs they do not
  control, and an attacker who derives a key after a break cannot
  register a competing commitment that outranks the owner's earlier
  valid one.
- If the legacy UTXO is spent under normal rules, its commitments become
  void automatically; no revocation transaction is needed.
- A holder MAY register a newer commitment to rotate destinations, but
  reviewers should note the tension: earliest-valid precedence means
  rotation only helps if the earlier commitment expires, is validly
  revoked before `H_cutoff`, or the UTXO moves first. A destination
  change is a new commitment; it does not amend the old one.
  Supersession, renewal, and revocation are recognized only before
  `H_cutoff`, by an anchored, control-bound record referencing the
  commitment replaced; **no revocation is recognized after the
  snapshot**, when a legacy-key revocation is indistinguishable from
  an attacker's. Wallet UX for rotation is an open question. Claim
  competition across tiers is specified in specification §9.7.

### Algorithm agility

Shield binds a *hash* of a PQ destination, not a specific signature
scheme. The PQ output type is expected to come from community work on PQ
signatures and output types (BIP-360-style hidden-key outputs combined
with a PQ signature scheme). Candidate signature families under discussion
include ML-DSA (FIPS 204), SLH-DSA (FIPS 205), and hash-based designs such
as SHRINCS/Waystone. This document takes no position among them; a
destination descriptor format MUST include an algorithm identifier so that
future migration between schemes does not invalidate existing commitments
whose destinations can be re-expressed.

During any transition period, PQ outputs SHOULD support hybrid
authorization (classical AND post-quantum) so that failure of either
family alone is not fatal. The details belong to the PQ output
specification, not here.

### Privacy considerations

- Anchors reveal only salted hashes (or Merkle roots). Observers cannot
  tell which UTXOs are registered, or to what destinations, until a claim
  reveals the preimage.
- Batched anchoring by a custodian reveals that the custodian registered
  *something*, and batch sizes may leak approximate customer counts.
  Padding batches to standard sizes is RECOMMENDED for custodians.
- At claim time, the link between the legacy UTXO and the PQ destination
  becomes public, as with any migration transaction.

## Rationale

**Why register before migrating?** Migration to PQ outputs is the primary
defense and should proceed as soon as a PQ output type exists. But
migration takes years, some holders are unreachable, and a break could
arrive mid-migration. A commitment is cheap insurance that can be taken
out *today* in registry form, before PQ outputs exist, because it binds
only a hash of a future destination.

**Why earliest-valid-wins?** Any rule that let the *latest* commitment
win would let a post-break attacker override the owner. Earliest-valid
precedence plus a maturity period bounds the window in which a *secret*
pre-break attacker could register stolen targets: they would have to
produce control proofs with derived keys, anchor and mature commitments
before the cutoff, in public, without knowing whether the owner already
registered earlier. Mandatory control binding removes the cheaper attack
— registering for other people's outputs without any key at all.

**Why freeze rather than reallocate unprovable coins?** Shield cannot help
exposed-key coins whose owners never register and have no seed proof. For
those, BQRP-2 proposes freezing, not reallocation and not replacement
issuance. "Lossless" in BQRP therefore means **balance-preserving before
fees and costs, and only for qualifying owners** who can present proof an
attacker cannot forge. Claim transaction fees, anchor fees, and any
migration costs are real losses this design does not eliminate — a scope
limit this document states plainly rather than marketing around.

**Why not rely on seed proofs alone?** Zero-knowledge seed proofs (BQRP-2
tier T2) help HD-wallet holders but not raw-key, P2PK, or many custodial
arrangements. Commitments cover those cases without depending on proof
system maturity.

## Backwards Compatibility

- Registration is backwards compatible: anchors are ordinary transactions
  under current rules, and unregistered holders are unaffected.
- Honoring claims requires future consensus rules (see BQRP-2) that are
  **likely a hard fork / new chain requiring explicit social
  coordination**, unless a soft-fork formulation is proven; this draft
  does not claim soft-fork compatibility for the claim path. Nodes that
  do not adopt those rules would continue to accept legacy spends, and
  the resulting chain-split and ticker questions are social, not
  something this document can settle.
- Shield composes with BIP-360 (hidden-key outputs reduce future
  exposure) and with BIP-361 (a sunset schedule supplies a natural
  `H_cutoff`). It does not require either to be useful as a registry, but
  claims need *some* activating rule set.

## Reference Implementation

A Python reference prototype in this repository models commitment
construction (including the control-proof hash field), anchoring records,
maturity and earliest-valid precedence checks, and negative cases
(forged preimages, destination substitution, late registration, and
non-control-bound griefing commitments). It is illustrative, unaudited,
and must not be used with mainnet funds. Test vectors for the commitment
format are provisional until the encoding is reviewed.

## Security Considerations

- **Secret-break front-running.** An attacker who secretly achieves key
  derivation before `H_cutoff` could anchor commitments for victim UTXOs
  and wait out the maturity period. Maturity length, canary outputs
  (BQRP-2), and public monitoring of dormant-coin movement mitigate but
  cannot eliminate this. The residual risk is fundamental to any
  pre-registration scheme and must be weighed against the alternative
  (no recovery path at all for exposed coins).
- **Salt and preimage custody.** Losing the salt or destination preimage
  makes a commitment unclaimable. Wallets MUST back up commitment data
  with the same care as keys, and SHOULD derive salts deterministically
  from wallet seed material with domain separation so a seed backup
  suffices. (Note the tension: seed-derived salts are recoverable by
  anyone who obtains the seed — acceptable, since the seed already
  controls the coins.)
- **Griefing.** Anyone can anchor hash values for UTXOs they do not own,
  but under mandatory control binding such commitments are invalid: the
  griefer cannot produce a control proof for an output they do not
  control, so their registration neither wins precedence nor blocks the
  owner's later valid commitment. Residual griefing is limited to anchor
  spam (indexing burden, priced only by fees) and to actors who actually
  hold or have derived the legacy key — the secret-break case above.
  Script types without a specified control-proof format are the weak
  spot: they must remain ineligible rather than accepting weaker proofs
  that reintroduce griefing.
- **Denial of service.** The registry's DoS surface is priced, not
  eliminated, and this draft states the residual risks plainly:
  - *Junk anchors.* Anyone can anchor enumerable hashes naming other
    people's coins. Control binding makes them ineligible and unable to
    block, but indexers must still scan and store them; anchor fees are
    the anti-spam price, and a wealthy attacker can still inflate
    indexer state, while fees high enough to deter spam may price out
    small holders.
  - *Batch leaf withholding.* An operator can anchor a root and then
    withhold leaf data, stranding registrants. The clock 1 publication
    deadline, loss of priority for withheld batches, registrant-held
    inclusion data, and the fallback individual anchor path mitigate
    this; but fallback re-anchoring must still mature before
    `H_cutoff`, and long-term archiving of published leaf data depends
    on independent archivers.
  - *Challenge-window flooding.* Attackers can file many invalid
    challenges against provisional claims during clock 2. A challenge
    must present a full earlier commitment opening, control proof, and
    anchor reference with available data to supersede; cheap checks
    (anchor height, data availability, hash match) SHOULD run before
    expensive proof verification, challenges SHOULD be deduplicated by
    commitment identity, and challenge transactions SHOULD be priced by
    fee/weight. Residual risk: plausible-looking challenges still cost
    verification, and pricing challenges too high deters legitimate
    challengers, which is itself a security failure.
  - *Indexer burden.* Enumerating anchors, archiving batch data, and
    tracking provisional claims, revocations, and expiries is a
    decades-long obligation. If only a few indexers discharge it,
    precedence verification centralizes in practice even though the
    rules are permissionless. Bounded batch sizes and leaf-data
    formats remain to be specified.
- **Privacy leakage via timing.** Anchoring immediately after receiving
  funds may correlate the anchor transaction with the UTXO. Batching and
  delayed anchoring reduce this.
- **Quantum hash attacks.** Grover's algorithm gives only a quadratic
  speedup against the 256-bit hash commitments used here; preimage
  resistance remains adequate under current estimates. If hash security
  margins change, commitment formats are versioned (`v1`) to allow
  migration.

## Open Questions

1. What are the canonical control-proof formats for script types BIP-322
   does not cover (bare P2PK, bare multisig, timelocked scripts), and can
   they be verified at claim time without trusting the claimant's
   software?
2. What maturity period balances secret-break front-running against
   usability? Is 4,320 blocks (~30 days) defensible?
3. How should destination rotation work under earliest-valid precedence?
4. What is the canonical PQ destination descriptor format, and which
   signature schemes should it support at launch?
5. How is batch data availability enforced in practice — who archives
   batch contents, how are challenges raised and resolved within the
   provisional 2,016-block clock 1 publication deadline, and what
   happens to customers of a custodian that withholds data past it?
6. Who bears the indexing burden of a publicly enumerable registry, and
   should anchor fees or formats price that externality?
7. Does the registry need an explicit expiry/renewal protocol, or is
   re-anchoring sufficient?

## References

Primary prior art and dependencies. BQRP's individual mechanisms build on
this work; listing a proposal here does not imply its authors endorse BQRP.

- BIP-2, "Updated BIP Process":
  <https://github.com/bitcoin/bips/blob/master/bip-0002.mediawiki>
- BIP-322, "Generic Signed Message Format":
  <https://github.com/bitcoin/bips/blob/master/bip-0322.mediawiki>
- BIP-340, "Schnorr Signatures for secp256k1" (tagged hashes):
  <https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki>
- BIP-360, "Pay-to-Merkle-Root" — Hunter Beast, Ethan Heilman, and Isabel
  Foxen Duke; draft merged into bitcoin/bips in February 2026:
  <https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki>
- BIP-361, "Post Quantum Migration and Legacy Signature Sunset" — Jameson
  Lopp et al.; draft, 2026:
  <https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki>
- PACTs, "Provable Address-Control Timestamps" — Dan Robinson (Paradigm),
  2026-05-01; reported by The Block, "Paradigm researcher proposes
  timestamp 'escape hatch' to protect Satoshi-era bitcoin from quantum
  threats":
  <https://www.theblock.co/news/ecosystems/2026-05-01-paradigm-researcher-timestamp-escape-hatch-satoshi-era-bitcoin-quantum-399738>
- Bitcoin Quantum Parachute (BQP) — Ali Mizani, Delving Bitcoin topic
  3958, 2026-12-22:
  <https://delvingbitcoin.org/t/bitcoin-quantum-parachute-bqp-a-dormant-emergency-plan-for-the-quantum-transition/3958>
- ES8, "Evidence-graded settlement: handling quantum-vulnerable coins
  without a freeze" — Jonathan Bulkeley, Delving Bitcoin topic 3615,
  December 2026 (revision 8.5, 2026-12-24):
  <https://delvingbitcoin.org/t/evidence-graded-settlement-handling-quantum-vulnerable-coins-without-a-freeze-spec-prototype-second-implementation/3615>
- Waystone, "Bitcoin cryptography upgrade proposal" — Delving Bitcoin
  topic 3789, December 2026:
  <https://delvingbitcoin.org/t/waystone-bitcoin-cryptography-upgrade-proposal/3789>
- Hourglass spending rules (rate-limiting P2PK spends) — Hunter Beast and
  Michael Casey, draft created 2025-04-29, `hourglass` branch:
  <https://github.com/cryptoquick/bips/blob/hourglass/bip-hourglass.mediawiki>
- "Rate-limit exposed-key coins after the sunset instead of freezing
  them" — Delving Bitcoin topic 4062, December 2026:
  <https://delvingbitcoin.org/t/rate-limit-exposed-key-coins-after-the-sunset-instead-of-freezing-them/4062>
- BitMEX Research quantum canary / canary-fund proposal, April 2026,
  summarized in John Ho, "Would We Know If a Quantum Computer Stole
  Bitcoin?", QDay Index, updated 2026-12-10:
  <https://qdayindex.com/learn/would-we-know-quantum-attack/>
- NIST FIPS 204, "Module-Lattice-Based Digital Signature Standard"
  (ML-DSA); FIPS 205, "Stateless Hash-Based Digital Signature Standard"
  (SLH-DSA).
- RFC 2119, "Key words for use in RFCs to Indicate Requirement Levels":
  <https://www.rfc-editor.org/rfc/rfc2119>
- BQRP-2 (Emergency Freeze and Snapshot Claims) and BQRP-3 (Theft Excision
  and Transaction Replay), companion drafts in this repository.
