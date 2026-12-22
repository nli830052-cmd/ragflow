"""Which retrieval setting finds the gold page for the failing questions? (no LLM)"""
import json, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from dify_api import call
D = r"C:\lyn\dify-lab\data\hansu"; ds = json.load(open(f"{D}/chunk_exp_kbs.json"))["H5_하이브리드v5_오독교정_1024"]["dataset"]
Q = {}
for f in ["questions.json", "questions_extra.json", "questions_amb.json", "questions_gap.json"]:
    for q in json.load(open(f"{D}/{f}", encoding="utf-8")): Q[q["id"]] = q
FAIL = [60, 63, 73, 82, 109, 120, 122, 124, 33, 41, 78, 46, 88, 93, 86]
RR = {"reranking_provider_name": "langgenius/huggingface_tei/huggingface_tei", "reranking_model_name": "bge-reranker-v2-m3"}
S = {"벡터+리랭커 top4": {"search_method": "semantic_search", "reranking_enable": True, "reranking_mode": "reranking_model", "reranking_model": RR, "top_k": 4},
     "하이브리드+리랭커 top4": {"search_method": "hybrid_search", "reranking_enable": True, "reranking_mode": "reranking_model", "reranking_model": RR, "top_k": 4},
     "하이브리드+리랭커 top6": {"search_method": "hybrid_search", "reranking_enable": True, "reranking_mode": "reranking_model", "reranking_model": RR, "top_k": 6},
     "벡터+리랭커 top6": {"search_method": "semantic_search", "reranking_enable": True, "reranking_mode": "reranking_model", "reranking_model": RR, "top_k": 6}}
res = {}
for i in FAIL:
    q = Q[i]; gp = q.get("page"); row = {}
    for name, rm in S.items():
        recs = call("POST", f"/datasets/{ds}/hit-testing", {"query": q["question"], "retrieval_model": dict(rm, score_threshold_enabled=False, score_threshold=0)}).get("records", [])
        pages = []
        for r in recs:
            c = r["segment"]["content"]; import re; m = re.match(r"\[문서 (\d+)쪽", c); pages.append(int(m.group(1)) if m else None)
        row[name] = (gp in pages, pages)
    res[i] = row
    print(f"#{i} gold {gp} | " + " | ".join(f"{k}: {'O' if v[0] else '.'} {v[1]}" for k, v in row.items()), flush=True)
for k in S: print(k, sum(1 for i in FAIL if res[i][k][0]), "/", len(FAIL))
