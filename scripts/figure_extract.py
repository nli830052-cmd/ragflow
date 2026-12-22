"""Per-figure extraction: caption + English labels, bundled as one chunk per figure.
Figure boxes come from Docling layout (data/hansu/docling_layout/pNNN.json). For each box, a zone (box + 25pt above, + CAP_BELOW pt below)
is cropped from a 300dpi gray render and read with RapidOCR (Korean PP-OCRv5). Lines whose centre is inside the box = labels;
lines below the box = caption candidates (prefer the line matching '그림 N-N').
Usage: python -X utf8 scripts/figure_extract.py --out data/hansu/figures [--pages 63,70,93]"""
import argparse, json, os, re, time
import cv2, fitz, numpy as np
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType

from book_cfg import PDF  # 책은 BOOK 환경변수 (scripts/book_cfg.py)
from book_cfg import D
CAP = re.compile(r"(그림|표)\s*\d+\s*[-−–]\s*\d+|\d+\s*[-−–]\s*\d+\s*[\]〕)]")   # tolerant: broken "[그림" prefix still matches on "N-N]"
ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--pages", default=""); ap.add_argument("--dpi", type=int, default=300)
ap.add_argument("--below", type=float, default=70)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
pic = json.load(open(f"{D}/picture_pages_auto.json"))["picture_pages"]
pages = [int(x) for x in a.pages.split(",")] if a.pages else pic
eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE,
                       "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5})
doc = fitz.open(PDF); sc = a.dpi / 72.0
allfig = {}
for n in pages:
    lay = json.load(open(f"{D}/docling_layout/p{n:03d}.json"))
    page = doc[n - 1]; H, W = page.rect.height, page.rect.width
    pix = page.get_pixmap(dpi=a.dpi, colorspace=fitz.csGRAY)
    g = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w)
    figs = []
    for k, p in enumerate(lay["pictures"]):
        b = p["bbox"]
        if not b: continue
        top, bot, l, r = H - b["t"], H - b["b"], b["l"], b["r"]       # page points, y down
        zx0, zx1 = max(0, l - 20), min(W, r + 20); zy0, zy1 = max(0, top - 25), min(H, bot + a.below)
        crop = g[int(zy0 * sc):int(zy1 * sc), int(zx0 * sc):int(zx1 * sc)]
        t0 = time.perf_counter()
        res = eng(np.stack([crop] * 3, axis=-1))
        dt = time.perf_counter() - t0
        items = []
        for bx, t in (zip(res.boxes, res.txts) if res.boxes is not None else []):   # boxes is None when nothing was detected
            cx, cy = np.array(bx).mean(axis=0); cx = zx0 + cx / sc; cy = zy0 + cy / sc
            items.append((cy, cx, t.strip()))
        inside = sorted([(cy, cx, t) for cy, cx, t in items if top <= cy <= bot and l - 3 <= cx <= r + 3])
        below = sorted([(cy, cx, t) for cy, cx, t in items if cy > bot])
        above = sorted([(cy, cx, t) for cy, cx, t in items if cy < top])
        def line_of(pool, cy0):
            """join all fragments whose centre is on the same text line as cy0 (OCR splits one caption into pieces)"""
            same = sorted([(cx, t) for cy, cx, t in pool if abs(cy - cy0) < 7])
            return " ".join(t for _, t in same)
        cands = []
        for pool in (below, above):
            for cy, cx, t in pool:
                if CAP.search(t): cands.append(("zone", line_of(items, cy))); break
        # strip passes: 600dpi bands right under the box; OCR output depends on the crop height, so read two heights and keep the best candidate
        for below_pt in (45, 85):
            pix2 = page.get_pixmap(dpi=600, colorspace=fitz.csGRAY, clip=fitz.Rect(zx0, bot - 3, zx1, min(H, bot + below_pt)))
            st = np.frombuffer(pix2.samples, dtype=np.uint8).reshape(pix2.h, pix2.w)
            r2 = eng(np.stack([st] * 3, axis=-1))
            strip = []
            if r2.boxes is not None:
                for bx2, t2 in zip(r2.boxes, r2.txts):
                    c2 = np.array(bx2).mean(axis=0)
                    strip.append((bot - 3 + c2[1] / (600 / 72.0), zx0 + c2[0] / (600 / 72.0), t2.strip()))
            for cy, cx, t in sorted(strip):
                if CAP.search(t): cands.append(("strip", line_of(strip, cy))); break
        good = [c for c in cands if re.search(r"그림|표", c[1])] or cands
        capline = max(good, key=lambda c: len(c[1]))[1] if good else None
        second = bool(capline) and not any(src == "zone" for src, _ in cands)
        figs.append({"page": n, "idx": k, "bbox_pt": [round(v, 1) for v in (l, top, r, bot)], "caption": capline, "caption_found_by_pattern": bool(capline), "caption_from_second_pass": second,
                     "below_lines": [t for _, _, t in below][:4], "labels": [t for _, _, t in inside], "ocr_sec": round(dt, 1)})
        print(n, k, "caption:", capline, "| labels", len(inside), f"{dt:.1f}s", flush=True)
    allfig[n] = figs
    json.dump(figs, open(f"{a.out}/p{n:03d}.json", "w"), ensure_ascii=False, indent=1)
json.dump(allfig, open(f"{a.out}/_all_{'subset' if a.pages else 'full'}.json", "w"), ensure_ascii=False)
