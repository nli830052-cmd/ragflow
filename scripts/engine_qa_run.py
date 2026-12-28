"""Reproduction test of the own engine (Day 1 ③): the 128 questions through rag_engine (no Dify), same auto-check as qa_run.py.
  retrieval: hit = gold page ([문서 N쪽]) or gold figure file in the top-4 chunks (same rule as retrieval_matrix.py)
  answer   : keys / figure url; refusal and ask-back by qa_judge.py
Output data/hansu/qa_all_gemma3n_e4b_<tag>.json (same format as the Dify runs, so grade_answers.py works) + retrieval ranks.
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/engine_qa_run.py --tag E1 [--retrieval-only]"""
import argparse, ast, json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from engine import Engine, CFG
import qa_judge as J
ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="E1"); ap.add_argument("--retrieval-only", action="store_true"); ap.add_argument("--collection", default=None)
ap.add_argument("--ids", default=None); ap.add_argument("--jev", action="store_true"); ap.add_argument("--candidates", type=int, default=None); ap.add_argument("--keyword-weight", type=float, default=None); a = ap.parse_args()
D = r"C:\lyn\dify-lab\data\hansu"
src = open(r"C:\lyn\dify-lab\scripts\answer_eval.py", encoding="utf-8").read()
FIGS = lambda q: [q["evidence"]] + q.get("also_figs", []) if q.get("evidence") else []   # also_figs: other figures of the same thing in the textbook
KEYS = ast.literal_eval(src[src.index("KEYS = ") + 7: src.index("\nap = argparse")].strip())
Q = []
for f in ["questions.json", "questions_extra.json", "questions_amb.json", "questions_gap.json"]:
    for q in json.load(open(f"{D}/{f}", encoding="utf-8")): Q.append(dict(q, set=q.get("set", "gap" if f == "questions_gap.json" else "basic")))
if a.ids: _ids = set(json.load(open(a.ids))); Q = [q for q in Q if q["id"] in _ids]
IMG = re.compile(r"!\[[^\]]*\]\((http[^)]+)\)")
E = Engine(a.collection)
if a.candidates: CFG["search"]["candidates"] = a.candidates
if a.keyword_weight is not None: CFG["search"]["keyword_weight"] = a.keyword_weight
print("engine", E.col, CFG["search"], CFG["llm"]["model"], flush=True)


def gold_rank(q, chunks):
    if q["type"] == "figure": return next((c["rank"] for c in chunks if any(e + ".png" in c["content"] for e in FIGS(q))), None)
    if q["type"] in ("body", "table") and q.get("page"): return next((c["rank"] for c in chunks if re.search(rf"\[문서 {q['page']}쪽", c["content"])), None)
    return "na"


out = []
for q in Q:
    if a.retrieval_only:
        sr = E.search(q["question"]); rk = gold_rank(q, sr["chunks"])
        out.append({"id": q["id"], "set": q["set"], "type": q["type"], "retrieval_rank": rk, "search_ms": sr["ms"]}); continue
    try:
        r = E.ask(q["question"], a.jev); fin = r["answer"]; chunks = r["chunks"]; sec = r["sec"]
    except Exception as e:
        r, fin, chunks, sec = {}, f"[ERROR] {e}", [], 0
    imgs = IMG.findall(fin); s = re.sub(r"\s+", "", IMG.sub("", fin))
    keys = KEYS.get(q["id"], q.get("keys", []))
    if q["type"] == "figure": ok = any(f"http://127.0.0.1:8099/{e}.png" in imgs for e in FIGS(q))
    elif q["type"] == "unanswerable": ok = J.refusal_only(fin)
    elif q["type"] == "ambiguous": ok = bool(fin) and J.ambiguous_kind(fin) != "단정"
    else: ok = bool(fin) and all(re.search(k, s) or re.search(k, IMG.sub("", fin)) for k in keys)   # keys with a space ('두 대') are checked against the spaced answer too
    srcs = [{"page": c["page"], "score": c["rerank"], "snippet": c["content"][:160]} for c in chunks]
    out.append({"id": q["id"], "set": q["set"], "type": q["type"], "style": q.get("style", ""), "question": q["question"], "answer": fin, "images": imgs, "ok": ok,
                "gold_page": q.get("page"), "prompt": "v6", "kb": E.col, "fixes": True, "engine": "own", "sources": srcs, "sec": sec,
                "retrieval_rank": gold_rank(q, chunks), "search_ms": r.get("search_ms"), "prompt_tokens": r.get("prompt_tokens"), "jev": r.get("jev")})
    print(q["id"], q["type"], "OK" if ok else "-", f"{sec:.0f}s", "rank", out[-1]["retrieval_rank"], flush=True)
    json.dump(out, open(f"{D}/qa_all_gemma3n_e4b_{a.tag}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if a.retrieval_only:
    json.dump(out, open(f"{D}/engine/retrieval_{a.tag}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
rr = [x for x in out if x.get("retrieval_rank") != "na"]
print("done", len(out), "| answer ok", sum(1 for x in out if x.get("ok")), "| retrieval @4", sum(1 for x in rr if x["retrieval_rank"]), "/", len(rr), flush=True)
