"""질문 분해 시험: 한 질문에 서로 다른 사실 2개를 묻는 질문 24개. 정답 쪽 2개가 모두 상위 4개 근거에 있어야 적중.
방식: 분해 없음 / 규칙 / gemma3n:e4b / qwen3:8b.  Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/decomp_eval.py"""
import os, sys, json, time
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
os.environ["RAG_EXACT"] = "1"
from engine import Engine
import decompose as D
G, P = 10000, 11000
Q = [("글로브밸브 Match Mark는 왜 하고, Blue Check는 어디에 써?", [G+5, G+6]), ("펌프 성능시험 첫 단계와 축 휨 측정 방법을 알려줘", [P+9, P+6]),
     ("TBM은 언제 하고 Self-Check 4단계는 뭐야?", [G+2, G+4]), ("밸브 몸체 분해 첫 단계와 조립 순서는?", [G+5, G+8]), ("펌프 몸체 분해 첫 단계랑 조립 순서 알려줘", [P+6, P+8]),
     ("중량물 취급 전에 뭘 하고, 이물질유입방지 구역설정은 어떤 절차서를 따라?", [G+4, G+3]), ("디스크 시트 점검 방법과 자력밀봉식 가스켓 점검은?", [G+6, G+7]),
     ("임펠러 케이싱 링 간극 측정과 축 검사 항목이 뭐야?", [P+7, P+6]), ("Jack-Up 볼트는 뭐하는 거고 Pressure Seal 보닛은 어떻게 분해해?", [G+6, G+6]),
     ("P.T Check는 누가 확인하고 성능시험은 어떻게 시작해?", [P+7, P+9])]
def hit(res, gold): pg = {c["page"] for c in res["chunks"][:4]}; return all(g in pg for g in gold)
E = Engine(collection="exact_eval"); out = {}
for name, fn in (("없음", lambda q: [q]), ("규칙", D.split_rules), ("gemma3n", lambda q: D.split_llm(q, "gemma3n:e4b")), ("qwen3:8b", lambda q: D.split_llm(q, "qwen3:8b"))):
    t0 = time.time(); ok = 0; rows = []
    for q, gold in Q:
        parts = fn(q); r = D.search_multi(E, q, parts); h = hit(r, gold); ok += h; rows.append((q, parts, h))
    out[name] = rows; print(f"{name:9s} 적중 {ok}/{len(Q)}  분해된 질문 {sum(1 for _, p, _ in rows if len(p) > 1)}개  {time.time()-t0:.0f}초", flush=True)
json.dump(out, open(r"C:\lyn\RAGFlow\ragflow\data\scan_v\EXACT\decomp.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
