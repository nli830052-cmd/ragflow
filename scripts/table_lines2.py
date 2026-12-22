"""Table grid from the RULING LINES of the scan (instead of Docling's cell boxes), text from RapidOCR (Korean PP-OCRv5).
Docling is used only for the table's bounding box. Merged cells are detected where the border between two neighbouring
grid cells has no ink.
Usage: python -X utf8 scripts/table_lines.py --page 97 --docling-json data/hansu/docling_de4/p097.json --out data/hansu/hybrid
Writes pNNN_table_lines.md / .json (+ a debug overlay pNNN_lines.png)."""
import argparse, json, os, time
import cv2, fitz, numpy as np
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType

PDF = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"
ap = argparse.ArgumentParser()
ap.add_argument("--page", type=int, required=True); ap.add_argument("--docling-json", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--dpi", type=int, default=200); ap.add_argument("--hk", type=int, default=60); ap.add_argument("--vk", type=int, default=45)
ap.add_argument("--reread-header", action="store_true"); ap.add_argument("--merge-gap", type=int, default=10); ap.add_argument("--edge-ink", type=float, default=0.5)
a = ap.parse_args()

page = fitz.open(PDF)[a.page - 1]
sc = a.dpi / 72.0
pix = page.get_pixmap(dpi=a.dpi, colorspace=fitz.csGRAY)
gray = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w).copy()
bb = json.load(open(a.docling_json, encoding="utf-8"))["tables"][0]["prov"][0]["bbox"]
Hpt = page.rect.height
m = int(5 * sc)
X0, X1 = int(bb["l"] * sc) - m, int(bb["r"] * sc) + m
Y0, Y1 = int((Hpt - bb["t"]) * sc) - m, int((Hpt - bb["b"]) * sc) + m
X0, Y0 = max(0, X0), max(0, Y0); X1, Y1 = min(pix.w, X1), min(pix.h, Y1)
crop = gray[Y0:Y1, X0:X1]

bg = cv2.resize(cv2.medianBlur(cv2.resize(crop, None, fx=0.25, fy=0.25), 21), (crop.shape[1], crop.shape[0]))
ink = 255 - cv2.threshold(cv2.divide(crop, bg, scale=255), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
hm = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (a.hk, 1)))
vm = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, a.vk)))


def centers(profile, minlen, gap):
    idx = np.where(profile >= minlen)[0]
    if len(idx) == 0: return []
    groups, cur = [], [idx[0]]
    for i in idx[1:]:
        if i - cur[-1] <= 3: cur.append(i)
        else: groups.append(cur); cur = [i]
    groups.append(cur)
    c = [int(np.mean(g)) for g in groups]
    out = [c[0]]
    for v in c[1:]:
        if v - out[-1] > gap: out.append(v)
    return out


ys = centers((hm > 0).sum(axis=1), a.hk, a.merge_gap)
xs = centers((vm > 0).sum(axis=0), a.vk, a.merge_gap)
R, C = len(ys) - 1, len(xs) - 1
if R < 1 or C < 1: raise SystemExit(f"no grid found: {len(ys)} horizontal / {len(xs)} vertical lines")

# union-find over grid cells; neighbours are merged when the shared border has (almost) no ink
parent = list(range(R * C))
def find(i):
    while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
    return i
def union(i, j): parent[find(i)] = find(j)
hd = cv2.dilate(hm, np.ones((5, 5), np.uint8)); vd = cv2.dilate(vm, np.ones((5, 5), np.uint8))
for r in range(R):
    for c in range(C):
        if c + 1 < C:   # right neighbour: vertical border at xs[c+1] between ys[r]..ys[r+1]
            seg = vd[ys[r] + 4:ys[r + 1] - 3, xs[c + 1]]
            if seg.size and (seg > 0).mean() < a.edge_ink: union(r * C + c, r * C + c + 1)
        if r + 1 < R:   # lower neighbour: horizontal border at ys[r+1] between xs[c]..xs[c+1]
            seg = hd[ys[r + 1], xs[c] + 4:xs[c + 1] - 3]
            if seg.size and (seg > 0).mean() < a.edge_ink: union(r * C + c, (r + 1) * C + c)

eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE,
                       "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5})
t0 = time.perf_counter()
res = eng(np.stack([gray] * 3, axis=-1))
dt = time.perf_counter() - t0
buckets = {}
for b, t in zip(res.boxes, res.txts):
    cx, cy = np.array(b).mean(axis=0)
    cx -= X0; cy -= Y0
    r = next((i for i in range(R) if ys[i] <= cy < ys[i + 1]), None); c = next((i for i in range(C) if xs[i] <= cx < xs[i + 1]), None)
    if r is not None and c is not None: buckets.setdefault(find(r * C + c), []).append((cy, cx, t))
grid = [[" ".join(t for _, _, t in sorted(buckets.get(find(r * C + c), []))) for c in range(C)] for r in range(R)]
roots = {find(i) for i in range(R * C)}
merged = len(roots)
empty = sum(1 for root in roots if root not in buckets)   # merged cells count once

# ---- post-processing (v2): (1) restore "-" in cells that have ink but no OCR text, (2) re-read header cells at 600 dpi
def cellbox(root):
    cells = [i for i in range(R * C) if find(i) == root]; rs = [i // C for i in cells]; cs = [i % C for i in cells]
    return xs[min(cs)], ys[min(rs)], xs[max(cs) + 1], ys[max(rs) + 1], min(rs)
dash = 0; reread = 0
hi = fitz.open(PDF)[a.page - 1].get_pixmap(dpi=600, colorspace=fitz.csGRAY)
hi = np.frombuffer(hi.samples, dtype=np.uint8).reshape(hi.h, hi.w)
k6 = 600 / a.dpi
for root in sorted(roots):
    x0, y0, x1, y1, r0 = cellbox(root)
    rr, cc = divmod(root, C)
    if root not in buckets:
        inner = ink[y0 + 6:y1 - 6, x0 + 6:x1 - 6]
        yy, xx = np.where(inner > 0)
        if os.environ.get("DBG"): print("empty cell", rr, cc, "ink", len(xx), "bw", (xx.max() - xx.min() + 1) if len(xx) else 0, "bh", (yy.max() - yy.min() + 1) if len(xx) else 0, "box", (x0, y0, x1, y1))
        if len(xx) >= 8:
            bw = xx.max() - xx.min() + 1; bh = yy.max() - yy.min() + 1
            if bw >= 8 and bw >= 3 * bh and bh <= 18:
                grid[rr][cc] = "-"; dash += 1
    elif r0 == 0 and a.reread_header:
        gx0, gy0, gx1, gy1 = int((X0 + x0) * k6), int((Y0 + y0) * k6), int((X0 + x1) * k6), int((Y0 + y1) * k6)
        sub = hi[gy0 + 12:gy1 - 12, gx0 + 12:gx1 - 12]
        if sub.size:
            sub = cv2.copyMakeBorder(sub, 30, 30, 30, 30, cv2.BORDER_CONSTANT, value=255)
            r2 = eng(np.stack([sub] * 3, axis=-1))
            if r2.boxes is not None:
                items = sorted([(np.array(b2).mean(axis=0)[1] // 40, np.array(b2).mean(axis=0)[0], t2) for b2, t2 in zip(r2.boxes, r2.txts)])
                txt = " ".join(t2 for _, _, t2 in items).strip()
                if txt and txt != grid[rr][cc]: grid[rr][cc] = txt; reread += 1
print("dash restored", dash, "header cells re-read", reread)
suf = "_lines2"
md = ["| " + " | ".join(grid[0]) + " |", "|" + "|".join(["---"] * C) + "|"] + ["| " + " | ".join(row) + " |" for row in grid[1:]]
os.makedirs(a.out, exist_ok=True)
nl = chr(10)
open(f"{a.out}/p{a.page:03d}_table{suf}.md", "w", encoding="utf-8").write(nl.join(md))
json.dump({"grid": grid, "rows": R, "cols": C, "independent_cells": merged, "empty": empty, "ocr_sec": round(dt, 1), "h_lines": len(ys), "v_lines": len(xs)},
          open(f"{a.out}/p{a.page:03d}_table{suf}.json", "w"), ensure_ascii=False, indent=1)
ov = cv2.cvtColor(crop, cv2.COLOR_GRAY2BGR)
for y in ys: cv2.line(ov, (0, y), (ov.shape[1], y), (0, 0, 255), 1)
for x in xs: cv2.line(ov, (x, 0), (x, ov.shape[0]), (255, 0, 0), 1)
cv2.imwrite(f"{a.out}/p{a.page:03d}_lines.png", cv2.resize(ov, None, fx=0.5, fy=0.5))
print(nl.join(md)); print(f"grid {R}x{C}, independent cells {merged}, empty independent cells {empty}/{merged}, lines h{len(ys)} v{len(xs)}, ocr {dt:.1f}s")
