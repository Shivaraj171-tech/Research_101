#!/usr/bin/env python3
"""Pull the papers' own result figures out of their PDFs, for the explainer page and videos.

  python3 scripts/extract_figures.py --pdfs <folder or .zip>      # find, extract, check, pick, sheets
  python3 scripts/extract_figures.py --pdfs <...> --only vidp     # one paper
  python3 scripts/extract_figures.py --repick                     # after editing vision.json / selection.json

Per paper on the explainer page (33):
 1. FIND its PDF under --pdfs: arXiv id in the file name, else arXiv id or title words on page 1,
    else assets/figures/pdf_map.json {"slug": "path/to.pdf"}.
 2. CANDIDATES from up to three independent extractors, merged when they overlap (IoU > 0.5):
      caption  "Fig. 3"/"Figure 3"/"TABLE II" captions + the images and vector drawings above them
               (below, for tables) in the same column; a short centred caption under a full-width
               figure is treated as full width.
      image    every embedded raster image covering > 4% of the page, with the nearest caption.
      layout   boxes from a layout-detection model (Docling), if scripts/layout_detect.py was run
               and wrote assets/figures/layout/<slug>.json. Runs on a computer with model access.
    Agreement between extractors is recorded; it raises confidence.
 3. QUALITY flags, computed from the PDF: tiny, blank, text-only, edge-cuts-text, no-caption.
 4. SHEETS: assets/figures/sheets/<slug>.png tiles every candidate with its id and our review's
    numbers, for the vision check: a vision model (Claude) looks at each sheet and records, per id,
    in assets/figures/vision.json:
        {"vidp": {"f4": {"verdict": "result", "complete": true, "numbers": "match", "note": "..."}}}
    verdict: result | setup | qualitative | bad-crop | not-a-figure
    numbers: match | differ | none   (do the plotted/tabled numbers agree with our review's?)
    See assets/figures/VISION_CHECK.md for the exact checklist.
 5. PICK up to two per paper. Order of authority: selection.json (a person) > vision.json (a model
    that looked) > heuristic score (caption words, our numbers in the caption, agreement, flags).
    selection.json: {"vidp": [4, "table 2", {"page": 6, "box": [x0, y0, x1, y1], "label": "Figure 5"}]}
    A box is in PDF points, top-left origin, and is cropped as given (for a figure every extractor missed).
 6. review.html shows everything with flags, sources, verdicts and the picks.

The PNGs are figures from copyrighted papers; they stay in this private repo for personal study.
"""
import argparse, glob, json, os, re, sys, tempfile, zipfile

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_reviews as P  # noqa: E402
import paper_results as PR  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "assets", "figures")
DPI = 200
CAP = re.compile(r"^\s*(fig\.?|figure|table)\s*(\d+|[IVXL]+)\b\s*[:.|]?", re.I)
ROMAN = dict(I=1, V=5, X=10, L=50)
RESULT_WORDS = ["result", "success", "comparison", "compare", " vs", "versus", "error", "accuracy", "rate", "ablation",
                "performance", "baseline", "trial", "iou", "dice", "f1", "collision", "violation", "coverage",
                "mean", "std", "%", "quantitative", "evaluation"]
SETUP_WORDS = ["overview", "pipeline", "architecture", "framework", "setup", "illustration", "schematic", "diagram",
               "hardware", "platform"]
SOURCE_RANK = {"manual": 0, "layout": 1, "caption": 2, "image": 3}
FLAG_COST = {"tiny": 4, "blank": 6, "text-only": 4, "edge-cuts-text": 2, "no-caption": 1}
VERDICT_RANK = {"result": 0, "qualitative": 1, "setup": 3, "bad-crop": 9, "not-a-figure": 9}


def num(s):
    """'4' -> 4, 'IV' -> 4 (IEEE numbers tables in Roman numerals)."""
    if s.isdigit():
        return int(s)
    v = [ROMAN[c] for c in s.upper()]
    return sum(-a if i + 1 < len(v) and a < v[i + 1] else a for i, a in enumerate(v))


def papers():
    return P.FIRST8 + P.REST


def arxiv_id(p):
    m = re.search(r"(\d{4}\.\d{4,5})", p["url"] + " " + p["cite"])
    return m.group(1) if m else None


def load(name, default):
    f = os.path.join(OUT, name)
    return json.load(open(f)) if os.path.exists(f) else default


# ---------------------------------------------------------------- 1. find the PDF
def find_pdfs(src):
    if src.lower().endswith(".zip"):
        d = tempfile.mkdtemp(prefix="pdfzip-")
        with zipfile.ZipFile(src) as z:
            for n in z.namelist():
                if n.lower().endswith(".pdf") and ".." not in n and not n.startswith("/"):
                    z.extract(n, d)
        src = d
    return sorted(glob.glob(os.path.join(src, "**", "*.pdf"), recursive=True))


def match(p, pdfs, manual, first_pages):
    if p["slug"] in manual:
        return os.path.join(ROOT, manual[p["slug"]])
    aid = arxiv_id(p)
    if aid:
        for f in pdfs:
            if aid in os.path.basename(f):
                return f
    words = [w.lower() for w in re.findall(r"[A-Za-z]{5,}", p["title"])][:4]
    for f in pdfs:
        first = first_pages.get(f, "")
        if (aid and aid in first) or (words and all(w in first for w in words)):
            return f
    return None


# ---------------------------------------------------------------- 2. candidates
def _col(page, cap):
    W, H = page.rect.width, page.rect.height
    if cap.width > 0.55 * W or abs((cap.x0 + cap.x1) / 2 - W / 2) < 0.06 * W:  # wide, or centred on the page
        return pymupdf.Rect(0, 0, W, H)
    return pymupdf.Rect(0, 0, W / 2, H) if cap.x0 < W / 2 else pymupdf.Rect(W / 2, 0, W, H)


def _visuals(page):
    vis = [pymupdf.Rect(i["bbox"]) for i in page.get_image_info()]
    # table rules and axis lines are zero-height rects, which PyMuPDF treats as empty: give them 1 pt
    vis += [pymupdf.Rect(d["rect"]) + (-1, -1, 1, 1) for d in page.get_drawings() if d["rect"].width > 4 or d["rect"].height > 4]
    return [r for r in vis if r.width < page.rect.width * 0.98 or r.height < page.rect.height * 0.9]  # drop page frames


def _captions(page):
    for b in page.get_text("blocks"):
        if b[6] != 0:
            continue
        text = b[4].strip().replace("\n", " ")
        m = CAP.match(text)
        # a real caption has a separator after the number ("Fig. 4:", "Figure 4.") or is an
        # upper-case "TABLE II"; "Fig. 4 shows ..." in body text is a reference, not a caption
        if m and (m.group(0).rstrip()[-1:] in ":.|" or m.group(1).isupper()):
            kind = "table" if m.group(1).lower().startswith("tab") else "figure"
            yield kind, num(m.group(2)), text, pymupdf.Rect(b[:4])


def from_captions(page, blocks, visual):
    for kind, n, text, cap in _captions(page):
        col = _col(page, cap)
        if kind == "figure":
            cand = [r for r in visual if r.y1 <= cap.y0 + 2 and r.intersects(col) and cap.y0 - r.y1 < page.rect.height * 0.6]
        else:
            cand = [r for r in visual if r.y0 >= cap.y1 - 2 and r.intersects(col) and r.y0 - cap.y1 < page.rect.height * 0.5]
        if not cand:
            continue
        # keep only the visuals connected to the caption: walk away from it, stop at a gap > 40 pt
        cand.sort(key=lambda r: -r.y1 if kind == "figure" else r.y0)
        box, edge = pymupdf.Rect(cand[0]), (cand[0].y0 if kind == "figure" else cand[0].y1)
        if (kind == "figure" and cap.y0 - cand[0].y1 > 40) or (kind == "table" and cand[0].y0 - cap.y1 > 40):
            continue
        for r in cand[1:]:
            if (kind == "figure" and r.y1 < edge - 40) or (kind == "table" and r.y0 > edge + 40):
                break
            box |= r
            edge = min(edge, r.y0) if kind == "figure" else max(edge, r.y1)
        for o in blocks:  # body text between the visuals and the caption ends the figure
            r = pymupdf.Rect(o[:4])
            if kind == "figure" and len(o[4]) > 200 and r.intersects(col) and box.y0 < r.y1 < cap.y0:
                box.y0 = r.y1
        box |= cap
        box = (box + (-4, -4, 4, 4)) & page.rect
        box &= col + (-4, 0, 4, 0)
        yield dict(kind=kind, num=n, caption=text, box=box, src="caption")


def from_images(page, captions):
    area = page.rect.width * page.rect.height
    imgs = [pymupdf.Rect(i["bbox"]) & page.rect for i in page.get_image_info()]
    imgs = [r for r in imgs if r.width * r.height > 0.04 * area]
    groups = []  # merge images that touch (multi-panel figures)
    for r in imgs:
        for g in groups:
            if (g + (-12, -12, 12, 12)).intersects(r):
                g |= r
                break
        else:
            groups.append(pymupdf.Rect(r))
    for g in groups:
        below = [c for c in captions if c[0] == "figure" and c[3].y0 >= g.y1 - 4 and c[3].y0 - g.y1 < 60
                 and min(c[3].x1, g.x1) - max(c[3].x0, g.x0) > 0]
        if below:
            kind, n, text, cap = min(below, key=lambda c: c[3].y0)
            yield dict(kind=kind, num=n, caption=text, box=((g | cap) + (-4, -4, 4, 4)) & page.rect, src="image")
        else:
            yield dict(kind="figure", num=None, caption="", box=(g + (-4, -4, 4, 4)) & page.rect, src="image")


def from_layout(slug, doc):
    f = os.path.join(OUT, "layout", slug + ".json")
    if not os.path.exists(f):
        return []
    out = []
    for it in json.load(open(f)):
        page = doc[it["page"] - 1]
        box = pymupdf.Rect(it["box"]) & page.rect
        cap = it.get("caption", "")
        m = CAP.match(cap)
        n = num(m.group(2)) if m else None
        # the model's box excludes the caption: add the PDF caption just below (figure) or above (table)
        near = [c for c in _captions(page) if c[0] == it["kind"] and min(abs(c[3].y0 - box.y1), abs(box.y0 - c[3].y1)) < 30
                and min(c[3].x1, box.x1) - max(c[3].x0, box.x0) > 0]
        if near:
            box |= near[0][3]
            if n is None:
                n, cap = near[0][1], cap or near[0][2]
        out.append(dict(kind=it["kind"], num=n, caption=cap, box=(box + (-4, -4, 4, 4)) & page.rect, src="layout", pno=it["page"] - 1))
    return out


def iou(a, b):
    i = a & b
    if i.is_empty:
        return 0.0
    ia = i.width * i.height
    return ia / (a.width * a.height + b.width * b.height - ia)


def merge(cands):
    """Same page and IoU > 0.5, or same (kind, number): one candidate. Box from the best source."""
    out = []
    for c in sorted(cands, key=lambda c: SOURCE_RANK[c["src"]]):
        for o in out:
            same_num = c["num"] is not None and (c["kind"], c["num"]) == (o["kind"], o["num"])
            if o["pno"] == c["pno"] and (iou(o["box"], c["box"]) > 0.5 or same_num):
                if c["src"] not in o["sources"]:
                    o["sources"].append(c["src"])
                if o["num"] is None and c["num"] is not None:
                    o["num"], o["caption"] = c["num"], c["caption"]
                break
            if same_num:  # same number on another page: a caption that mentions it, keep the first
                o["sources"].append(c["src"] + "?")
                break
        else:
            out.append(dict(c, sources=[c["src"]]))
    return out


# ---------------------------------------------------------------- 3. quality flags
def flags(page, box, blocks, visual, pix):
    fl = []
    if box.width < 100 or box.height < 40 or box.width * box.height < 12000:
        fl.append("tiny")
    s = pix.samples
    step = max(1, len(s) // 3 // 20000) * 3
    white = sum(1 for i in range(0, len(s) - 2, step) if s[i] > 240 and s[i + 1] > 240 and s[i + 2] > 240)
    if white / max(1, len(range(0, len(s) - 2, step))) > 0.985:
        fl.append("blank")
    inner = box + (6, 6, -6, -6)
    vis_area = sum((r & inner).width * (r & inner).height for r in visual if r.intersects(inner))
    if vis_area < 0.05 * inner.width * inner.height:
        fl.append("text-only")
    for b in blocks:
        r = pymupdf.Rect(b[:4])
        if len(b[4]) > 40 and r.intersects(box) and not (box + (-3, -3, 3, 3)).contains(r) and (r & box).height > 0.3 * r.height and (r & box).width > 0.3 * r.width:
            fl.append("edge-cuts-text")
            break
    return fl


def score(c, p):
    t = c["caption"].lower()
    s = sum(1 for w in RESULT_WORDS if w in t) - 2 * sum(1 for w in SETUP_WORDS if w in t)
    r = PR.RESULTS.get(p["slug"])
    if r:
        for _, v, _ in r["bars"]:
            if re.search(r"(?<![\d.])" + re.escape(str(v).rstrip("0").rstrip(".")) + r"(?![\d])", t):
                s += 3
    s += len({x.rstrip("?") for x in c["sources"]}) - 1  # extractors agree
    return s - sum(FLAG_COST[f] for f in c["flags"])


def cid(c, k):
    if c["num"] is not None:
        return ("t" if c["kind"] == "table" else "f") + str(c["num"])
    return f"i{c['page']}-{k}"


def extract(p, pdf, sel):
    d = os.path.join(OUT, p["slug"])
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(os.path.join(d, "*.png")):
        os.remove(f)
    doc = pymupdf.open(pdf)
    cands = []
    for pno, page in enumerate(doc):
        blocks = [b for b in page.get_text("blocks") if b[6] == 0]
        visual = _visuals(page)
        caps = list(_captions(page))
        for c in list(from_captions(page, blocks, visual)) + list(from_images(page, caps)):
            cands.append(dict(c, pno=pno))
    cands += from_layout(p["slug"], doc)
    for k, m in enumerate(x for x in sel.get(p["slug"], []) if isinstance(x, dict)):
        lab = m.get("label", "")
        mm = CAP.match(lab)
        cands.append(dict(kind="table" if lab.lower().startswith("tab") else "figure", num=num(mm.group(2)) if mm else None,
                          caption=m.get("caption", lab), box=pymupdf.Rect(m["box"]), src="manual", pno=m["page"] - 1))
    items, k = [], 0
    for c in merge(cands):
        page = doc[c["pno"]]
        pix = page.get_pixmap(clip=c["box"], dpi=DPI)
        c["page"] = c["pno"] + 1
        c["flags"] = [] if c["src"] == "manual" else flags(page, c["box"], [b for b in page.get_text("blocks") if b[6] == 0], _visuals(page), pix)
        if c["num"] is None:
            k += 1
            if not c["caption"]:
                c["flags"].append("no-caption")
        c["id"] = cid(c, k)
        name = f"{c['id']}_p{c['page']}.png"
        pix.save(os.path.join(d, name))
        items.append(dict(id=c["id"], file=f"assets/figures/{p['slug']}/{name}", kind=c["kind"], num=c["num"], page=c["page"],
                          caption=c["caption"][:400], box=[round(v, 1) for v in c["box"]], sources=c["sources"], flags=c["flags"],
                          score=score(c, p) + (1 if c["page"] > len(doc) / 3 else 0), w=pix.width, h=pix.height))
    return items


# ---------------------------------------------------------------- 4. contact sheets for the vision check
def contact_sheet(slug, title, items):
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(os.path.join(OUT, "sheets"), exist_ok=True)
    font = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s) if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf") else ImageFont.load_default()
    TW, TH, cols = 560, 420, 3
    r = PR.RESULTS.get(slug)
    ours = "Our review's numbers: " + (", ".join(f"{b[0]} = {b[1]}" for b in r["bars"]) if r else "none (no headline numbers)")
    rows = (len(items) + cols - 1) // cols or 1
    sheet = Image.new("RGB", (cols * TW, 90 + rows * (TH + 40)), "white")
    dr = ImageDraw.Draw(sheet)
    dr.text((10, 8), f"{slug}: {title}"[:110], fill="black", font=font(22))
    dr.text((10, 44), ours[:150], fill="#1d4ed8", font=font(16))
    dr.text((10, 66), ours[150:300], fill="#1d4ed8", font=font(16))
    for i, it in enumerate(items):
        x, y = (i % cols) * TW, 90 + (i // cols) * (TH + 40)
        im = Image.open(os.path.join(ROOT, it["file"])).convert("RGB")
        im.thumbnail((TW - 16, TH - 8))
        sheet.paste(im, (x + 8, y + 36))
        dr.rectangle([x + 4, y + 32, x + TW - 4, y + TH + 32], outline="#9ca3af", width=1)
        dr.text((x + 8, y + 4), f"[{it['id']}] p{it['page']} · {'+'.join(it['sources'])}" + (f" · {','.join(it['flags'])}" if it["flags"] else ""), fill="#c0262d" if it["flags"] else "black", font=font(17))
    path = os.path.join(OUT, "sheets", slug + ".png")
    sheet.save(path)
    return path


# ---------------------------------------------------------------- 5. pick
def pick(slug, items, sel, vision):
    for it in items:
        it["use"], it["why"] = False, ""
    want = sel.get(slug)
    if want:
        keys = set()
        for w in want:
            if isinstance(w, int):
                keys.add(("figure", w))
            elif isinstance(w, str):
                keys.add((w.split()[0].lower(), int(w.split()[1])))
        for it in items:
            if (it["kind"], it["num"]) in keys or "manual" in it["sources"]:
                it["use"], it["why"] = True, "selection.json"
        return items
    v = vision.get(slug, {})
    if v:
        ok = [it for it in items if it["id"] in v and v[it["id"]].get("verdict") in ("result", "qualitative") and v[it["id"]].get("complete", True)]
        ok.sort(key=lambda it: (VERDICT_RANK[v[it["id"]]["verdict"]], v[it["id"]].get("numbers") != "match", -it["score"]))
        for it in ok[:2]:
            it["use"], it["why"] = True, "vision: " + v[it["id"]]["verdict"] + (", numbers match" if v[it["id"]].get("numbers") == "match" else "")
        return items
    ranked = sorted(items, key=lambda i: (-i["score"], i["kind"] != "figure"))
    good = [i for i in ranked if i["score"] > 0][:2] or [i for i in ranked if i["kind"] == "figure" and not i["flags"]][:1]
    for it in good:
        it["use"], it["why"] = True, "heuristic (not yet vision-checked)"
    return items


def sheet(index, vision):
    rows = []
    for slug, v in index.items():
        vs = vision.get(slug, {})
        rows.append(f"<h2>{v['title']} <small>({slug})</small></h2><p>{v.get('pdf') or '<b>No PDF matched</b>'}"
                    f"{' · vision-checked' if vs else ' · <b>not vision-checked yet</b>'}</p><div class=g>")
        for it in v.get("figures", []):
            vv = vs.get(it["id"], {})
            rows.append(f"<figure class='{'use' if it['use'] else ''}'><img src='../../{it['file']}'><figcaption><b>[{it['id']}]</b> p.{it['page']} · score {it['score']} · "
                        f"{'+'.join(it['sources'])}{' · <span class=fl>' + ', '.join(it['flags']) + '</span>' if it['flags'] else ''}"
                        f"{'<br><b>Vision:</b> ' + vv.get('verdict', '') + ', ' + ('complete' if vv.get('complete', True) else 'INCOMPLETE') + ', numbers ' + vv.get('numbers', '?') + (' · ' + vv['note'] if vv.get('note') else '') if vv else ''}"
                        f"{'<br><b>USED</b> (' + it['why'] + ')' if it['use'] else ''}<br>{it['caption'][:220]}</figcaption></figure>")
        rows.append("</div>")
    html = ("<!DOCTYPE html><meta charset=utf-8><title>Figure picks</title><style>body{font:14px sans-serif;margin:20px}"
            ".g{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px}figure{margin:0;border:2px solid #ddd;padding:6px}"
            "figure.use{border-color:#15803d;background:#f0fdf4}img{max-width:100%}.fl{color:#c0262d}</style><h1>Extracted figures: check the green picks</h1>"
            "<p>Override in assets/figures/selection.json, e.g. {\"vidp\": [4, \"table 2\"]}, or give a page and box for a missed figure; then run with --repick.</p>" + "".join(rows))
    open(os.path.join(OUT, "review.html"), "w").write(html)


VISION_CHECK = """# Vision check of the extracted figures

For each paper, open `assets/figures/sheets/<slug>.png` (every candidate, its id in brackets, and our
review's numbers in blue). Open a single crop in `assets/figures/<slug>/` when a tile is too small to read.
For every candidate id, record in `assets/figures/vision.json`:

| field | values | question |
|---|---|---|
| verdict | result, qualitative, setup, bad-crop, not-a-figure | Does it show a measured outcome (plot or table of numbers: result), example outputs without numbers (qualitative), the system or method (setup), a cut-off or mixed crop (bad-crop), or something else (not-a-figure)? |
| complete | true, false | Are all panels, axes, legend and the caption inside the crop? |
| numbers | match, differ, none | Do the values you can read agree with our review's numbers (within reading precision)? "none" if it shows none of them. |
| note | text | What it shows, in one line, and any number you read that differs from our review. |

Rules: judge only what is visible; if a value cannot be read, say so in the note rather than guessing.
A "differ" is a finding: check the paper's text and fix our review or flag the paper.
Then run `python3 scripts/extract_figures.py --repick`.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdfs", help="folder (searched recursively) or .zip with the PDFs")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--repick", "--sheet-only", action="store_true", help="re-pick from vision.json/selection.json, no extraction")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    ipath = os.path.join(OUT, "index.json")
    index, sel, vision, manual = load("index.json", {}), load("selection.json", {}), load("vision.json", {}), load("pdf_map.json", {})
    if not a.repick:
        if not a.pdfs:
            ap.error("give --pdfs <folder or .zip>, or --repick")
        pdfs = find_pdfs(a.pdfs)
        print(len(pdfs), "PDFs found")
        first = {}
        for f in pdfs:
            try:
                first[f] = pymupdf.open(f)[0].get_text().lower()
            except Exception as e:
                print("unreadable:", f, e)
        for p in papers():
            if a.only and p["slug"] not in a.only:
                continue
            f = match(p, pdfs, manual, first)
            if not f:
                print("NO PDF  ", p["slug"])
                index[p["slug"]] = dict(title=p["title"], pdf=None, figures=[])
                continue
            items = extract(p, f, sel)
            index[p["slug"]] = dict(title=p["title"], pdf=os.path.relpath(f, ROOT) if f.startswith(ROOT) else os.path.basename(f), figures=items)
            fl = sum(1 for i in items if i["flags"])
            print(f"{len(items):3d} candidates ({fl} flagged) ", p["slug"], "<-", os.path.basename(f))
    for slug, v in index.items():
        pick(slug, v.get("figures", []), sel, vision)
        if v.get("figures"):
            v["sheet"] = os.path.relpath(contact_sheet(slug, v["title"], v["figures"]), ROOT)
    json.dump(index, open(ipath, "w"), indent=1)
    open(os.path.join(OUT, "VISION_CHECK.md"), "w").write(VISION_CHECK)
    sheet(index, vision)
    used = sum(1 for v in index.values() if any(i["use"] for i in v.get("figures", [])))
    todo = [s for s, v in index.items() if v.get("figures") and s not in vision]
    for slug, v in vision.items():  # a model read numbers that disagree with our review: a finding, not a pick problem
        for k, x in v.items():
            if x.get("numbers") == "differ":
                print(f"NUMBERS DIFFER  {slug} [{k}]: {x.get('note', '')}")
    print(f"{used}/{len(index)} papers have a pick. Vision check still needed for {len(todo)}: sheets in assets/figures/sheets/")


if __name__ == "__main__":
    main()
