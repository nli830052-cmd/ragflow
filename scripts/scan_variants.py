"""쪽 종류 판별 + 변형별 청크 생성. 본문은 파일로만 저장, 화면에는 건수만.
Usage: python -X utf8 scripts/scan_variants.py B0|B1|B2    (B0=글자 순서 그대로, B1=읽기 순서 복원, B2=B1+표·슬라이드·도면 쪽에 주제 한 줄)"""
import json, os, re, sys, collections, urllib.request
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); from ingest import layout as L
V = sys.argv[1]; BX = r"C:\lyn\RAGFlow\ragflow\data\scan_ocr_boxes"; OUT = rf"C:\lyn\RAGFlow\ragflow\data\scan_v\{V}"; os.makedirs(OUT, exist_ok=True)
KEYS = ["전기", "기계", "배관", "학술", "제어", "배치", "스캔문서", "계통", "도면"]
def ask(p):
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps({"model": "gemma3n:e4b", "stream": False, "options": {"temperature": 0, "num_predict": 80, "num_ctx": 4096},
         "messages": [{"role": "user", "content": p}]}).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))["message"]["content"].strip().splitlines()[0][:120]
TOPIC = "아래는 문서 한 쪽을 OCR한 글자다. 이 쪽이 무엇에 대한 내용인지 한 문장(40자 안팎, 제목처럼)으로만 답하라. 다른 말은 쓰지 마라.\n\n{t}"
rows, kinds, types = [], collections.Counter(), {}
for i, k in enumerate(KEYS, 1):
    for fn in sorted(os.listdir(os.path.join(BX, k))):
        m = re.fullmatch(r"p(\d+)\.json", fn)
        if not m: continue
        pg = json.load(open(os.path.join(BX, k, fn), encoding="utf-8")); kind, f = L.classify(pg); kinds[(k, kind)] += 1; types[f"{k}:{m.group(1)}"] = kind
        text = "\n".join(pg["txts"]) if (V == "B0" or (V == "B3" and kind != "table")) else L.reading_text(pg, kind)
        if len(text.strip()) < 20: continue
        if V == "B2" and kind in ("table", "slide", "drawing"): text = "주제: " + ask(TOPIC.format(t=text[:1500])) + "\n" + text
        n = i * 1000 + int(m.group(1)); rows.append({"id": f"{k}_p{m.group(1)}", "doc": k, "position": len(rows), "page": n, "content": f"[문서 {n}쪽]\n{k}\n{text}", "kind": kind})
with open(f"{OUT}/chunks.jsonl", "w", encoding="utf-8") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
json.dump({"|".join(k): v for k, v in kinds.items()}, open(f"{OUT}/kinds.json", "w", encoding="utf-8"), ensure_ascii=False); json.dump(types, open(f"{OUT}/types.json", "w"), ensure_ascii=False)
tot = collections.Counter(); [tot.update({kd: v}) for (k, kd), v in kinds.items()]
print(V, "chunks", len(rows), dict(tot))
