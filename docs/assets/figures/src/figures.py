#!/usr/bin/env python3
"""README figures for Locus. Run: python3 docs/assets/figures/src/figures.py

Writes <stem>-light.svg and <stem>-dark.svg into docs/assets/figures/.
`flow` follows programs/locus/src/lib.rs (accounts and instructions),
arms-service/src/main.rs (/query, /state-root) and locus-client/src/lib.rs
(query_with_attestation, hash_embedding, hash_neighbors).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figkit import Fig  # noqa: E402

OUT = Path(__file__).resolve().parent.parent


def flow() -> Fig:
    """One memory, one commit, one attested query."""
    f = Fig(
        760, 452,
        "Off-chain, ARMS holds the agent's memory as points, each an id, a vector and data. "
        "Every id and vector, but not the data, is hashed into a Merkle root, which the owner commits with "
        "commit_memory to the agent's AgentMemory account on Solana. A requester asks ARMS "
        "for the k points nearest a query vector, hashes the query and the results, and "
        "sends both hashes with attest_retrieval, paying the owner's read fee. The program "
        "writes a RetrievalAttestation account holding the two hashes beside the memory root "
        "and version current at that moment. It stores the hashes as given and does not "
        "check them against the memory.",
    )
    f.group(24, 20, 712, 150, "off-chain", id="off")
    f.box(40, 54, 180, 100, "Memory root",
          "SHA-256 Merkle root over every point's id and vector, not its data", id="root")
    f.box(290, 54, 180, 100, "ARMS memory",
          "arms-service: points, each an id, a vector and data", id="arms")
    f.box(540, 54, 180, 100, "Requester",
          "any wallet; hashes the query and the results", id="req")

    f.group(24, 262, 712, 150, "Solana devnet", id="chain")
    f.box(40, 296, 240, 100, "AgentMemory",
          "one account per agent: memory_root, version, read fee", id="mem")
    f.box(430, 296, 290, 100, "RetrievalAttestation",
          "one account per query: query_hash, result_hash, requester, time, and the "
          "memory_root and version at that moment",
          kind="accent", id="att")

    # Off-chain moves.
    f.link("arms", "root", "hash")
    f.link("req", "arms", "query, k", a_at=0.3, b_at=0.3)
    f.link("arms", "req", "results", a_at=0.72, b_at=0.72)

    # On-chain writes.
    f.link("root", "mem", a_side="b", b_side="t", a_at=0.75, b_at=0.5625)
    f.text(187, 208, "commit_memory", "code")
    f.text(187, 226, "signed by the owner", "note")
    f.number(1, 155, 214)

    f.link("req", "att", a_side="b", b_side="t", a_at=0.5, b_at=0.69, accent=True)
    f.text(618, 208, "attest_retrieval", "code", "end")
    f.text(618, 226, "requester signs, pays fee", "note", "end")
    f.number(3, 652, 214)
    f.number(2, 505, 44)

    f.link("mem", "att", "root, version")
    f.text(
        24, 440,
        "Anyone can read both accounts. The program does not check the hashes against the memory.",
        "say",
    )
    return f


if __name__ == "__main__":
    for stem, fn in [("flow", flow)]:
        print(fn().save(OUT / stem))
