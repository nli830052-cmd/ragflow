"""R1 청크의 그림·표 영역 조각에 모델이 이미지를 읽은 글을 덧붙여 R2 청크를 만든다. 본문은 화면에 찍지 않는다."""
import json, os, re
D = r"C:\lyn\RAGFlow\ragflow\data"; OUT = rf"{D}\scan_v\R2"; os.makedirs(OUT, exist_ok=True)
rows = [json.loads(l) for l in open(rf"{D}\scan_v\R1\chunks.jsonl", encoding="utf-8")]; by = {r["id"]: r for r in rows}; V = {}
for f in os.listdir(rf"{D}\scan_vlm"):
    j = json.load(open(rf"{D}\scan_vlm\{f}", encoding="utf-8"))
    if j["text"].strip(): V[f"{j['doc']}_p{j['page']:03d}_r{j['region']}"] = j
dn = {"1000": "전기", "2000": "기계"}
KEYS = [d["key"] for d in json.load(open(rf"{D}\scan_docs.json", encoding="utf-8"))]
added = merged = 0
for cid, j in V.items():
    n = (KEYS.index(j["doc"]) + 1) * 1000 + j["page"]; tag = "표" if j["label"] == "table" else "그림"; body = j["text"].strip()
    if cid in by: by[cid]["content"] += f"\n[이미지 판독]\n{body}"; merged += 1
    else: rows.append({"id": cid, "doc": j["doc"], "position": len(rows), "page": n, "kind": j["label"], "content": f"[문서 {n}쪽]\n{j['doc']}\n[{tag} 영역]\n[이미지 판독]\n{body}"}); added += 1
with open(rf"{OUT}\chunks.jsonl", "w", encoding="utf-8") as f:
    for i, r in enumerate(rows): r["position"] = i; f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("R2 청크", len(rows), "| 판독 있는 영역", len(V), "| 기존 조각에 덧붙임", merged, "| 새 조각", added)
