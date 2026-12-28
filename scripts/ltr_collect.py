"""LTR 시험 1단계: 질문마다 검색 후보(벡터 상위 40 + 키워드 상위 40의 합집합, 최대 80개)의 점수·순위·리랭커 점수와 정답 여부를 저장한다.
질문 = 사람이 만든 정답 있는 108문항(본문·표·그림) + 생성 질문 125개. 정답 규칙은 기존 검색 지표와 같다(정답 쪽 표시가 든 조각 / 정답 그림 파일이 든 조각 / 생성 질문은 원본 조각).
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/ltr_collect.py   ->  data/hansu/ltr/features.jsonl (이어서 실행 가능)"""
import json, os, re, sys, time
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
from engine import Engine, CFG, embed, rerank, query_sparse
D = r"C:\lyn\dify-lab\data\hansu"; OUT = D + r"\ltr\features.jsonl"
E = Engine(); s = CFG["search"]; W = s["keyword_weight"]
Q = []
for f in ["questions", "questions_extra", "questions_amb", "questions_gap"]:
    for q in json.load(open(f"{D}/{f}.json", encoding="utf-8")):
        if q["type"] in ("body", "table") and q.get("page"): Q.append({"qid": q["id"], "src": "human", "type": q["type"], "question": q["question"], "gold_page": q["page"]})
        elif q["type"] == "figure" and q.get("evidence"): Q.append({"qid": q["id"], "src": "human", "type": "figure", "question": q["question"], "gold_fig": q["evidence"]})
for q in json.load(open(f"{D}/gen/questions_gen.json", encoding="utf-8")):
    Q.append({"qid": q["id"], "src": "gen", "type": q["type"], "question": q["question"], "gold_ids": q["chunk_ids"]})
done = {json.loads(l)["qid"] for l in open(OUT, encoding="utf-8")} if os.path.exists(OUT) else set()
print("questions", len(Q), "already", len(done), flush=True)


def is_gold(q, pl):
    c = pl["content"]
    if "gold_page" in q: return bool(re.search(rf"\[문서 {q['gold_page']}쪽", c))
    if "gold_fig" in q: return q["gold_fig"] + ".png" in c
    return pl["chunk_id"] in q["gold_ids"]


t0 = time.time()
with open(OUT, "a", encoding="utf-8") as out:
    for n, q in enumerate(Q, 1):
        if q["qid"] in done: continue
        qx = E.AF.expand_query(q["question"]); dv = embed([qx])[0]
        dh = E.qc.query_points(E.col, query=dv, using="dense", limit=s["fetch_k"], with_payload=True).points
        sh = E.qc.query_points(E.col, query=query_sparse(qx), using="bm25", limit=s["fetch_k"], with_payload=True).points
        cand = {}
        for key, hits in (("dense", dh), ("sparse", sh)):
            lo, hi = (min(p.score for p in hits), max(p.score for p in hits)) if hits else (0, 1)
            for r, p in enumerate(hits, 1):
                c = cand.setdefault(p.id, {"p": p, "dense_rank": 41, "sparse_rank": 41, "dense_raw": 0.0, "sparse_raw": 0.0, "dense_norm": 0.0, "sparse_norm": 0.0})
                c[key + "_rank"] = r; c[key + "_raw"] = p.score; c[key + "_norm"] = (p.score - lo) / ((hi - lo) or 1)
        ids = list(cand); sc = rerank(qx, [cand[i]["p"].payload["content"] for i in ids])
        row = {"qid": q["qid"], "src": q["src"], "type": q["type"], "question": q["question"], "query": qx, "cands": []}
        for j, i in enumerate(ids):
            c = cand[i]; pl = c["p"].payload
            row["cands"].append({"id": pl["chunk_id"], "page": pl["page"], "kind": pl.get("kind"), "len": len(pl["content"]), "dense_rank": c["dense_rank"], "sparse_rank": c["sparse_rank"],
                                 "dense_raw": round(c["dense_raw"], 5), "sparse_raw": round(c["sparse_raw"], 4), "dense_norm": round(c["dense_norm"], 4), "sparse_norm": round(c["sparse_norm"], 4),
                                 "fused": round((1 - W) * c["dense_norm"] + W * c["sparse_norm"], 4), "rerank": round(sc.get(j, -10), 4), "label": int(is_gold(q, pl)),
                                 "num_match": len(set(re.findall(r"\d+(?:\.\d+)?", qx)) & set(re.findall(r"\d+(?:\.\d+)?", pl["content"]))), "abbr_match": len({a.lower() for a in re.findall(r"[A-Za-z]{2,}", qx)} & {a.lower() for a in re.findall(r"[A-Za-z]{2,}", pl["content"])})})
        out.write(json.dumps(row, ensure_ascii=False) + "\n"); out.flush()
        if n % 20 == 0: print(n, "/", len(Q), f"{time.time() - t0:.0f}s", flush=True)
print("done", f"{time.time() - t0:.0f}s", flush=True)
