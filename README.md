# Locus

Locus keeps an on-chain record of an AI agent's memory: the memory stays off-chain in
[ARMS](https://github.com/Lumi-node/ARMS), a root of it is committed to a Solana program,
and each query against it leaves a Solana account holding hashes of the query and the
results.

**Status: hackathon prototype**, built for the Solana Frontier Hackathon (Colosseum). It
has run on Solana devnet only, and one end-to-end run, on 11 May 2026, is recorded below.
An attestation is a record, not a proof: the program stores the hashes it is sent and does
not check them.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/figures/flow-dark.svg">
    <img src="docs/assets/figures/flow-light.svg" alt="Off-chain, ARMS holds the agent&#x27;s memory as points, each an id, a vector and data. Every id and vector, but not the data, is hashed into a Merkle root, which the owner commits with commit_memory to the agent&#x27;s AgentMemory account on Solana. A requester asks ARMS for the k points nearest a query vector, hashes the query and the results, and sends both hashes with attest_retrieval, paying the owner&#x27;s read fee. The program writes a RetrievalAttestation account holding the two hashes beside the memory root and version current at that moment. It stores the hashes as given and does not check them against the memory." width="792">
  </picture>
</p>

An agent that acts on-chain may look something up in its memory first. Locus is meant to
let anyone see, afterwards, which version of the memory a lookup was made against, and a
hash of what came back. The memory is a set of ARMS points: a vector, an id and attached data. (1) The
owner commits a root, a SHA-256 Merkle root over every point's id and vector. (2) A
requester asks for the k points nearest a query vector. (3) The requester hashes the query
and the results and calls `attest_retrieval`, which pays the owner a read fee and writes an
account holding both hashes beside the root and version current at that moment. In the
demo the points are Solana wallets, each described by 64 numbers summarising its recent
transactions, and a query asks which wallets behave most like a given one. Apart from that
one recorded run, nothing has been measured.

## Run the demo

You need Rust, the Solana CLI, Anchor 0.31.1 (the version in `Anchor.toml` and
`Cargo.toml`), some devnet SOL, and a [Helius](https://www.helius.dev/) API key: `ingest`
reads each wallet's mainnet history through Helius's Enhanced Transactions API.
`scripts/install-toolchain.sh` installs the Solana CLI and Anchor, but it pins Anchor
0.30.1; read it before running it.

```bash
# ARMS is a path dependency of this workspace (see Cargo.toml): clone it beside this repository.
git clone https://github.com/Lumi-node/ARMS ../research_repos/arms

# Settings. In .env, set LOCUS_KEYPAIR to the full path of ~/.config/solana/locus-dev.json
# (the default the scripts use) and HELIUS_API_KEY to your key.
cp .env.example .env
cp data/wallets.example.json data/wallets.json   # 59 wallet addresses

# A devnet keypair with SOL; then build and deploy the program (writes LOCUS_PROGRAM_ID to .env).
./scripts/airdrop.sh
./scripts/deploy-devnet.sh

# The ARMS service: in memory, 64 dimensions. Leave it running.
cargo run --release -p arms-service -- --dim 64

# In a second shell: embed the wallets, store them, register the agent (read fee
# 1,000 lamports), commit the root.
cargo run --release -p locus-demo -- ingest --wallets data/wallets.json --dim 64

# An attested query: the 5 wallets nearest one of the ingested wallets.
cargo run --release -p locus-demo -- similar --wallet <wallet address> --k 5
```

`similar` uses the stored vector of the wallet you name as the query, so that wallet comes
back first, at distance 0. Its output has this shape (from `locus-demo/src/query.rs`; the
attestation of the recorded run is in the next section):

```text
=== top 5 behaviorally similar wallets to <wallet address> ===
   1. <wallet address>                              dist=0.0000   <summary of its transactions>
   2. <another wallet>                              dist=<distance> <summary>
   ...

=== on-chain attestation ===
  signature : <attest_retrieval transaction>
  pda       : <RetrievalAttestation account>
  query_hash : <64 hex digits>
  result_hash: <64 hex digits>
  version    : <memory version>
  nonce      : <number>

  solscan tx : https://solscan.io/tx/<attest_retrieval transaction>?cluster=devnet
  solscan pda: https://solscan.io/account/<RetrievalAttestation account>?cluster=devnet
```

To read an attestation back from devnet:
`cargo run --release -p locus-demo -- show-attestation --pda <RetrievalAttestation account>`.
It also needs `LOCUS_PROGRAM_ID` and `LOCUS_KEYPAIR` (a path to a keypair file, used only to
build the client) from `.env`, and it takes `--pda` only: a transaction signature is not
accepted.

To keep the committed root current while the memory changes, run the relayer. It reads
`/state-root` from the ARMS service every 30 seconds and commits the root when it changes:
`cargo run --release -p locus-relayer -- --agent <owner public key>`.

## On Solana devnet

The program was deployed to devnet as
[`C6AJ43ZpzPLtmcwDS1FQP7cQXtWHNwsLty5ijdLTxzmK`](https://solscan.io/account/C6AJ43ZpzPLtmcwDS1FQP7cQXtWHNwsLty5ijdLTxzmK?cluster=devnet).
The transactions of the recorded run (links open Solscan).

**Checked on 14 December 2026**, read-only, with `solana account`, `solana program show` and
`solana confirm -v` against `https://api.devnet.solana.com`: the program, all four
transactions and both accounts exist and match this section. The program is an executable
upgradeable program whose upgrade authority is the owner account below (still the case on
that date). Devnet is a test network that may be reset, so a later check can find them gone.

| Step | Transaction or account |
|---|---|
| Program deploy | [`2V2Yrot…d2n`](https://solscan.io/tx/2V2YrotUpxWSkeBz63cHUXkffQZZQJzZgFVyJPV4PaJsctJVPUTfYym5PJxiusXP6D191JEu9tMnrZCkCg8qtd2n?cluster=devnet) |
| `initialize_agent` | [`2FPgj7p…RLZ`](https://solscan.io/tx/2FPgj7p5yw3hU4wpTbEZY46kbQavPBp2FAwvK4ZtyKRVocY2kuVyUoW8VkhMtJAEy1p9mkC5Nyo5jUi4D9vCwRLZ?cluster=devnet) |
| `commit_memory` | [`3EJotzn…AywF`](https://solscan.io/tx/3EJotznRcuofQmoKy1PgDBqZZYSUywXKth6eGRQPeGxJW6ejfhfQPPwqz9hP6N4eRWAfoxbpxMa9Tgm2RgV4AywF?cluster=devnet) |
| `attest_retrieval`, 11 May 2026 23:28:15 UTC | [`4UxWaB1…j8iX`](https://solscan.io/tx/4UxWaB1TXvJdxwEfchLd7cKnAS17MhXDJ8zcfhNGzg5CLfbzYdSDghvjbQkL59zp5aoGdFGnsTJ2koKYxHxLj8iX?cluster=devnet) |
| The `RetrievalAttestation` account it wrote | [`9z8SwfDQRu2Nt1wbtQooLitpb3WQXge8PzxdyYebQLVt`](https://solscan.io/account/9z8SwfDQRu2Nt1wbtQooLitpb3WQXge8PzxdyYebQLVt?cluster=devnet) |

What that attestation records:

| Field | Value |
|---|---|
| `agent` | `Be6GXRzY39G7brV7WSXKurjAubjo6tj3U3G7THE5GjF4`, the `AgentMemory` account of owner `3fcFs6zAi3E6FBADfr52pAfi7o4QgCHeKegQSRPhvwj8` |
| `version` | 1 |
| `memory_root` | The root committed at version 1 |
| `query_hash` | `d5d98ebe29342856fb0f3e6d6412f219122e825b0f8b6164c85b72234587946f` |
| `result_hash` | `4553cb46fa3ec8d8aed75376d154667094cebce6e5c1ce2a3b76ac495cdd11b6` |
| `requester` | `3fcFs6zAi3E6FBADfr52pAfi7o4QgCHeKegQSRPhvwj8`, the owner |
| `nonce` | `16070694091605954182` |

The hashes and the nonce are the instruction data of the `attest_retrieval` transaction, and
the same values are stored in the `RetrievalAttestation` account (read from devnet on 14
December 2026; the pitch video shows them at 2:22). The `memory_root` is
`bd8e1419cf6699efd55d6a573f9c6a2f942a51c3c593f22e19fddf5caf8f5f16`, the root sent by the
`commit_memory` transaction above. The `AgentMemory` account has moved on since: it is now at
version 2, after a second `commit_memory` on 12 May 2026 at 00:45:21 UTC, with `read_count` 1
and `read_fee_lamports` 1000. In this run the requester was
the owner's own wallet, so the read fee went from the owner to the owner.

<p align="center">
  <a href="demo/locus-pitch-final.mp4"><img src="docs/assets/figures/pitch-poster.jpg" alt="A frame of the pitch video: the Solana Explorer page, on devnet, of the RetrievalAttestation account 9z8SwfDQRu2Nt1wbtQooLitpb3WQXge8PzxdyYebQLVt, 193 bytes, owned by the Locus program C6AJ43ZpzPLtmcwDS1FQP7cQXtWHNwsLty5ijdLTxzmK, with one successful transaction on 11 May 2026 at 23:28:15 UTC" width="720"></a>
</p>

The pitch video, 3 minutes, MP4, 33 MB: [`demo/locus-pitch-final.mp4`](demo/locus-pitch-final.mp4).
This frame, at 2:26, is the Solana Explorer page of the attestation account above. How
the video was made is at the [end of this page](#how-the-pitch-video-was-made).

## How it works

### The program

`programs/locus/src/lib.rs` is an Anchor program with two kinds of account.

| Account | Address seeds | Fields |
|---|---|---|
| `AgentMemory`, one per agent | `"agent"`, owner | `owner`, `memory_root`, `version`, `last_updated`, `read_fee_lamports`, `write_count`, `read_count`, `metadata_uri` (at most 200 bytes) |
| `RetrievalAttestation`, one per attested query | `"attest"`, agent account, version, nonce | `agent`, `memory_root`, `version`, `query_hash`, `result_hash`, `requester`, `timestamp`, `nonce` |

| Instruction | Who signs | What it does |
|---|---|---|
| `initialize_agent(read_fee_lamports, metadata_uri)` | Owner | Creates the `AgentMemory` account, version 0 |
| `commit_memory(root)` | Owner | Sets `memory_root` (not all zeros), adds 1 to `version` |
| `attest_retrieval(query_hash, result_hash, nonce)` | Requester, anyone | Pays the read fee to the owner; writes a `RetrievalAttestation` with the hashes, the current `memory_root` and `version`, and the time |
| `update_read_fee(new_fee)` | Owner | Changes the read fee |
| `close_agent` | Owner | Closes the `AgentMemory` account and returns its rent |

`commit_memory` and `attest_retrieval` also emit the events `MemoryCommitted` and
`RetrievalAttested`.

### What is hashed

| Hash | Computed by | Over |
|---|---|---|
| Memory root | `arms-service`, `GET /state-root` | A binary Merkle tree. Each leaf is SHA-256 of the point's id, a zero byte, and its vector (f32, little-endian). Leaves are sorted; each pair is hashed with SHA-256, and an odd leaf is paired with itself. The data attached to a point is not included. |
| `query_hash` | `locus-client`, `hash_embedding` | SHA-256 of the query vector (f32, little-endian) |
| `result_hash` | `locus-client`, `hash_neighbors` | SHA-256 over the results in order: each id, a zero byte, its vector and its distance |

### What an attestation shows, and what it does not

It shows that at a given time a requester paid the read fee and recorded a query hash and
a result hash while a given memory root and version were current. The program's own trust
notes are in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

It does not show that the results are right, or that they came from the memory with that
root:

- The program stores whatever hashes the requester sends. It checks that the agent
  account belongs to the named owner and that the fee is paid, and nothing about the
  hashes.
- Checking a result needs the stored points: recompute the root, run the query again and
  compare the result hash. The points are not published, and this repository has no tool
  for that check yet.
- The root is only as current as the last commit. The relayer commits at most once per
  poll (30 seconds by default), so the memory can change between a commit and a query.
- `arms-service` keeps everything in memory. After a restart the points, and the means to
  recompute a root, are gone unless they were saved elsewhere.

The fee is charged by the program for each attestation. `arms-service` has no access
control, so a query made without an attestation costs nothing.

### Components

| Directory | What it is |
|---|---|
| [`programs/locus/`](programs/locus/) | The Anchor program above |
| [`locus-client/`](locus-client/) | Rust SDK: `LocusClient` sends the program's instructions and calls the ARMS service; `query_with_attestation` queries, hashes and attests in one call |
| [`arms-service/`](arms-service/) | An HTTP service (Axum) around the `arms-core` crate: `POST /place`, `/get`, `/query`; `GET /state-root`, `/healthz` |
| [`locus-relayer/`](locus-relayer/) | Polls `/state-root` and commits the root when it changes; signs as the owner |
| [`locus-demo/`](locus-demo/) | The demo CLI: `seed-wallets`, `ingest`, `similar`, `show-attestation` |
| [`tests/locus.ts`](tests/locus.ts) | Anchor tests: initialize, commit, attest with a fee |

`arms-service` places each point in an ARMS space (`Arms::place`) and also keeps its own
map of id to vector and data. In this version `/query` and `/state-root` work on that map:
`/query` ranks every stored point by Euclidean distance, by brute force, rather than
calling ARMS's `near`. In ARMS terms a point's vector is `coord` in this API and its data
is `payload`.

### The demo data

Each wallet becomes a point with 64 numbers, computed in `locus-demo/src/embed.rs` from up
to 100 of its recent mainnet transactions: how often it calls each program (hashed into 32
slots), five flags (swaps, NFTs, staking, transfers, lending), and five scaled amounts
(transactions, distinct tokens, SOL moved, days spanned, average fee). The remaining 22
numbers are zero. The point's data is the wallet address and a summary of its transaction
types. `locus-demo seed-wallets` builds a wallet list from the largest holders of USDC,
USDT, JUP, BONK and JTO.

## Intended use

An audit trail for agents that act on-chain, such as trading, governance or coordination
agents: before acting, an agent records which query it made against which version of its
memory, and what came back. In this prototype that record holds what the requester says it
got; see [what an attestation shows](#what-an-attestation-shows-and-what-it-does-not).

## Build and test

```bash
anchor build              # the Solana program
cargo build --release     # every crate in the workspace (needs ../research_repos/arms)
anchor test               # tests/locus.ts
```

The program's ID is set in `programs/locus/src/lib.rs` by `declare_id!(...)`.
`scripts/deploy-devnet.sh` does the following for you; by hand, after the first
`anchor deploy`, copy the printed program ID into:

1. `declare_id!(...)` in [`programs/locus/src/lib.rs`](programs/locus/src/lib.rs)
2. the `[programs.devnet]` entry in [`Anchor.toml`](Anchor.toml)
3. `LOCUS_PROGRAM_ID` in your `.env`

Then build and deploy once more, so that the deployed ID matches the one in the code.

| Script | What it does |
|---|---|
| `scripts/install-toolchain.sh` | Installs the Solana CLI (v1.18.26) and Anchor through AVM (0.30.1; the workspace uses 0.31.1) |
| `scripts/airdrop.sh` | Creates the devnet keypair if missing and requests devnet SOL |
| `scripts/deploy-devnet.sh` | Builds, writes the program ID into the code, and deploys to devnet |
| `scripts/seed-demo.sh` | Builds, starts `arms-service`, runs `ingest`, then stops the service when it exits, so a later `similar` finds nothing |

## Plans

Not started in this repository:

- Mainnet deployment, with a token-incentivised coordinator for ARMS nodes
- Proofs of retrieval: replace the SHA-256 result hash with a zero-knowledge proof (a
  SNARK) over the actual neighbour set
- Integrations with Solana agent frameworks

## Related work

Locus builds on earlier work by the same author:

- **ARMS**, the memory store Locus uses: [github.com/Lumi-node/ARMS](https://github.com/Lumi-node/ARMS) ·
  [Zenodo DOI](https://doi.org/10.5281/zenodo.18263613)
- **HAT**, a Hierarchical Attention Tree index for ARMS-style memory: [github.com/Lumi-node/HAT](https://github.com/Lumi-node/HAT)
- **infinite-context**, which applies HAT to local language models: [github.com/Lumi-node/infinite-context](https://github.com/Lumi-node/infinite-context)
- Copies of ARMS and HAT on Hugging Face: [AutomateCapture/ARMS](https://huggingface.co/AutomateCapture/ARMS) ·
  [AutomateCapture/HAT](https://huggingface.co/AutomateCapture/HAT)
- Author: Andrew Young, ORCID [0009-0002-3685-4289](https://orcid.org/0009-0002-3685-4289)

## How the pitch video was made

The video was recorded with Playwright ([`scripts/demo-solscan.spec.ts`](scripts/demo-solscan.spec.ts))
at 1920×1080. The slides, including the animated terminal in section 5, are HTML in
[`demo/demo.html`](demo/demo.html). From 2:10 to 2:30 the recording opens the real
explorer.solana.com pages of the attestation transaction and account. The narration text
is [`demo/narration.json`](demo/narration.json); the final narration was generated locally
with Qwen3-TTS ([`scripts/generate-narration-qwen3.py`](scripts/generate-narration-qwen3.py)),
and [`scripts/mux-demo.sh`](scripts/mux-demo.sh) joins it to the recording with ffmpeg.
`scripts/generate-narration.py` (edge-tts) and `scripts/generate-narration-csm.py` (CSM)
write the same narration track with other text-to-speech engines. A two-minute cut is in
[`demo/locus-pitch-2min.mp4`](demo/locus-pitch-2min.mp4).

```bash
npx playwright install chromium
npx playwright test scripts/demo-solscan.spec.ts     # the recording
python3 scripts/generate-narration-qwen3.py          # the narration track
./scripts/mux-demo.sh                                # demo/locus-pitch-final.mp4
```

## Team

Andrew Young, independent AI researcher (Lumi Node / Automate Capture LLC).
[andrew@automate-capture.com](mailto:andrew@automate-capture.com)

## License

MIT. See [LICENSE](LICENSE).
