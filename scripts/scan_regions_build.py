"""쪽 안 영역 분리(그림·표·문장) → 그림·표 영역은 이미지로 오려 저장, 글자는 영역별 청크로. 본문은 화면에 찍지 않는다.
Usage: .venv-ocr/Scripts/python -X utf8 scripts/scan_regions_build.py"""
import collections, json, os, re, sys
import cv2, fitz, numpy as np
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); from ingest import regions as RG, layout as L
SRC = r"C:\lyn\RAGFlow\ragflow\data\scan_in"; BX = r"C:\lyn\RAGFlow\ragflow\data\scan_ocr_boxes"; OUT = r"C:\lyn\RAGFlow\ragflow\data\scan_v\R1"; CROP = r"C:\lyn\RAGFlow\ragflow\data\scan_regions"
os.makedirs(OUT, exist_ok=True); os.makedirs(CROP, exist_ok=True)
DOCS = json.load(open(r"C:\lyn\RAGFlow\ragflow\data\scan_docs.json", encoding="utf-8")); KEYS = [d["key"] for d in DOCS]; FN = {d["key"]: d["file"] for d in DOCS}
FIG_RES = 0.6; TABLE_BOXES = 80
def label(g, P, r):
    x0, y0, x1, y1 = r; ink = RG.ink_mask(g); tm = np.zeros_like(ink)
    for b in P["boxes"]: cv2.fillPoly(tm, [np.array(b, np.int32)], 255)
    tm = cv2.dilate(tm, np.ones((13, 13), np.uint8)); res = cv2.bitwise_and(ink, cv2.bitwise_not(tm))
    rr = (res[y0:y1, x0:x1] > 0).sum() / max(1, (ink[y0:y1, x0:x1] > 0).sum())
    nb = sum(1 for b in P["boxes"] if x0 <= sum(p[0] for p in b) / 4 <= x1 and y0 <= sum(p[1] for p in b) / 4 <= y1)
    return ("figure" if rr >= FIG_RES else "table" if nb >= TABLE_BOXES else "text"), round(float(rr), 2), nb
rows, stat, per_page = [], collections.Counter(), {}
for i, k in enumerate(KEYS, 1):
    doc = fitz.open(os.path.join(SRC, FN[k])); os.makedirs(os.path.join(CROP, k), exist_ok=True)
    for fn in sorted(os.listdir(os.path.join(BX, k))):
        m = re.fullmatch(r"p(\d+)\.json", fn)
        if not m: continue
        pg = int(m.group(1)); P = json.load(open(os.path.join(BX, k, fn), encoding="utf-8")); n = i * 1000 + pg
        pix = doc[pg - 1].get_pixmap(dpi=200, colorspace=fitz.csGRAY); g = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width)
        regs = RG.detect(g, P["boxes"]); labs = [label(g, P, r) for r in regs]
        outside, inside = RG.split_text(P["boxes"], P["txts"], regs); keep_text = list(outside); info = []
        sub = lambda idx: {"boxes": [P["boxes"][j] for j in idx], "txts": [P["txts"][j] for j in idx], "w": P["w"], "h": P["h"]}
        for ri, (r, (lb, rr, nb)) in enumerate(zip(regs, labs)):
            info.append({"region": [int(v) for v in r], "label": lb, "residual": rr, "boxes": nb}); stat[(k, lb)] += 1
            if lb == "text": keep_text += inside[ri]; continue
            open(os.path.join(CROP, k, f"p{pg:03d}_r{ri}.png"), "wb").write(cv2.imencode(".png", g[r[1]:r[3], r[0]:r[2]])[1].tobytes())
            sp = sub(inside[ri]); body = L.reading_text(sp, "table" if lb == "table" else "slide")
            if len(body.strip()) >= 10: rows.append({"id": f"{k}_p{pg:03d}_r{ri}", "doc": k, "position": len(rows), "page": n, "kind": lb, "content": f"[문서 {n}쪽]\n{k}\n[{'그림' if lb=='figure' else '표'} 영역]\n{body}"})
        txt = L.reading_text(sub(sorted(keep_text)), "slide") if keep_text else ""
        if len(txt.strip()) >= 20: rows.append({"id": f"{k}_p{pg:03d}_t", "doc": k, "position": len(rows), "page": n, "kind": "text", "content": f"[문서 {n}쪽]\n{k}\n{txt}"})
        per_page[f"{k}:{pg:03d}"] = info
with open(os.path.join(OUT, "chunks.jsonl"), "w", encoding="utf-8") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
json.dump(per_page, open(os.path.join(OUT, "regions.json"), "w", encoding="utf-8"), ensure_ascii=False)
tot = collections.Counter(); [tot.update({lb: v}) for (k, lb), v in stat.items()]
print("청크", len(rows), "영역", dict(tot)); [print(k, {lb: stat[(k, lb)] for lb in ("figure", "table", "text") if stat[(k, lb)]}) for k in KEYS]
for key in ("배치:011", "계통:025"): print(key, [(x["label"], x["residual"], x["boxes"]) for x in per_page[key]])
