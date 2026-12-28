"""Retrieval-only comparison across knowledge bases (vector + reranker, top 5) with format-neutral evidence matching:
body: evidence phrase present (spaces/commas ignored); table: all value tokens of the evidence present in ONE retrieved chunk. Figure questions excluded (kordoc has no images)."""
import json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from dify_api import call
D = r"C:\lyn\dify-lab\data\hansu"
KB = json.load(open(f"{D}/chunk_exp_kbs.json"))
names = sys.argv[1:] or ["C7_구조분리_표v3_1024", "K1_kordoc_1024", "K2_kordoc_페이지구조_1024"]
Q = json.load(open(f"{D}/questions.json", encoding="utf-8")) + json.load(open(f"{D}/questions_extra.json", encoding="utf-8"))
Q = [q for q in Q if q["type"] in ("body", "table")]
sq = lambda s: re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", s)).replace(",", "").replace("–", "-")
RR = {"reranking_provider_name": "langgenius/huggingface_tei/huggingface_tei", "reranking_model_name": "bge-reranker-v2-m3"}
def match(q, content):
    c = sq(content); ev = q["evidence"]
    if "|" in ev:
        toks = [t for t in ev.split("|") if t.strip()]
        return all(sq(t) in c for t in toks)
    return sq(ev) in c
out = {}
for nm in names:
    ds = KB[nm]["dataset"]; rows = []
    for q in Q:
        recs = call("POST", f"/datasets/{ds}/hit-testing", {"query": q["question"], "retrieval_model": {"search_method": "semantic_search", "reranking_enable": True, "reranking_mode": "reranking_model", "reranking_model": RR, "top_k": 5, "score_threshold_enabled": False, "score_threshold": 0}}).get("records", [])
        rank = next((i + 1 for i, x in enumerate(recs) if match(q, x["segment"]["content"])), None)
        rows.append({"id": q["id"], "type": q["type"], "rank": rank})
    out[nm] = rows
    h = lambda t, k: sum(1 for r in rows if (t is None or r["type"] == t) and r["rank"] and r["rank"] <= k); n = lambda t: sum(1 for r in rows if t is None or r["type"] == t)
    print(f"{nm:28s} hit@1 {h(None,1)}/{n(None)} hit@3 {h(None,3)} hit@5 {h(None,5)} | body {h('body',5)}/{n('body')} table {h('table',5)}/{n('table')}", flush=True)
json.dump(out, open(f"{D}/retrieval_compare.json", "w"), ensure_ascii=False)
