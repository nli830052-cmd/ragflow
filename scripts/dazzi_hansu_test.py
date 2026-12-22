"""Dazzi(AutoRAG) 엔진 검색 단계로 한수원 예상질문 5개 측정. Usage: python -X utf8 scripts/dazzi_hansu_test.py"""
import json, os, re, subprocess, time
H = os.path.expanduser("~/.autorag")
env = dict(os.environ, AUTORAG_HOME=H, AUTORAG_CONFIG=H + r"\config.json", NODE_NO_WARNINGS="1", AUTORAG_PROVIDER_LOCAL_SERVER_API_KEY="ollama")
A = r"C:\lyn\autorag-lab\node_modules\.bin\autorag.cmd"
Q = [("Q001", "가압경수로형 원전은 어느 정도 농축된 우라늄을 연료로 쓰나요?", "원자력계통기초I_9쪽.md", "2~5"),
     ("Q009", "주증기안전밸브는 어떤 원리로 열리나요?", "원자력계통기초II-1_2015쪽.md", "스프링"),
     ("Q015", "주발전기 회전자와 고정자는 각각 어떤 방식으로 냉각하나요?", "원자력계통기초II-2_3020쪽.md", "수소"),
     ("Q020", "순환수계통의 기능은?", "원자력계통기초III-1_4107쪽.md", "잠열"),
     ("Q029", "총 노심 우회 유량은 몇 %인가요?", "원자력계통기초I_41쪽.md", "3.00")]
res = []
for qid, q, doc, kw in Q:
    t0 = time.time()
    p = subprocess.run([A, "lite", "retrieve", q, "--top-k", "5", "--json"], capture_output=True, text=True, encoding="utf-8", env=env, cwd=r"C:\lyn\dazzi-app\ws_hansu", timeout=400)
    try: j = json.loads(p.stdout[p.stdout.index("{"):])
    except Exception: res.append({"id": qid, "q": q, "err": (p.stderr or p.stdout)[-300:]}); print(qid, "ERR", (p.stderr or p.stdout)[-200:]); continue
    hits = [(os.path.basename(r["source"]), r.get("method"), r["content"]) for r in j.get("results", [])]
    rd = next((k + 1 for k, h in enumerate(hits) if h[0] == doc), None); rk = next((k + 1 for k, h in enumerate(hits) if kw in h[2]), None)
    res.append({"id": qid, "q": q, "gold": doc, "rank_doc": rd, "rank_kw": rk, "top": [h[0] for h in hits], "methods": sorted({h[1] for h in hits}), "snippet": (hits[0][2][:160] if hits else ""), "sec": round(time.time() - t0, 1)})
    print(qid, "doc@", rd, "kw@", rk, f"{time.time()-t0:.0f}s", [h[0] for h in hits][:3])
json.dump(res, open(r"C:\lyn\dify-lab\data\autorag\dazzi_hansu5.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
