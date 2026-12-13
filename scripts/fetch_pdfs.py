#!/usr/bin/env python3
"""Download every paper in the library to YOUR machine, in one command.

  python3 scripts/fetch_pdfs.py                       # everything
  python3 scripts/fetch_pdfs.py --email you@uni.edu   # also ask Unpaywall (finds more open copies)
  python3 scripts/fetch_pdfs.py --only 01 02          # folders starting with these prefixes
  python3 scripts/fetch_pdfs.py --textbooks           # free textbook PDFs only
  python3 scripts/fetch_pdfs.py --zip                 # then pack everything into library/library-pdfs.zip
  python3 scripts/fetch_pdfs.py --dry-run             # show what it would try, download nothing

Works with plain Python 3 (no pip installs), so it runs the same on a laptop,
in Termux, or in Termux's Debian.

Where each PDF comes from, in order, using only legal open-access copies:
  1. arXiv, for rows whose identifier is arXiv:XXXX
  2. the row's own link, when it already points at a .pdf
  3. OpenAlex's open-access location for the paper's DOI
  4. Unpaywall's open-access location for the DOI (only with --email; Unpaywall asks for one)
  5. OpenAlex title search, used only when the title matches exactly
Anything still missing is listed in library/pdfs/MISSING.md with its link,
so you can get it through your university library.

Files you already have are skipped, so you can re-run it any time.
PDFs go to library/pdfs/<folder>/ (git-ignored). Most are free to read but not
licensed for redistribution: do not commit them.
"""
import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "library")
OUT = os.path.join(ROOT, "pdfs")
DELAY = 4.0  # arXiv asks automated clients to wait a few seconds between requests
UA = "research-library-fetch/2.0 (python urllib)"
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s,;|]+", re.I)


# ---------- small helpers ----------

def http_get(url, timeout=60, accept=None):
    headers = {"User-Agent": UA}
    if accept:
        headers["Accept"] = accept
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.headers.get("Content-Type", "")


def get_json(url):
    try:
        body, _ = http_get(url, timeout=30, accept="application/json")
        return json.loads(body)
    except Exception:
        return None


def have(path):
    return os.path.exists(path) and os.path.getsize(path) > 10_000


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def slug(t, n=70):
    s = re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_")
    return s[:n] or "paper"


def find_doi(row):
    """A DOI written anywhere in the row: identifier, link or venue."""
    for field in ("identifier", "url", "venue"):
        m = DOI_RE.search(row.get(field, "") or "")
        if m:
            return m.group(0).rstrip(").")
    return None


def download_pdf(url, path):
    """Save url to path only if the server really returns a PDF."""
    try:
        body, ctype = http_get(url)
    except Exception as e:
        return f"{type(e).__name__}: {e}"
    if not body.startswith(b"%PDF"):
        return f"not a PDF ({ctype or 'unknown type'})"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".part"
    with open(tmp, "wb") as fh:
        fh.write(body)
    os.replace(tmp, path)
    return None


# ---------- open-access lookups ----------

def openalex_params(extra):
    p = dict(extra)
    if os.environ.get("OPENALEX_API_KEY"):
        p["api_key"] = os.environ["OPENALEX_API_KEY"]
    return urllib.parse.urlencode(p)


def openalex_pdfs(work):
    urls = []
    if not work:
        return urls
    for loc in [work.get("best_oa_location")] + list(work.get("oa_locations") or []):
        if loc and loc.get("pdf_url"):
            urls.append(loc["pdf_url"])
    return urls


def openalex_by_doi(doi):
    q = openalex_params({})
    return openalex_pdfs(get_json(f"https://api.openalex.org/works/doi:{urllib.parse.quote(doi)}" + (f"?{q}" if q else "")))


def openalex_by_title(title):
    data = get_json("https://api.openalex.org/works?" + openalex_params({"search": title, "per-page": "5"}))
    want = norm_title(title)
    for work in (data or {}).get("results", []):
        if norm_title(work.get("title") or work.get("display_name")) == want:
            return openalex_pdfs(work)
    return []


def unpaywall(doi, email):
    data = get_json(f"https://api.unpaywall.org/v2/{urllib.parse.quote(doi)}?email={urllib.parse.quote(email)}")
    urls = []
    for loc in [(data or {}).get("best_oa_location")] + list((data or {}).get("oa_locations") or []):
        if loc and loc.get("url_for_pdf"):
            urls.append(loc["url_for_pdf"])
    return urls


# ---------- main work ----------

def candidates(row, email):
    """Yield (source, url) pairs to try, best first. Lookups happen lazily."""
    ident = row.get("identifier", "") or ""
    if ident.startswith("arXiv:"):
        yield "arXiv", f"https://arxiv.org/pdf/{ident.split(':', 1)[1]}"
    url = row.get("url", "") or ""
    m = re.search(r"arxiv\.org/(?:abs|pdf)/([\w.\-/]+?)(?:v\d+)?(?:\.pdf)?$", url)
    if m and not ident.startswith("arXiv:"):
        yield "arXiv", f"https://arxiv.org/pdf/{m.group(1)}"
    if url.lower().split("?")[0].endswith(".pdf"):
        yield "link", url
    # Open repositories whose PDF address follows from the page address.
    m = re.search(r"\b(PMC\d+)", url)
    if m:
        yield "Europe PMC", f"https://europepmc.org/backend/ptpmcrender.fcgi?accid={m.group(1)}&blobtype=pdf"
    m = re.search(r"hal[\w.\-]*\.(?:fr|science)/(hal-\d+)", url)
    if m:
        yield "HAL", f"https://hal.science/{m.group(1)}/document"
    if re.match(r"https?://www\.mdpi\.com/[\d\-]+/\d+/\d+/\d+/?$", url):
        yield "MDPI", url.rstrip("/") + "/pdf"
    doi = find_doi(row)
    if doi:
        for u in openalex_by_doi(doi):
            yield "OpenAlex", u
        if email:
            for u in unpaywall(doi, email):
                yield "Unpaywall", u
    else:
        for u in openalex_by_title(row["title"]):
            yield "OpenAlex title", u


def target_path(row):
    ident = row.get("identifier", "") or ""
    if ident.startswith("arXiv:"):  # same names as earlier versions of this script
        name = ident.split(":", 1)[1].replace("/", "_") + ".pdf"
    else:
        name = slug(row["title"]) + ".pdf"
    return os.path.join(OUT, row["folder"], name)


def fetch_row(row, email, dry):
    path = target_path(row)
    rel = os.path.relpath(path, ROOT)
    if have(path):
        print("have    ", rel)
        return "have", None
    tried, seen = [], set()
    for source, url in candidates(row, email):
        if url in seen:
            continue
        seen.add(url)
        if dry:
            print("would   ", rel, "<-", source, url)
            return "dry", None
        err = download_pdf(url, path)
        time.sleep(DELAY)
        if err is None:
            print("saved   ", rel, f"({source})")
            return "saved", None
        tried.append(f"{source}: {err}")
    reason = "; ".join(tried) if tried else "no open-access copy found"
    print("MISSING ", row["title"][:70], "-", reason[:120])
    return "missing", reason


def write_missing(missing):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "MISSING.md")
    with open(path, "w") as fh:
        fh.write("# Papers to get by hand\n\n")
        fh.write("No legal open-access PDF was found for these. Open the link, sign in through your "
                 "university library (or ask the library / the authors), and save the PDF in the folder shown.\n\n")
        fh.write("| Folder | Title | Link | Why it was missed |\n| --- | --- | --- | --- |\n")
        for row, reason in missing:
            t = row["title"].replace("|", "/")
            fh.write(f"| {row['folder']} | {t} | {row['url']} | {reason.replace('|', '/')[:160]} |\n")
    return path


def main():
    ap = argparse.ArgumentParser(description="Download all library papers (open-access copies only).")
    ap.add_argument("--only", nargs="*", default=None, help="folder prefixes, e.g. 01 11")
    ap.add_argument("--textbooks", action="store_true", help="only the free textbook PDFs")
    ap.add_argument("--email", default=os.environ.get("UNPAYWALL_EMAIL"),
                    help="your email, sent only to Unpaywall, which requires one (or set UNPAYWALL_EMAIL)")
    ap.add_argument("--dry-run", action="store_true", help="list what would be downloaded, download nothing")
    ap.add_argument("--zip", action="store_true", help="also write library/library-pdfs.zip (git-ignored)")
    a = ap.parse_args()

    counts = {"have": 0, "saved": 0, "missing": 0, "dry": 0}
    missing = []

    if not a.textbooks:
        with open(os.path.join(ROOT, "library.csv"), newline="") as fh:
            rows = list(csv.DictReader(fh))
        if a.only:
            rows = [r for r in rows if any(r["folder"].startswith(p) for p in a.only)]
        rows = [r for r in rows if "news" not in (r.get("venue") or "").lower()]  # news items have no PDF
        print(f"{len(rows)} papers to check. Already-downloaded files are skipped.\n")
        for row in rows:
            status, reason = fetch_row(row, a.email, a.dry_run)
            counts[status] += 1
            if status == "missing":
                missing.append((row, reason))

    if not a.only:
        with open(os.path.join(ROOT, "textbooks.csv"), newline="") as fh:
            for row in csv.DictReader(fh):
                if not row["direct_pdf"]:
                    continue
                path = os.path.join(OUT, "00-textbooks", slug(row["title"], 60) + ".pdf")
                if have(path):
                    print("have    ", os.path.relpath(path, ROOT)); counts["have"] += 1; continue
                if a.dry_run:
                    print("would   ", os.path.relpath(path, ROOT), "<-", row["direct_pdf"]); counts["dry"] += 1; continue
                err = download_pdf(row["direct_pdf"], path)
                time.sleep(DELAY)
                if err is None:
                    print("saved   ", os.path.relpath(path, ROOT)); counts["saved"] += 1
                else:
                    print("MISSING ", row["title"][:70], "-", err); counts["missing"] += 1
                    missing.append(({"folder": "00-textbooks", "title": row["title"], "url": row["url"]}, err))

    print(f"\nDone: {counts['saved']} downloaded, {counts['have']} already here, {counts['missing']} missing"
          + (f", {counts['dry']} would be tried" if a.dry_run else "") + ".")
    if missing and not a.dry_run:
        print("Papers to get through your library are listed in", os.path.relpath(write_missing(missing), os.path.join(ROOT, "..")))
    if not a.email and not a.dry_run and missing:
        print("Tip: re-run with --email you@uni.edu to also ask Unpaywall; it often finds more open copies.")

    if a.zip:
        import zipfile
        zpath = os.path.join(ROOT, "library-pdfs.zip")
        n = 0
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            for d, _, files in os.walk(OUT):
                for f in sorted(files):
                    if f.endswith(".pdf"):
                        z.write(os.path.join(d, f), os.path.relpath(os.path.join(d, f), OUT))
                        n += 1
        print(f"\nzipped {n} PDFs -> {os.path.relpath(zpath, os.path.join(ROOT, '..'))} ({os.path.getsize(zpath) / 1e6:.0f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
