"""저장된 'Jev 있음' 답(J1on, J3가 아무 문장도 빼지 않음)에 사전 시험(judge_bench.py)의 J3 프롬프트를 적용해 다시 채점. J1·J2·답은 다시 만들지 않는다.
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/rescore_j3.py  -> data/hansu/engine/rescore_j3.json"""
import ast, json, re, sys, time
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
import judge as JG, qa_judge as J
from engine import CFG
D = r"C:\lyn\dify-lab\data\hansu"
src = open(r"C:\lyn\dify-lab\scripts\judge_bench.py", encoding="utf-8").read(); ns = {"re": re, "json": json}
exec(src[src.index("J3_SCHEMA = "):src.index("def chat(")], ns); exec(src[src.index("def j3_prompt"):src.index("res = {}")], ns)
s2 = open(r"C:\lyn\dify-lab\scripts\answer_eval.py", encoding="utf-8").read()
KEYS = ast.literal_eval(s2[s2.index("KEYS = ") + 7: s2.index("\nap = argparse")].strip())
Q = {}
for f in ["questions", "questions_extra", "questions_amb", "questions_gap"]:
    for q in json.load(open(f"{D}\{f}.json", encoding="utf-8")): Q[q["id"]] = q
CH = [json.loads(l)["content"] for l in open(D + r"\engine\chunks_C2p.jsonl", encoding="utf-8")]
sq = lambda s: re.sub(r"\s+", "", s)
rows = []
for x in json.load(open(D + r"\qa_all_gemma3n_e4b_J1on.json", encoding="utf-8")):
    q = Q[x["id"]]; a = x["answer"]; new = a; flagged = []; sec = 0
    if not JG.FIG_Q.search(x["question"]) and not J.REFUSE.search(a):
        ch = [{"text": next((c for c in CH if c.startswith(s["snippet"][:150])), s["snippet"])} for s in x["sources"]]
        t = time.time(); out = JG._chat(CFG["llm"], ns["j3_prompt"](x["question"], a, ch), ns["J3_SCHEMA"], 600); sec = round(time.time() - t, 2)
        mine = JG.sentences(a); S = (out or {}).get("sentences", [])
        bad = [m for m in mine if any(not s["supported"] and len(sq(s["text"])) > 8 and (sq(s["text"])[:20] in sq(m) or sq(m)[:20] in sq(s["text"])) for s in S)]
        flagged = [s["text"] for s in S if not s["supported"]]
        if bad:
            if len(bad) == len(mine): new = "문서에서 찾을 수 없습니다."
            else:
                for b in bad: new = new.replace(b, "")
    keys = KEYS.get(x["id"], q.get("keys", [])); body = sq(re.sub(r"!\[[^\]]*\]\([^)]*\)", "", new))
    if x["type"] == "unanswerable": ok = J.refusal_only(new)
    elif x["type"] == "ambiguous": ok = J.ambiguous_kind(new) != "단정"
    elif x["type"] == "figure": ok = x["ok"]
    else: ok = all(re.search(k, body) for k in keys)
    rows.append({"id": x["id"], "type": x["type"], "before": x["ok"], "ok": ok, "changed": new != a, "refused_by_j3": new != a and J.refusal_only(new), "flagged": flagged, "answer": new, "sec": sec})
    json.dump(rows, open(D + r"\engine\rescore_j3.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok before", sum(bool(r["before"]) for r in rows), "after", sum(bool(r["ok"]) for r in rows), "| answers changed", sum(r["changed"] for r in rows), "refused", sum(r["refused_by_j3"] for r in rows))
for r in rows:
    if r["changed"] or r["flagged"]: print(r["id"], r["type"], bool(r["before"]), "->", bool(r["ok"]), "changed" if r["changed"] else "flag only", [f[:60] for f in r["flagged"]][:3])
