"""Heuristic table-page detector for the scanned PDF: counts long horizontal/vertical ruling lines per page (100 dpi gray).
A table page = >=3 long horizontal lines AND >=3 long vertical lines, with an intersection grid.
Usage: python -X utf8 scripts/detect_tables.py -> data/hansu/table_pages.json"""
import json
import cv2, fitz, numpy as np

from book_cfg import PDF  # 책은 BOOK 환경변수 (scripts/book_cfg.py)
doc = fitz.open(PDF)
res = {}
for i in range(len(doc)):
    pix = doc[i].get_pixmap(dpi=100, colorspace=fitz.csGRAY)
    g = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w).copy()
    bg = cv2.resize(cv2.medianBlur(cv2.resize(g, None, fx=0.25, fy=0.25), 21), (g.shape[1], g.shape[0]))
    ink = 255 - cv2.threshold(cv2.divide(g, bg, scale=255), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    L = int(pix.w * 0.18)  # a ruling line must span >=18% of the page width/height
    h = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (L, 1)))
    v = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, int(pix.h * 0.06))))
    nh = cv2.connectedComponents((cv2.dilate(h, np.ones((3, 1), np.uint8)) > 0).astype(np.uint8))[0] - 1
    nv = cv2.connectedComponents((cv2.dilate(v, np.ones((1, 3), np.uint8)) > 0).astype(np.uint8))[0] - 1
    inter = int((cv2.bitwise_and(cv2.dilate(h, np.ones((5, 5), np.uint8)), cv2.dilate(v, np.ones((5, 5), np.uint8))) > 0).sum() > 0)
    cross = cv2.connectedComponents((cv2.bitwise_and(cv2.dilate(h, np.ones((7, 7), np.uint8)), cv2.dilate(v, np.ones((7, 7), np.uint8))) > 0).astype(np.uint8))[0] - 1
    res[i + 1] = {"h": int(nh), "v": int(nv), "cross": int(cross), "table": bool(nh >= 3 and nv >= 3 and cross >= 6)}
json.dump(res, open(__import__("book_cfg").D + "/table_pages.json", "w"), indent=1)
tp = [p for p, r in res.items() if r["table"]]
print("table pages:", len(tp), tp)
for p in (26, 30, 63, 70, 93): print(p, res[p])
