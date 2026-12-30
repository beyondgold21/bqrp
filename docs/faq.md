# BQRP FAQ

## What is BQRP?

BQRP, the Bitcoin Quantum Recovery Protocol, is a research proposal for
preserving provable Bitcoin ownership if quantum computers or another
cryptanalytic breakthrough can derive secp256k1 private keys from exposed
public keys before Bitcoin completes a post-quantum upgrade.

It has two core modules plus an appendix:

- **Shield (core):** record recovery evidence before an emergency; and
- **Rescue (core):** freeze exposed legacy spends and process snapshot claims.

**Appendix: Continuity (independent research note — not part of the core
BQRP proposal (Shield + Rescue)).** Continuity explores evidence-graded
handling of suspected theft and replay instead of rolling back the whole
chain. It does **not** claim an ability to identify general quantum theft;
only canary-grade decisive evidence could ever justify excision, and unknown
or suspected transactions replay as legitimate by default. Rejecting
Continuity does not affect Shield or Rescue.

## Is Continuity part of the core BQRP proposal?

No. Continuity is an appendix: an independent research note, not part of the
core BQRP proposal (Shield + Rescue). It does not claim an ability to
identify general quantum theft. Only canary-grade decisive evidence could
ever justify excision; unknown or suspected transactions replay as legitimate
by default, because dormancy, clustering, and timing are signals, not proof.
Shield and Rescue stand or fall on their own: rejecting Continuity does not
affect Shield or Rescue.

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

The narrowed Rescue profile does not roll back the blockchain. It partitions
the validated activation-parent UTXOs. Coins already spent cannot be
restored. Historical replay is the independent Continuity research appendix.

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

If an exposed-key coin has no qualifying evidence presented, it is
dormant (T5): its legacy spend is frozen rather than letting a
legacy-key holder—who might be an attacker—claim it, a later qualifying
proof may still claim it, and it is never reallocated or replaced.

This is one of the most controversial parts of the proposal and requires
explicit community judgment.

## Does BQRP confiscate coins?

BQRP does not propose transferring dormant (T5) coins to a government, foundation,
developer fund, miner, or other users. It also does not propose minting
replacement coins.

However, freezing the legacy spend of a dormant coin would prevent its
owner from spending it by legacy key under the adopting chain's rules
until qualifying proof is presented. Calling that “not confiscation” does not make
the property-rights concern disappear. Reviewers should debate the effect
honestly.

## What is Shield?

The v2 control-bound commitment binds exact script hash, outpoint, amount,
chain, destination, expiry, salt and proof. Direct anchors only. Priority
is among verified, timely presented proofs in a fixed competition window;
an earlier hidden commitment is not observable. Standalone legacy-key
revocation is excluded, because a secretly derived legacy key could
otherwise revoke the legitimate owner's commitment. Registration
protects no real funds today.

## Does registering a Shield commitment move my coins?

No, under the design concept. Registration records evidence; it does not spend
or lock the coin under current Bitcoin rules.

That also means registration alone provides no protection unless a future
consensus rule recognizes the commitment.

## What is a seed-knowledge proof (claim tier T2)?

Many wallets derive keys from a seed phrase or seed material. A quantum
attacker who derives one leaf private key should not learn the seed.

A zero-knowledge proof could show that the claimant knows seed material that
derives the relevant key, without revealing the seed. The proof would also bind
the claim destination so it cannot be copied and redirected.

T2's initial scope is limited to one HD wallet profile: BIP-39 + BIP-32/44,
path `m/44'/0'/0'` (see specification §9.5). Other wallet profiles are out of
initial scope unless separately specified and reviewed; do not assume a seed
from another profile would qualify.

This is technically demanding. The proof system, circuit, proving time, proof
size, and wallet implementation all need independent review.

## What if my public key was never exposed?

Your coin may be safer because the attacker does not have the public key needed
for derivation. BQRP explores a commit-and-reveal path (claim tier T3,
**non-normative / experimental**): first commit to a post-quantum destination,
wait for that commitment to be buried, then reveal the public key and claim to
the committed destination. T3 is not a settled core claim path and must not be
relied on as if it were.

This only works if key derivation is slower than the commitment and
confirmation process. It would not be safe against minute-scale derivation.

## What if I lost my seed and never registered?

If your public key is exposed and you have no qualifying evidence, BQRP cannot
distinguish you from an attacker who derived your private key. The coin would
remain dormant (T5: legacy spend frozen, never reallocated) until a
later qualifying proof is presented under this proposal.

If your public key was never exposed and you still control the legacy key,
commit-and-reveal (T3, non-normative / experimental) may help, depending on
attacker speed and final rules.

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

Shield is insurance for coins that remain in legacy outputs, and Rescue is
the core emergency measure if orderly migration fails. Continuity is only an
appendix research note, not part of the core proposal.

## How is BQRP different from BIP-360 and BIP-361?

BIP-360 concerns an output type that reduces public-key exposure. BIP-361
concerns planned migration and legacy-signature sunset.

Core BQRP focuses on recovery evidence and emergency snapshot claims after a
sudden break; ledger continuity is covered only by the Continuity appendix
research note. Ideally, BQRP destinations and claim rules
would align with BIP-360/BIP-361 directions rather than compete with them.

## How is BQRP different from PACTs and Bitcoin Quantum Parachute?

PACTs and Bitcoin Quantum Parachute already explore private timestamped
commitments and pre-registered post-quantum keys. BQRP acknowledges that prior
art.

BQRP's claimed contribution is integration only: a common tiered claim
framework across its two core modules. PACTs, BQP, or ES8 may be simpler and
preferable;
if so, BQRP should adopt, interoperate with, or defer to them.

## What triggers the emergency freeze?

The draft favors publicly verifiable evidence, such as a properly constructed
canary spend or other reproducible proof of key derivation. Rumors, private
claims, and press reports should not be enough.

Trigger design remains an open question. A mechanical trigger can be gamed; a
social trigger can be slow or captured. Any emergency power needs bounds and
expiry.

## Who decides the snapshot height?

The narrowed snapshot is the validated parent of the first activating block.
The freeze classifier and activation authority remain unresolved. No
historical theft recovery is claimed.

## What happens to exchanges and custodians?

Off-chain batching and custodian attestations are not part of core
settlement; v2 core is direct anchors only, and batching is
roadmap/future research. T4 remains research only. Custody contracts and insolvency
remain outside consensus. No current protection.

## What happens to Lightning?

Lightning channels, HTLCs, and timelocked contracts need dedicated analysis. A
freeze that prevents channel closure or timeout resolution could transfer funds
unfairly.

BQRP does not claim to solve Lightning migration in this draft. Lightning
developers are specifically invited to review the failure modes.

## Could BQRP split Bitcoin?

Yes. Rescue is likely a hard fork or new-chain social-coordination event —
BQRP does not claim it is a soft fork — and any emergency freeze or snapshot
rule could split the network if users disagree. The Continuity appendix, if
ever adopted independently, would likewise likely be a hard fork or new-chain
event. BQRP cannot force consensus or decide which chain receives a ticker.

Modularity is intended to reduce that risk by letting the community evaluate
the two core modules, Shield and Rescue, separately from each other and from
the Continuity appendix. Rejecting Continuity does not affect Shield or
Rescue.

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
