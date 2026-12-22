"""RapidOCR (PP-OCRv5 Korean) over selected pages of a scanned PDF, with optional preprocessing.
Usage: python -X utf8 scripts/ocr_rapid.py PDF OUT_DIR --pages 30,70 [--dpi 200] [--prep none|bin]
Writes OUT_DIR/pNNN.txt (lines, reading order) and OUT_DIR/_timing.json.
prep=bin: divide by blurred background (removes show-through/shading) then Otsu threshold."""
import argparse, json, os, time
import cv2, fitz, numpy as np
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType

ap = argparse.ArgumentParser()
ap.add_argument("pdf"); ap.add_argument("out"); ap.add_argument("--pages", required=True)
ap.add_argument("--dpi", type=int, default=200); ap.add_argument("--prep", default="none")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE,
                       "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5})
doc = fitz.open(a.pdf)


def prep(g):
    if a.prep == "none": return g
    bg = cv2.medianBlur(cv2.resize(g, None, fx=0.25, fy=0.25), 21)
    bg = cv2.resize(bg, (g.shape[1], g.shape[0]))
    norm = cv2.divide(g, bg, scale=255)
    _, b = cv2.threshold(norm, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return b


timing = {}
for n in [int(x) for x in a.pages.split(",")]:
    pix = doc[n - 1].get_pixmap(dpi=a.dpi, colorspace=fitz.csGRAY)
    g = prep(np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w).copy())
    t = time.perf_counter()
    r = eng(np.stack([g] * 3, axis=-1))
    dt = time.perf_counter() - t
    lines = list(r.txts or [])
    open(f"{a.out}/p{n:03d}.txt", "w", encoding="utf-8").write("\n".join(lines))
    timing[n] = {"sec": round(dt, 1), "lines": len(lines), "chars": sum(map(len, lines))}
    print(n, timing[n], flush=True)
json.dump(timing, open(f"{a.out}/_timing.json", "w"), indent=1)
