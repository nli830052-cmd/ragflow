"""스캔 문서 모음 시험: 색인(문서 5종 이상을 한 컬렉션에) → 자동 질문 → 검색 순위·답변 핵심어 일치·시간.
설정은 한수원 교재용 그대로(튜닝 없음). Usage: python -X utf8 scripts/offline_guard.py scripts/scan_eval_run.py [--reindex]"""
import json, os, sys, time, re
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
from engine import Engine
OUT = os.environ.get("SCAN_OUT", r"C:\lyn\RAGFlow\ragflow\data\scan_eval")
E = Engine(collection=os.environ.get("SCAN_COL", "scan_eval"))
if os.environ.get("SCAN_PROMPT") == "old": E.prompt = open("C:/lyn/dify-lab/rag_engine/prompt_v6.txt", encoding="utf-8").read()      # 교재용 프롬프트로 되돌려 비교
if "--reindex" in sys.argv:
    t = time.time(); info = E.index(f"{OUT}/chunks.jsonl"); info["sec"] = round(time.time() - t, 1); json.dump(info, open(f"{OUT}/index_info.json", "w"), ensure_ascii=False); print("index", info, flush=True)
qs = json.load(open(f"{OUT}/questions.json", encoding="utf-8")); res = []
norm = lambda s: re.sub(r"[\s·,.\-()\[\]]", "", s).lower()
for q in qs:
    t = time.time()
    try:
        sr = E.search(q["question"]); pages = [c.get("page") for c in sr["chunks"]]
        gold = q.get("pages") or [q["page"]]; rank = next((i + 1 for i, pgx in enumerate(pages) if pgx in gold), None)
        docs_hit = sum(1 for c in sr["chunks"] if c.get("doc") == q["doc"])
        a = E.ask(q["question"]); ans = a.get("answer", "") if isinstance(a, dict) else str(a)
        refused = "찾을 수 없" in ans or "알 수 없" in ans
        keyhit = sum(1 for k in q["keys"] if norm(k) in norm(ans)); ok = (keyhit == len(q["keys"])) and not refused
        res.append({**q, "rank": rank, "doc_in_top4": docs_hit, "answer": ans, "refused": refused, "keyhit": keyhit, "ok": ok, "sec": round(time.time() - t, 1)})
    except Exception as e: res.append({**q, "error": str(e)[:120]})
    print(q["id"], q["doc"], "rank", res[-1].get("rank"), "ok", res[-1].get("ok"), res[-1].get("sec"), flush=True)
json.dump(res, open(f"{OUT}/results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
n = len(res); print("done", n, "| retrieval@4", sum(1 for r in res if r.get("rank")), "| answer ok", sum(1 for r in res if r.get("ok")))
