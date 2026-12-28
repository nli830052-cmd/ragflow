"""질문 1개가 엔진을 통과하는 모든 중간값을 캡처해 JSON으로 저장(두 매뉴얼 컬렉션 pump_ours 전용 - 반출 허용 문서).
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/trace_ask.py"""
import json, os, sys, time
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
os.environ["RAG_EXACT"] = "1"
import engine as EN
from engine import Engine, tokens, tid, embed, query_sparse, rerank
E = Engine(collection="pump_ours"); AF = E.AF
OUT = r"C:\lyn\RAGFlow\ragflow\data\scan_v\EXACT\trace.json"; res = []
for q in ["Blue Check는 어디에 쓰는 점검이야?", "9.1.5 항 펌프 몸체 분해 첫 단계는?"]:
    t = {"question": q}; qx = AF.expand_query(q); t["expanded"] = qx; t["tokens"] = tokens(qx); t["token_ids"] = [tid(x) for x in t["tokens"]]
    dv = embed([qx])[0]; t["dense_vec_dim"] = len(dv); t["dense_vec_head"] = [round(x, 4) for x in dv[:6]]
    short = lambda p: {"id": p.id, "page": p.payload["page"], "doc": p.payload["doc"], "score": round(getattr(p, "score", 0) or 0, 4), "head": p.payload["content"][:60].replace("\n", " ")}
    dh = E.qc.query_points(E.col, query=dv, using="dense", limit=40, with_payload=True).points
    sh = E.qc.query_points(E.col, query=query_sparse(qx), using="bm25", limit=40, with_payload=True).points
    t["dense_top5"] = [short(p) for p in dh[:5]]; t["bm25_top5"] = [short(p) for p in sh[:5]]
    import exact as EXM
    t["exact_terms"] = EXM.terms_of(q); t["exact_hits"] = [short(p) | {"score": None} for p in EXM.find(E, q)]
    sr = E.search(q); t["candidates"] = [{k: c[k] for k in ("rank", "page", "rerank", "dense_rank", "sparse_rank", "exact")} for c in sr["candidates"]][:12]
    t["top4"] = [{"rank": c["rank"], "page": c["page"], "rerank": c["rerank"], "chars": len(c["content"])} for c in sr["chunks"]]
    t["search_ms"] = sr["ms"]; msgs = E.messages(sr["query"], sr["chunks"]); t["prompt_system_chars"] = len(msgs[0]["content"]); t["prompt_system"] = msgs[0]["content"]; t["prompt_user"] = msgs[1]["content"]
    r = E.ask(q); t["raw"] = r["raw"]; t["stages"] = r["stages"]; t["answer"] = r["answer"]; t["cited"] = r["cited"]; t["evidence"] = [{k: (v if k != "text" else str(v)[:80]) for k, v in e.items()} for e in (r["evidence"] or [])][:4]
    t["steps"] = r["steps"]; t["prompt_tokens"] = r["prompt_tokens"]; t["gen_tokens"] = r["gen_tokens"]; t["sec"] = r["sec"]; res.append(t)
    print(q, "| top4 pages", [c["page"] for c in t["top4"]], "| sec", t["sec"], "| refused", r["refused"], flush=True)
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
