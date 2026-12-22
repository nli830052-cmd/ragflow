"""KPVP 학술대회 자료 전체 쪽 GPU OCR (글자 위치 포함). 본문은 파일로만. Usage: .venv-ocr/Scripts/python -X utf8 scripts/kpvp_full_ocr.py"""
import glob, json, os, time
import numpy as np, cv2, fitz, nvidia
for p in nvidia.__path__:
    for d in glob.glob(os.path.join(p, "*", "bin")): os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType
SRC = r"C:\lyn\RAGFlow\ragflow\data\scan_in\KPVP_2026년도연차학술대회1.pdf"; OUT = r"C:\lyn\RAGFlow\ragflow\data\kpvp_ocr"; os.makedirs(OUT, exist_ok=True)
eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE, "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5, "EngineConfig.onnxruntime.use_cuda": True})
def prep(g):
    bg = cv2.medianBlur(cv2.resize(g, None, fx=0.25, fy=0.25), 21); bg = cv2.resize(bg, (g.shape[1], g.shape[0]))
    return cv2.threshold(cv2.divide(g, bg, scale=255), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
doc = fitz.open(SRC); t0 = time.time(); n = 0
for pg in range(1, len(doc) + 1):
    f = os.path.join(OUT, f"p{pg:03d}.json")
    if os.path.exists(f): continue
    pix = doc[pg - 1].get_pixmap(dpi=200, colorspace=fitz.csGRAY); g = prep(np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width)); r = eng(g)
    open(f, "w", encoding="utf-8").write(json.dumps({"w": int(g.shape[1]), "h": int(g.shape[0]), "boxes": [b.tolist() for b in r.boxes] if r is not None and r.boxes is not None else [], "txts": list(r.txts) if r is not None and r.txts is not None else []}, ensure_ascii=False)); n += 1
    if n % 20 == 0: print(pg, round(time.time() - t0), "s", flush=True)
print("DONE", n, "쪽", round(time.time() - t0), "초")
