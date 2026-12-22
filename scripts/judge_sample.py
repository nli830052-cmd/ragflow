"""Collect the judge-benchmark sample: 24 questions (12 wrong + 12 correct, all types) with the top-4 chunks of the current best setup
(H5 KB, hybrid + bge-reranker-v2-m3, query expansion) and the answer/grade of run H5v6fix_hyb. Output data/hansu/top20_sample.json"""
import json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from dify_api import call
import answer_fixes as AF
D = r"C:\lyn\dify-lab\data\hansu"; sq = lambda s: re.sub(r"\s+", "", s or "")
G = {r["id"]: r for r in json.load(open(f"{D}/qa_graded_gemma3n_e4b_H5v6fix_hyb.json", encoding="utf-8"))}
Q = {}
for f in ["questions.json", "questions_extra.json", "questions_amb.json", "questions_gap.json"]:
    for q in json.load(open(f"{D}/{f}", encoding="utf-8")): Q[q["id"]] = q
wrong = [i for i, r in G.items() if not r["ok"]]
right = []
cnt = {}
for i, r in sorted(G.items()):
    k = (r["type"], r["set"] == "gap")
    if r["ok"] and cnt.get(k, 0) < 2: cnt[k] = cnt.get(k, 0) + 1; right.append(i)
ids = wrong + right[:12]
ds = json.load(open(f"{D}/chunk_exp_kbs.json"))["H5_하이브리드v5_오독교정_1024"]["dataset"]
RR = {"reranking_provider_name": "langgenius/huggingface_tei/huggingface_tei", "reranking_model_name": "bge-reranker-v2-m3"}
rm = {"search_method": "hybrid_search", "reranking_enable": True, "reranking_mode": "reranking_model", "reranking_model": RR, "top_k": 4, "score_threshold_enabled": False, "score_threshold": 0}
out = []
for i in ids:
    q = Q[i]; recs = call("POST", f"/datasets/{ds}/hit-testing", {"query": AF.expand_query(q["question"]), "retrieval_model": rm}).get("records", [])
    ch = []
    for n, rr in enumerate(recs):
        c = rr["segment"]["content"]
        if q["type"] == "figure": gold = bool(q.get("evidence")) and q["evidence"] + ".png" in c
        else: ev = sq(q.get("evidence")); gold = bool(ev) and len(ev) >= 4 and ev in sq(c)
        ch.append({"id": f"c{n+1}", "text": c, "gold": gold})
    out.append({"id": i, "type": q["type"], "question": q["question"], "answer": G[i]["answer"], "answer_ok": G[i]["ok"], "chunks": ch})
    print(i, q["type"], G[i]["ok"], [c["gold"] for c in ch])
json.dump(out, open(f"{D}/top20_sample.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
