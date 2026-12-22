"""T3: 표문장을 AutoRAG 방식(한 행 = 한 줄 `[표 제목 · 쪽] 열: 값 | 열: 값`)으로 바꿔 색인했을 때, 표 질문의 정답쪽 검색이 달라지는지"""
import sys, json, re, collections
sys.path.insert(0, r"C:\lyn\dify-lab"); sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
from rag_engine import engine as E
C = [json.loads(l) for l in open("data/library/chunks.jsonl", encoding="utf-8")]
tables = [c for c in C if c["kind"] == "표"]
def parse(c):
    lines = c["content"].split("\n"); cap = next((l for l in lines if l.startswith("<표")), ""); rows = [[x.strip() for x in l.strip().strip("|").split("|")] for l in lines if l.startswith("|")]
    rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", x) for x in r)]
    return cap, rows
newc, changed = [], 0
bypage = collections.defaultdict(list)
for t in tables: bypage[t["page"]].append(t)
for c in C:
    if c["kind"] != "표문장": newc.append(c); continue
    m = re.match(r"\[문서 (\d+)쪽 표 문장\]\s*(.*)", c["content"].split("\n")[0]); cap0 = (m.group(2) if m else "").strip()
    src = next((t for t in bypage.get(c["page"], []) if cap0 and cap0 in parse(t)[0]), None)
    if not src: newc.append(c); continue
    cap, rows = parse(src); hdr = rows[0]; lines = [f"[문서 {c['page']}쪽 표 문장] {cap}"]
    for r in rows[1:]:
        if len(r) != len(hdr): continue
        lines.append(f"[{cap} · {c['page']}쪽] " + " | ".join(f"{h}: {v}" for h, v in zip(hdr, r)))
    d = dict(c); d["content"] = "\n".join(lines); newc.append(d); changed += 1
print("표문장 청크", sum(c["kind"] == "표문장" for c in C), "새 형식으로 바꾼 것", changed)
print(newc[[i for i, c in enumerate(C) if c["kind"] == "표문장"][1]]["content"][:600])
open("data/autorag/chunks_ar_tbl.jsonl", "w", encoding="utf-8").write("\n".join(json.dumps(c, ensure_ascii=False) for c in newc))
eng2 = E.Engine("hansu_AR_tbl"); print(eng2.index("data/autorag/chunks_ar_tbl.jsonl"), flush=True)
eng1 = E.Engine()
R = [json.loads(l) for l in open("data/eval100/results.jsonl", encoding="utf-8")]
Q = [r for r in R if r["type"] in ("표", "본문+표", "표+표", "단위·표기") and r["lib_pages"]]
rows = []
for r in Q:
    gold = set(r["lib_pages"])
    def rk(eng):
        ch = eng.search(r["q"])["chunks"]; pg = []
        for c in ch:
            if c["page"] not in pg: pg.append(c["page"])
        return next((i + 1 for i, p in enumerate(pg) if p in gold), 0), [c["id"] for c in ch][:4]
    a, ai = rk(eng1); b, bi = rk(eng2); rows.append({"id": r["id"], "type": r["type"], "q": r["q"], "base": a, "ar": b, "base_ids": ai, "ar_ids": bi})
json.dump(rows, open("data/autorag/t3_table.json", "w", encoding="utf-8"), ensure_ascii=False)
h = lambda k, key: sum(1 for x in rows if 1 <= x[key] <= k)
print("표 관련 질문", len(rows)); print("현재 top1/top4:", h(1, "base"), h(4, "base")); print("새 형식 top1/top4:", h(1, "ar"), h(4, "ar"))
print("좋아진:", [x["id"] for x in rows if x["base"] != 1 and x["ar"] == 1 or (not 1 <= x["base"] <= 4 and 1 <= x["ar"] <= 4)])
print("나빠진:", [x["id"] for x in rows if (x["base"] == 1 and x["ar"] != 1) or (1 <= x["base"] <= 4 and not 1 <= x["ar"] <= 4)])
