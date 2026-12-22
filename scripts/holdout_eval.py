"""확인용 질문(사람 검토 35개)을 한 번만 채점한다. 엔진을 이 질문들로 고치지 않는다. 멀티턴은 화면과 같게 최근 3턴을 넘긴다.
채점: 본문·표·다른 표현·짧은 질문·멀티턴 = 정답 키 모두 포함 / 답 없음 = 거절 문구만 / 모호 = 되묻기 또는 두 가지 이상 나열.
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/holdout_eval.py [tag]  -> data/hansu/holdout/result_<tag>.json"""
import json, os, re, statistics, sys, time
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
import qa_judge as J
from engine import Engine
D = os.environ.get("QDIR", r"C:\lyn\dify-lab\data\hansu\holdout");   # QDIR=data/books/b12/eval for 1권 2부
tag = sys.argv[1] if len(sys.argv) > 1 else "F2"
Q = json.load(open(D + "\\" + os.environ.get("QSET", "questions_holdout.json"), encoding="utf-8"))   # QSET=questions_holdout_v2.json for the 2nd set
E = Engine(); E.ask("RCP 몇 단이야?")                    # warm-up, not scored
out = []
for q in Q:
    hist = []
    for t in q.get("turns") or [q["question"]]:
        r = E.ask(t, history=hist); hist.append({"q": r["question"], "a": r["answer"][:200], "asked_back": r["asked_back"]})
    a = r["answer"]; s = re.sub(r"\s+", "", re.sub(r"!\[[^\]]*\]\([^)]*\)", "", a))
    if q["type"] == "unanswerable": ok = J.refusal_only(a)
    elif q["type"] == "ambiguous": ok = J.ambiguous_kind(a) != "단정"
    elif q["type"] == "figure": ok = any(re.search(q["keys"][0], u) for u in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", a))   # the expected figure file is shown
    else: ok = all(re.search(k, s) or re.search(k, a) for k in q["keys"])   # keys with a space ('두 대') are checked against the spaced answer too
    pages = [c["page"] for c in r["chunks"]]
    out.append({"id": q["id"], "type": q["type"], "question": q["question"], "resolved": r["question"], "how": r.get("resolved_by", ""), "answer": a, "ok": ok,
                "gold_page": q["page"], "in_top4": (q["page"] in pages) if q["page"] else None, "pages": pages, "sec": r["sec"]})
    print("O" if ok else "X", q["id"], q["type"], "|", q["question"][:40], "|", a.replace("\n", " ")[:90], f"{r['sec']}s", flush=True)
json.dump(out, open(fr"{D}\result_{tag}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
T = list(dict.fromkeys(x["type"] for x in out))
print("ok", sum(x["ok"] for x in out), "/", len(out), {t: f"{sum(x['ok'] for x in out if x['type'] == t)}/{sum(x['type'] == t for x in out)}" for t in T},
      "| gold page in top4", sum(bool(x["in_top4"]) for x in out if x["in_top4"] is not None), "/", sum(x["in_top4"] is not None for x in out), "| median", statistics.median(x["sec"] for x in out))
