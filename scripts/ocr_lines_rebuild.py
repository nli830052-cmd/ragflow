"""형광펜용 줄 위치를 다시 만든다. 검색용 본문과 청크는 건드리지 않는다.
  1) 원본 PDF 106쪽을 150·200·300dpi 세 가지로 다시 읽음 (RapidOCR 한국어, PC 안의 모델만). 쪽마다 저장하므로 중간에 끊겨도 이어서 실행
  2) 세 번의 결과를 합침: 같은 자리의 줄은 가장 잘 읽힌 것 하나만
  3) 검색용 본문의 줄을 위치에 맞춰 붙임: 잘못 읽은 줄은 본문 글자로 바꿈
Run: python -X utf8 scripts/offline_guard.py scripts/ocr_lines_rebuild.py  -> data/hansu/engine/ocr_lines.new.json"""
import collections, json, os, sys, time
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
import evidence as EV

from book_cfg import PDF, D as BD   # 책은 BOOK 환경변수 (scripts/book_cfg.py)
D = BD + "/engine"

PASS = D + r"\ocr_pass"; DPIS = (150, 200, 300)
os.makedirs(PASS, exist_ok=True)


def read_pages():
    import fitz, numpy as np
    from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType
    eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE,
                           "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5})
    doc = fitz.open(PDF)
    for n in range(1, len(doc) + 1):
        out = f"{PASS}\\p{n:03d}.json"
        if os.path.exists(out): continue
        t0 = time.time(); lines = []
        for dpi in DPIS:
            pm = doc[n - 1].get_pixmap(dpi=dpi)
            r = eng(np.frombuffer(pm.samples, np.uint8).reshape(pm.height, pm.width, pm.n)[:, :, :3].copy()); k = 72 / dpi
            if r.boxes is None: continue
            for b, t, s in zip(r.boxes, r.txts, r.scores):
                lines.append({"t": t.strip(), "b": [round(float(v) * k, 1) for v in (b[:, 0].min(), b[:, 1].min(), b[:, 0].max(), b[:, 1].max())], "s": round(float(s), 3), "dpi": dpi})
        json.dump(lines, open(out, "w", encoding="utf-8"), ensure_ascii=False)
        print(f"page {n}/{len(doc)} lines {len(lines)} {time.time() - t0:.0f}s", flush=True)


def overlap(a, b, i, j):
    """overlap of two boxes along one axis, as a share of the smaller one"""
    return max(0, min(a[j], b[j]) - max(a[i], b[i])) / max(min(a[j] - a[i], b[j] - b[i]), 0.1)


def merge():
    old = json.load(open(D + r"\ocr_lines.json", encoding="utf-8"))
    body = collections.defaultdict(list)
    for l in open(D + "/chunks_C2p.jsonl" if os.path.exists(D + "/chunks_C2p.jsonl") else BD + "/chunks_C2p.jsonl", encoding="utf-8"):
        r = json.loads(l)
        if r.get("kind") == "본문": body[str(r["page"])].append(r["content"])
    out, replaced = {}, 0
    for pg, page in old.items():
        cand = json.load(open(f"{PASS}\\p{int(pg):03d}.json", encoding="utf-8")) + [dict(l, dpi=0) for l in page["lines"] if not l.get("inferred")]
        chunk_lines = list(dict.fromkeys(s for c in body.get(pg, []) for s in c.split("\n") if EV.norm(s) and not s.startswith("[문서")))
        CB = [EV.bigrams(s) for s in chunk_lines]
        known = set().union(*CB) if CB else set()

        def quality(l):                                 # a line that agrees with the search text is a well read line
            b = EV.bigrams(l["t"])
            agree = len(b & known) / len(b) if b and known else 0.5
            return (agree * l.get("s", 0.5), len(b))

        keep = []
        for l in sorted((l for l in cand if EV.norm(l["t"])), key=quality, reverse=True):
            if not any(overlap(l["b"], k["b"], 1, 3) > 0.5 and overlap(l["b"], k["b"], 0, 2) > 0.5 for k in keep): keep.append(l)
        keep.sort(key=lambda l: ((l["b"][1] + l["b"][3]) / 2, l["b"][0]))
        # which position holds which line of the search text
        at = []
        for b in CB:
            best = max(range(len(keep)), key=lambda i: len(b & EV.bigrams(keep[i]["t"])) / len(b), default=None) if len(b) >= 2 else None
            at.append(best if best is not None and len(b & EV.bigrams(keep[best]["t"])) / len(b) >= 0.6 else None)
        found = [k for k, i in enumerate(at) if i is not None]
        for a, c in zip(found, found[1:]):              # badly read positions between two known lines take the text lines between them
            miss = [k for k in range(a + 1, c) if len(EV.norm(chunk_lines[k])) > 6]
            free = [i for i in range(at[a] + 1, at[c]) if keep[i]["b"][2] - keep[i]["b"][0] > 100 and i not in at]
            if miss and len(miss) == len(free):
                for k, i in zip(miss, free): keep[i] = dict(keep[i], t=chunk_lines[k], from_text=True); replaced += 1
        out[pg] = {"w": page["w"], "h": page["h"], "lines": [{k: v for k, v in l.items() if k != "dpi"} for l in keep]}
    json.dump(out, open(D + r"\ocr_lines.new.json", "w", encoding="utf-8"), ensure_ascii=False)
    n_old = sum(sum(not l.get("inferred") for l in p["lines"]) for p in old.values())
    print("merged: positions", n_old, "->", sum(len(p["lines"]) for p in out.values()), "| badly read lines replaced by search text", replaced)


read_pages()
merge()
