"""판정 모델 기준 확률을 시험 50문항 밖의 문항(개발용)으로 맞춘다.
 J1: 검색 상위 4조각 중 정답 쪽 조각을 남기는 쪽(재현율 95% 이상 중 가장 높은 기준)
 J2: 정답 쪽이 든 조각 묶음 vs 다른 질문의 조각 묶음(정확도가 가장 높은 기준)
 J3: 맞은 답의 문장+자기 조각 vs 같은 문장+다른 질문의 조각(정확도가 가장 높은 기준)
Usage: RAG_JUDGE=laya|kev .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/dm_calibrate.py"""
import json, os, random, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from engine import Engine
import judge as JG, judge_dm as D
HD = r"C:\lyn\dify-lab\data\hansu"; B = os.environ["RAG_JUDGE"]
test = set(json.load(open(r"C:\lyn\dify-lab\data\manual\ids50.json")))
Q = []
for f in ["questions.json", "questions_extra.json", "questions_amb.json", "questions_gap.json"]: Q += json.load(open(f"{HD}/{f}", encoding="utf-8"))
d0 = {x["id"]: x for x in json.load(open(f"{HD}/qa_all_gemma3n_e4b_D0.json", encoding="utf-8"))}
dev = [q for q in Q if q["id"] not in test and q["type"] in ("body", "table") and q.get("page")]
random.seed(1); random.shuffle(dev); dev = dev[:40]
E = Engine(); j1, j2, j3 = [], [], []; allch = []
for q in dev:
    sr = E.search(q["question"]); ch = sr["chunks"]; allch.append((q, ch))
for k, (q, ch) in enumerate(allch):
    other = allch[(k + 7) % len(allch)][1]
    for c in ch: j1.append((D.noul(f"질문: {q['question']}\n\n문서 조각:\n{c['content'][:D.CHUNK_CHARS]}", D.Q1), bool(re.search(rf"\[문서 {q['page']}쪽", c["content"]))))
    if any(re.search(rf"\[문서 {q['page']}쪽", c["content"]) for c in ch):
        j2.append((D.noul(f"질문: {q['question']}\n\n[문서]\n" + "\n\n".join(c["content"][:D.CHUNK_CHARS] for c in ch), D.Q2), True))
        j2.append((D.noul(f"질문: {q['question']}\n\n[문서]\n" + "\n\n".join(c["content"][:D.CHUNK_CHARS] for c in other), D.Q2), False))
    r = d0.get(q["id"])
    if r and r["ok"]:
        for s in JG.sentences(r["answer"])[:2]:
            j3.append((D.noul(f"[문서]\n" + "\n\n".join(c["content"][:D.CHUNK_CHARS] for c in ch) + f"\n\n답변 문장: {s}", D.Q3), True))
            j3.append((D.noul(f"[문서]\n" + "\n\n".join(c["content"][:D.CHUNK_CHARS] for c in other) + f"\n\n답변 문장: {s}", D.Q3), False))
grid = [i / 100 for i in range(5, 96, 5)]
def acc(S, t): return sum((p >= t) == y for p, y in S) / len(S)
pos = [p for p, y in j1 if y]; neg = [p for p, y in j1 if not y]
t1 = max([t for t in grid if sum(p >= t for p in pos) / len(pos) >= 0.95] or [0.05])
t2 = max(grid, key=lambda t: (acc(j2, t), -abs(t - 0.5))); t3 = max(grid, key=lambda t: (acc(j3, t), -abs(t - 0.5)))
out = {"backend": B, "dev_questions": len(dev), "n": [len(j1), len(j2), len(j3)], "t1": t1, "t2": t2, "t3": t3,
       "j1_pos_median": sorted(pos)[len(pos) // 2], "j1_neg_median": sorted(neg)[len(neg) // 2],
       "j1_recall_at_t1": sum(p >= t1 for p in pos) / len(pos), "j1_drop_neg_at_t1": sum(p < t1 for p in neg) / len(neg), "j2_acc": acc(j2, t2), "j3_acc": acc(j3, t3),
       "j1_acc_at_0.5": acc(j1, 0.5), "j2_acc_at_0.5": acc(j2, 0.5), "j3_acc_at_0.5": acc(j3, 0.5)}
json.dump(out, open(rf"C:\lyn\dify-lab\data\manual\calib_{B}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(out)
