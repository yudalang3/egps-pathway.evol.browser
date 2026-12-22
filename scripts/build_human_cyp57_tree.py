#!/usr/bin/env python3
"""
Align the 57 curated Human CYP proteins with FAMSA (pyfamsa) and build a
reproducible BIONJ phylogeny (via R ape::bionj) using Poisson/Kimura protein
distances on gap-filtered pairwise positions, rooted at ancestral CYP51A1.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pyfamsa

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data" / "case_study" / "human_cyp57"
FASTA_IN = DATA_DIR / "human_cyp57_proteins.fasta"
MSA_OUT = DATA_DIR / "human_cyp57_aligned.fasta"
DIST_OUT = REPO_ROOT / "temp" / "human_cyp57_dist.tsv"
NWK_OUT = DATA_DIR / "human_cyp57_bionj.nwk"
RSCRIPT_EXE = Path(r"C:\R_envs\R-4.5.2\bin\Rscript.exe")
PROVENANCE_LOG = REPO_ROOT / "logs" / "case_study_provenance.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_fasta(path: Path) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    name = None
    chunks: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(">"):
            if name is not None:
                records.append((name, "".join(chunks)))
            name = line[1:].split()[0]
            chunks = []
        else:
            chunks.append(line)
    if name is not None:
        records.append((name, "".join(chunks)))
    return records


def main() -> int:
    records = read_fasta(FASTA_IN)
    print(f"Loaded {len(records)} sequences from {FASTA_IN}")

    # 1. Deterministic FAMSA alignment (1 thread for bit-exact reproducibility)
    seqs = [pyfamsa.Sequence(name.encode("ascii"), seq.encode("ascii")) for name, seq in records]
    aligner = pyfamsa.Aligner(threads=1)
    msa = aligner.align(seqs)

    aligned: list[tuple[str, str]] = []
    for s in msa:
        aligned.append((s.id.decode("ascii"), s.sequence.decode("ascii")))
    # Sort alphabetically by gene name so input order is deterministic
    aligned.sort(key=lambda x: x[0])

    aln_len = len(aligned[0][1])
    with MSA_OUT.open("w", encoding="utf-8", newline="\n") as f:
        for name, seq in aligned:
            f.write(f">{name}\n")
            for i in range(0, len(seq), 80):
                f.write(seq[i : i + 80] + "\n")
    print(f"Wrote FAMSA MSA ({len(aligned)} seqs x {aln_len} cols) -> {MSA_OUT}")

    # 2. Pairwise Poisson protein distance (d = -ln(1 - p)) on ungapped pairs
    names = [n for n, _ in aligned]
    n = len(names)
    arr = np.array([list(s) for _, s in aligned])
    dist = np.zeros((n, n), dtype=np.float64)
    for i in range(n):
        for j in range(i + 1, n):
            valid = (arr[i] != "-") & (arr[j] != "-")
            n_valid = int(np.sum(valid))
            if n_valid == 0:
                p = 0.95
            else:
                diff = int(np.sum(arr[i, valid] != arr[j, valid]))
                p = min(diff / n_valid, 0.95)
            d = -math.log(1.0 - p)
            dist[i, j] = d
            dist[j, i] = d

    with DIST_OUT.open("w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(names) + "\n")
        for i, name in enumerate(names):
            f.write(name + "\t" + "\t".join(f"{dist[i, j]:.8f}" for j in range(n)) + "\n")

    # 3. Build BIONJ tree in R (ape::bionj), root at ancestral CYP51A1, clamp tiny neg edges, ladderize
    r_code = (
        f"library(ape); "
        f"m <- as.matrix(read.table('{DIST_OUT.as_posix()}', header=TRUE, row.names=1, sep='\\t', check.names=FALSE)); "
        f"tr <- bionj(as.dist(m)); "
        f"tr$edge.length[tr$edge.length < 0] <- 0; "
        f"tr <- root(tr, outgroup='CYP51A1', resolve.root=TRUE); "
        f"tr <- ladderize(tr, right=FALSE); "
        f"write.tree(tr, file='{NWK_OUT.as_posix()}', digits=8); "
        f"cat('Tree tips:', length(tr$tip.label), 'is.rooted:', is.rooted(tr), 'min_edge:', min(tr$edge.length), 'max_edge:', max(tr$edge.length), '\\n')"
    )
    proc = subprocess.run([str(RSCRIPT_EXE), "-e", r_code], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        print(proc.stderr, file=sys.stderr)
        return proc.returncode
    print(proc.stdout.strip())

    # 4. Update provenance log if it exists
    if PROVENANCE_LOG.exists():
        prov = json.loads(PROVENANCE_LOG.read_text(encoding="utf-8"))
        prov["phylogeny"] = {
            "msa_tool": f"pyfamsa {pyfamsa.__version__} (FAMSA, threads=1)",
            "alignment_columns": aln_len,
            "distance_model": "Pairwise Poisson amino-acid distance d = -ln(1 - p) on ungapped sites (p capped at 0.95)",
            "tree_method": "ape::bionj (R 4.5.2), rooted at ancestral CYP51A1 (lanosterol 14-alpha-demethylase), ladderized",
        }
        prov.setdefault("outputs", {})
        for p in [MSA_OUT, NWK_OUT]:
            prov["outputs"][p.name] = {"path": str(p.relative_to(REPO_ROOT)), "sha256": sha256_file(p)}
        PROVENANCE_LOG.write_text(json.dumps(prov, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Updated provenance log -> {PROVENANCE_LOG}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
