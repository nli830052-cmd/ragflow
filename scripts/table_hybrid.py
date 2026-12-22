"""Method 2: table STRUCTURE from Docling (json), cell TEXT from local RapidOCR (Korean PP-OCRv5).
Usage: python -X utf8 scripts/table_hybrid.py --page 93 --docling-json data/hansu/docling_de4/p093.json --out data/hansu/hybrid
Steps: read Docling table grid + cell boxes -> estimate row/col edges (so cells Docling left out, e.g. '-' cells, still get a box)
       -> crop each cell from a 300dpi render of the original scan -> RapidOCR -> fill the Markdown table."""
import argparse, json, os, statistics, time
import cv2, fitz, numpy as np
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType

PDF = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"
ap = argparse.ArgumentParser()
ap.add_argument("--page", type=int, required=True); ap.add_argument("--docling-json", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--dpi", type=int, default=300); ap.add_argument("--nolines", action="store_true"); ap.add_argument("--mode", default="crop"); ap.add_argument("--shrink", type=float, default=1.5)
a = ap.parse_args()
SUF = ("_nl" if a.nolines else "") + ("_full" if a.mode == "full" else "")
os.makedirs(a.out, exist_ok=True)

eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE,
                       "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5})
j = json.load(open(a.docling_json, encoding="utf-8"))
tb = j["tables"][0]["data"]; R, C = tb["num_rows"], tb["num_cols"]; cells = tb["table_cells"]
# Docling cell boxes are TOPLEFT page points (page 595x842)
page = fitz.open(PDF)[a.page - 1]
sc = a.dpi / 72.0
gray = np.frombuffer((pix := page.get_pixmap(dpi=a.dpi, colorspace=fitz.csGRAY)).samples, dtype=np.uint8).reshape(pix.h, pix.w)


def remove_lines(g, minlen):
    """whiten long horizontal / vertical rules (table borders) so they are not read as characters"""
    inv = 255 - cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 31, 15)
    inv = 255 - inv  # ink = 255
    h = cv2.morphologyEx(inv, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (minlen, 1)))
    v = cv2.morphologyEx(inv, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, minlen)))
    mask = cv2.dilate(cv2.bitwise_or(h, v), np.ones((5, 5), np.uint8))
    out = g.copy(); out[mask > 0] = 255
    return out


if a.nolines: gray = remove_lines(gray, 300)


def med(v): return statistics.median(v) if v else None


# row / col edges from single-span cells
col_l = [med([c["bbox"]["l"] for c in cells if c["start_col_offset_idx"] == k and c["col_span"] == 1]) for k in range(C)]
col_r = [med([c["bbox"]["r"] for c in cells if c["end_col_offset_idx"] == k + 1 and c["col_span"] == 1]) for k in range(C)]
row_t = [med([c["bbox"]["t"] for c in cells if c["start_row_offset_idx"] == k and c["row_span"] == 1]) for k in range(R)]
row_b = [med([c["bbox"]["b"] for c in cells if c["end_row_offset_idx"] == k + 1 and c["row_span"] == 1]) for k in range(R)]
# fill missing edges by interpolation between neighbours
def fill(v):
    for i, x in enumerate(v):
        if x is None:
            lo = next((v[k] for k in range(i - 1, -1, -1) if v[k] is not None), None); hi = next((v[k] for k in range(i + 1, len(v)) if v[k] is not None), None)
            v[i] = (lo + hi) / 2 if lo is not None and hi is not None else (lo if lo is not None else hi)
    return v
col_l, col_r, row_t, row_b = map(fill, (col_l, col_r, row_t, row_b))
# cell boundaries: midpoints between neighbouring cells, so a box covers the whole cell
xs = [col_l[0] - 4] + [(col_r[k] + col_l[k + 1]) / 2 for k in range(C - 1)] + [col_r[-1] + 4]
ys = [row_t[0] - 4] + [(row_b[k] + row_t[k + 1]) / 2 for k in range(R - 1)] + [row_b[-1] + 4]


def ocr_box(x0, y0, x1, y1):
    s = a.shrink
    X0, Y0, X1, Y1 = [int(round(v * sc)) for v in (x0 + s, y0 + s, x1 - s, y1 - s)]
    crop = gray[max(0, Y0):Y1, max(0, X0):X1]
    if crop.size == 0: return ""
    pad = cv2.copyMakeBorder(crop, 30, 30, 30, 30, cv2.BORDER_CONSTANT, value=255)
    rgb = np.stack([pad] * 3, axis=-1)
    r = eng(rgb)
    txt = list(r.txts or [])
    if not txt:  # tiny cells (single '-' or '/'): recognition only, no detection
        r = eng(rgb, use_det=False, use_cls=False, use_rec=True); txt = list(r.txts or [])
    return " ".join(t.strip() for t in txt if t.strip())


if a.mode == "full":
    # one OCR pass over the whole page, then each text box is assigned to the grid cell that contains its centre
    t0 = time.perf_counter()
    res = eng(np.stack([gray] * 3, axis=-1))
    boxes = [(np.array(b).mean(axis=0) / sc, t) for b, t in zip(res.boxes, res.txts)]
    def cell_of(x, y):
        k = next((i for i in range(C) if xs[i] <= x < xs[i + 1]), None); r = next((i for i in range(R) if ys[i] <= y < ys[i + 1]), None)
        return r, k
    buckets = {}
    for (x, y), t in boxes:
        r, k = cell_of(x, y)
        if r is not None and k is not None: buckets.setdefault((r, k), []).append((y, x, t))
    grid = [[None] * C for _ in range(R)]
    for r in range(R):
        for k in range(C):
            grid[r][k] = " ".join(t for _, _, t in sorted(buckets.get((r, k), [])))
    for c in cells:                       # spanning cells: copy the text of the union region to every covered position
        if c["row_span"] > 1 or c["col_span"] > 1:
            r0, r1, c0, c1 = c["start_row_offset_idx"], c["end_row_offset_idx"], c["start_col_offset_idx"], c["end_col_offset_idx"]
            txt = " ".join(t for (x, y), t in sorted(boxes, key=lambda b: (b[0][1], b[0][0])) if xs[c0] <= x < xs[c1] and ys[r0] <= y < ys[r1])
            for r in range(r0, r1):
                for k in range(c0, c1): grid[r][k] = txt
    dt = time.perf_counter() - t0
    md = ["| " + " | ".join(g or "" for g in grid[0]) + " |", "|" + "|".join(["---"] * C) + "|"] + ["| " + " | ".join(g or "" for g in row) + " |" for row in grid[1:]]
    open(f"{a.out}/p{a.page:03d}_table{SUF}.md", "w", encoding="utf-8").write("\n".join(md))
    json.dump({"grid": grid, "sec": round(dt, 1)}, open(f"{a.out}/p{a.page:03d}_table{SUF}.json", "w"), ensure_ascii=False, indent=1)
    print("\n".join(md)); print("seconds", round(dt, 1)); raise SystemExit
grid = [[None] * C for _ in range(R)]
t0 = time.perf_counter()
done = set()
for c in sorted(cells, key=lambda c: (c["start_row_offset_idx"], c["start_col_offset_idx"])):   # spanning cells first
    if c["row_span"] > 1 or c["col_span"] > 1:
        r0, r1, c0, c1 = c["start_row_offset_idx"], c["end_row_offset_idx"], c["start_col_offset_idx"], c["end_col_offset_idx"]
        txt = ocr_box(xs[c0], ys[r0], xs[c1], ys[r1])
        for r in range(r0, r1):
            for k in range(c0, c1): grid[r][k] = txt; done.add((r, k))
for r in range(R):
    for k in range(C):
        if (r, k) not in done: grid[r][k] = ocr_box(xs[k], ys[r], xs[k + 1], ys[r + 1])
dt = time.perf_counter() - t0
md = ["| " + " | ".join(g or "" for g in grid[0]) + " |", "|" + "|".join(["---"] * C) + "|"] + ["| " + " | ".join(g or "" for g in row) + " |" for row in grid[1:]]
open(f"{a.out}/p{a.page:03d}_table{SUF}.md", "w", encoding="utf-8").write("\n".join(md))
json.dump({"grid": grid, "sec": round(dt, 1), "cells_ocr": R * C}, open(f"{a.out}/p{a.page:03d}_table{SUF}.json", "w"), ensure_ascii=False, indent=1)
print("\n".join(md)); print("seconds", round(dt, 1))
