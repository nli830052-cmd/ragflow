import fitz, numpy as np, cv2, json, sys
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType
eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE, "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5})
doc = fitz.open(r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"); pg = doc[92]; H = pg.rect.height
bb = json.load(open(r"C:\lyn\dify-lab\data\hansu\docling_de4\p093.json", encoding="utf-8"))["tables"][0]["prov"][0]["bbox"]
sc = 200 / 72; x0 = int(bb["l"] * sc) - 14; y0 = int((H - bb["t"]) * sc) - 14
for dpi in (300, 400):
    r = fitz.Rect((x0 + 175) / sc, (y0 + 40) / sc, (x0 + 420) / sc, (y0 + 135) / sc)
    p = pg.get_pixmap(dpi=dpi, colorspace=fitz.csGRAY, clip=r); g = np.frombuffer(p.samples, dtype=np.uint8).reshape(p.h, p.w)
    g = cv2.copyMakeBorder(g, 30, 30, 30, 30, cv2.BORDER_CONSTANT, value=255)
    res = eng(np.stack([g] * 3, axis=-1))
    print(dpi, [t for t in res.txts] if res.boxes is not None else None, flush=True)
    cv2.imwrite(rf"C:\lyn\dify-lab\scan_mask\hdr_cell_{dpi}.png", g)
print("done", flush=True)
