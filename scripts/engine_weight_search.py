"""Day 2 ③ 가중치 탐색 (retrieval only, no LLM): for the 108 page-gold questions, fetch vector top-40 and keyword (Kiwi BM25) top-40
from Qdrant once, rerank every candidate once, then compute every setting offline:
  fusion score = (1 - w) * vector + w * keyword   (each min-max normalised over its own top-40; missing = 0), w = 0.0 .. 1.0
  candidates   = fusion top N (N = 8, 10, 20, 40)  -> reranker -> top 4      (and 'no reranker': fusion top 4)
  baseline     = current engine: vector 4 + keyword 4 -> reranker -> top 4
Output: data/hansu/engine/weights_<tag>.json  (per-question cache + metrics table)
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/engine_weight_search.py --tag C2p --collection hansu_C2p"""
import argparse, json, re, sys, time
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
from engine import Engine, embed, query_sparse, rerank
ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="C2p"); ap.add_argument("--collection", default="hansu_C2p"); ap.add_argument("--k", type=int, default=40)
a = ap.parse_args()
D = r"C:\lyn\dify-lab\data\hansu"
Q = []
for f in ["questions.json", "questions_extra.json", "questions_amb.json", "questions_gap.json"]:
    for q in json.load(open(f"{D}/{f}", encoding="utf-8")): Q.append(dict(q, set=q.get("set", "gap" if f == "questions_gap.json" else "basic")))
E = Engine(a.collection)


def rel_fn(q):
    if q["type"] == "figure" and q.get("evidence"): return lambda t: q["evidence"] + ".png" in t
    if q["type"] in ("body", "table") and q.get("page"): return lambda t: bool(re.search(rf"\[문서 {q['page']}쪽", t))
    return None


cache, t0 = [], time.time()
for q in Q:
    rel = rel_fn(q)
    if not rel: continue
    qx = E.AF.expand_query(q["question"])
    dh = E.qc.query_points(E.col, query=embed([qx])[0], using="dense", limit=a.k, with_payload=True).points
    sh = E.qc.query_points(E.col, query=query_sparse(qx), using="bm25", limit=a.k, with_payload=True).points
    cand = {}
    for r, p in enumerate(dh, 1): cand.setdefault(p.id, {"p": p, "d": None, "s": None, "ds": 0.0, "ss": 0.0}).update(d=r, ds=p.score)
    for r, p in enumerate(sh, 1): cand.setdefault(p.id, {"p": p, "d": None, "s": None, "ds": 0.0, "ss": 0.0}).update(s=r, ss=p.score)
    ids = list(cand); sc = rerank(qx, [cand[i]["p"].payload["content"] for i in ids])
    norm = lambda vals: (min(vals), max(vals)) if vals else (0, 1)
    dmn, dmx = norm([p.score for p in dh]); smn, smx = norm([p.score for p in sh])
    rows = []
    for j, i in enumerate(ids):
        c = cand[i]
        rows.append({"id": i, "d": c["d"], "s": c["s"], "dn": (c["ds"] - dmn) / ((dmx - dmn) or 1) if c["d"] else 0.0, "sn": (c["ss"] - smn) / ((smx - smn) or 1) if c["s"] else 0.0,
                     "rr": round(sc.get(j, -1e9), 5), "rel": rel(c["p"].payload["content"])})
    cache.append({"id": q["id"], "type": q["type"], "set": q["set"], "rows": rows})
    if len(cache) % 20 == 0: print(len(cache), f"{time.time() - t0:.0f}s", flush=True)


def rank_of(sel):                                 # sel: list of rows in final order -> first relevant rank (1-based) or None
    return next((k for k, r in enumerate(sel, 1) if r["rel"]), None)


def run(rows, w, n, use_rr):
    fused = sorted(rows, key=lambda r: -((1 - w) * r["dn"] + w * r["sn"]))
    fused = [r for r in fused if r["d"] or r["s"]][:n]
    return sorted(fused, key=lambda r: -r["rr"]) if use_rr else fused


def metrics(ranks):
    n = len(ranks)
    return {"@1": sum(1 for x in ranks if x == 1), "@4": sum(1 for x in ranks if x and x <= 4), "@10": sum(1 for x in ranks if x and x <= 10),
            "MRR": round(sum(1 / x for x in ranks if x) / n, 3)}


res = {"n": len(cache), "baseline": metrics([rank_of(sorted([r for r in c["rows"] if (r["d"] and r["d"] <= 4) or (r["s"] and r["s"] <= 4)], key=lambda r: -r["rr"])) for c in cache]), "grid": []}
for n in (8, 10, 20, 40):
    for w10 in range(0, 11):
        w = w10 / 10
        res["grid"].append({"w": w, "n": n, "rerank": True, **metrics([rank_of(run(c["rows"], w, n, True)) for c in cache])})
for w10 in range(0, 11):
    w = w10 / 10
    res["grid"].append({"w": w, "n": 4, "rerank": False, **metrics([rank_of(run(c["rows"], w, 4, False)) for c in cache])})
json.dump({"res": res, "cache": cache}, open(f"{D}/engine/weights_{a.tag}.json", "w", encoding="utf-8"), ensure_ascii=False)
print("baseline", res["baseline"])
for g in res["grid"]: print(g)
