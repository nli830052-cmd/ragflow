"""교재(hansu_lib) 예상질문 200개: 정확 문자열 채널 끔/켬 검색 비교(답 생성 없음). 기대 쪽 모두가 상위 5개 근거의 ±1쪽 안에 있으면 일치."""
import os, sys, json, collections
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
os.environ["EVAL_SET"] = "eval200"
import importlib.util
spec = importlib.util.spec_from_file_location("e2", r"C:\lyn\dify-lab\scripts\eval200_run.py"); m = importlib.util.module_from_spec(spec); sys.argv = ["x"]; spec.loader.exec_module(m)
from engine import Engine
import exact as EXM
E = Engine(); Q = [q for q in m.questions() if q["type"] not in ("답없음", "모호") and q["lib_pages"]]
def run(on):
    os.environ["RAG_EXACT"] = "1" if on else "0"; out = []
    for q in Q:
        pg = [c["page"] for c in E.search(q["q"])["chunks"][:5] if c.get("page") is not None]
        out.append(all(any(abs(p - e) <= 1 for p in pg) for e in q["lib_pages"]))
    return out
trig = [q for q in Q if EXM.terms_of(q["q"])]
off = run(False); on = run(True)
print("질문", len(Q), "| 채널이 동작한 질문(식별자·영문 용어 포함)", len(trig), "| 끔", sum(off), "켬", sum(on))
for q, a, b in zip(Q, off, on):
    if a != b: print("변화", "좋아짐" if b else "나빠짐", q["q"][:50], EXM.terms_of(q["q"]))
print("동작한 질문 용어 예:", [EXM.terms_of(q["q"]) for q in trig[:8]])
