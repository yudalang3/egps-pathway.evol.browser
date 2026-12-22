"""Strict automated validator for MTV_references_20261215_v7.{enw,ris}."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
)
RAW_JSON = ROOT / "logs" / "ydl_curated_20261215" / "v7_ref_multisource_raw.json"
OUT_DIR = ROOT / "manuscripts" / "ydl_curated_20261215"
ENW_PATH = OUT_DIR / "MTV_references_20261215_v7.enw"
RIS_PATH = OUT_DIR / "MTV_references_20261215_v7.ris"
LOG_PATH = ROOT / "logs" / "ydl_curated_20261215" / "v7_endnote_validation_report.json"


def parse_enw(text: str) -> list[dict]:
    blocks = [b.strip() for b in text.replace("\r\n", "\n").split("\n\n") if b.strip()]
    recs = []
    for idx, b in enumerate(blocks, 1):
        rec: dict[str, list[str]] = {}
        for line in b.split("\n"):
            m = re.match(r"^(%[A-Z0-9@]) (.+)$", line)
            assert m, f"ENW record {idx} malformed line: {line!r}"
            rec.setdefault(m.group(1), []).append(m.group(2))
        assert "%0" in rec and "%T" in rec and "%A" in rec, f"ENW record {idx} missing core tags"
        recs.append(rec)
    return recs


def parse_ris(text: str) -> list[dict]:
    blocks = [b.strip() for b in text.replace("\r\n", "\n").split("\n\n") if b.strip()]
    recs = []
    for idx, b in enumerate(blocks, 1):
        lines = b.split("\n")
        assert lines[0].startswith("TY  - "), f"RIS record {idx} does not start with TY"
        assert lines[-1] == "ER  -" or lines[-1] == "ER  - ", f"RIS record {idx} bad ER: {lines[-1]!r}"
        rec: dict[str, list[str]] = {}
        for line in lines[:-1]:
            m = re.match(r"^([A-Z0-9]{2})  - (.+)$", line)
            assert m, f"RIS record {idx} malformed line: {line!r}"
            rec.setdefault(m.group(1), []).append(m.group(2))
        assert "TY" in rec and "TI" in rec and "AU" in rec, f"RIS record {idx} missing core tags"
        recs.append(rec)
    return recs


def main() -> None:
    enw_bytes = ENW_PATH.read_bytes()
    ris_bytes = RIS_PATH.read_bytes()

    checks = []

    # 1. Encoding & BOM checks
    assert not enw_bytes.startswith(b"\xef\xbb\xbf"), "ENW has UTF-8 BOM!"
    assert not ris_bytes.startswith(b"\xef\xbb\xbf"), "RIS has UTF-8 BOM!"
    assert enw_bytes.startswith(b"%0 "), f"ENW starts with {enw_bytes[:10]!r}"
    assert ris_bytes.startswith(b"TY  - "), f"RIS starts with {ris_bytes[:10]!r}"
    checks.append("No UTF-8 BOM; exact header bytes verified (%0 / TY  - )")

    enw_text = enw_bytes.decode("utf-8")
    ris_text = ris_bytes.decode("utf-8")

    # 2. Forbidden character / artifact checks
    for label, txt in (("ENW", enw_text), ("RIS", ris_text)):
        assert "<" not in txt and ">" not in txt, f"{label} contains HTML/XML angle brackets!"
        assert "et al" not in txt.lower(), f"{label} contains 'et al.'!"
        for bad in ("\u2010", "\u2011", "\u2013", "\u2014"):
            assert bad not in txt, f"{label} contains non-ASCII dash {bad!r}!"
    checks.append("Zero XML/HTML tags, zero 'et al.', zero non-ASCII dashes")

    # 3. Parse and compare ENW vs RIS
    enw_recs = parse_enw(enw_text)
    ris_recs = parse_ris(ris_text)
    assert len(enw_recs) == 24, f"Expected 24 ENW records, got {len(enw_recs)}"
    assert len(ris_recs) == 24, f"Expected 24 RIS records, got {len(ris_recs)}"
    checks.append("Exact record count: 24 in ENW, 24 in RIS")

    for i, (e, r) in enumerate(zip(enw_recs, ris_recs), 1):
        assert e["%A"] == r["AU"], f"Rec {i} author mismatch ENW vs RIS"
        assert e["%T"] == r["TI"], f"Rec {i} title mismatch ENW vs RIS"
        assert e["%D"] == r["PY"], f"Rec {i} year mismatch ENW vs RIS"
        assert e.get("%R", []) == r.get("DO", []), f"Rec {i} DOI mismatch ENW vs RIS"
        assert e.get("%V", []) == r.get("VL", []), f"Rec {i} Volume mismatch ENW vs RIS"
        assert e.get("%N", []) == r.get("IS", []), f"Rec {i} Issue mismatch ENW vs RIS"
        assert e.get("%M", []) == r.get("AN", []), f"Rec {i} PMID mismatch ENW vs RIS"
        assert e.get("%@", []) == r.get("SN", []), f"Rec {i} ISSN/ISBN mismatch ENW vs RIS"
        # Pages parity
        epg = e.get("%P", [""])[0]
        if "EP" in r:
            rpg = f"{r['SP'][0]}-{r['EP'][0]}"
        else:
            rpg = r.get("SP", [""])[0]
        assert epg == rpg, f"Rec {i} pages mismatch: ENW={epg!r} vs RIS={rpg!r}"
    checks.append("100% 1:1 field parity between ENW and RIS across all 24 records")

    # 4. Cross-check against raw Crossref/PubMed API responses
    raw_list = json.loads(RAW_JSON.read_text(encoding="utf-8"))
    raw_by_doi = {item["doi"]: item for item in raw_list if item.get("doi")}
    doi_checked = 0
    for e in enw_recs:
        if "%R" not in e:
            continue
        doi = e["%R"][0]
        assert doi in raw_by_doi, f"Unverified DOI: {doi}"
        src = raw_by_doi[doi]
        cr = src.get("crossref", {})
        pm = src.get("pubmed", {})
        # Volume check
        if cr.get("status") == 200 and cr.get("volume"):
            assert e.get("%V", [""])[0] == str(cr["volume"]), f"Volume mismatch for {doi}"
        elif pm.get("status") == 200 and pm.get("volume"):
            assert e.get("%V", [""])[0] == str(pm["volume"]), f"PubMed Volume mismatch for {doi}"
        # Issue check
        if cr.get("status") == 200 and cr.get("issue"):
            assert e.get("%N", [""])[0] == str(cr["issue"]), f"Issue mismatch for {doi}"
        elif pm.get("status") == 200 and pm.get("issue"):
            assert e.get("%N", [""])[0] == str(pm["issue"]), f"PubMed Issue mismatch for {doi}"
        # Pages check (skip placeholder 0-0 in Crossref for gcomm and bioRxiv)
        if doi == "10.48130/gcomm-0026-0015":
            assert e["%P"][0] == "e016"
        elif doi == "10.64898/2026.12.08.772407":
            assert e["%P"][0] == "2026.12.08.772407"
        else:
            expected_pg = cr.get("page") or cr.get("article_number") or pm.get("pages")
            assert e["%P"][0] == expected_pg, f"Pages mismatch for {doi}: got {e['%P'][0]} vs {expected_pg}"
        # Author count check
        if doi == "10.1093/nar/gkae1010":
            assert e["%A"] == ["UniProt Consortium,"]
        elif cr.get("status") == 200 and cr.get("authors"):
            assert len(e["%A"]) == len(cr["authors"]), f"Author count mismatch for {doi}"
        elif pm.get("status") == 200 and pm.get("authors"):
            assert len(e["%A"]) == len(pm["authors"]), f"PubMed author count mismatch for {doi}"
        doi_checked += 1
    assert doi_checked == 21, f"Expected 21 DOI checks, got {doi_checked}"
    checks.append("All 21 DOI-bearing records programmatically verified against Crossref/PubMed raw JSON")

    # 5. Corporate author trailing comma check
    all_authors = [a for e in enw_recs for a in e["%A"]]
    assert "UniProt Consortium," in all_authors
    assert "GTEx Project," in all_authors
    assert "Yu, Dalang" in all_authors
    assert not any("egps-pathway.evol.browser" in str(e) for e in enw_recs), "Old GitHub repo ref still present!"
    checks.append("Corporate author trailing commas verified; old GitHub repo ref cleanly replaced by bioRxiv 10.64898/2026.12.08.772407")

    report = {
        "status": "PASSED",
        "record_count": len(enw_recs),
        "doi_verified_count": doi_checked,
        "enw_path": str(ENW_PATH),
        "ris_path": str(RIS_PATH),
        "checks": checks,
    }
    LOG_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL VALIDATION GATES PASSED!")
    for c in checks:
        print("  [OK]", c)


if __name__ == "__main__":
    main()
