"""Illustration images for the report (page 93 + page 26 as running examples) -> viewer/hansu_overview/*.png
Real data only: scan render, preprocessing variants, OCR boxes, Docling layout boxes, table grid, figure crop."""
import json, os, shutil
import cv2, fitz, numpy as np
from PIL import Image

PDF = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"
D = r"C:\lyn\dify-lab\data\hansu"; O = r"C:\lyn\dify-lab\viewer\hansu_overview"
os.makedirs(O, exist_ok=True)
doc = fitz.open(PDF)
W = 620   # output width of full-page images


def save(img, name, width=W):
    h, w = img.shape[:2]; s = width / w
    cv2.imwrite(f"{O}/{name}", cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA))
    print("saved", name, flush=True)


def gray(n, dpi=200):
    p = doc[n - 1].get_pixmap(dpi=dpi, colorspace=fitz.csGRAY)
    return np.frombuffer(p.samples, dtype=np.uint8).reshape(p.h, p.w)


# ---- 0. diagnosis: raw scan page 93 (+ page 26)
for n in (93, 26):
    p = doc[n - 1].get_pixmap(dpi=100); a = np.frombuffer(p.samples, dtype=np.uint8).reshape(p.h, p.w, 3)
    save(cv2.cvtColor(a, cv2.COLOR_RGB2BGR), f"s0_scan_p{n}.png")
# ---- 1. preprocessing: raw vs binarized crop of page 26 (text area)
g = gray(26, 200); h, w = g.shape; crop = g[int(h * .12):int(h * .30), int(w * .08):int(w * .92)]
binar = cv2.adaptiveThreshold(crop, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 15)
save(cv2.cvtColor(crop, cv2.COLOR_GRAY2BGR), "s1_raw_crop.png", 900); save(cv2.cvtColor(binar, cv2.COLOR_GRAY2BGR), "s1_bin_crop.png", 900)
# ---- 2. OCR boxes on page 26 and 93
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType
eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE, "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5})
for n in (26, 93):
    g = gray(n, 200); res = eng(np.stack([g] * 3, axis=-1)); img = cv2.cvtColor(g, cv2.COLOR_GRAY2BGR)
    for b in (res.boxes if res.boxes is not None else []): cv2.polylines(img, [np.array(b, dtype=np.int32)], True, (0, 0, 230), 3)
    save(img, f"s2_ocr_p{n}.png"); print(n, "boxes", 0 if res.boxes is None else len(res.boxes), flush=True)
# ---- 3. layout (Docling boxes): tables green, pictures orange, page 93
lay = json.load(open(f"{D}/docling_layout/p093.json")); pg = doc[92]; H = pg.rect.height
p = pg.get_pixmap(dpi=100); a = cv2.cvtColor(np.frombuffer(p.samples, dtype=np.uint8).reshape(p.h, p.w, 3), cv2.COLOR_RGB2BGR); s = 100 / 72
for k, col in (("tables", (0, 150, 0)), ("pictures", (0, 120, 240))):
    for t in lay.get(k, []):
        b = t.get("bbox")
        if b: cv2.rectangle(a, (int(b["l"] * s), int((H - b["t"]) * s)), (int(b["r"] * s), int((H - b["b"]) * s)), col, 4)
save(a, "s3_layout_p93.png")
shutil.copy(f"{D}/hybrid/p093_lines.png", f"{O}/s3_table_grid_p93.png")
a = Image.open(f"{O}/s3_table_grid_p93.png"); a.thumbnail((900, 900)); a.save(f"{O}/s3_table_grid_p93.png")
a = Image.open(f"{D}/figure_img/p093_0.png"); a.thumbnail((700, 700)); a.save(f"{O}/s3_figure_p93.png")
print("done", flush=True)
