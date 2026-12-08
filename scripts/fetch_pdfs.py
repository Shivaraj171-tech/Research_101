#!/usr/bin/env python3
"""Download the library's PDFs to YOUR machine (library/pdfs/, git-ignored).

  python3 scripts/fetch_pdfs.py                 # everything
  python3 scripts/fetch_pdfs.py --only 01 02    # folders starting with these prefixes
  python3 scripts/fetch_pdfs.py --textbooks     # free textbook PDFs only
  python3 scripts/fetch_pdfs.py --zip           # download, then pack everything into library/library-pdfs.zip

arXiv asks automated clients to go slowly, so the script waits DELAY seconds
between requests and skips files you already have. Nothing is uploaded anywhere.
Most files are free to read but not licensed for redistribution: do not commit them.
"""
import argparse
import csv
import os
import time
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "library")
OUT = os.path.join(ROOT, "pdfs")
DELAY = 4.0
UA = "Mozilla/5.0 (research-library-fetch)"


def fetch(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 10_000:
        print("have  ", os.path.relpath(path, ROOT))
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as fh:
            fh.write(r.read())
        print("saved ", os.path.relpath(path, ROOT))
    except Exception as e:  # keep going on any single failure
        print("FAILED", url, "->", e)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None, help="folder prefixes, e.g. 01 11")
    ap.add_argument("--textbooks", action="store_true", help="only the free textbook PDFs")
    ap.add_argument("--zip", action="store_true", help="also write library/library-pdfs.zip (git-ignored)")
    a = ap.parse_args()

    if not a.textbooks:
        with open(os.path.join(ROOT, "library.csv")) as fh:
            for row in csv.DictReader(fh):
                if a.only and not any(row["folder"].startswith(p) for p in a.only):
                    continue
                ident = row["identifier"]
                if ident.startswith("arXiv:"):
                    aid = ident.split(":", 1)[1]
                    if fetch(f"https://arxiv.org/pdf/{aid}", os.path.join(OUT, row["folder"], f"{aid}.pdf")):
                        time.sleep(DELAY)
    with open(os.path.join(ROOT, "textbooks.csv")) as fh:
        for row in csv.DictReader(fh):
            if row["direct_pdf"]:
                name = "".join(c if c.isalnum() else "_" for c in row["title"])[:60] + ".pdf"
                if fetch(row["direct_pdf"], os.path.join(OUT, "00-textbooks", name)):
                    time.sleep(DELAY)
    print("\nNon-arXiv papers (journals, reports, theses) are not fetched: open their links from the folder READMEs.")
    print("Murray-Li-Sastry (CC BY 4.0) has no direct PDF link: download it from its OAPEN page.")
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


if __name__ == "__main__":
    main()
