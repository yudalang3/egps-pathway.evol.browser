#!/usr/bin/env python3
"""
Curate, verify, and log provenance for the Human Cytochrome P450 (CYP) 57-gene
phylogenetic case study (MBE Methods §4.3 / Figure 3 / T1-T3).

Data sources:
  1. UniProtKB/Swiss-Prot reviewed human entries (CC-BY 4.0) via uniprot_tools.py
  2. GTEx Portal API V2 median TPM across adult human tissues via gtex_cli.py
  3. Canonical 57 functional human CYP gene list & clan/substrate classification
     (Nelson et al., 2004, Pharmacogenetics 14:1-18; Nebert et al., 2013,
      Human Genomics 7:12; Guengerich, 2015, Cytochrome P450 4th ed.)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
UNIPROT_JSON = REPO_ROOT / "temp" / "uniprot_human_cyp.json"
GTEX_CACHE = REPO_ROOT / "temp" / "gtex_cyp_cache.json"
OUT_DIR = REPO_ROOT / "data" / "case_study" / "human_cyp57"
PROVENANCE_LOG = REPO_ROOT / "logs" / "case_study_provenance.json"

GTEX_CLI = Path(
    r"C:\Users\yudal\.gemini\config\plugins\genomics\skills\gtex_database\scripts\gtex_cli.py"
)

# Canonical 57 functional human CYP genes (HGNC symbol -> (CYP_Clan, Primary_Substrate))
# Note: TBXAS1 = CYP5A1 (Clan 3), PTGIS = CYP8A1 (Clan 7).
# Classification follows Nelson et al. (2004) / Guengerich (2015) / UniProtKB curation.
CANONICAL_HUMAN_CYP57: dict[str, tuple[str, str]] = {
    # Clan 2 (CYP1, CYP2, CYP17, CYP21)
    "CYP1A1": ("Clan 2", "Xenobiotics"),
    "CYP1A2": ("Clan 2", "Xenobiotics"),
    "CYP1B1": ("Clan 2", "Xenobiotics"),
    "CYP2A6": ("Clan 2", "Xenobiotics"),
    "CYP2A7": ("Clan 2", "Orphan"),
    "CYP2A13": ("Clan 2", "Xenobiotics"),
    "CYP2B6": ("Clan 2", "Xenobiotics"),
    "CYP2C8": ("Clan 2", "Xenobiotics"),
    "CYP2C9": ("Clan 2", "Xenobiotics"),
    "CYP2C18": ("Clan 2", "Xenobiotics"),
    "CYP2C19": ("Clan 2", "Xenobiotics"),
    "CYP2D6": ("Clan 2", "Xenobiotics"),
    "CYP2E1": ("Clan 2", "Xenobiotics"),
    "CYP2F1": ("Clan 2", "Xenobiotics"),
    "CYP2J2": ("Clan 2", "Eicosanoids/Fatty acids"),
    "CYP2R1": ("Clan 2", "Vitamins"),
    "CYP2S1": ("Clan 2", "Xenobiotics"),
    "CYP2U1": ("Clan 2", "Eicosanoids/Fatty acids"),
    "CYP2W1": ("Clan 2", "Orphan"),
    "CYP17A1": ("Clan 2", "Steroids"),
    "CYP21A2": ("Clan 2", "Steroids"),
    # Clan 3 (CYP3, CYP5 = TBXAS1)
    "CYP3A4": ("Clan 3", "Xenobiotics"),
    "CYP3A5": ("Clan 3", "Xenobiotics"),
    "CYP3A7": ("Clan 3", "Xenobiotics"),
    "CYP3A43": ("Clan 3", "Xenobiotics"),
    "TBXAS1": ("Clan 3", "Eicosanoids/Fatty acids"),
    # Clan 4 (CYP4)
    "CYP4A11": ("Clan 4", "Eicosanoids/Fatty acids"),
    "CYP4A22": ("Clan 4", "Eicosanoids/Fatty acids"),
    "CYP4B1": ("Clan 4", "Xenobiotics"),
    "CYP4F2": ("Clan 4", "Eicosanoids/Fatty acids"),
    "CYP4F3": ("Clan 4", "Eicosanoids/Fatty acids"),
    "CYP4F8": ("Clan 4", "Eicosanoids/Fatty acids"),
    "CYP4F11": ("Clan 4", "Eicosanoids/Fatty acids"),
    "CYP4F12": ("Clan 4", "Eicosanoids/Fatty acids"),
    "CYP4F22": ("Clan 4", "Eicosanoids/Fatty acids"),
    "CYP4V2": ("Clan 4", "Eicosanoids/Fatty acids"),
    "CYP4X1": ("Clan 4", "Orphan"),
    "CYP4Z1": ("Clan 4", "Orphan"),
    # Mitochondrial Clan (CYP11, CYP24, CYP27)
    "CYP11A1": ("Mitochondrial", "Steroids"),
    "CYP11B1": ("Mitochondrial", "Steroids"),
    "CYP11B2": ("Mitochondrial", "Steroids"),
    "CYP24A1": ("Mitochondrial", "Vitamins"),
    "CYP27A1": ("Mitochondrial", "Bile acids/Sterols"),
    "CYP27B1": ("Mitochondrial", "Vitamins"),
    "CYP27C1": ("Mitochondrial", "Vitamins"),
    # Clan 7 (CYP7, CYP8 = PTGIS/CYP8B1, CYP39)
    "CYP7A1": ("Clan 7", "Bile acids/Sterols"),
    "CYP7B1": ("Clan 7", "Bile acids/Sterols"),
    "PTGIS": ("Clan 7", "Eicosanoids/Fatty acids"),
    "CYP8B1": ("Clan 7", "Bile acids/Sterols"),
    "CYP39A1": ("Clan 7", "Bile acids/Sterols"),
    # Single-family clans (Clan 19, 20, 26, 46, 51)
    "CYP19A1": ("Clan 19", "Steroids"),
    "CYP20A1": ("Clan 20", "Orphan"),
    "CYP26A1": ("Clan 26", "Vitamins"),
    "CYP26B1": ("Clan 26", "Vitamins"),
    "CYP26C1": ("Clan 26", "Vitamins"),
    "CYP46A1": ("Clan 46", "Bile acids/Sterols"),
    "CYP51A1": ("Clan 51", "Bile acids/Sterols"),
}

# 8 physiologically representative GTEx tissueSiteDetailId columns for CYP biology
GTEX_TISSUES: list[tuple[str, str]] = [
    ("Liver", "Liver"),
    ("Small_Intestine_Terminal_Ileum", "Intestine"),
    ("Kidney_Cortex", "Kidney"),
    ("Adrenal_Gland", "Adrenal"),
    ("Lung", "Lung"),
    ("Brain_Cortex", "Brain"),
    ("Heart_Left_Ventricle", "Heart"),
    ("Testis", "Testis"),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_subcellular_location(entry: dict[str, Any]) -> str:
    locs: list[str] = []
    for c in entry.get("comments", []):
        if c.get("commentType") == "SUBCELLULAR LOCATION":
            for sl in c.get("subcellularLocations", []):
                val = sl.get("location", {}).get("value", "")
                if val:
                    locs.append(val)
    joined = " | ".join(locs).lower()
    has_er = ("endoplasmic reticulum" in joined) or ("microsome" in joined)
    has_mito = "mitochondr" in joined
    if has_er and has_mito:
        return "ER + Mitochondrion"
    if has_mito:
        return "Mitochondrion"
    if has_er:
        return "ER/Microsome"
    if "membrane" in joined:
        return "Membrane (other)"
    return "Unspecified"


def extract_ensembl_gene_id(entry: dict[str, Any]) -> str:
    for xref in entry.get("uniProtKBCrossReferences", []):
        if xref.get("database") == "Ensembl":
            for prop in xref.get("properties", []):
                if prop.get("key") == "GeneId" and prop.get("value"):
                    return str(prop["value"])
    return ""


def parse_uniprot_entries() -> dict[str, dict[str, Any]]:
    raw = json.loads(UNIPROT_JSON.read_text(encoding="utf-8"))
    results = raw.get("results", [])
    by_gene: dict[str, dict[str, Any]] = {}
    extras: list[str] = []
    for entry in results:
        genes = entry.get("genes", [])
        gene_name = genes[0].get("geneName", {}).get("value", "") if genes else ""
        acc = entry.get("primaryAccession", "")
        seq = entry.get("sequence", {}).get("value", "")
        if gene_name in CANONICAL_HUMAN_CYP57:
            by_gene[gene_name] = {
                "gene": gene_name,
                "accession": acc,
                "entry_name": entry.get("uniProtkbId", ""),
                "length": len(seq),
                "sequence": seq,
                "subcellular_location": extract_subcellular_location(entry),
                "ensembl_gene_id": extract_ensembl_gene_id(entry),
                "clan": CANONICAL_HUMAN_CYP57[gene_name][0],
                "substrate_class": CANONICAL_HUMAN_CYP57[gene_name][1],
            }
        else:
            extras.append(f"{gene_name or 'UNKNOWN'}({acc})")
    missing = sorted(set(CANONICAL_HUMAN_CYP57) - set(by_gene))
    print(f"UniProt raw entries: {len(results)}")
    print(f"Matched canonical human CYPs: {len(by_gene)} / {len(CANONICAL_HUMAN_CYP57)}")
    if missing:
        print(f"MISSING canonical genes: {missing}")
    if extras:
        print(f"Non-canonical/extra reviewed entries skipped: {extras}")
    return by_gene


def run_gtex_cli(args: list[str], out_path: Path) -> Any:
    cmd = ["uv", "run", str(GTEX_CLI), *args, "--output", str(out_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            f"GTEx CLI failed ({proc.returncode}): {' '.join(cmd)}\n"
            f"STDERR: {proc.stderr.strip()}"
        )
    return json.loads(out_path.read_text(encoding="utf-8"))


def fetch_gtex_expression(by_gene: dict[str, dict[str, Any]]) -> dict[str, Any]:
    cache: dict[str, Any] = {}
    if GTEX_CACHE.exists():
        cache = json.loads(GTEX_CACHE.read_text(encoding="utf-8"))

    tmp_id = REPO_ROOT / "temp" / "gtex_tmp_id.json"
    tmp_expr = REPO_ROOT / "temp" / "gtex_tmp_expr.json"

    genes = sorted(by_gene.keys())
    for idx, gene in enumerate(genes, 1):
        if gene in cache and cache[gene].get("tissues"):
            continue
        id_data = run_gtex_cli(["resolve-gencode-id", gene], tmp_id)
        # gtex_cli resolve-gencode-id returns a list or dict with data
        records = id_data.get("data", id_data) if isinstance(id_data, dict) else id_data
        gencode_id = None
        if isinstance(records, list):
            for rec in records:
                if str(rec.get("geneSymbol", "")).upper() == gene.upper():
                    gencode_id = rec.get("gencodeId")
                    break
            if not gencode_id and records:
                gencode_id = records[0].get("gencodeId")
        elif isinstance(records, dict):
            gencode_id = records.get("gencode_id") or records.get("gencodeId")

        if not gencode_id:
            print(f"[{idx:02d}/{len(genes)}] WARNING: could not resolve GENCODE ID for {gene}")
            cache[gene] = {"gencodeId": None, "tissues": {}}
            continue

        expr_data = run_gtex_cli(["get-median-expression", gencode_id], tmp_expr)
        expr_rows = expr_data.get("data", expr_data) if isinstance(expr_data, dict) else expr_data
        tissue_map: dict[str, float] = {}
        if isinstance(expr_rows, list):
            for row in expr_rows:
                tid = row.get("tissueSiteDetailId")
                med = row.get("median")
                if tid is not None and med is not None:
                    tissue_map[str(tid)] = float(med)
        cache[gene] = {"gencodeId": gencode_id, "tissues": tissue_map}
        GTEX_CACHE.write_text(json.dumps(cache, indent=2), encoding="utf-8")
        print(f"[{idx:02d}/{len(genes)}] {gene} -> {gencode_id} ({len(tissue_map)} tissues)")

    return cache


def write_outputs(by_gene: dict[str, dict[str, Any]], gtex_cache: dict[str, Any]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PROVENANCE_LOG.parent.mkdir(parents=True, exist_ok=True)

    genes = sorted(by_gene.keys())
    if len(genes) != 57:
        raise RuntimeError(f"Expected 57 canonical human CYP genes, got {len(genes)}")

    # 1. Protein FASTA
    fasta_path = OUT_DIR / "human_cyp57_proteins.fasta"
    with fasta_path.open("w", encoding="utf-8", newline="\n") as f:
        for g in genes:
            rec = by_gene[g]
            f.write(f">{g}\n")
            seq = rec["sequence"]
            for i in range(0, len(seq), 80):
                f.write(seq[i : i + 80] + "\n")

    # 2. Categorical tracks TSV
    cat_path = OUT_DIR / "human_cyp57_categorical.tsv"
    with cat_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("gene\tuniprot_acc\tgencode_id\tclan\tlocation\tsubstrate\n")
        for g in genes:
            rec = by_gene[g]
            gid = gtex_cache.get(g, {}).get("gencodeId") or ""
            f.write(
                f"{g}\t{rec['accession']}\t{gid}\t{rec['clan']}\t"
                f"{rec['subcellular_location']}\t{rec['substrate_class']}\n"
            )

    # 3. Expression matrices (raw median TPM and log2(TPM + 1))
    tpm_path = OUT_DIR / "human_cyp57_expression_tpm.tsv"
    log2_path = OUT_DIR / "human_cyp57_expression_log2tpm.tsv"
    tissue_cols = [label for _, label in GTEX_TISSUES]
    missing_gtex: list[str] = []

    with (
        tpm_path.open("w", encoding="utf-8", newline="\n") as ftpm,
        log2_path.open("w", encoding="utf-8", newline="\n") as flog,
    ):
        header = "gene\t" + "\t".join(tissue_cols) + "\n"
        ftpm.write(header)
        flog.write(header)
        for g in genes:
            tmap = gtex_cache.get(g, {}).get("tissues", {})
            if not tmap:
                missing_gtex.append(g)
            raw_vals = []
            log_vals = []
            for tid, _ in GTEX_TISSUES:
                if tid in tmap:
                    v = float(tmap[tid])
                    raw_vals.append(f"{v:.4f}")
                    log_vals.append(f"{math.log2(v + 1.0):.4f}")
                else:
                    raw_vals.append("NA")
                    log_vals.append("NA")
            ftpm.write(g + "\t" + "\t".join(raw_vals) + "\n")
            flog.write(g + "\t" + "\t".join(log_vals) + "\n")

    # 4. Provenance log
    prov = {
        "case_study_id": "human_cyp57",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "n_genes": len(genes),
        "sources": {
            "uniprot": {
                "query": 'organism_id:9606 AND reviewed:true AND family:"cytochrome P450 family"',
                "license": "CC-BY 4.0 (https://www.uniprot.org/help/license)",
                "tool": "uniprot_tools.py (UniProtKB REST API)",
            },
            "gtex": {
                "api": "GTEx Portal API V2 median gene expression (TPM, datasetId: gtex_v10)",
                "license": "GTEx Portal Terms of Use (https://gtexportal.org/home/license)",
                "tool": "gtex_cli.py",
                "tissues": [
                    {"tissueSiteDetailId": tid, "column_label": lbl}
                    for tid, lbl in GTEX_TISSUES
                ],
                "genes_missing_gtex": missing_gtex,
            },
            "clan_and_substrate_reference": [
                "Nelson et al. (2004) Pharmacogenetics 14:1-18",
                "Nebert et al. (2013) Human Genomics 7:12",
                "Guengerich (2015) Cytochrome P450 (4th ed.)",
            ],
        },
        "outputs": {
            p.name: {"path": str(p.relative_to(REPO_ROOT)), "sha256": sha256_file(p)}
            for p in [fasta_path, cat_path, tpm_path, log2_path]
        },
    }
    PROVENANCE_LOG.write_text(json.dumps(prov, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote curated files to {OUT_DIR}")
    print(f"Genes missing GTEx median expression: {missing_gtex}")
    print(f"Wrote provenance log to {PROVENANCE_LOG}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare Human CYP57 case study dataset")
    parser.add_argument(
        "--stage",
        choices=["inspect", "fetch-gtex", "build", "all"],
        default="inspect",
    )
    args = parser.parse_args()

    by_gene = parse_uniprot_entries()
    if args.stage == "inspect":
        for g in sorted(by_gene):
            r = by_gene[g]
            print(f"  {g:8s} {r['accession']:8s} len={r['length']:3d}  {r['clan']:13s}  {r['subcellular_location']:15s}  {r['substrate_class']}")
        return 0

    if args.stage in ("fetch-gtex", "all"):
        cache = fetch_gtex_expression(by_gene)
    else:
        cache = json.loads(GTEX_CACHE.read_text(encoding="utf-8"))

    if args.stage in ("build", "all"):
        write_outputs(by_gene, cache)
    return 0


if __name__ == "__main__":
    sys.exit(main())
