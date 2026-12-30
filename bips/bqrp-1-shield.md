# BQRP-1 — Shield: control-bound recovery commitments

Author: Sheng Yen Chen, Beyondgold21 Co., Ltd. — Taiwan

**Unassigned BIP-style research draft.** No activated BIP, registration
service, or real-fund use. The narrow review profile v2 supersedes the
earlier conceptual format for review, not consensus.

## Purpose and dependency

Preserve evidence of qualified control before a selected cutoff. This
does not prove legal ownership or exclude a secret attacker before cutoff.
[PACTs](https://www.paradigm.xyz/writing/pacts-protecting-your-bitcoin-from-a-quantum-sunset)
and [BQP](https://delvingbitcoin.org/t/bitcoin-quantum-parachute-bqp-a-dormant-emergency-plan-for-the-quantum-transition/3958)
are direct prior art; prefer them if they achieve the same result more simply.

## Experimental v2

The versioned message binds genesis, outpoint, amount, script hash,
destination descriptor hash, expiry and salt; the commitment binds the
message and proof digests. See [review profile v2](../docs/review-profile-v2.md)
for exact bytes. Actual BIP-322 or script-appropriate proof verification
is required; the model receives only synthetic verifier outcomes.

Direct chain anchors only. An anchor must mature before cutoff; cutoff
must be no later than expiry. Ordering is (height, display-order txid,
output position, leaf index zero for direct anchors). Priority is among
verified, timely presented candidates, not all hidden commitments.
The fixed competition window is not extended on supersession.
See [Rescue](bqrp-2-rescue.md).

No standalone legacy-key revocation or supersession in the core, even
before published detection: a secretly derived legacy key cannot
authenticate revoking the legitimate owner's commitment. A validly spent
output is absent from the activation parent; rotation/inheritance using
independent evidence is open. Off-chain batching and its data
availability are roadmap/future research, not eligible in the narrow
profile, whose core is direct anchors only.

## Limits

Anchor wire format, chain inclusion, script proof profiles, fees, privacy,
censorship resistance and wallet safety remain unimplemented or unresolved.
Registration under current rules protects no funds. See
[specification §8](../docs/specification.md#8-shield-pre-commitment-recovery-registry)
and [prior art](../docs/prior-art.md). v1 bytes are historical only.
