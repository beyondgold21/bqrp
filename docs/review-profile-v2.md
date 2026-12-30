# Narrow BQRP review profile v2

Unreleased research only. Historical v1 encoding and vectors remain
unchanged and are not compatible v2 evidence. No consensus, wallet,
registration service or protection for real funds.

## Exact experimental encodings

DH(tag, fields...) means SHA256(SHA256(UTF-8 tag) repeated twice ||
concatenated fields, each prefixed by its unsigned 64-bit big-endian
byte length). Integers are unsigned big-endian; txids and genesis hashes
are internal byte order (reverse display hex); other hashes are raw
32-byte values. Script hash is SHA256 of the exact raw script.

- BQRP/control-message/v2: chain, internal txid, u32 vout, u64 amount,
  script hash, PQ descriptor hash, u64 expiry, 32-byte salt.
- BQRP/control-proof/v2: opaque control-proof bytes.
- BQRP/commitment/v2: control-message digest, control-proof digest.
- BQRP/direct-anchor-reference/v2: commitment id, u64 anchor height,
  internal anchor txid, u32 anchor output position.
- BQRP/claim-context/v2: chain, snapshot, activation, serialized outpoint
  (nested length-prefixed internal txid, u32 vout, u64 amount), script hash,
  ASCII tier T1/T2, destination descriptor hash, u64 fee, direct-anchor
  reference digest (T1) or zero-length field (T2). A real verifier must
  authenticate this context and actual transaction outputs. No such verifier
  is selected or implemented here.

Static test vectors use public dummy scripts and proof bytes, not real
signatures. The v2 model keys finalization by outpoint on one activation
branch; consensus must explicitly maintain and undo nullifier state.

## Design decisions and remaining blockers

| Previous problem | Narrow-profile decision | Not established |
| --- | --- | --- |
| Earliest-valid and ties | Explicit anchor location; fixed competition interval | Fairness, censorship, txid grinding |
| Secret-key compromise | No standalone legacy-key revocation/supersession in core: a secretly derived legacy key cannot authenticate revoking the owner's commitment | Safe independent rotation and inheritance |
| T5 | Dormant: legacy spend frozen; a later qualifying proof may claim; never reallocated | Availability of proof for offline owners |
| Global accounting | Activation-parent partition, no historical reconstruction | Classifier, UTXO integration, coinbase, HTLC, real reorg |
| Batch DA | Direct anchors only in v2 core; batching is roadmap/future research | Objective consensus publication, cost (future research only) |
| Claim replay | Claim-time context includes fee and anchor | Actual PQ authorization, transaction binding, fork choice |
| T2 | One HD profile; T3/T4 outside core | Audited circuit, quantum soundness, cost |
| Fee allocation | Conservation is gross: a finalized right counts once at payout + fee | Fee destination is unmodeled — no miner/coinbase credit, payout UTXO creation, subsidy, or exactly-once fee accounting is checked |

The next defensible milestone is independent byte-level reproduction of v2
and genuine script-control verification on public synthetic keys, before
expanding scope. No real-fund tests. Run make check, make demo, make vectors
and check the historical vector diff is empty. The synthetic tests include
the prior ranking counterexample, fixed deadline, late dormant claims,
ordinary/recovery mutual exclusion, script and fork mutations and branch
rebuild. Actual chain/script/PQ verification is not established.
See [state machine](state-machine.md).
