"""스캔 OCR 결과 → 쪽 단위 청크(기존 엔진 형식). 문서마다 쪽 번호에 i*1000을 더해 한 컬렉션에 섞는다. 본문은 화면에 찍지 않는다.
Usage: python -X utf8 scripts/scan_chunks.py"""
import json, os, re
OCR = os.environ.get("SCAN_OCR", r"C:\lyn\RAGFlow\ragflow\data\scan_ocr"); OUT = os.environ.get("SCAN_OUT", r"C:\lyn\RAGFlow\ragflow\data\scan_eval"); os.makedirs(OUT, exist_ok=True)
meta = json.load(open(f"{OCR}/_batch.json", encoding="utf-8"))["docs"] if os.path.exists(f"{OCR}/_batch.json") else None
KEYS = ["전기", "기계", "배관", "학술", "제어", "배치", "스캔문서", "계통", "도면"]
rows, stat = [], {}
for i, k in enumerate(KEYS, 1):
    d = os.path.join(OCR, k); n = 0; chars = 0
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        m = re.fullmatch(r"p(\d+)\.txt", fn)
        if not m: continue
        text = open(os.path.join(d, fn), encoding="utf-8").read().strip()
        if len(text) < 20: continue
        pg = i * 1000 + int(m.group(1)); n += 1; chars += len(text)
        rows.append({"id": f"{k}_p{m.group(1)}", "doc": k, "position": len(rows), "page": pg, "content": f"[문서 {pg}쪽]\n{k}\n{text}"})
    stat[k] = {"chunks": n, "chars": chars}
with open(f"{OUT}/chunks.jsonl", "w", encoding="utf-8") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
json.dump(stat, open(f"{OUT}/chunk_stat.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("chunks", len(rows), {k: v["chunks"] for k, v in stat.items()})
