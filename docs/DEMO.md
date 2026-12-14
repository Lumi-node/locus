# Locus demo

The demo is a command line. There is no UI. The commands to run it from scratch are in the
[README](../README.md#run-the-demo); this page is the script of the recorded run.

## What the demo shows

1. The Locus Anchor program is deployed on devnet. On 14 December 2026 it was still there:
   `solana program show C6AJ43ZpzPLtmcwDS1FQP7cQXtWHNwsLty5ijdLTxzmK --url devnet`.
2. An agent's memory root can be committed on-chain (`commit_memory`).
3. The relayer commits the root again when the ARMS service reports a new one. The recorded
   run used `ingest`, which commits the root itself; the relayer was not part of it.
4. A similarity query over the ingested wallets returns the nearest points by Euclidean
   distance. How many wallets were ingested in the recorded run is not recorded in this
   repository; `data/wallets.example.json` lists 59. Whether the neighbours are
   behaviourally similar has not been measured.
5. Each query writes a `RetrievalAttestation` account on devnet with the query hash, the
   result hash, the version, and a read-fee transfer. The program stores the hashes it is
   given and does not check them.

## Demo script — terminal

```bash
# 1. show the program is deployed
solana program show <PROGRAM_ID> --url devnet

# 2. start the ARMS HTTP service
cargo run --release -p arms-service -- --dim 64

# 3. ingest wallet behavioral features
cargo run --release -p locus-demo -- ingest --wallets data/wallets.json --limit <N>   # --limit is optional; omit it to ingest every wallet in the file

# 4. commit shows up on-chain (relayer logs)
cargo run --release -p locus-relayer -- --agent <OWNER> --arms http://localhost:8080 --interval 10

# 5. attested similarity query
cargo run --release -p locus-demo -- similar --wallet <DEX_WALLET> --k 10

# 6. read the attestation back from devnet (--pda only; a signature is not accepted)
cargo run --release -p locus-demo -- show-attestation --pda <PDA>
```

## What the technical demo video needs to capture

(per the build brief §14 — keep ≤3 minutes)

1. README header on screen, voiceover hook.
2. Empty ARMS state → first `state-root` call.
3. Ingest progress bar + final commit tx on Solscan.
4. `similar` command returning neighbors + clicking the Solscan attestation link.
5. Solscan view of the `RetrievalAttestation` PDA with all fields decoded.

## Known limitations

- Devnet only. Mainnet is roadmap.
- `arms-service` ranks every stored point by brute force. HAT is not used.
- `result_hash` is a SHA-256 hash, not a proof. A zero-knowledge proof is not started.
- Each wallet is described by 64 numbers (`locus-demo/src/embed.rs`); the first 42 are computed and the other 22 are zero. Their usefulness for finding similar wallets has not been measured.
