"""교재 어휘 검사(coverage.missing)에 이전 새 문서 시험 질문이 몇 개나 걸리는지. 모델 불필요."""
import sys, json
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
import coverage, engine
from engine import Engine
E = Engine(collection="hansu_lib"); D = r"C:\lyn\RAGFlow\ragflow\data"; V = D + r"\scan_v"
def load(p): return json.load(open(p, encoding="utf-8"))
sets = {"scan_q+q2(131문항)": load(D + r"\scan_q\questions.json") + load(D + r"\scan_q2\questions.json"), "펌프·밸브(16)": load(V + r"\PUMP\questions.json")}
for nm, qs in sets.items():
    hit = [q for q in qs if coverage.missing(q["question"], E.AF.colloq_terms(q["question"]))]
    print(nm, "전체", len(qs), "| 교재 어휘 검사에 걸림", len(hit))
R = {k: load(V + rf"\{k}\results.json") for k in ("B0", "H_B0")}
allr = R["B0"] + R["H_B0"]; ref = [r for r in allr if r.get("refused")]
g = [r for r in allr if coverage.missing(r["question"], E.AF.colloq_terms(r["question"]))]
print("B0 131문항: 거절", len(ref), "| 어휘 검사에 걸린 것", len(g), "| 걸렸고 실제 거절", sum(1 for r in g if r.get("refused")), "| 걸렸는데 정답쪽 상위4 있음", sum(1 for r in g if r.get("rank")))
