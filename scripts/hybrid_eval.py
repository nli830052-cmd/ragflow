"""Retrieval-only comparison on one KB: vector+rerank vs hybrid (vector + keyword) +rerank vs hybrid weighted-score, via Dify hit-testing.
Uses evidence phrases (spaces ignored) for body/table and the expected image file for figure questions. env DIFY_EMAIL, DIFY_PASSWORD"""
import json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from dify_api import call
D = r"C:\lyn\dify-lab\data\hansu"
kb = sys.argv[1] if len(sys.argv) > 1 else "C7_구조분리_표v3_1024"
ds = json.load(open(f"{D}/chunk_exp_kbs.json"))[kb]["dataset"]
Q = json.load(open(f"{D}/questions.json", encoding="utf-8")) + json.load(open(f"{D}/questions_extra.json", encoding="utf-8"))
Q = [q for q in Q if q["type"] in ("body", "table", "figure")]
sq = lambda s: re.sub(r"\s+", "", s).replace(",", "")
RR = {"reranking_provider_name": "langgenius/huggingface_tei/huggingface_tei", "reranking_model_name": "bge-reranker-v2-m3"}
MODES = {
    "벡터+리랭커": {"search_method": "semantic_search", "reranking_enable": True, "reranking_mode": "reranking_model", "reranking_model": RR},
    "하이브리드+리랭커": {"search_method": "hybrid_search", "reranking_enable": True, "reranking_mode": "reranking_model", "reranking_model": RR},
    "키워드만": {"search_method": "full_text_search", "reranking_enable": False},
    "하이브리드(가중치)": {"search_method": "hybrid_search", "reranking_enable": False, "reranking_mode": "weighted_score", "weights": {"vector_setting": {"vector_weight": 0.5, "embedding_provider_name": "langgenius/huggingface_tei/huggingface_tei", "embedding_model_name": "bge-m3"}, "keyword_setting": {"keyword_weight": 0.5}}},
}
res = {}
for name, rm in MODES.items():
    rows = []
    for q in Q:
        body = {"query": q["question"], "retrieval_model": {**rm, "top_k": 5, "score_threshold_enabled": False, "score_threshold": 0}}
        try: recs = call("POST", f"/datasets/{ds}/hit-testing", body).get("records", [])
        except Exception as e: print(name, "ERR", str(e)[:150]); rows = None; break
        cont = [sq(x["segment"]["content"]) for x in recs]
        key = (q["evidence"] + ".png") if q["type"] == "figure" else sq(q["evidence"])
        rank = next((i + 1 for i, c in enumerate(cont) if key in c), None)
        rows.append({"id": q["id"], "type": q["type"], "rank": rank})
    if rows is None: continue
    res[name] = rows
    def hit(t, k): xs = [r for r in rows if t is None or r["type"] == t]; return sum(1 for r in xs if r["rank"] and r["rank"] <= k), len(xs)
    print(f"{name:12s} hit@1 {hit(None,1)} hit@3 {hit(None,3)} hit@5 {hit(None,5)} | " + " ".join(f"{t}:{hit(t,5)[0]}/{hit(t,5)[1]}" for t in ("body", "table", "figure")), flush=True)
json.dump({"kb": kb, "results": res}, open(f"{D}/hybrid_eval_{kb[:2]}.json", "w", encoding="utf-8"), ensure_ascii=False)
