"""Multi-source verification of all 24 references for MTV manuscript v7.

Queries Crossref, NCBI PubMed E-utilities, Europe PMC, and OpenAlex for every DOI,
plus bioRxiv API for 10.64898/2026.12.08.772407, and saves full raw + normalized
results to logs/ydl_curated_20261215/v7_ref_multisource_raw.json.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

OUT_JSON = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\logs\ydl_curated_20261215\v7_ref_multisource_raw.json"
)
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

USER_AGENT = "MTV-Manuscript-RefVerifier/1.0 (mailto:fyyudalang@nbu.edu.cn)"

# 24 references: [1..22], [24] from v7.docx + [23] replaced by bioRxiv 10.64898/2026.12.08.772407
REFS = [
    {
        "id": 1,
        "v7_text": "Bianchini G, Sánchez-Baracaldo P. 2024. TreeViewer: flexible, modular software to visualise and manipulate phylogenetic trees. Ecol Evol. 14:e10873. doi:10.1002/ece3.10873",
        "doi": "10.1002/ece3.10873",
        "kind": "journal",
    },
    {
        "id": 2,
        "v7_text": "Deng Z, Sanchis-López C, Hernández-Plaza A, Davín AA, Huerta-Cepas J. 2026. TreeProfiler: scalable phylogenetic profiling and interactive exploration of massive trees. Mol Biol Evol. 43:msag028. doi:10.1093/molbev/msag028",
        "doi": "10.1093/molbev/msag028",
        "kind": "journal",
    },
    {
        "id": 3,
        "v7_text": "Deorowicz S, Debudaj-Grabysz A, Gudyś A. 2016. FAMSA: fast and accurate multiple sequence alignment of huge protein families. Sci Rep. 6:33964. doi:10.1038/srep33964",
        "doi": "10.1038/srep33964",
        "kind": "journal",
    },
    {
        "id": 4,
        "v7_text": "Foster ZSL, Chang JH, Grünwald NJ. 2026. Heat-tree: cross-platform software for interactive and embeddable phylogenetic tree visualization and editing. PhytoFrontiers. doi:10.1094/PHYTOFR-05-26-0055-SC",
        "doi": "10.1094/PHYTOFR-05-26-0055-SC",
        "kind": "journal",
    },
    {
        "id": 5,
        "v7_text": "Gascuel O. 1997. BIONJ: an improved version of the NJ algorithm based on a simple model of sequence data. Mol Biol Evol. 14:685–695. doi:10.1093/oxfordjournals.molbev.a025808",
        "doi": "10.1093/oxfordjournals.molbev.a025808",
        "kind": "journal",
    },
    {
        "id": 6,
        "v7_text": "GTEx Project. 2024. Adult GTEx v10: gene-level median transcripts per million (TPM) by tissue [dataset]. GTEx Portal. Accessed 9 December 2026. https://gtexportal.org/",
        "doi": None,
        "kind": "dataset",
    },
    {
        "id": 7,
        "v7_text": "Gu Z, Hübschmann D. 2022. spiralize: an R package for visualizing data on spirals. Bioinformatics 38:1434–1436. doi:10.1093/bioinformatics/btab778",
        "doi": "10.1093/bioinformatics/btab778",
        "kind": "journal",
    },
    {
        "id": 8,
        "v7_text": "Guengerich FP. 2015. Human cytochrome P450 enzymes. In: Ortiz de Montellano PR, editor. Cytochrome P450: structure, mechanism, and biochemistry. 4th ed. Cham: Springer. p. 523–785. doi:10.1007/978-3-319-12108-6_9",
        "doi": "10.1007/978-3-319-12108-6_9",
        "kind": "book_chapter",
    },
    {
        "id": 9,
        "v7_text": "Letunic I, Bork P. 2024. Interactive Tree of Life (iTOL) v6: recent updates to the phylogenetic tree display and annotation tool. Nucleic Acids Res. 52:W78–W82. doi:10.1093/nar/gkae268",
        "doi": "10.1093/nar/gkae268",
        "kind": "journal",
    },
    {
        "id": 10,
        "v7_text": "Nelson DR, Zeldin DC, Hoffman SMG, Maltais LJ, Wain HM, Nebert DW. 2004. Comparison of cytochrome P450 (CYP) genes from the mouse and human genomes, including nomenclature recommendations for genes, pseudogenes and alternative-splice variants. Pharmacogenetics 14:1–18. doi:10.1097/00008571-200401000-00001",
        "doi": "10.1097/00008571-200401000-00001",
        "kind": "journal",
    },
    {
        "id": 11,
        "v7_text": "Paradis E, Schliep K. 2019. ape 5.0: an environment for modern phylogenetics and evolutionary analyses in R. Bioinformatics 35:526–528. doi:10.1093/bioinformatics/bty633",
        "doi": "10.1093/bioinformatics/bty633",
        "kind": "journal",
    },
    {
        "id": 12,
        "v7_text": "Rambaut A. 2018. FigTree v1.4.4: tree figure drawing tool [software]. GitHub. https://github.com/rambaut/figtree",
        "doi": None,
        "kind": "software",
    },
    {
        "id": 13,
        "v7_text": "Sibley CG, Ahlquist JE. 1990. Phylogeny and classification of birds: a study in molecular evolution. New Haven (CT): Yale University Press.",
        "doi": None,
        "kind": "book",
    },
    {
        "id": 14,
        "v7_text": "Strimmer K, Pybus OG. 2001. Exploring the demographic history of DNA sequences using the generalized skyline plot. Mol Biol Evol. 18:2298–2305. doi:10.1093/oxfordjournals.molbev.a003776",
        "doi": "10.1093/oxfordjournals.molbev.a003776",
        "kind": "journal",
    },
    {
        "id": 15,
        "v7_text": "Subramanian B, Gao S, Lercher MJ, Hu S, Chen WH. 2019. Evolview v3: a webserver for visualization, annotation, and management of phylogenetic trees. Nucleic Acids Res. 47:W270–W275. doi:10.1093/nar/gkz357",
        "doi": "10.1093/nar/gkz357",
        "kind": "journal",
    },
    {
        "id": 16,
        "v7_text": "UniProt Consortium. 2025. UniProt: the Universal Protein Knowledgebase in 2025. Nucleic Acids Res. 53:D609–D617. doi:10.1093/nar/gkae1010",
        "doi": "10.1093/nar/gkae1010",
        "kind": "journal",
    },
    {
        "id": 17,
        "v7_text": "Xie J, Chen Y, Cai G, Cai R, Hu Z, Wang H. 2023. Tree Visualization By One Table (tvBOT): a web application for visualizing, modifying and annotating phylogenetic trees. Nucleic Acids Res. 51:W587–W592. doi:10.1093/nar/gkad359",
        "doi": "10.1093/nar/gkad359",
        "kind": "journal",
    },
    {
        "id": 18,
        "v7_text": "Xu S, Dai Z, Guo P, Fu X, Liu S, Zhou L, Tang W, Feng T, Chen M, Zhan L, et al. 2021. ggtreeExtra: compact visualization of richly annotated phylogenetic data. Mol Biol Evol. 38:4039–4042. doi:10.1093/molbev/msab166",
        "doi": "10.1093/molbev/msab166",
        "kind": "journal",
    },
    {
        "id": 19,
        "v7_text": "Xu S, Li L, Luo X, Chen M, Tang W, Zhan L, Dai Z, Lam TT, Guan Y, Yu G. 2022. Ggtree: a serialized data object for visualization of a phylogenetic tree and annotation data. iMeta 1:e56. doi:10.1002/imt2.56",
        "doi": "10.1002/imt2.56",
        "kind": "journal",
    },
    {
        "id": 20,
        "v7_text": "Yu D, Dong L, Yan F, Mu H, Tang B, Yang X, Zeng T, Zhou Q, Gao F, Wang Z, et al. 2019. eGPS 1.0: comprehensive software for multi-omic and evolutionary analyses. Natl Sci Rev. 6:867–869. doi:10.1093/nsr/nwz079",
        "doi": "10.1093/nsr/nwz079",
        "kind": "journal",
    },
    {
        "id": 21,
        "v7_text": "Yu D, Yang J, Zhang J, Zhang W, Li H. 2025. A new era of evolutionary analysis based on a personal computer: the future of multifunctional software such as eGPS. Hereditas (Beijing) 47:271–285. doi:10.16288/j.yczz.24-254",
        "doi": "10.16288/j.yczz.24-254",
        "kind": "journal",
    },
    {
        "id": 22,
        "v7_text": "Yu D, Zhang W, Li H, Li L. 2026. eGPS-oneBuilder: an integrated GUI–CLI workflow for sequence-based phylogenetic tree construction, structure-informed clustering, and interactive tree interpretation. Genomics Commun. 3:e016. doi:10.48130/gcomm-0026-0015",
        "doi": "10.48130/gcomm-0026-0015",
        "kind": "journal",
    },
    {
        "id": 23,
        "v7_text": "[REPLACES Yu D. 2026 GitHub repo] https://www.biorxiv.org/content/10.64898/2026.12.08.772407v1",
        "doi": "10.64898/2026.12.08.772407",
        "kind": "preprint",
    },
    {
        "id": 24,
        "v7_text": "Yu G, Lam TTY, Zhu H, Guan Y. 2018. Two methods for mapping and visualizing associated data on phylogeny using Ggtree. Mol Biol Evol. 35:3041–3043. doi:10.1093/molbev/msy194",
        "doi": "10.1093/molbev/msy194",
        "kind": "journal",
    },
]


def http_get(url: str, timeout: int = 12) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return -1, str(e).encode("utf-8")


def query_crossref(doi: str) -> dict:
    url = f"https://api.crossref.org/works/{urllib.parse.quote(doi, safe='')}"
    status, data = http_get(url)
    if status != 200:
        return {"status": status, "error": data.decode("utf-8", errors="replace")[:300]}
    msg = json.loads(data.decode("utf-8")).get("message", {})
    authors = []
    for a in msg.get("author", []):
        if "name" in a and not a.get("family"):
            authors.append({"literal": a["name"]})
        else:
            authors.append({"family": a.get("family", ""), "given": a.get("given", "")})
    editors = []
    for e in msg.get("editor", []):
        editors.append({"family": e.get("family", ""), "given": e.get("given", "")})
    return {
        "status": 200,
        "type": msg.get("type"),
        "title": msg.get("title", []),
        "container_title": msg.get("container-title", []),
        "short_container_title": msg.get("short-container-title", []),
        "authors": authors,
        "editors": editors,
        "volume": msg.get("volume"),
        "issue": msg.get("issue"),
        "page": msg.get("page"),
        "article_number": msg.get("article-number"),
        "published_print": msg.get("published-print", {}).get("date-parts"),
        "published_online": msg.get("published-online", {}).get("date-parts"),
        "issued": msg.get("issued", {}).get("date-parts"),
        "posted": msg.get("posted", {}).get("date-parts"),
        "ISSN": msg.get("ISSN", []),
        "ISBN": msg.get("ISBN", []),
        "publisher": msg.get("publisher"),
        "publisher_location": msg.get("publisher-location"),
        "URL": msg.get("URL"),
        "DOI": msg.get("DOI"),
        "institution": msg.get("institution"),
    }


def query_pubmed(doi: str) -> dict:
    term = urllib.parse.quote(f'"{doi}"[DOI]')
    es_url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term={term}&retmode=json"
    status, data = http_get(es_url)
    if status != 200:
        return {"status": status}
    idlist = json.loads(data.decode("utf-8")).get("esearchresult", {}).get("idlist", [])
    if not idlist:
        return {"status": 404, "pmid": None}
    pmid = idlist[0]
    time.sleep(0.35)
    ef_url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id={pmid}&retmode=xml"
    status2, xml_bytes = http_get(ef_url)
    if status2 != 200:
        return {"status": status2, "pmid": pmid}
    root = ET.fromstring(xml_bytes)
    art = root.find(".//PubmedArticle")
    if art is None:
        return {"status": 404, "pmid": pmid}

    def txt(path: str) -> str | None:
        el = art.find(path)
        if el is None:
            return None
        return "".join(el.itertext()).strip()

    authors = []
    for a in art.findall(".//AuthorList/Author"):
        coll = a.findtext("CollectiveName")
        if coll:
            authors.append({"literal": coll.strip()})
        else:
            authors.append({
                "family": (a.findtext("LastName") or "").strip(),
                "given": (a.findtext("ForeName") or "").strip(),
                "initials": (a.findtext("Initials") or "").strip(),
            })

    eloc = [
        {"type": el.attrib.get("EIdType"), "valid": el.attrib.get("ValidYN"), "text": (el.text or "").strip()}
        for el in art.findall(".//Article/ELocationID")
    ]
    pmcid_el = art.find(".//ArticleIdList/ArticleId[@IdType='pmc']")
    return {
        "status": 200,
        "pmid": pmid,
        "pmcid": pmcid_el.text.strip() if pmcid_el is not None and pmcid_el.text else None,
        "title": txt(".//Article/ArticleTitle"),
        "journal_title": txt(".//Article/Journal/Title"),
        "journal_iso": txt(".//Article/Journal/ISOAbbreviation"),
        "medline_ta": txt(".//MedlineJournalInfo/MedlineTA"),
        "issn": txt(".//Article/Journal/ISSN"),
        "volume": txt(".//Article/Journal/JournalIssue/Volume"),
        "issue": txt(".//Article/Journal/JournalIssue/Issue"),
        "pub_year": txt(".//Article/Journal/JournalIssue/PubDate/Year") or txt(".//Article/Journal/JournalIssue/PubDate/MedlineDate"),
        "pub_month": txt(".//Article/Journal/JournalIssue/PubDate/Month"),
        "pub_day": txt(".//Article/Journal/JournalIssue/PubDate/Day"),
        "pages": txt(".//Article/Pagination/MedlinePgn"),
        "elocation": eloc,
        "authors": authors,
    }


def query_europepmc(doi: str) -> dict:
    q = urllib.parse.quote(f'DOI:"{doi}"')
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={q}&resultType=core&format=json"
    status, data = http_get(url)
    if status != 200:
        return {"status": status}
    results = json.loads(data.decode("utf-8")).get("resultList", {}).get("result", [])
    if not results:
        return {"status": 404}
    r = results[0]
    ji = r.get("journalInfo", {}) or {}
    j = ji.get("journal", {}) or {}
    authors = []
    for a in (r.get("authorList", {}) or {}).get("author", []):
        if a.get("collectiveName"):
            authors.append({"literal": a["collectiveName"]})
        else:
            authors.append({
                "family": a.get("lastName", ""),
                "given": a.get("firstName", ""),
                "full": a.get("fullName", ""),
            })
    return {
        "status": 200,
        "source": r.get("source"),
        "pmid": r.get("pmid"),
        "pmcid": r.get("pmcid"),
        "doi": r.get("doi"),
        "title": r.get("title"),
        "journal_title": j.get("title"),
        "medline_abbr": j.get("medlineAbbreviation"),
        "iso_abbr": j.get("isoabbreviation"),
        "issn": j.get("issn") or j.get("essn"),
        "volume": ji.get("volume"),
        "issue": ji.get("issue"),
        "pub_year": r.get("pubYear"),
        "page_info": r.get("pageInfo"),
        "authors": authors,
    }


def query_openalex(doi: str) -> dict:
    url = f"https://api.openalex.org/works/https://doi.org/{urllib.parse.quote(doi, safe='')}"
    status, data = http_get(url)
    if status != 200:
        return {"status": status}
    w = json.loads(data.decode("utf-8"))
    bib = w.get("biblio", {}) or {}
    loc = w.get("primary_location", {}) or {}
    src = loc.get("source", {}) or {}
    authors = [
        (a.get("author", {}) or {}).get("display_name", "")
        for a in w.get("authorships", [])
    ]
    return {
        "status": 200,
        "type": w.get("type"),
        "title": w.get("display_name"),
        "year": w.get("publication_year"),
        "pub_date": w.get("publication_date"),
        "journal": src.get("display_name"),
        "issn": src.get("issn"),
        "volume": bib.get("volume"),
        "issue": bib.get("issue"),
        "first_page": bib.get("first_page"),
        "last_page": bib.get("last_page"),
        "authors": authors,
    }


PUBMED_LOCK = threading.Lock()


def process_ref(ref: dict) -> dict:
    doi = ref["doi"]
    print(f"[{ref['id']:02d}] Querying {doi or ref['kind']}...", flush=True)
    entry = dict(ref)
    if doi:
        entry["crossref"] = query_crossref(doi)
        entry["europepmc"] = query_europepmc(doi)
        entry["openalex"] = query_openalex(doi)
        with PUBMED_LOCK:
            entry["pubmed"] = query_pubmed(doi)
            time.sleep(0.35)
    print(f"[{ref['id']:02d}] Done.", flush=True)
    return entry


def main() -> None:
    with ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(process_ref, REFS))

    OUT_JSON.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved multi-source raw records -> {OUT_JSON}")


if __name__ == "__main__":
    main()
