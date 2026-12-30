# BQRP FAQ

## What is BQRP?

BQRP, the Bitcoin Quantum Recovery Protocol, is a research proposal for
preserving provable Bitcoin ownership if quantum computers or another
cryptanalytic breakthrough can derive secp256k1 private keys from exposed
public keys before Bitcoin completes a post-quantum upgrade.

It has three modules:

- **Shield:** record recovery evidence before an emergency;
- **Rescue:** freeze exposed legacy spends and process snapshot claims; and
- **Continuity:** evidence-graded handling of suspected theft — decisive
  excision only on cryptographic or canary-grade evidence — and replay of
  other transactions instead of rolling back the whole chain.

## Is BQRP active on Bitcoin?

No. BQRP is not an activated BIP, has no assigned BIP number, has no network
consensus, and is not production software. It does not change what transactions
Bitcoin nodes accept today.

## Can I use BQRP to protect my bitcoin now?

No. There is no production BQRP wallet, registration service, or activated
recovery rule. Do not send funds, disclose a seed, or install software based on
this repository.

The repository contains research documents and a non-normative
state-machine toy only.

## Why not simply roll back the blockchain?

A rollback does not solve the identity problem. After a key-derivation break,
an attacker may possess the same legacy private keys as legitimate owners.
Rolling back to an earlier state would let the attacker try to spend again
unless recovery requires stronger evidence.

A rollback would also invalidate legitimate payments, exchange settlement,
Lightning activity, and off-chain delivery made in reliance on confirmed
transactions. BQRP instead proposes snapshot claims and, optionally, selective
evidence-graded excision: only decisively evidenced theft is removed;
unknown transactions are replayed as legitimate, because dormancy and
clustering are signals, not proof.

## Why is a private-key signature not enough?

Because the assumed attacker can derive that private key from an exposed
public key. If a rescue system accepts the legacy key alone, it must also
accept the attacker's copy.

Recovery therefore needs evidence the attacker cannot forge after the break,
such as a prior commitment or knowledge of the wallet seed.

## What does “lossless” mean?

It means only balance-preserving **before fees and recovery costs**, for
owners who can present qualifying proof. Fees, proof generation, and
operational costs can still reduce what an owner receives. BQRP aims to
preserve qualifying balances before those costs, the 21 million cap, and as
much legitimate finality as possible.

It does not mean every coin can be recovered.

## What happens to Satoshi-era or other dormant exposed coins?

If the owner made a qualifying Shield commitment or can present a valid
seed-knowledge proof, the coin could be claimed under the relevant tier.

If an exposed-key coin has no qualifying evidence, BQRP would leave it frozen
or unspendable rather than let a legacy-key holder—who might be an attacker—
claim it. The coin would not be reallocated or replaced.

This is one of the most controversial parts of the proposal and requires
explicit community judgment.

## Does BQRP confiscate coins?

BQRP does not propose transferring frozen coins to a government, foundation,
developer fund, miner, or other users. It also does not propose minting
replacement coins.

However, freezing an unprovable coin would prevent its owner from spending it
under the adopting chain's rules. Calling that “not confiscation” does not make
the property-rights concern disappear. Reviewers should debate the effect
honestly.

## What is Shield?

Shield is a pre-commitment registry. Before an emergency, a holder anchors a
salted, **control-bound** commitment: it contains the hash of a
script-appropriate proof of control (e.g. a BIP-322 full proof) over a
message binding the coin, amount, destination, expiry, and salt. Anchors must
be publicly enumerable; batch roots are eligible only if their leaf data is
published.

If Rescue is later adopted, the holder reveals the control proof, proving it
existed before the cutoff, and claims to the bound destination. The earliest
valid control-bound commitment wins; junk commitments without a valid control
proof are ineligible. Claims are provisional during a claim challenge
window (provisionally 2,016 blocks from when the claim is recorded — a
separate clock from the 2,016-block anchor data-availability window that
starts at anchoring) so an earlier valid commitment can supersede. If the
emergency cutoff is at or before the commitment's expiry height, the claim
itself has no deadline; expiry passing before any emergency lapses the
commitment and it must be renewed.

Shield is related to PACTs and Bitcoin Quantum Parachute. BQRP does not claim
to have invented timestamped commitments.

## Does registering a Shield commitment move my coins?

No, under the design concept. Registration records evidence; it does not spend
or lock the coin under current Bitcoin rules.

That also means registration alone provides no protection unless a future
consensus rule recognizes the commitment.

## What is a seed-knowledge proof?

Many wallets derive keys from a seed phrase or seed material. A quantum
attacker who derives one leaf private key should not learn the seed.

A zero-knowledge proof could show that the claimant knows seed material that
derives the relevant key, without revealing the seed. The proof would also bind
the claim destination so it cannot be copied and redirected.

This is technically demanding. The proof system, circuit, proving time, proof
size, and wallet implementation all need independent review.

## What if my public key was never exposed?

Your coin may be safer because the attacker does not have the public key needed
for derivation. BQRP provides a commit-and-reveal path: first commit to a
post-quantum destination, wait for that commitment to be buried, then reveal
the public key and claim to the committed destination.

This only works if key derivation is slower than the commitment and
confirmation process. It would not be safe against minute-scale derivation.

## What if I lost my seed and never registered?

If your public key is exposed and you have no qualifying evidence, BQRP cannot
distinguish you from an attacker who derived your private key. The coin would
remain frozen under this proposal.

If your public key was never exposed and you still control the legacy key,
commit-and-reveal may help, depending on attacker speed and final rules.

## What post-quantum signature does BQRP use?

BQRP does not mandate one. Candidates include ML-DSA, SLH-DSA,
SHRINCS/Waystone-direction designs, and hybrid policies.

The choice affects signature size, validation cost, hardware-wallet support,
backup behavior, and state management. It should be made through Bitcoin's
broader post-quantum output and Script review, not frozen prematurely here.

## Why not just migrate everyone to post-quantum addresses?

That is the preferred outcome if post-quantum outputs are ready and holders
migrate in time. BQRP addresses the failure case: a break arrives before the
upgrade and migration are complete, or dormant holders never move.

Shield is insurance for coins that remain in legacy outputs. Rescue and
Continuity are emergency measures if orderly migration fails.

## How is BQRP different from BIP-360 and BIP-361?

BIP-360 concerns an output type that reduces public-key exposure. BIP-361
concerns planned migration and legacy-signature sunset.

BQRP focuses on recovery evidence, emergency snapshot claims, and ledger
continuity after a sudden break. Ideally, BQRP destinations and claim rules
would align with BIP-360/BIP-361 directions rather than compete with them.

## How is BQRP different from PACTs and Bitcoin Quantum Parachute?

PACTs and Bitcoin Quantum Parachute already explore private timestamped
commitments and pre-registered post-quantum keys. BQRP acknowledges that prior
art.

BQRP's claimed contribution is integration only: a common tiered claim
framework across modules. PACTs, BQP, or ES8 may be simpler and preferable;
if so, BQRP should adopt, interoperate with, or defer to them.

## What triggers the emergency freeze?

The draft favors publicly verifiable evidence, such as a properly constructed
canary spend or other reproducible proof of key derivation. Rumors, private
claims, and press reports should not be enough.

Trigger design remains an open question. A mechanical trigger can be gamed; a
social trigger can be slow or captured. Any emergency power needs bounds and
expiry.

## Who decides the snapshot height?

Ideally, a pre-agreed evidence rule identifies a height before the earliest
decisively evidenced theft, with a safety margin. In practice, secret theft
may make the correct height impossible to know.

Snapshot selection has distributional consequences and may require social
coordination. BQRP should make the evidence and alternatives public rather than
pretend the height is purely technical.

## What happens to exchanges and custodians?

Custodians could batch Shield commitments for customers and later process
claims. Batch leaf data must be published for the root to be eligible at all,
and customers should receive inclusion proofs so they can verify that their
commitments were actually anchored.

A bounded custodian-attestation tier is proposed only for publicly identifiable
custodial coins. It must not become a general power to assign personal coins.

Custody contracts, insolvency, and legal ownership remain outside consensus.

## What happens to Lightning?

Lightning channels, HTLCs, and timelocked contracts need dedicated analysis. A
freeze that prevents channel closure or timeout resolution could transfer funds
unfairly.

BQRP does not claim to solve Lightning migration in this draft. Lightning
developers are specifically invited to review the failure modes.

## Could BQRP split Bitcoin?

Yes. Rescue and Continuity are likely hard forks or new-chain
social-coordination events — BQRP does not claim they are soft forks — and any
emergency freeze, snapshot, or replay rule could split the network if users
disagree. BQRP cannot force consensus or decide which chain receives a
ticker.

Modularity is intended to reduce that risk by letting the community evaluate
Shield, Rescue, and Continuity separately.

## Is AI involved?

Yes. AI-assisted research and drafting were used to prepare BQRP. That is a
disclosure, not evidence of correctness.

The proposal should be judged by its arguments, test vectors, implementations,
and independent review—not by the tools used to draft it.

## How can I review or criticize BQRP?

Start with the [review guide](review-guide.md). The most useful feedback is a
concrete attack, a simpler alternative, a missing prior-art citation, a
validation-cost analysis, or a wallet/custodian implementation constraint.

## What should happen next?

The next steps are public technical review, comparison with existing proposals,
byte-level specification work, independent prototypes, adversarial test
vectors, and wallet/custodian readiness analysis. Activation should not be
discussed as imminent.

See the [roadmap](roadmap.md).
