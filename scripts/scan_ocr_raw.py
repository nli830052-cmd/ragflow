"""전처리 없는 원본 그레이로 GPU OCR(글자 위치 포함). SCAN_ 문서 제외, 학술대회는 5~25쪽 + 29쪽. 본문은 파일로만.
Usage: .venv-ocr/Scripts/python -X utf8 scripts/scan_ocr_raw.py"""
import glob, json, os, time
import numpy as np, fitz, nvidia
for p in nvidia.__path__:
    for d in glob.glob(os.path.join(p, "*", "bin")): os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType
SRC = r"C:\lyn\RAGFlow\ragflow\data\scan_in"; OUT = r"C:\lyn\RAGFlow\ragflow\data\scan_ocr_raw"
DOCS = json.load(open(r"C:\lyn\RAGFlow\ragflow\data\scan_docs.json", encoding="utf-8"))
eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE, "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5, "EngineConfig.onnxruntime.use_cuda": True})
t0 = time.time(); n = 0
for d in DOCS:
    k = d["key"]
    if k == "스캔문서": continue
    pgs = list(range(1, 5)) if d["pages"] == 4 else (list(range(5, 26)) + [29] if k == "학술" else list(range(6, 26)))
    od = os.path.join(OUT, k); os.makedirs(od, exist_ok=True); doc = fitz.open(os.path.join(SRC, d["file"]))
    for pg in pgs:
        f = os.path.join(od, f"p{pg:03d}.json")
        if os.path.exists(f): continue
        pix = doc[pg - 1].get_pixmap(dpi=200, colorspace=fitz.csGRAY); g = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width); r = eng(g)
        open(f, "w", encoding="utf-8").write(json.dumps({"w": int(g.shape[1]), "h": int(g.shape[0]), "boxes": [b.tolist() for b in r.boxes] if r is not None and r.boxes is not None else [], "txts": list(r.txts) if r is not None and r.txts is not None else []}, ensure_ascii=False)); n += 1
    print(k, round(time.time() - t0), "s", flush=True)
print("DONE", n, "쪽", round(time.time() - t0), "초")
