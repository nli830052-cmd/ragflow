"""Controlled retrieval comparison (no LLM): knowledge base x search method, every question with a gold page/figure.
hit = gold page ([문서 N쪽] of the chunk) or gold figure file appears in the top 4 chunks. Query expansion (abbreviations) applied as in qa_run --fixes.
Output data/hansu/retrieval_matrix.json"""
import json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from dify_api import call
import answer_fixes as AF
D = r"C:\lyn\dify-lab\data\hansu"; reg = json.load(open(f"{D}/chunk_exp_kbs.json"))
KBS = sys.argv[1].split(",") if len(sys.argv) > 1 else ["H5_하이브리드v5_오독교정_1024", "H9_제목구조v4_표제목_1024"]
Q = []
for f in ["questions.json", "questions_extra.json", "questions_amb.json", "questions_gap.json"]:
    for q in json.load(open(f"{D}/{f}", encoding="utf-8")):
        if q["type"] in ("body", "table", "figure") and (q.get("page") or q["type"] == "figure"):
            Q.append(dict(q, set=q.get("set", "gap" if f == "questions_gap.json" else "basic")))
RR = {"reranking_provider_name": "langgenius/huggingface_tei/huggingface_tei", "reranking_model_name": "bge-reranker-v2-m3"}
METHODS = {"벡터+리랭커": "semantic_search", "하이브리드+리랭커": "hybrid_search"}
res = {}
for kb in KBS:
    ds = reg[kb]["dataset"]
    for mn, sm in METHODS.items():
        rm = {"search_method": sm, "reranking_enable": True, "reranking_mode": "reranking_model", "reranking_model": RR, "top_k": 4, "score_threshold_enabled": False, "score_threshold": 0}
        rows = []
        for q in Q:
            recs = call("POST", f"/datasets/{ds}/hit-testing", {"query": AF.expand_query(q["question"]), "retrieval_model": rm}).get("records", [])
            cont = [r["segment"]["content"] for r in recs]
            if q["type"] == "figure": hit = next((i + 1 for i, c in enumerate(cont) if q["evidence"] + ".png" in c), None)
            else: hit = next((i + 1 for i, c in enumerate(cont) if re.search(rf"\[문서 {q['page']}쪽", c)), None)
            rows.append({"id": q["id"], "type": "gap" if q["set"] == "gap" else q["type"], "rank": hit})
        res[f"{kb}|{mn}"] = rows
        by = {t: (sum(1 for r in rows if r["type"] == t and r["rank"]), sum(1 for r in rows if r["type"] == t)) for t in ("body", "table", "figure", "gap")}
        print(f"{kb[:12]:12s} {mn:9s} top4 {sum(1 for r in rows if r['rank'])}/{len(rows)} top1 {sum(1 for r in rows if r['rank'] == 1)} | " + " ".join(f"{t} {a}/{b}" for t, (a, b) in by.items()), flush=True)
json.dump(res, open(f"{D}/retrieval_matrix.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
