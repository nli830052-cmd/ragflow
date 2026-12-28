"""재순위 후보 수 30/60/100 비교(검색만): 교재 190문항 + 새 문서 131문항(scan_v_B0, scan_v_H_B0) + 두 매뉴얼 28문항. 1위 재순위 점수와 적중의 관계도 본다."""
import os, sys, json, collections, importlib.util
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
import engine as EN
from engine import Engine
V = r"C:\lyn\RAGFlow\ragflow\data\scan_v"; J = lambda p: json.load(open(p, encoding="utf-8"))
os.environ["EVAL_SET"] = "eval200"; sys.argv = ["x"]
spec = importlib.util.spec_from_file_location("e2", r"C:\lyn\dify-lab\scripts\eval200_run.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
sets = {}
sets["교재190"] = (Engine(), [(q["q"], q["lib_pages"], "tol") for q in m.questions() if q["type"] not in ("답없음", "모호") and q["lib_pages"]])
sets["새문서96"] = (Engine(collection="scan_v_B0"), [(q["question"], [q["page"]], "exact") for q in J(V + "/B0/questions.json")])
sets["홀드아웃35"] = (Engine(collection="scan_v_H_B0"), [(q["question"], [q["page"]], "exact") for q in J(V + "/H_B0/questions.json")])
ex = J(V + "/EXACT/result.json")["on"]; E_ex = Engine(collection="exact_eval"); sets["매뉴얼식별자28"] = (E_ex, [(x["q"], x["gold"], "exact") for x in ex])
CFGS = [(30, 40), (60, 80), (100, 120)]; os.environ["RAG_EXACT"] = "1"; res = {}
def hit(pages, gold, mode): return all(any((abs(p - e) <= 1) if mode == "tol" else p == e for p in pages) for e in gold) if mode == "tol" else any(p in gold for p in pages)
for nm, (E, Q) in sets.items():
    for cand, fk in CFGS:
        EN.CFG["search"]["fetch_k"] = fk; rows = []
        for q, gold, mode in Q:
            sr = E.search(q, candidates=cand); top = sr["chunks"]; pages = [c["page"] for c in top[:4] if c.get("page") is not None]
            rows.append((hit(pages, gold, mode), top[0]["rerank"] if top else 0))
        res[(nm, cand)] = rows
    print(nm, len(Q), {c: sum(1 for h, _ in res[(nm, c)] if h) for c, _ in CFGS}, flush=True)
# 1위 재순위 점수와 적중(후보 30 기준)
allr = [r for (nm, c), rows in res.items() if c == 30 for r in rows]
for lo, hi in ((0, .2), (.2, .5), (.5, .8), (.8, 1.01)):
    b = [h for h, s in allr if lo <= s < hi]; print(f"1위 점수 {lo}~{hi}: {len(b)}개 중 적중 {sum(b)}")
