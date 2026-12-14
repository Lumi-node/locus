# Locus — Architecture

## Layering

Locus is a two-layer system. Layer 1 (ARMS) is an existing open-source spatial memory fabric. Layer 2 (Locus) is the Solana protocol that anchors ARMS state and prices retrieval.

```
Layer 2 — Locus (this repo)
  ├─ programs/locus    on-chain accounts + instructions (Anchor)
  ├─ locus-client      Rust SDK
  ├─ locus-relayer     ARMS -> Solana bridge process
  ├─ locus-demo        end-to-end CLI for the hackathon proof
  └─ arms-service      Axum HTTP wrapper around arms-core

Layer 1 — ARMS (external)
  └─ arms-core crate   Point, Proximity, Merge, Place, Near
```

## On-chain data model

### `AgentMemory` (PDA, one per agent)
- seeds: `["agent", owner]`
- fields: `owner`, `memory_root [u8;32]`, `version u64`, `last_updated i64`, `read_fee_lamports u64`, `write_count u64`, `read_count u64`, `metadata_uri String≤200`

### `RetrievalAttestation` (PDA, one per attested read)
- seeds: `["attest", agent_memory, version, nonce]`
- fields: `agent`, `memory_root`, `version`, `query_hash`, `result_hash`, `requester`, `timestamp`, `nonce`

## Trust model

- The agent owner is the only party that can `commit_memory` or `update_read_fee`. Anyone can `attest_retrieval` — they pay the fee.
- An attestation does *not* prove that the off-chain retrieval was correct. It records that, at time T, requester R paid fee F and stored query hash Q and result hash H while memory root M at version V was current. The program does not check Q or H.
- Replacing the SHA-256 `result_hash` with a SNARK over the actual k-NN computation would close the gap. That is not started.

## Merkle root over ARMS state

`arms-service` (`GET /state-root`) computes a sorted binary Merkle tree over `SHA256(id || 0x00 || coord_le_bytes)` leaves; an odd node is paired with itself. The relayer reads that root and posts it via `commit_memory` when it changes. The tree is rebuilt from scratch on every request; there is no incremental construction.
