"""Runs in the OCR environment (.venv-ocr, GPU): OCR the given pages of one PDF, raw grayscale at 200 dpi (no binarisation: it erased thin glyphs).
Usage: python -X utf8 ocr_run.py <pdf> <out.json> <page,page,...>   -> {"<page>": {"w", "h", "boxes", "txts"}}
Everything is local: RapidOCR PP-OCRv5 Korean models are on disk."""
import glob, json, os, sys
import numpy as np
try:
    import nvidia
    for p in nvidia.__path__:
        for d in glob.glob(os.path.join(p, "*", "bin")): os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
    GPU = True
except Exception: GPU = False
import fitz
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType
pdf, out, pages = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(",") if x]
eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE, "Rec.lang_type": LangRec.KOREAN,
                       "Rec.ocr_version": OCRVersion.PPOCRV5, "EngineConfig.onnxruntime.use_cuda": GPU})
doc = fitz.open(pdf); res = {}
for pg in pages:
    pix = doc[pg - 1].get_pixmap(dpi=200, colorspace=fitz.csGRAY); g = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width); r = eng(g)
    res[str(pg)] = {"w": int(g.shape[1]), "h": int(g.shape[0]), "boxes": [b.tolist() for b in r.boxes] if r is not None and r.boxes is not None else [], "txts": list(r.txts) if r is not None and r.txts is not None else []}
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print("ocr pages", len(res))
