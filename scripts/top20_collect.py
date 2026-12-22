"""Video-1 item 1: look at search results rank 1..20 per question (no LLM).
Same KB + search as the current best answer run (H5, hybrid + bge-reranker-v2-m3), but top_k 20 instead of 4.
For every question: the 20 chunks (rank, score, pages, kind, text) and where the gold evidence first appears.
gold = evidence phrase (spaces ignored) in the chunk; figure questions = expected image file; fallback = gold page tag.
Output data/hansu/top20.json
Usage: python -X utf8 scripts/top20_collect.py [KB] [search_method]"""
import json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from dify_api import call
import answer_fixes as AF
D = r"C:\lyn\dify-lab\data\hansu"
KB = sys.argv[1] if len(sys.argv) > 1 else "H5_하이브리드v5_오독교정_1024"
SM = sys.argv[2] if len(sys.argv) > 2 else "hybrid_search"
OUT = sys.argv[3] if len(sys.argv) > 3 else f"{D}/top20.json"
ds = json.load(open(f"{D}/chunk_exp_kbs.json"))[KB]["dataset"]
sq = lambda s: re.sub(r"\s+", "", s or "")
Q = []
for f in ["questions.json", "questions_extra.json", "questions_amb.json", "questions_gap.json"]:
    for q in json.load(open(f"{D}/{f}", encoding="utf-8")):
        Q.append(dict(q, set=q.get("set", "gap" if f == "questions_gap.json" else "basic")))
RR = {"reranking_provider_name": "langgenius/huggingface_tei/huggingface_tei", "reranking_model_name": "bge-reranker-v2-m3"}
rm = {"search_method": SM, "reranking_enable": True, "reranking_mode": "reranking_model", "reranking_model": RR, "top_k": 20,
      "score_threshold_enabled": False, "score_threshold": 0}


def kind(c):
    if "그림]" in c and ".png" in c: return "그림"
    if "[표 구조화]" in c or c.count("|") > 8: return "표"
    return "본문"


def gold_of(q, c):
    if q["type"] == "figure" and q.get("evidence"): return q["evidence"] + ".png" in c
    ev = sq(q.get("evidence"))
    if ev and len(ev) >= 4 and ev in sq(c): return True
    return False


out = []
for q in Q:
    recs = call("POST", f"/datasets/{ds}/hit-testing", {"query": AF.expand_query(q["question"]), "retrieval_model": rm}).get("records", [])
    rows = []
    for i, r in enumerate(recs):
        c = r["segment"]["content"]
        pages = [int(p) for p in re.findall(r"\[문서 (\d+)쪽", c)]
        rows.append({"rank": i + 1, "score": round(r.get("score") or 0, 4), "pages": sorted(set(pages)), "kind": kind(c), "text": c,
                     "gold_ev": gold_of(q, c), "gold_page": bool(q.get("page")) and q.get("page") in pages})
    ev_rank = next((x["rank"] for x in rows if x["gold_ev"]), None)
    pg_rank = next((x["rank"] for x in rows if x["gold_page"]), None)
    out.append({"id": q["id"], "set": q["set"], "type": q["type"], "question": q["question"], "expanded": AF.expand_query(q["question"]),
                "evidence": q.get("evidence"), "page": q.get("page"), "ev_rank": ev_rank, "page_rank": pg_rank, "rows": rows})
    print(q["id"], q["type"], "ev", ev_rank, "page", pg_rank, flush=True)
json.dump({"kb": KB, "search": SM, "rerank": "bge-reranker-v2-m3", "top_k": 20, "q": out}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", OUT, len(out))
