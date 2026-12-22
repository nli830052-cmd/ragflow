import json, re, math, collections, sys
from qdrant_client import QdrantClient
qc = QdrantClient(url="http://127.0.0.1:6333")
pages = collections.defaultdict(list); off = None
while True:
    pts, off = qc.scroll("hansu_lib", limit=500, offset=off, with_payload=True, with_vectors=False)
    for p in pts:
        pl = p.payload; pages[pl["page"]].append(pl["content"])
    if off is None: break
text = {pg: "\n".join(v) for pg, v in pages.items()}; print("pages", len(text), flush=True)
norm = lambda s: re.sub(r"\s+", "", s).lower()
N = {pg: norm(t) for pg, t in text.items()}
R = [json.loads(l) for l in open("data/eval100/results.jsonl", encoding="utf-8")]
def toks(q):
    t = set(re.findall(r"[A-Za-z][A-Za-z0-9\-/\.]{1,}", q)) | set(re.findall(r"\d+(?:[.,]\d+)?(?:\s?[%℃°]|\s?(?:MPa|kg/cm2|psig|psi|rpm|kW|MW|mm|cm|m3/h|gpm|초|분|개|대|배|ppm|bar|℃)\b)?", q))
    t |= set(re.findall(r"[\"'“‘]([^\"'”’]{2,20})[\"'”’]", q))
    stop = {"the", "and", "of", "is", "to", "in", "or"}
    return [x.strip() for x in t if len(x.strip()) >= 2 and x.lower() not in stop]
df = lambda k: sum(1 for v in N.values() if k in v)
res = []; rescued = []; used = 0
for r in R:
    ks = toks(r["q"]); gold = set(r["lib_pages"]); base = [t["page"] for t in r["top"]]
    if not ks: res.append((r["id"], r["type"], None, bool(gold & set(base)), bool(gold))); continue
    used += 1; sc = collections.Counter()
    for k in ks:
        nk = norm(k); d = df(nk)
        if d == 0 or d > 40: continue
        w = math.log(len(N) / d)
        for pg, v in N.items():
            if nk in v: sc[pg] += w
    rank = [pg for pg, _ in sc.most_common(10)]
    gr = next((i + 1 for i, pg in enumerate(rank) if pg in gold), None)
    res.append((r["id"], r["type"], gr or 0, bool(gold & set(base)), bool(gold)))
    if gold and not (gold & set(base)) and gr: rescued.append((r["id"], r["q"][:50], gr, ks))

W = [x for x in res if x[2] is not None and x[4]]
print("정답쪽이 있는 질문 중 정확 토큰이 있는 것:", len(W))
print(" 기준(현재 top4) 정답 포함:", sum(x[3] for x in W))
print(" grep 단독 top1:", sum(1 for x in W if x[2] == 1), "top3:", sum(1 for x in W if 1 <= x[2] <= 3), "top10:", sum(1 for x in W if x[2] >= 1))
print(" 기준이 놓친 것 중 grep이 찾은 것:", rescued)
print(" 기준이 맞췄는데 grep은 못 찾은 것:", sum(1 for x in W if x[3] and x[2] == 0))
print(" 종류별:", collections.Counter(x[1] for x in W))
json.dump(res, open("data/eval100/grep_test.json", "w", encoding="utf-8"), ensure_ascii=False)
