#!/usr/bin/env python3
"""Third figure extractor: a layout-detection model (Docling) finds pictures and tables in each PDF.

Runs on a computer that can download model weights (they come from huggingface.co, which the cloud
sessions here cannot reach). Writes assets/figures/layout/<slug>.json, which extract_figures.py merges
with its own two extractors.

  pip install docling pymupdf            # tested against docling 2.158 / docling-core 2.110 APIs
  python3 scripts/layout_detect.py --pdfs <folder or .zip> [--only slug ...]
  python3 scripts/extract_figures.py --pdfs <same>          # then merge, check, pick

Docling API used (checked in the 2.158 source): DocumentConverter(format_options={InputFormat.PDF:
PdfFormatOption(pipeline_options=PdfPipelineOptions(...))}).convert(path).document; document.pictures /
.tables; item.prov[0].page_no and .bbox (BoundingBox l,t,r,b + coord_origin, .to_top_left_origin(h));
document.pages[n].size.height; item.caption_text(document). If a later Docling renames these, fix here.
"""
import argparse, json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_figures as E  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdfs", required=True)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption
    import pymupdf

    opts = PdfPipelineOptions()
    opts.do_ocr = False  # arXiv PDFs are born-digital
    conv = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
    pdfs = E.find_pdfs(a.pdfs)
    first = {f: pymupdf.open(f)[0].get_text().lower() for f in pdfs}
    out_dir = os.path.join(E.OUT, "layout")
    os.makedirs(out_dir, exist_ok=True)
    manual = E.load("pdf_map.json", {})
    for p in E.papers():
        if a.only and p["slug"] not in a.only:
            continue
        f = E.match(p, pdfs, manual, first)
        if not f:
            print("NO PDF  ", p["slug"])
            continue
        t0 = time.time()
        doc = conv.convert(f).document
        items = []
        for kind, coll in (("figure", doc.pictures), ("table", doc.tables)):
            for it in coll:
                if not it.prov:
                    continue
                pv = it.prov[0]
                bb = pv.bbox.to_top_left_origin(doc.pages[pv.page_no].size.height)
                items.append(dict(page=pv.page_no, kind=kind, box=[bb.l, bb.t, bb.r, bb.b], caption=it.caption_text(doc)))
        json.dump(items, open(os.path.join(out_dir, p["slug"] + ".json"), "w"), indent=1)
        print(f"{len(items):3d} boxes  {p['slug']}  ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
