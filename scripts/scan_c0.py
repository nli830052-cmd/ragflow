"""전처리 없는 OCR 결과로 조각(C0) 생성 + 학술대회 날짜 질문 생성. 본문은 화면에 찍지 않는다."""
import collections, json, os, re
DD = r"C:\lyn\RAGFlow\ragflow\data"; V = rf"{DD}\scan_v"; RAW = rf"{DD}\scan_ocr_raw"
DOCS = json.load(open(rf"{DD}\scan_docs.json", encoding="utf-8")); KEYS = [d["key"] for d in DOCS]; rows = []
for k in KEYS:
    d = os.path.join(RAW, k)
    if not os.path.isdir(d): continue
    for fn in sorted(os.listdir(d)):
        P = json.load(open(os.path.join(d, fn), encoding="utf-8")); pg = int(fn[1:4]); t = "\n".join(P["txts"])
        if len(t.strip()) < 20: continue
        n = (KEYS.index(k) + 1) * 1000 + pg; rows.append({"id": f"{k}_p{pg:03d}", "doc": k, "page": n, "kind": "raw", "content": f"[문서 {n}쪽]\n{k}\n{t}"})
for l in open(rf"{V}\B0\chunks.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r["doc"] == "스캔문서": rows.append(r)
for i, r in enumerate(rows): r["position"] = i
os.makedirs(rf"{V}\C0", exist_ok=True)
with open(rf"{V}\C0\chunks.jsonl", "w", encoding="utf-8") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("C0 청크", len(rows))
# 기존 질문(SCAN_ 제외)
q1 = [q for q in json.load(open(rf"{DD}\scan_q\questions.json", encoding="utf-8")) + json.load(open(rf"{DD}\scan_q2\questions.json", encoding="utf-8")) if q["doc"] != "스캔문서"]
for i, q in enumerate(q1, 1): q["id"] = i
json.dump(q1, open(rf"{V}\C0\questions.json", "w", encoding="utf-8"), ensure_ascii=False); print("기존 질문", len(q1))
# 날짜 질문: 학술대회 시각표 쪽에 나온 날짜
pat = re.compile(r"(?<!\d)(1[0-2]|[1-9])\s*[\./]\s*(3[01]|[12]\d|[1-9])(?!\d)|(\d{1,2})\s*월\s*(\d{1,2})\s*일"); tm = re.compile(r"\d{1,2}\s*:\s*\d{2}")
pages = collections.defaultdict(set)
for fn in sorted(os.listdir(rf"{RAW}\학술")):
    P = json.load(open(rf"{RAW}\학술\{fn}", encoding="utf-8")); t = " ".join(P["txts"]); pg = int(fn[1:4])
    if len(tm.findall(t)) < 5: continue
    for m in pat.finditer(t):
        a, b = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        if 1 <= int(a) <= 12 and 1 <= int(b) <= 31: pages[f"{int(a)}.{int(b)}"].add(4000 + pg)
cand = {d: sorted(p) for d, p in pages.items() if len(p) >= 3}
print("날짜 후보(시각표 쪽 3개 이상에 등장)", len(cand), "| 날짜별 쪽 수", sorted(len(p) for p in cand.values()))
dq = [{"id": i + 1, "doc": "학술", "page": p[0], "pages": p, "question": f"{d} 발표날에 일정이 뭐였지?", "keys": []} for i, (d, p) in enumerate(sorted(cand.items()))]
os.makedirs(rf"{V}\D_C0", exist_ok=True); os.makedirs(rf"{V}\D_B0", exist_ok=True)
for n in ("D_C0", "D_B0"): json.dump(dq, open(rf"{V}\{n}\questions.json", "w", encoding="utf-8"), ensure_ascii=False)
print("날짜 질문", len(dq))
