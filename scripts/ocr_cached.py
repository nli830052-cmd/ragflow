"""OCR with the page-content cache: RapidOCR (PP-OCRv5 Korean, gray 200dpi) -> per-page JSON {page_w_pt, page_h_pt, lines:[{box, x_pt, y_pt, text, score}]} stored in the cache DB.
A page whose content was already OCR'd with the same version (in this or ANOTHER file) is skipped.
Usage: python -X utf8 scripts/ocr_cached.py PDF [--pages 1,2,3 | --range 1-20]"""
import argparse, sys, time
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
import pipeline_cache as pc

import os
STEP, VERSION = "ocr", "rapidocr-ppocrv5-ko-mobile|gray|dpi200|v1" + os.environ.get("OCR_VERSION_SUFFIX", "")
ap = argparse.ArgumentParser(); ap.add_argument("pdf"); ap.add_argument("--pages", default=""); ap.add_argument("--range", default=""); ap.add_argument("--dpi", type=int, default=200)
a = ap.parse_args()
import fitz
t0 = time.perf_counter()
doc_id, sha, new, hashes = pc.register_pdf(a.pdf)
n = len(hashes)
print(f"doc_id {doc_id} ({'new file' if new else 'file already registered'}) sha256 {sha[:12]}… pages {n}; page hashing {time.perf_counter() - t0:.0f}s", flush=True)
pages = [int(x) for x in a.pages.split(",")] if a.pages else (list(range(int(a.range.split("-")[0]), int(a.range.split("-")[1]) + 1)) if a.range else list(range(1, n + 1)))
todo = [p for p in pages if pc.get(hashes[p], STEP, VERSION) is None]
print(f"requested {len(pages)} pages: cache hits {len(pages) - len(todo)}, to process {len(todo)}" + (f" (pages {todo[:12]}{'…' if len(todo) > 12 else ''})" if todo else ""), flush=True)
if todo:
    import numpy as np
    from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType
    eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE, "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5})
    pdf = fitz.open(a.pdf); sc = a.dpi / 72.0; t_all = time.perf_counter()
    for i, p in enumerate(todo, 1):
        t1 = time.perf_counter(); pg = pdf[p - 1]
        pix = pg.get_pixmap(dpi=a.dpi, colorspace=fitz.csGRAY); g = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w)
        res = eng(np.stack([g] * 3, axis=-1)); lines = []
        if res.boxes is not None:
            for b, t, s in zip(res.boxes, res.txts, res.scores):
                c = np.array(b).mean(axis=0)
                lines.append({"box": [[round(float(x) / sc, 1), round(float(y) / sc, 1)] for x, y in b], "x_pt": round(float(c[0]) / sc, 1), "y_pt": round(float(c[1]) / sc, 1), "text": t.strip(), "score": round(float(s), 3)})
        dt = time.perf_counter() - t1
        pc.put(hashes[p], STEP, VERSION, {"page_w_pt": pg.rect.width, "page_h_pt": pg.rect.height, "lines": lines}, dt, {"dpi": a.dpi})
        print(f"page {p}: {len(lines)} lines, {dt:.1f}s  ({i}/{len(todo)})", flush=True)
    print(f"OCR done in {(time.perf_counter() - t_all) / 60:.1f} min", flush=True)
print("pages with OCR result:", sum(1 for p in range(1, n + 1) if pc.get(hashes[p], STEP, VERSION) is not None), "of", n, flush=True)
