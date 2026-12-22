"""T1: grep 채널을 후보 풀에 합쳤을 때 (재순위 전) 정답쪽이 상위 4쪽에 드는지 — 현재 방식과 같은 조건에서 비교"""
import sys, json, re, math, collections, types
sys.path.insert(0, r"C:\lyn\dify-lab"); sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
from rag_engine import engine as E
eng = E.Engine(); CFG = E.CFG; S = CFG["search"]
pages = collections.defaultdict(list); off = None
while True:
    pts, off = eng.qc.scroll(eng.col, limit=500, offset=off, with_payload=True, with_vectors=False)
    for p in pts: pages[p.payload["page"]].append(p)
    if off is None: break
norm = lambda s: re.sub(r"\s+", "", s).lower()
N = {pg: norm("\n".join(p.payload["content"] for p in v)) for pg, v in pages.items()}
def toks(q):
    t = set(re.findall(r"[A-Za-z][A-Za-z0-9\-/\.]{1,}", q)) | set(re.findall(r"\d+(?:[.,]\d+)?(?:\s?[%℃°]|\s?(?:MPa|kg/cm2|psig|psi|rpm|kW|MW|mm|cm|m3/h|gpm|초|분|개|대|배|ppm|bar)\b)?", q))
    t |= set(re.findall(r"[\"'“‘]([^\"'”’]{2,20})[\"'”’]", q))
    return [x.strip() for x in t if len(x.strip()) >= 2 and x.lower() not in {"the", "and", "of", "is", "to", "in", "or"}]
def grep_pages(q, k=5):
    sc = collections.Counter()
    for t in toks(q):
        nk = norm(t); d = sum(1 for v in N.values() if nk in v)
        if d == 0 or d > 40: continue
        w = math.log(len(N) / d)
        for pg, v in N.items():
            if nk in v: sc[pg] += w
    return [pg for pg, _ in sc.most_common(k)]
def pool(q):
    qx = eng.AF.expand_query(q); w = S["keyword_weight"]; dv = E.embed([qx])[0]
    dh = eng.qc.query_points(eng.col, query=dv, using="dense", limit=S["fetch_k"], with_payload=True).points
    sh = eng.qc.query_points(eng.col, query=E.query_sparse(qx), using="bm25", limit=S["fetch_k"], with_payload=True).points
    cand = {}
    for key, hits in (("dense", dh), ("sparse", sh)):
        lo, hi = (min(p.score for p in hits), max(p.score for p in hits)) if hits else (0, 1)
        for p in hits:
            c = cand.setdefault(p.id, {"p": p, "dense": 0.0, "sparse": 0.0}); c[key] = (p.score - lo) / ((hi - lo) or 1)
    fused = sorted(cand, key=lambda i: -((1 - w) * cand[i]["dense"] + w * cand[i]["sparse"]))[:S["candidates"]]
    return qx, {i: cand[i]["p"] for i in fused}
def top(qx, cand):
    ids = list(cand); sc = E.rerank(qx, [cand[i].payload["content"] for i in ids]); o = sorted(range(len(ids)), key=lambda j: -sc[j])
    out = []
    for j in o:
        pg = cand[ids[j]].payload["page"]
        if pg not in out: out.append(pg)
    return out
R = [json.loads(l) for l in open("data/eval100/results.jsonl", encoding="utf-8")]
rows = []
for n, r in enumerate(R, 1):
    gold = set(r["lib_pages"]); qx, cand = pool(r["q"]); b = top(qx, cand)
    gp = grep_pages(r["q"]); cand2 = dict(cand)
    for pg in gp:
        for p in pages[pg]: cand2[p.id] = p
    g = top(qx, cand2); rk = lambda L: next((i + 1 for i, pg in enumerate(L) if pg in gold), 0)
    rows.append({"id": r["id"], "type": r["type"], "q": r["q"], "gold": sorted(gold), "grep_tokens": toks(r["q"]), "grep_pages": gp, "base_rank": rk(b), "grep_rank": rk(g), "base_top4": b[:4], "grep_top4": g[:4], "pool_has_gold": bool(gold & {p.payload["page"] for p in cand.values()}), "grep_pages_has_gold": bool(gold & set(gp))})
    if n % 20 == 0: print(n, flush=True)
json.dump(rows, open("data/autorag/t1_grep_merge.json", "w", encoding="utf-8"), ensure_ascii=False)
A = [x for x in rows if x["gold"]]
h = lambda k, key: sum(1 for x in A if 1 <= x[key] <= k)
print("정답쪽 있는 질문", len(A)); print("현재  top1/top4:", h(1, "base_rank"), h(4, "base_rank")); print("합침  top1/top4:", h(1, "grep_rank"), h(4, "grep_rank"))
print("좋아진 질문(top4 밖→안):", [x["id"] for x in A if not (1 <= x["base_rank"] <= 4) and 1 <= x["grep_rank"] <= 4])
print("나빠진 질문(top4 안→밖):", [x["id"] for x in A if (1 <= x["base_rank"] <= 4) and not (1 <= x["grep_rank"] <= 4)])
print("순위 하락(top1→아래):", [x["id"] for x in A if x["base_rank"] == 1 and x["grep_rank"] != 1])
print("순위 상승(→top1):", [x["id"] for x in A if x["base_rank"] != 1 and x["grep_rank"] == 1])
