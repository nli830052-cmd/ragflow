"""전체 파이프라인(E.ask)이 정답 쪽을 찾고도 거절하는 문항의 단계별 출력 확인."""
import sys, json
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
from engine import Engine
E = Engine(collection="pump_ours")
Q = json.load(open(r"C:\lyn\RAGFlow\ragflow\data\scan_v\PUMP\questions.json", encoding="utf-8"))
for i in (4, 5, 9):
    a = E.ask(Q[i - 1]["question"])
    print(i, "refused", a.get("refused"), "| raw:", a.get("raw", "")[:100].replace("\n", " "), "| ans:", a["answer"][:70].replace("\n", " "))
    print("   pages", [c["page"] for c in a["chunks"]], "| keys", [k for k in a if k not in ("chunks", "answer", "raw", "question")])
    for k in ("steps", "stages", "log"):
        if a.get(k): print("  ", k, json.dumps(a[k], ensure_ascii=False)[:700])
