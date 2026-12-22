"""Day 1 ④ 1~20위 진단: for each of the 128 questions, search wide (vector top-20 + Kiwi keyword top-20 -> rerank all) and record
where the gold chunks land, plus the production setting (4+4 -> top 4). Relevant chunk = contains the gold page tag [문서 N쪽]
(body/table) or the gold figure file (figure), same rule as engine_qa_run.py.
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/engine_diag20.py --tag E1 --collection hansu_H5 --chunks <jsonl>"""
import argparse, json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from engine import Engine, CFG, embed, query_sparse, rerank
ap = argparse.ArgumentParser(); ap.add_argument("--tag"); ap.add_argument("--collection"); ap.add_argument("--chunks"); ap.add_argument("--wide", type=int, default=20)
a = ap.parse_args()
D = r"C:\lyn\dify-lab\data\hansu"
Q = []
for f in ["questions.json", "questions_extra.json", "questions_amb.json", "questions_gap.json"]:
    for q in json.load(open(f"{D}/{f}", encoding="utf-8")): Q.append(dict(q, set=q.get("set", "gap" if f == "questions_gap.json" else "basic")))
ROWS = [json.loads(l) for l in open(a.chunks, encoding="utf-8")]
E = Engine(a.collection); W = a.wide


def rel_fn(q):
    if q["type"] == "figure" and q.get("evidence"): return lambda t: q["evidence"] + ".png" in t
    if q["type"] in ("body", "table") and q.get("page"): return lambda t: bool(re.search(rf"\[문서 {q['page']}쪽", t))
    return None


out = []
for q in Q:
    rel = rel_fn(q)
    prod = E.search(q["question"])                                   # production: 4 + 4 -> rerank -> top 4
    qx = prod["query"]
    dh = E.qc.query_points(E.col, query=embed([qx])[0], using="dense", limit=W, with_payload=True).points
    sh = E.qc.query_points(E.col, query=query_sparse(qx), using="bm25", limit=W, with_payload=True).points
    cand = {}
    for r, p in enumerate(dh, 1): cand.setdefault(p.id, {"p": p, "d": None, "s": None})["d"] = r
    for r, p in enumerate(sh, 1): cand.setdefault(p.id, {"p": p, "d": None, "s": None})["s"] = r
    ids = list(cand); sc = rerank(qx, [cand[i]["p"].payload["content"] for i in ids])
    order = sorted(range(len(ids)), key=lambda j: -sc.get(j, -1e9))
    wide = []
    for rank, j in enumerate(order, 1):
        c = cand[ids[j]]; pl = c["p"].payload; t = pl["content"]
        wide.append({"rank": rank, "chunk_id": pl["chunk_id"], "pos": pl["position"], "page": pl["page"], "rerank": round(sc.get(j, 0), 4),
                     "dense_rank": c["d"], "sparse_rank": c["s"], "rel": bool(rel and rel(t)), "snippet": t[:220]})
    first = lambda lst: next((x for x in lst if x), None)
    rec = {"id": q["id"], "set": q["set"], "type": q["type"], "question": q["question"], "query": qx,
           "gold": (q.get("evidence") if q["type"] == "figure" else q.get("page")), "n_rel": sum(1 for r in ROWS if rel and rel(r["content"])) if rel else None,
           "prod_rank": first([c["rank"] for c in prod["chunks"] if rel and rel(c["content"])]) if rel else "na",
           "wide_rank": first([w["rank"] for w in wide if w["rel"]]) if rel else "na",
           "dense_rank": first([r for r, p in enumerate(dh, 1) if rel and rel(p.payload["content"])]) if rel else "na",
           "sparse_rank": first([r for r, p in enumerate(sh, 1) if rel and rel(p.payload["content"])]) if rel else "na",
           "n_cand": len(wide), "top": wide[:W]}
    out.append(rec)
    print(q["id"], q["type"], "prod", rec["prod_rank"], "wide", rec["wide_rank"], "dense", rec["dense_rank"], "sparse", rec["sparse_rank"], flush=True)
json.dump(out, open(f"{D}/engine/diag20_{a.tag}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", len(out))
