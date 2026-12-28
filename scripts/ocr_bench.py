"""OCR 속도 비교(본문 출력 없음): 같은 쪽을 장치·해상도·전처리별로 돌려 시간·줄 수·글자 수만 기록.
Usage: .venv-ocr/Scripts/python -X utf8 scripts/ocr_bench.py --device cpu|gpu --dpi 200 --prep bin|none --tag NAME [--det-limit N]"""
import argparse, glob, json, os, sys, time
import numpy as np, cv2, fitz
import onnxruntime as ort
ap = argparse.ArgumentParser(); ap.add_argument("--device", default="gpu"); ap.add_argument("--dpi", type=int, default=200); ap.add_argument("--prep", default="bin")
ap.add_argument("--tag", required=True); ap.add_argument("--limit", type=int, default=0, help="Det.limit_side_len (0=기본)"); ap.add_argument("--det", default="mobile")
a = ap.parse_args()
if a.device == "gpu":
    import nvidia
    for p in nvidia.__path__:
        for d in glob.glob(os.path.join(p, "*", "bin")): os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType
P = {"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE, "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5,
     "EngineConfig.onnxruntime.use_cuda": a.device == "gpu", "EngineConfig.onnxruntime.use_dml": False}
if a.limit: P["Det.limit_side_len"] = a.limit
eng = RapidOCR(params=P)
SRC = r"C:\lyn\RAGFlow\ragflow\data\scan_in"
SET = [("2026년_협력사맞춤형기술교육_전기.pdf", [10, 20, 30]), ("KPVP_2026년도연차학술대회1.pdf", [10, 20, 30]), ("PowerPlant_GeneralArrangement_Guidance.pdf", [10, 20, 30]),
       ([f for f in os.listdir(SRC) if f.startswith("SCAN_")][0], [10, 20, 30])]
def prep(g):
    if a.prep == "none": return g
    bg = cv2.medianBlur(cv2.resize(g, None, fx=0.25, fy=0.25), 21); bg = cv2.resize(bg, (g.shape[1], g.shape[0]))
    _, b = cv2.threshold(cv2.divide(g, bg, scale=255), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU); return b
def img(doc, n):
    pix = doc[n - 1].get_pixmap(dpi=a.dpi, colorspace=fitz.csGRAY); return prep(np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width))
d0 = fitz.open(os.path.join(SRC, SET[0][0])); eng(img(d0, 5))  # warm-up (모델 로딩·CUDA 초기화 제외)
rows = []; t_all = time.time(); text = {}
for fn, pgs in SET:
    d = fitz.open(os.path.join(SRC, fn))
    for n in pgs:
        t = time.time(); r = eng(img(d, n)); dt = time.time() - t
        txt = list(r.txts) if r is not None and r.txts is not None else []
        rows.append({"doc": fn[:12], "page": n, "sec": round(dt, 2), "lines": len(txt), "chars": sum(map(len, txt))}); text[f"{fn}:{n}"] = txt
out = {"tag": a.tag, "device": a.device, "dpi": a.dpi, "prep": a.prep, "limit": a.limit, "providers": ort.get_available_providers()[:2], "pages": len(rows), "total_sec": round(time.time() - t_all, 1),
       "sec_per_page": round((time.time() - t_all) / len(rows), 2), "chars": sum(r["chars"] for r in rows), "lines": sum(r["lines"] for r in rows), "rows": rows}
od = r"C:\lyn\RAGFlow\ragflow\data\ocr_bench"; os.makedirs(od, exist_ok=True)
json.dump(out, open(f"{od}/{a.tag}.json", "w", encoding="utf-8"), ensure_ascii=False); json.dump(text, open(f"{od}/{a.tag}.txt.json", "w", encoding="utf-8"), ensure_ascii=False)
print(a.tag, "| sec/page", out["sec_per_page"], "| chars", out["chars"], "| lines", out["lines"], "| providers", out["providers"])
