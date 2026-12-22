"""Analyze multi-source raw reference metadata and print field-by-field comparison."""
from __future__ import annotations

import json
from pathlib import Path

RAW = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\logs\ydl_curated_20261215\v7_ref_multisource_raw.json"
)
OUT_MD = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\logs\ydl_curated_20261215\v7_ref_multisource_summary.md"
)


def fmt_authors(alist: list, max_n: int = 30) -> str:
    if not alist:
        return "(none)"
    out = []
    for a in alist[:max_n]:
        if isinstance(a, str):
            out.append(a)
        elif "literal" in a:
            out.append(f"[CORP] {a['literal']}")
        else:
            out.append(f"{a.get('family', '')}, {a.get('given', '')}".strip(", "))
    if len(alist) > max_n:
        out.append(f"... (+{len(alist) - max_n} more)")
    return "; ".join(out)


def main() -> None:
    data = json.loads(RAW.read_text(encoding="utf-8"))
    lines = ["# Multi-Source Reference Verification Summary\n"]

    for item in data:
        rid = item["id"]
        doi = item.get("doi")
        lines.append(f"## [{rid:02d}] ({item['kind']}) DOI: `{doi}`")
        lines.append(f"- **v7.docx**: {item['v7_text']}")
        if not doi:
            lines.append("- *(No DOI; verified via authoritative web/publisher records)*\n")
            continue

        cr = item.get("crossref", {})
        pm = item.get("pubmed", {})
        ep = item.get("europepmc", {})
        oa = item.get("openalex", {})

        if cr.get("status") == 200:
            lines.append(
                f"- **Crossref**: type=`{cr.get('type')}` | authors({len(cr.get('authors', []))})={fmt_authors(cr.get('authors', []))} | "
                f"title=`{(cr.get('title') or [''])[0]}` | journal=`{(cr.get('container_title') or [''])[0]}` | "
                f"short=`{(cr.get('short_container_title') or [''])[0]}` | "
                f"vol=`{cr.get('volume')}` | iss=`{cr.get('issue')}` | page=`{cr.get('page')}` | artno=`{cr.get('article_number')}` | "
                f"print=`{cr.get('published_print')}` | online=`{cr.get('published_online')}` | issued=`{cr.get('issued')}` | posted=`{cr.get('posted')}` | "
                f"ISSN=`{cr.get('ISSN')}` | ISBN=`{cr.get('ISBN')}` | publisher=`{cr.get('publisher')}` | editors={fmt_authors(cr.get('editors', []))}"
            )
        else:
            lines.append(f"- **Crossref**: status={cr.get('status')} err={cr.get('error', '')}")

        if pm.get("status") == 200:
            lines.append(
                f"- **PubMed**: PMID=`{pm.get('pmid')}` | PMCID=`{pm.get('pmcid')}` | authors({len(pm.get('authors', []))})={fmt_authors(pm.get('authors', []))} | "
                f"title=`{pm.get('title')}` | journal=`{pm.get('journal_title')}` | MedlineTA=`{pm.get('medline_ta')}` | ISO=`{pm.get('journal_iso')}` | "
                f"year=`{pm.get('pub_year')}` {pm.get('pub_month') or ''} {pm.get('pub_day') or ''} | vol=`{pm.get('volume')}` | iss=`{pm.get('issue')}` | "
                f"pages=`{pm.get('pages')}` | eloc=`{pm.get('elocation')}` | ISSN=`{pm.get('issn')}`"
            )
        else:
            lines.append(f"- **PubMed**: status={pm.get('status')}")

        if ep.get("status") == 200:
            lines.append(
                f"- **EuropePMC**: source=`{ep.get('source')}` | PMID=`{ep.get('pmid')}` | PMCID=`{ep.get('pmcid')}` | "
                f"journal=`{ep.get('journal_title')}` | abbr=`{ep.get('medline_abbr')}` | "
                f"year=`{ep.get('pub_year')}` | vol=`{ep.get('volume')}` | iss=`{ep.get('issue')}` | pageInfo=`{ep.get('page_info')}`"
            )
        else:
            lines.append(f"- **EuropePMC**: status={ep.get('status')}")

        if oa.get("status") == 200:
            lines.append(
                f"- **OpenAlex**: type=`{oa.get('type')}` | year=`{oa.get('year')}` ({oa.get('pub_date')}) | "
                f"journal=`{oa.get('journal')}` | vol=`{oa.get('volume')}` | iss=`{oa.get('issue')}` | "
                f"pages=`{oa.get('first_page')}-{oa.get('last_page')}` | authors({len(oa.get('authors', []))})={fmt_authors(oa.get('authors', []))}"
            )
        else:
            lines.append(f"- **OpenAlex**: status={oa.get('status')}")
        lines.append("")

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote summary -> {OUT_MD}")


if __name__ == "__main__":
    main()
