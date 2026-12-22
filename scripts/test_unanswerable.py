"""문서(두 정비 절차서)에 답이 없는 질문 10개: 전체 파이프라인이 거절하는지, 지어내는지."""
import sys, json
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
from engine import Engine
E = Engine(collection="pump_ours")
Q = ["원심펌프의 정격 유량은 몇 m3/h야?", "글로브 밸브 한 개 가격은 얼마야?", "펌프 임펠러 재질은 뭐야?", "원심펌프 정비 주기는 몇 개월이야?", "밸브 제작사는 어디야?",
     "펌프 모터 전압은 몇 V야?", "글로브 밸브 최대 사용 온도는 몇 도야?", "펌프 베어링 교체 비용은 얼마야?", "이 밸브는 몇 년도에 설치됐어?", "정비 담당자 연락처는 어떻게 돼?"]
n_ref = 0; rows = []
for q in Q:
    a = E.ask(q); ref = bool(a.get("refused")) or "찾을 수 없" in a["answer"] or "알 수 없" in a["answer"]; n_ref += ref
    rows.append((q, ref, a["answer"][:80].replace("\n", " "), [s[0] for s in a.get("stages", [])][:1]))
for r in rows: print("거절" if r[1] else "답함 ", r[0], "|", r[2], "|", r[3])
print("RESULT 거절", n_ref, "/", len(Q))
