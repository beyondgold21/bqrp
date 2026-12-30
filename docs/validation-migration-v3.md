# v0.3 Migration First — independent reproduction record

**Local engineering alpha, 2026-12-30.** Based on public tag `v0.2.0`,
commit `19a7de5171c2911448dd857f0c32bd8e265e5b0e`. The base remains
unchanged. This report does not certify safety or consensus readiness.

## Results

| Check | Observed |
| --- | --- |
| Strict `make migration-check`, Python 3.12.16 | PASS: 135 tests, zero skips; 114 historical + 21 new v3 tests |
| Real ECDSA & ML-DSA-65 via OpenSSL 3.5.10 | PASS: valid dual witness accepted by experimental verifier |
| Compromised EC key, valid re-sign of changed destination / fee / outpoint / amount | PASS: copied PQ signature rejected; legacy-only redirect accepted by the old rule, intentionally |
| Wrong key, salt, script hash, chain, signature bytes, malformed chunks, unsupported activation flag | PASS: rejected by the profile validator |
| Independent encoding generator and static JSON | PASS: byte-for-byte match; fixture is synthetic, not a real keypair |
| Historical v1/v2 vector file | Unchanged byte-for-byte |
| Ruff 0.17.8 (src, tests, examples) | PASS |
| mypy 2.5.0 strict (src) | PASS |
| Historical `make demo` | PASS; legacy/synthetic demonstration only |
| Git diff check | PASS |

## Real Bitcoin Core integration result

Bitcoin Core 29.0, isolated disposable regtest, standard relay policy
explicitly required (`-acceptnonstdtxn=0`), peer connections disabled.
The binary archive was retrieved from the official release directory and
matched the corresponding official `SHA256SUMS` entry. The checksum
manifest's release signatures were not independently verified in this lab.
No mainnet access or real BTC was used. All generated keys were ephemeral.

- 101 blocks mined before funding the native P2WSH output.
- Core `testmempoolaccept` accepted legacy-only, correctly dual-signed and
  EC-key-holder redirected transactions under current Bitcoin rules.
  The separate **v3** validation function rejected legacy-only and redirected
  transactions, even though the EC signature was valid.
- Two reproducible runs: old-rule legacy-only spend 155 vbytes; PQ-payload
  spend 1,478 and 1,479 vbytes. These are individual samples, not a benchmark.
- Serialized dual transaction was accepted and mined by unmodified Core;
  txid matched independently calculated value; correct payout and consumed
  prevout witnessed via RPC. Invalidating and reconsidering the block restored
  and re-consumed the old-rule UTXO, respectively.
- The above does **not** prove that a Bitcoin Core implementation of the
  additional validation rule exists, or that a soft fork can safely activate.
  Current Bitcoin Core accepts the simulated EC-only attack.

## Reproduce

```sh
make migration-check
BITCOIND=/path/to/bitcoind BITCOIN_CLI=/path/to/bitcoin-cli make migration-regtest
python3 -m ruff check src tests examples
python3 -m mypy src
```

Default `make check` can skip v3 real-signature tests if ML-DSA is unavailable;
strict `migration-check` fails rather than skips. Target `migration-regtest`
fails if prerequisites are missing. `make migration-vectors` independently
compares the encoded fixture; it does not itself verify a signature.

## Scope not verified

Consensus-level integration/activation, multi-input/output generalization,
script interpreter equivalence, consensus validation of all transaction
shapes, an independent implementation, PQ resource accounting and attack
benchmarks, wallet backup/PSBT integration, same-genesis fork replay,
future native PQ outputs, non-opt-in coins, pre-activation theft, package
release/production deployment. Detailed limitations in
[the v3 specification](migration-first-v3.md).
