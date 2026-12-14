"""Paper inbox: look up a paper from an arXiv id, DOI or link, download its PDF, search arXiv.

Network calls only (no database); server.py stores the results. Standard library only.
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

UA = {"User-Agent": "phd-tracker/2 (personal study app)"}
ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV_API = "https://export.arxiv.org/api/query"

ARXIV_RE = re.compile(r"(?:arxiv\.org/(?:abs|pdf)/|arxiv:\s*)?(\d{4}\.\d{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/\d{7})(v\d+)?",
                      re.I)
DOI_RE = re.compile(r"(10\.\d{4,9}/[^\s\"<>]+)", re.I)


def _get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (fixed https hosts / user's own link)
        return r.read()


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def _arxiv_entries(xml: bytes) -> list[dict]:
    out = []
    for e in ET.fromstring(xml).iter(f"{ATOM}entry"):
        eid = (e.findtext(f"{ATOM}id") or "").rsplit("/abs/", 1)[-1]
        if not eid or e.findtext(f"{ATOM}title") is None:
            continue
        base = re.sub(r"v\d+$", "", eid)
        out.append({
            "title": _clean(e.findtext(f"{ATOM}title")),
            "authors": ", ".join(_clean(a.findtext(f"{ATOM}name")) for a in e.findall(f"{ATOM}author")),
            "year": (e.findtext(f"{ATOM}published") or "")[:4],
            "venue": "arXiv",
            "url": f"https://arxiv.org/abs/{base}",
            "pdf_url": f"https://arxiv.org/pdf/{base}",
            "identifier": f"arXiv:{base}",
            "abstract": _clean(e.findtext(f"{ATOM}summary")),
            "published": (e.findtext(f"{ATOM}published") or "")[:10],
        })
    return out


def lookup(ref: str) -> dict:
    """Metadata for an arXiv id/link, a DOI/doi.org link, or a direct PDF link."""
    ref = ref.strip()
    if not ref:
        raise ValueError("Paste an arXiv id, a DOI or a link")
    doi = DOI_RE.search(ref)
    if doi and "arxiv" not in ref.lower():
        d = doi.group(1).rstrip(".")
        try:
            m = json.loads(_get(f"https://api.crossref.org/works/{urllib.parse.quote(d)}"))["message"]
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"Couldn't find DOI {d}: {e}") from e
        year = ""
        for k in ("published-print", "published-online", "issued", "created"):
            parts = (m.get(k) or {}).get("date-parts") or [[None]]
            if parts[0] and parts[0][0]:
                year = str(parts[0][0])
                break
        pdf_url = ""
        for link in m.get("link") or []:
            if "pdf" in (link.get("content-type") or ""):
                pdf_url = link.get("URL", "")
                break
        return {
            "title": _clean((m.get("title") or [""])[0]),
            "authors": ", ".join(_clean(f"{a.get('given', '')} {a.get('family', '')}") for a in m.get("author") or []),
            "year": year,
            "venue": _clean((m.get("container-title") or [""])[0]),
            "url": f"https://doi.org/{d}",
            "pdf_url": pdf_url,
            "identifier": f"doi:{d}",
            "abstract": _clean(re.sub(r"<[^>]+>", " ", m.get("abstract") or "")),
        }
    ax = ARXIV_RE.search(ref)
    if ax and ("arxiv" in ref.lower() or re.fullmatch(r"\d{4}\.\d{4,5}(v\d+)?", ref)):
        entries = _arxiv_entries(_get(f"{ARXIV_API}?id_list={ax.group(1)}"))
        if not entries:
            raise ValueError(f"arXiv has no paper {ax.group(1)}")
        return entries[0]
    if ref.lower().startswith(("http://", "https://")):
        name = urllib.parse.unquote(urllib.parse.urlparse(ref).path.rsplit("/", 1)[-1])
        name = re.sub(r"\.pdf$", "", name, flags=re.I).replace("_", " ").replace("-", " ")
        return {"title": _clean(name) or "Untitled paper", "authors": "", "year": "", "venue": "",
                "url": ref, "pdf_url": ref, "identifier": "", "abstract": ""}
    raise ValueError("That doesn't look like an arXiv id, a DOI or a link")


def download_pdf(url: str, dest: Path) -> bool:
    """Save a PDF; returns False if the link didn't give a PDF."""
    if not url:
        return False
    data = _get(url, timeout=90)
    if not data.startswith(b"%PDF"):
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    tmp.write_bytes(data)
    tmp.replace(dest)
    return True


def search_arxiv(query: str, n: int = 25) -> list[dict]:
    """Newest arXiv papers matching any of the comma-separated phrases."""
    terms = [t.strip() for t in query.split(",") if t.strip()]
    if not terms:
        return []
    q = " OR ".join(f'abs:"{t}"' if " " in t else f"abs:{t}" for t in terms)
    url = f"{ARXIV_API}?" + urllib.parse.urlencode({
        "search_query": q, "sortBy": "submittedDate", "sortOrder": "descending", "max_results": n})
    return _arxiv_entries(_get(url))


def ask_arxiv(words: list[str], n: int = 5) -> list[dict]:
    """Most relevant arXiv papers containing all the words (falls back to most of them)."""
    for k in (len(words), max(2, len(words) - 2)):
        q = " AND ".join(f"all:{w}" for w in words[:k])
        url = f"{ARXIV_API}?" + urllib.parse.urlencode({"search_query": q, "sortBy": "relevance", "max_results": n})
        hits = _arxiv_entries(_get(url))
        if hits:
            return hits
    return []


def bibtex(papers: list[dict]) -> str:
    """BibTeX for papers rows (title, authors, year, venue, url, identifier)."""
    seen: dict[str, int] = {}
    out = []
    for p in papers:
        first = (p.get("authors") or "anon").split(",")[0].split(" et al")[0].strip().split(" ")[-1]
        word = next((w for w in re.findall(r"[A-Za-z]+", p.get("title") or "") if len(w) > 3), "paper")
        key = re.sub(r"[^A-Za-z0-9]", "", f"{first}{p.get('year') or ''}{word}").lower() or "paper"
        seen[key] = seen.get(key, 0) + 1
        if seen[key] > 1:
            key += chr(ord("a") + seen[key] - 1)
        ident = p.get("identifier") or ""
        authors = " and ".join(a.strip() for a in (p.get("authors") or "").replace(" et al.", ", others").split(",")
                               if a.strip())
        fields = {"title": "{" + (p.get("title") or "") + "}", "author": authors, "year": p.get("year") or ""}
        venue = p.get("venue") or ""
        kind = "misc"
        if ident.lower().startswith("arxiv:") or venue.lower() == "arxiv":
            fields["eprint"] = ident.split(":", 1)[-1] if ident else ""
            fields["archivePrefix"] = "arXiv"
        elif venue:
            kind = "article"
            fields["journal"] = venue
        if ident.lower().startswith("doi:"):
            fields["doi"] = ident[4:]
        if p.get("url"):
            fields["url"] = p["url"]
        body = ",\n".join(f"  {k} = {{{v}}}" for k, v in fields.items() if v)
        out.append(f"@{kind}{{{key},\n{body}\n}}")
    return "\n\n".join(out) + "\n"
