import json, sys
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType
S = r"C:\Users\user\AppData\Local\Temp\claude\964e26ec67e16a67\fb636b98-47c9-4f6f-bbc0-9cb544d18a18\scratchpad"
eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE, "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5})
out = {}
for i in [0, 1, 2, 5, 6, 7, 9, 11, 13, 14, 15, 16, 17]:
    r = eng(f"{S}\crops\{i:02d}.jpg")
    out[i] = [{"box": [[float(a), float(b)] for a, b in bx], "text": t, "score": float(s)} for bx, t, s in zip(r.boxes, r.txts, r.scores)] if r.boxes is not None else []
    print(i, len(out[i]), flush=True)
json.dump(out, open(S + "\slides_ocr.json", "w", encoding="utf-8"), ensure_ascii=False)
