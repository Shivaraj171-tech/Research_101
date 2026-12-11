#!/usr/bin/env python3
"""Pull the papers' own result figures out of their PDFs, for the explainer page and videos.

  python3 scripts/extract_figures.py --pdfs <folder or .zip>      # find, extract, pick, contact sheet
  python3 scripts/extract_figures.py --pdfs <...> --only vidp     # one paper
  python3 scripts/extract_figures.py --sheet-only                 # rebuild the review sheet

Steps, per paper on the explainer page (33):
 1. FIND its PDF anywhere under --pdfs: by arXiv id in the file name, else by the arXiv id or the
    title words on the first page, else by assets/figures/pdf_map.json  {"slug": "path/to.pdf"}.
 2. EXTRACT every captioned figure and table: the caption ("Fig. 3", "Figure 3", "Table 2") is
    found in the text, and the figure is the area above it (below it for tables) covered by images
    and vector drawings in the same column. Rendered at 200 dpi to assets/figures/<slug>/.
 3. PICK result figures: captions are scored for result words (success, error, comparison, vs,
    ablation, accuracy, rate, ...) and for the numbers our review quotes (e.g. "70", "14/20").
    The top two figures or tables are marked "use". Override in assets/figures/selection.json:
    {"slug": [3, "table 2"]}  (a number means that Figure).
 4. SHEET: assets/figures/review.html shows every extracted figure with its score and the pick,
    so a person can check before the videos are re-rendered.
Then: python3 scripts/build_explainer_page.py && node scripts/record_videos.js ... (see figures_pipeline.sh).

The PNGs are figures from copyrighted papers; they stay in this private repo for personal study.
"""
import argparse, glob, json, os, re, sys, tempfile, zipfile

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_reviews as P  # noqa: E402
import paper_results as PR  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "assets", "figures")
CAP = re.compile(r"^\s*(fig\.?|figure|table)\s*(\d+|[IVXL]+)\b\s*[:.|]?", re.I)
ROMAN = dict(I=1, V=5, X=10, L=50)


def num(s):
    """'4' -> 4, 'IV' -> 4 (IEEE numbers tables in Roman numerals)."""
    if s.isdigit():
        return int(s)
    v = [ROMAN[c] for c in s.upper()]
    return sum(-a if i + 1 < len(v) and a < v[i + 1] else a for i, a in enumerate(v))
RESULT_WORDS = ["result", "success", "comparison", "compare", "vs", "versus", "error", "accuracy", "rate", "ablation",
                "performance", "baseline", "trial", "iou", "dice", "f1", "collision", "violation", "coverage", "force",
                "mean", "std", "%"]
SETUP_WORDS = ["overview", "pipeline", "architecture", "framework", "setup", "illustration", "schematic", "diagram"]


def papers():
    return P.FIRST8 + P.REST


def arxiv_id(p):
    m = re.search(r"(\d{4}\.\d{4,5})", p["url"] + " " + p["cite"])
    return m.group(1) if m else None


def find_pdfs(src):
    if src.lower().endswith(".zip"):
        d = tempfile.mkdtemp(prefix="pdfzip-")
        with zipfile.ZipFile(src) as z:
            for n in z.namelist():
                if n.lower().endswith(".pdf") and ".." not in n:
                    z.extract(n, d)
        src = d
    return sorted(glob.glob(os.path.join(src, "**", "*.pdf"), recursive=True))


def match(p, pdfs, manual):
    if p["slug"] in manual:
        return os.path.join(ROOT, manual[p["slug"]])
    aid = arxiv_id(p)
    if aid:
        for f in pdfs:
            if aid in os.path.basename(f):
                return f
    words = [w.lower() for w in re.findall(r"[A-Za-z]{5,}", p["title"])][:4]
    for f in pdfs:
        try:
            first = pymupdf.open(f)[0].get_text().lower()
        except Exception:
            continue
        if (aid and aid in first) or (words and all(w in first for w in words)):
            return f
    return None


def figure_boxes(page):
    """Yield (kind, number, caption, rect) for each captioned figure/table on a page."""
    W = page.rect.width
    blocks = [b for b in page.get_text("blocks") if b[6] == 0]
    visual = [pymupdf.Rect(i["bbox"]) for i in page.get_image_info()]
    # table rules and axis lines are zero-height rects, which PyMuPDF treats as empty: give them 1 pt
    visual += [pymupdf.Rect(d["rect"]) + (-1, -1, 1, 1) for d in page.get_drawings() if d["rect"].width > 4 or d["rect"].height > 4]
    for b in blocks:
        text = b[4].strip().replace("\n", " ")
        m = CAP.match(text)
        if not m:
            continue
        kind = "table" if m.group(1).lower().startswith("tab") else "figure"
        cap = pymupdf.Rect(b[:4])
        full = cap.width > 0.55 * W
        col = pymupdf.Rect(0, 0, W, page.rect.height) if full else (pymupdf.Rect(0, 0, W / 2, page.rect.height) if cap.x0 < W / 2 else pymupdf.Rect(W / 2, 0, W, page.rect.height))
        if kind == "figure":
            cand = [r for r in visual if r.y1 <= cap.y0 + 2 and r.intersects(col) and cap.y0 - r.y1 < page.rect.height * 0.6]
        else:
            cand = [r for r in visual if r.y0 >= cap.y1 - 2 and r.intersects(col) and r.y0 - cap.y1 < page.rect.height * 0.5]
        if not cand:
            continue
        box = pymupdf.Rect(cand[0])
        for r in cand[1:]:
            box |= r
        # stop at the nearest text paragraph between the visuals and the caption (body text, not labels)
        for o in blocks:
            r = pymupdf.Rect(o[:4])
            if len(o[4]) > 200 and r.intersects(col) and kind == "figure" and box.y0 < r.y1 < cap.y0 and r.y1 - box.y0 > 0:
                box.y0 = max(box.y0, r.y1)
        box |= cap
        box = (box + (-4, -4, 4, 4)) & page.rect  # small margin; may cross the gutter by 4 pt
        box &= col + (-4, 0, 4, 0)
        if box.height < 40 or box.width < 80:
            continue
        yield kind, num(m.group(2)), text, box


def score(caption, p):
    c = caption.lower()
    s = sum(1 for w in RESULT_WORDS if w in c) - 2 * sum(1 for w in SETUP_WORDS if w in c)
    r = PR.RESULTS.get(p["slug"])
    if r:
        for _, v, _ in r["bars"]:
            if re.search(r"(?<![\d.])" + re.escape(str(v).rstrip("0").rstrip(".")) + r"(?![\d])", c):
                s += 3
    return s


def extract(p, pdf):
    d = os.path.join(OUT, p["slug"])
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(os.path.join(d, "*.png")):
        os.remove(f)
    doc = pymupdf.open(pdf)
    items = []
    for pno, page in enumerate(doc):
        for kind, num, cap, box in figure_boxes(page):
            name = f"{kind}_{num}_p{pno + 1}.png"
            page.get_pixmap(clip=box, dpi=200).save(os.path.join(d, name))
            items.append(dict(file=f"assets/figures/{p['slug']}/{name}", kind=kind, num=num, page=pno + 1,
                              caption=cap[:400], score=score(cap, p) + (1 if pno + 1 > len(doc) / 3 else 0)))
    seen, uniq = set(), []
    for it in items:  # a caption can be found twice; keep the first
        k = (it["kind"], it["num"])
        if k not in seen:
            seen.add(k)
            uniq.append(it)
    return uniq


def pick(slug, items, sel):
    """Mark the items shown in the video. selection.json entries: 4 = Figure 4, "table 2" = Table 2."""
    want = sel.get(slug)
    for it in items:
        it["use"] = False
    if want:
        keys = {("figure", w) if isinstance(w, int) else (w.split()[0].lower(), int(w.split()[1])) for w in want}
        for it in items:
            it["use"] = (it["kind"], it["num"]) in keys
    else:  # results are often in tables; a figure wins a tie
        ranked = sorted(items, key=lambda i: (-i["score"], i["kind"] != "figure"))
        good = [i for i in ranked if i["score"] > 0][:2] or [i for i in ranked if i["kind"] == "figure"][:1]
        for it in good:  # never pad with a setup figure that scored <= 0, unless it is all there is
            it["use"] = True
    return items


def sheet(index):
    rows = []
    for slug, v in index.items():
        rows.append(f"<h2>{v['title']} <small>({slug})</small></h2><p>{v.get('pdf') or '<b>No PDF matched</b>'}</p><div class=g>")
        for it in v.get("figures", []):
            rows.append(f"<figure class='{'use' if it['use'] else ''}'><img src='../../{it['file']}'><figcaption><b>{it['kind']} {it['num']}</b>, p.{it['page']}, score {it['score']}{' · USED' if it['use'] else ''}<br>{it['caption'][:220]}</figcaption></figure>")
        rows.append("</div>")
    html = ("<!DOCTYPE html><meta charset=utf-8><title>Figure picks</title><style>body{font:14px sans-serif;margin:20px}"
            ".g{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px}figure{margin:0;border:2px solid #ddd;padding:6px}"
            "figure.use{border-color:#15803d}img{max-width:100%}</style><h1>Extracted figures: check the green picks</h1>"
            "<p>Override picks in assets/figures/selection.json, e.g. {\"vidp\": [4, \"table 2\"]}, then rerun with --sheet-only.</p>" + "".join(rows))
    open(os.path.join(OUT, "review.html"), "w").write(html)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdfs", help="folder (searched recursively) or .zip with the PDFs")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--sheet-only", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    ipath = os.path.join(OUT, "index.json")
    index = json.load(open(ipath)) if os.path.exists(ipath) else {}
    sel = json.load(open(os.path.join(OUT, "selection.json"))) if os.path.exists(os.path.join(OUT, "selection.json")) else {}
    manual = json.load(open(os.path.join(OUT, "pdf_map.json"))) if os.path.exists(os.path.join(OUT, "pdf_map.json")) else {}
    if not a.sheet_only:
        if not a.pdfs:
            ap.error("give --pdfs <folder or .zip>, or --sheet-only")
        pdfs = find_pdfs(a.pdfs)
        print(len(pdfs), "PDFs found")
        for p in papers():
            if a.only and p["slug"] not in a.only:
                continue
            f = match(p, pdfs, manual)
            if not f:
                print("NO PDF  ", p["slug"])
                index[p["slug"]] = dict(title=p["title"], pdf=None, figures=[])
                continue
            items = extract(p, f)
            index[p["slug"]] = dict(title=p["title"], pdf=os.path.basename(f), figures=items)
            print(f"{len(items):3d} figs ", p["slug"], "<-", os.path.basename(f))
    for slug, v in index.items():
        pick(slug, v.get("figures", []), sel)
    json.dump(index, open(ipath, "w"), indent=1)
    sheet(index)
    used = sum(1 for v in index.values() if any(i["use"] for i in v.get("figures", [])))
    print(f"{used}/{len(index)} papers have a picked figure. Review: assets/figures/review.html")


if __name__ == "__main__":
    main()
