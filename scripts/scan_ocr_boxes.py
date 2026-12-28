"""스캔 대표 9종 164쪽을 GPU OCR로 다시 처리(쪽 단위 이어하기). 시간 구성(렌더·전처리·OCR)을 따로 잰다. 본문은 파일로만 저장.
Usage: .venv-ocr/Scripts/python -X utf8 scripts/scan_ocr_gpu.py"""
import glob, json, os, sys, time
import numpy as np, cv2, fitz, nvidia
for p in nvidia.__path__:
    for d in glob.glob(os.path.join(p, "*", "bin")): os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType
SRC = r"C:\lyn\RAGFlow\ragflow\data\scan_in"; OUT = r"C:\lyn\RAGFlow\ragflow\data\scan_ocr_boxes"
sys.path.insert(0, r"C:\lyn\dify-lab\scripts"); import importlib.util
spec = importlib.util.spec_from_file_location("b", r"C:\lyn\dify-lab\scripts\scan_ocr_batch.py"); src = open(spec.origin, encoding="utf-8").read()
DOCS = eval(src[src.index("DOCS = ["):src.index("env = dict")].replace("DOCS = ", "").replace("[f for f in os.listdir(SRC)", "[f for f in os.listdir(SRC)"), {"os": os, "SRC": SRC})
eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE, "Rec.lang_type": LangRec.KOREAN,
                       "Rec.ocr_version": OCRVersion.PPOCRV5, "EngineConfig.onnxruntime.use_cuda": True})
def prep(g):
    bg = cv2.medianBlur(cv2.resize(g, None, fx=0.25, fy=0.25), 21); bg = cv2.resize(bg, (g.shape[1], g.shape[0]))
    return cv2.threshold(cv2.divide(g, bg, scale=255), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
T = {"render": 0.0, "prep": 0.0, "ocr": 0.0, "pages": 0}; per_doc = {}; t0 = time.time()
eng(np.full((200, 400), 255, np.uint8))
for key, fn, a, b in DOCS:
    od = os.path.join(OUT, key); os.makedirs(od, exist_ok=True); doc = fitz.open(os.path.join(SRC, fn)); td = time.time(); n = 0
    for pg in range(a, b + 1):
        f = os.path.join(od, f"p{pg:03d}.json")
        if os.path.exists(f): continue
        t = time.time(); pix = doc[pg - 1].get_pixmap(dpi=200, colorspace=fitz.csGRAY); g = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width); T["render"] += time.time() - t
        t = time.time(); g = prep(g); T["prep"] += time.time() - t
        t = time.time(); r = eng(g); T["ocr"] += time.time() - t
        open(f, "w", encoding="utf-8").write(json.dumps({"w": int(g.shape[1]), "h": int(g.shape[0]), "boxes": [b_.tolist() for b_ in r.boxes] if r is not None and r.boxes is not None else [], "txts": list(r.txts) if r is not None and r.txts is not None else [], "scores": [float(x) for x in r.scores] if r is not None and r.scores is not None else []}, ensure_ascii=False)); n += 1; T["pages"] += 1
    per_doc[key] = {"pages": n, "sec": round(time.time() - td, 1)}; print(key, per_doc[key], flush=True)
T["wall_sec"] = round(time.time() - t0, 1); T["per_doc"] = per_doc
json.dump(T, open(os.path.join(OUT, "_timing.json"), "w"), ensure_ascii=False); print("DONE", {k: round(v, 1) if isinstance(v, float) else v for k, v in T.items() if k != "per_doc"})
