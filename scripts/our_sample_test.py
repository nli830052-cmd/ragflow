"""우리 엔진으로 샘플 24문항 검색 측정(같은 문서·질문). Usage: python -X utf8 scripts/our_sample_test.py"""
import json, os, sys, time
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); sys.path.insert(0, r"C:\lyn\dify-lab\scripts"); os.chdir(r"C:\lyn\dify-lab")
from engine import Engine
E = Engine(collection="sample_big"); print(E.index(r"C:\lyn\dify-lab\data\autorag\sample_big_chunks.jsonl"))
Q = json.load(open(r"C:\lyn\dify-lab\data\autorag\sample_questions.json", encoding="utf-8")); res = []
for i, q in enumerate(Q):
    t0 = time.time(); r = E.search(q["q"], top_n=5)
    chunks = r["chunks"] if isinstance(r, dict) else r
    tops = [(c["id"].split("#")[0], c["content"]) for c in chunks]
    rank = next((k + 1 for k, h in enumerate(tops) if h[0] == q["doc"]), None); kw = next((k + 1 for k, h in enumerate(tops) if q["kw"] in h[1]), None)
    res.append({**q, "rank_doc": rank, "rank_kw": kw, "top": [h[0] for h in tops], "sec": round(time.time() - t0, 2)}); print(i, q["type"], rank, kw)
json.dump(res, open(r"C:\lyn\dify-lab\data\autorag\our_sample_big.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("doc top1", sum(1 for r in res if r["rank_doc"] == 1), "top5", sum(1 for r in res if r["rank_doc"]), "kw top5", sum(1 for r in res if r["rank_kw"]), "/", len(res))
