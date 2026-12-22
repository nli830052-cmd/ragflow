"""서가: 여러 책의 조각·형광펜 줄 위치를 한 색인용으로 합친다 -> data/library/{chunks.jsonl, ocr_lines.json, library.json}.
엔진 안에서 쪽은 숫자 하나로 다룬다: 책마다 1000씩 더한 번호(1권 1부 = 1~, 1권 2부 = 1001~). 1권 1부 번호는 그대로라 기존 시험·출처 고치기·형광펜이 바뀌지 않는다.
사용자에게 보일 때만 '1권 2부 47쪽'으로 바꾼다 (rag_engine/library.py).
Usage: python -X utf8 scripts/build_library.py [b11 b12 ...]"""
import os, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book_cfg as C

OUT = r"C:\lyn\dify-lab\data\library"
books = sys.argv[1:] or list(C.BOOKS)
os.makedirs(OUT, exist_ok=True)
rows, ocr, lib = [], {}, []
for i, bk in enumerate(books):
    B = C.BOOKS[bk]; base = i * 1000; D = B["data"]
    eng = os.path.join(D, "engine")
    src = os.path.join(eng, "chunks_C2p.jsonl") if bk == "b11" else os.path.join(D, "chunks_C2p.jsonl")
    n = 0
    for l in open(src, encoding="utf-8"):
        r = json.loads(l)
        if base:
            r["content"] = re.sub(r"\[문서 (\d+)쪽", lambda m: f"[문서 {base + int(m.group(1))}쪽", r["content"])
            r["page"] = base + r["page"]
        r["id"] = f"{bk}_{r['id']}"; r["book"] = bk; r["position"] = len(rows)
        rows.append(r); n += 1
    for k, v in json.load(open(os.path.join(eng, "ocr_lines.json"), encoding="utf-8")).items():
        ocr[str(base + int(k))] = v
    lib.append({"book": bk, "base": base, "title": B["title"], "label": B["title"].replace("신입계통기초 ", ""), "name": os.path.splitext(os.path.basename(B["pdf"]))[0].replace("_", " "), "doc": B["doc"],
                "page_img": os.path.join(D, "page_img"), "figures": os.path.join(D, "figure_img"), "img_prefix": B["img"], "chunks": n})
    print(bk, base, n, "chunks")
with open(f"{OUT}/chunks.jsonl", "w", encoding="utf-8") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
json.dump(ocr, open(f"{OUT}/ocr_lines.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump(lib, open(f"{OUT}/library.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("total", len(rows), "chunks,", len(ocr), "pages with lines")
