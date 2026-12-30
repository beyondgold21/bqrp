# BQRP v0.3 Migration First — engineering alpha

**Unassigned research candidate. Not a wallet. Not an activated rule, a
claim of soft-fork deployment, or protection for real funds.** This document
is authoritative for the v0.3 experiment only; v0.2 remains a distinct
historical alternative. See [verification record](validation-migration-v3.md).

## 1. Design decision and limit

Prefer eventual native, independently reviewed post-quantum (PQ) outputs and
normal owner-initiated migration. The alternative below tests a narrower
second layer: an owner voluntarily funds an ordinary native witness-v0
P2WSH output, whose witness script commits to a second independent key.
On a hypothetical future activation, a node adds a dual-authorization
requirement when an input spends that exact script template.

There is no recovery registry, priority contest, timestamp opening race,
separate UTXO accounting, special issuance, chain rollback or recovery of
prior theft. The funding transaction itself commits the output to its
witness script. An unrelated third party cannot alter an existing P2WSH
script hash. The owner must actually move funds (or receive funds) into the
opt-in output; arbitrary preexisting outputs are not covered. No added rule
applies to non-opt-in outputs. This removes the v0.2 dispute/partition logic
at the cost of much narrower coverage. It does not replace research into
legacy rescue, BIP-361, or native PQ migration.

The new constraint would be a *restriction* of the existing witness-v0
validity set for the exact old-valid template. This is a candidate path to a
soft fork, not proof of deployability. Existing nodes accept EC-only spends;
without activation, this construction is not a PQ lock. New nodes would need
to enforce the condition at consensus for every exact template spend, not
just for matching policy, mempool, or wallet transactions. The present
Python validator is deliberately outside Bitcoin Core and cannot enforce it.

## 2. Cryptographic profile and bytes

Research algorithm ID is fixed by the `/v3` tag and template marker:
FIPS 204 ML-DSA-65 raw public key (1,952 bytes), pure signature (3,309 bytes),
empty context, and compressed secp256k1 EC key (33 bytes). Independent seed
material is REQUIRED for the PQ key; do not derive it from a potentially
exposed EC private scalar. Salt is 32 random bytes. Wallet generation,
backup, key verification and key lifecycle are not implemented.

Domain hash `D(tag, fields...)` is BIP340-style SHA256 tagged hashing of
concatenated fields, each prefixed with unsigned 64-bit big-endian byte
length (`src/bqrp/hashing.py`). Chain ID is the 32-byte genesis hash in
conventional RPC hex/display order. All lengths are byte counts. In
`legacy_digest`, ordinary Bitcoin serialization applies (little-endian
integers, outpoint hash internal byte order, CompactSize).

```text
C = D("BQRP/migration/key/v3", genesis, ec_pub, pq_pub, salt)
script = OP_DROP x 68
         PUSH8 "BQRPv003" OP_DROP
         PUSH32 C OP_DROP
         PUSH33 ec_pub OP_CHECKSIG
scriptPubKey = 0x00 0x20 SHA256(script)
```

`script` is exactly 147 bytes. Its public key is hidden until witness
revelation, subject to off-chain exposure. Recognition is exact byte equality
(including minimal direct pushes, compressed key prefix, marker, order and
length), and only native P2WSH prevouts. A lookalike script or P2SH-wrapped
output is not protected by this candidate. Wallets must not attach the label
to merely similar outputs. The commitment does not establish a PQ secret's
correct generation or availability. Wrong salt/key or lost key can lock the
owner out after activation.

The witness stack in serialization order is:

| Stack elements | Content |
| --- | --- |
| 1 | Strict DER, low-S ECDSA plus sighash byte `01` |
| 1 | Salt (32 bytes) |
| 25 | Raw ML-DSA-65 public key: 24 × 80 + 32 bytes |
| 42 | Raw ML-DSA-65 signature: 41 × 80 + 29 bytes |
| 1 | Exact witness script (147 bytes) |

Before activation, all 68 extra stack items may be empty or nonempty; the
script drops them, then checks ECDSA. After activation, only the exact
canonical chunk boundaries and sizes above qualify. The script uses 68
stack drops plus two more operand drops and one signature check, well below
the witness-v0 opcode limit; witness non-script items are at most 80 bytes,
68 extra stack items plus the legacy signature. The 80-byte limit reflects
Bitcoin Core standard policy, not the consensus 520-byte stack-item limit.
The extra data is normal SegWit witness, covered by WTXID and block witness
commitment; no unbounded external sidecar or off-chain registry is required.

## 3. Spend authorization

Proof-of-concept transaction shape: one native P2WSH input, one native
witness-v0 destination (20- or 32-byte program), version 2, empty scriptSig,
sequence `ffffffff`, locktime 0, nonnegative fee, positive output amount,
SIGHASH_ALL (`01`) only. It must be old-valid against the *actual* prevout.
Any unsupported shape must not fall back to EC-only validation for a matching
v3 script in a future consensus implementation. Multi-input and output,
RBF, timelocks, future PQ destinations and stateful integration are absent.

`tx_base` is the exact non-witness transaction serialization. `amount_le`
is the input amount as unsigned 64-bit little endian; `input_index_le` is
unsigned 32-bit little endian, always zero here.

```text
ECDSA message = BIP143 SIGHASH_ALL digest, with scriptCode = witness script
PQ message = D("BQRP/migration/spend/v3", genesis, tx_base, amount_le,
               actual_prevout_scriptPubKey, witness_script, input_index_le)
```

ML-DSA signs those 32 digest bytes as its **message** (pure ML-DSA,
not HashML-DSA). Openssl SPKI wrappers used by the prototype are derived
from the raw public keys; the witness contains raw PQ key bytes, not DER.
The key digest is domain-separated from the spend digest. Both EC and PQ
signatures must validate independently. The PQ message excludes the witness
so no self-reference exists and binds all supported transaction fields,
including outpoint, value, output destination, fee via output value,
prevout script hash, witness script and chain. A changed destination, fee,
input outpoint or input amount requires a new PQ authorization. Same-genesis
forks are **not** separate domains; replay to a fork sharing the same
transaction and prevout is not excluded by this design. No claim of
cryptographic finality or unique global PQ signature is made.

## 4. Validation algorithm (experiment)

1. Validate full legacy transaction against chain rules (outside the Python
   model). Resolve actual unspent prevout from the chain, not claimant data.
2. If the input spends an exact v3 native P2WSH script, optionally precheck
   profile shape and canonical bytes; verify EC authorization and binding to
   the script hash. If outside activation, old consensus continues unchanged.
3. If activated, require canonical PQ stack, match key commitment, and verify
   real FIPS 204 signature over the PQ message. An unavailable verifier is
   fatal, never a successful verification.
4. If the added rule fails, reject the transaction and containing block. Do
   not mint a new coin, credit a claim, or replace the destination. Consume
   the original UTXO only under standard transaction accounting when valid.
   Old UTXO rollback, chain-derived activation, block resource accounting,
   script cache keys/flags, and mempool revalidation are required in any
   actual implementation. No such implementation exists here.

A non-opt-in input is outside the v3 module, not a v3 error or automatic
freeze. `validate()` is solely the opt-in experiment; interpreting its
exceptions as a rule over arbitrary unrelated Bitcoin transactions is wrong.
The `active` boolean is a caller-supplied test flag, not a network parameter.
The Python code checks a strict subset of old validity, and actual Core
regtest corroborates selected transactions; a reviewed consensus proof and
full transaction interpreter remain absent.

## 5. Security argument and counterexamples

Assuming second-key secrecy, ML-DSA-65 unforgeability, canonical scripts and
hash binding, the adversary who steals the legacy EC key can sign the old
transaction but cannot change the authorized PQ message or substitute a PQ
key that matches `C`. Witness-script hash binding closes a third-party
registration race for opt-in UTXOs. The adversary can copy a valid witness
for the same non-witness spend; that does not redirect funds. The original
UTXO cannot be consumed twice on the same valid chain. No ownership proof
is inferred from an EC signature after an EC break.

This argument does **not** apply before activation, to funds stolen before
migration, to outputs not funded with this template, or on non-enforcing
chains. Old nodes can accept an EC-only redirect even after other nodes
activate. Witness stripping/malleation can be rejected only by enforcing
nodes; activation, fragmentation, relay, miner censorship and reorg risks
remain. Keeping both keys means loss of either after enforcement can block
access; no secret-free fallback, recovery from lost EC keys, unilateral
legacy-only rotation or emergency exception exists. A compromised device
that steals both secrets defeats this model. Threshold/custodial wallets,
Lightning, HTLCs, vaults and pre-signed transactions are not covered. Quantum
resistance relies on the cryptographic assumptions and implementation of
ML-DSA and SHA256, not on a security proof in this repository.

## 6. Cost, compatibility and prior work

A Core 29.0 regtest example measured 155 vbytes with empty extra items and
1,478–1,479 vbytes with the real PQ witness (exact size varies with the DER EC
signature). The added witness is substantial; benchmark block weight,
verification CPU, mempool policy, sigops and worst-case invalid signatures.
Do not infer scalability from one sample. Unmodified Core with standard
policy (`-acceptnonstdtxn=0`) accepted both witnesses and an EC-signed redirect
in isolated testing. The external v3 validator rejected the latter and the
EC-only placeholder. This is concrete evidence of old-validity for the
samples, not a consensus soft-fork proof or network readiness assessment.

- [BIP141](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki) and
  [BIP143](https://github.com/bitcoin/bips/blob/master/bip-0143.mediawiki):
  SegWit witness and signature serialization used here.
- [BIP360](https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki):
  independent hidden-key output proposal, not full PQ spending protection.
- [BIP361](https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki):
  schedule-driven migration and legacy-signature sunset. v3 makes no global
  freeze proposal and cannot replace its treatment of existing legacy UTXOs.
- [Bitcoin Quantum Parachute](https://delvingbitcoin.org/t/bitcoin-quantum-parachute-bqp-a-dormant-emergency-plan-for-the-quantum-transition/3958):
  directly relevant prior art for dual-key registrations and added emergency
  signatures. v3 explores commitment inside a voluntarily funded exact
  witness script rather than a separately time-stamped registry for old coins.
- [PACTs](https://www.paradigm.xyz/writing/pacts-protecting-your-bitcoin-from-a-quantum-sunset):
  prior work on precommitting evidence of address control. v3 does not offer
  its possible recovery path for existing unmigrated outputs. See v2 prior art.
- [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final): ML-DSA specification.

This is a synthesis/engineering experiment; neither dual authorization,
script commitments, nor post-quantum signatures are claimed novel. If native
PQ output designs make this template unnecessary, retire it rather than
compete with simpler consensus changes. Search and specialist comparison
with existing hybrid-script and witness-reserved-data proposals are needed
before asserting any distinct contribution.

## 7. Reproduction

From repository root (Python 3.11+, OpenSSL supporting ML-DSA-65):

```sh
make check
make migration-check
BITCOIND=/path/to/bitcoind BITCOIN_CLI=/path/to/bitcoin-cli make migration-regtest
```

`make check` retains historical unit tests and may report a SKIP for the new
real-signature class if OpenSSL lacks support. `make migration-check` is
strict, fails in that case, also compares independent fixture bytes.
`migration-regtest` requires both binaries, opens only isolated loopback
regtest RPC, and fails without dependencies; it uses synthetic disposable
keys, mines only regtest coins, and deletes data afterwards. No secrets or
Bitcoin mainnet transactions belong in these commands.

## 8. Remaining blockers

| Blocker | Needed before considering real funds |
| --- | --- |
| Consensus | Independent C++ implementation, complete input/transaction/block rules, unsupported shape handling, activation and undo |
| Limits | Consensus and policy sigops/resource budget, adversarial benchmarks, caching and invalid signature costs |
| Interoperability | Real wallet/descriptor support, send/receive UX, backup recovery, hardware wallets, external crypto review |
| Chain context | Reorg/activation/mempool validation; chain identity for forks; deployment and miner incentives |
| Cryptography | Independent FIPS 204 verifier equivalence, differential fuzzing, PQ algorithm agility and future migration |
| Coverage | Multi-input/output, fee changes, actual future PQ destinations, Lightning, existing coins and lost-key policy |
| Governance | Consensus community review, no activation claim, optional users understand locking and cost tradeoffs |

**Release gate:** suitable for discussion and repeatable lab tests after
review. Not suitable for actual funding, advertising a safety guarantee,
or activation. The public v0.2 release remains available independently.
