"""Merged per-page text for the scanned PDF: body OCR lines (RapidOCR, gray 200dpi, with positions)
 - lines inside Docling figure / table boxes are dropped,
 - the structured table (Markdown, ruling-line grid + RapidOCR text) and the figure chunk (caption + labels + image link) are inserted at the box position,
 - a page marker "[문서 N쪽]" starts every page.
Usage: python -X utf8 scripts/build_merged.py [--pages 1,2,3]   -> data/hansu/merged/pNNN.txt and data/hansu/merged_all.txt (resumable)"""
import argparse, json, os, re, time
import fitz, numpy as np
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType

D = r"C:\lyn\dify-lab\data\hansu"
PDF = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"
CAP = re.compile(r"(그림|표)\s*\d+\s*[-−–]\s*\d+|\d+\s*[-−–]\s*\d+\s*[\]〕)]")
ap = argparse.ArgumentParser(); ap.add_argument("--pages", default=""); ap.add_argument("--dpi", type=int, default=200)
a = ap.parse_args()
pages = [int(x) for x in a.pages.split(",")] if a.pages else list(range(1, 107))
os.makedirs(f"{D}/offline_run/merged", exist_ok=True)
eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE,
                       "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5})
doc = fitz.open(PDF); sc = a.dpi / 72.0
figs = json.load(open(f"{D}/figures/_all_full.json", encoding="utf-8"))
chunks = {(c["pdf_page"], c["figure_idx"]): c for c in map(json.loads, open(f"{D}/figure_chunks.jsonl", encoding="utf-8"))}
tables = set(json.load(open(f"{D}/table_pages_confirmed.json"))["confirmed_table_pages"])
log = []
for n in pages:
    out = f"{D}/offline_run/merged/p{n:03d}.txt"
    if os.path.exists(out): continue
    t0 = time.perf_counter()
    page = doc[n - 1]; H = page.rect.height
    pix = page.get_pixmap(dpi=a.dpi, colorspace=fitz.csGRAY)
    g = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w)
    res = eng(np.stack([g] * 3, axis=-1))
    lines = []
    if res.boxes is not None:
        for b, t in zip(res.boxes, res.txts):
            c = np.array(b).mean(axis=0); lines.append((c[1] / sc, c[0] / sc, t.strip()))       # (y_pt, x_pt, text), y down
    boxes = []   # (kind, l, top, r, bot, block_text)
    for f in figs.get(str(n), []):
        l, top, r, bot = f["bbox_pt"]; ch = chunks.get((n, f["idx"]))
        if ch: boxes.append(("fig", l, top, r, bot, ch["text"] + "\n" + ch["image_md"]))
    if n in tables:
        tj = json.load(open(f"{D}/docling_de4/p{n:03d}.json", encoding="utf-8"))["tables"][0]["prov"][0]["bbox"]
        md = open(f"{D}/hybrid/p{n:03d}_table_lines.md", encoding="utf-8").read()
        boxes.append(("table", tj["l"], H - tj["t"], tj["r"], H - tj["b"], "[표 구조화]\n" + md))
    kept, dropped = [], 0
    for y, x, t in lines:
        inside = False
        for kind, l, top, r, bot, _ in boxes:
            if l - 3 <= x <= r + 3 and top - 3 <= y <= bot + 3: inside = True
            if kind == "fig" and l - 3 <= x <= r + 3 and bot < y <= bot + 55 and CAP.search(t): inside = True    # caption line is part of the figure chunk
        if inside: dropped += 1
        else: kept.append((y, x, t))
    items = [(y, 0, t) for y, x, t in kept] + [(top, -1, blk) for _, l, top, r, bot, blk in boxes]
    items.sort(key=lambda z: (z[0], z[1]))
    text = f"[문서 {n}쪽]\n" + "\n".join(t for _, _, t in items if t)
    open(out, "w", encoding="utf-8").write(text)
    log.append({"page": n, "lines": len(lines), "dropped": dropped, "blocks": len(boxes), "chars": len(text), "sec": round(time.perf_counter() - t0, 1)})
    print(n, log[-1], flush=True)
if not a.pages:
    allp = [open(f"{D}/offline_run/merged/p{n:03d}.txt", encoding="utf-8").read() for n in range(1, 107) if os.path.exists(f"{D}/merged/p{n:03d}.txt")]
    open(f"{D}/merged_all.txt", "w", encoding="utf-8").write("\n\n".join(allp)); print("merged_all pages", len(allp))
