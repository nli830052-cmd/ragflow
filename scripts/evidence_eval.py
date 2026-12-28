"""Check the highlight locator on the 108 page-gold questions, using the stored engine answers (no LLM run).
hit = a highlighted line on the gold page contains the question's evidence snippet (bigram containment >= 0.6)."""
import json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
import evidence as EV
D = r"C:\lyn\dify-lab\data\hansu"
TAG = sys.argv[1] if len(sys.argv) > 1 else "F1"                    # which stored run
G = {x["id"]: x for x in json.load(open(f"{D}/qa_graded_gemma3n_e4b_{TAG}.json", encoding="utf-8"))}
Q = {}
for f in ["questions.json", "questions_extra.json", "questions_amb.json", "questions_gap.json"]:
    for q in json.load(open(f"{D}/{f}", encoding="utf-8")): Q[q["id"]] = q
rows, FIX, COMB = [], [], []
CH = [json.loads(l)["content"] for l in open(f"{D}/engine/chunks_C2p.jsonl", encoding="utf-8")]
for i, q in Q.items():
    if q["type"] not in ("body", "table") or not q.get("page") or not q.get("evidence"): continue
    g = G[i]; pages = [s["page"] for s in g["sources"] if s["page"]]
    ch = [(x["page"], next((c for c in CH if c.startswith(x["snippet"][:150])), x["snippet"])) for x in g["sources"] if x["page"]]
    cp = EV.source_pages(g["question"], g["answer"], ch)
    new = EV.fix_citation(g["answer"], pages, cp, bool(cp) and EV.page_strength(g["question"], g["answer"], ch)[cp[0]] >= 0.6)
    if new != g["answer"]: FIX.append((i, EV.cited_pages(g["answer"], list(dict.fromkeys(pages))), cp[0], q["page"]))
    cp, parts = EV.combined(g["question"], g["answer"], ch, cp)
    if parts: COMB.append(i)
    res = (EV.locate_clauses(parts) if parts else []) or EV.locate(g["question"], g["answer"], cp)
    ev = EV.bigrams(q["evidence"]); gold = q["page"]
    hit = None
    for r in res:
        if r["page"] == gold:
            if "|" in q["evidence"]:                                   # table evidence: every cell value must be inside the highlighted lines
                cells = [EV.norm(c) for c in q["evidence"].split("|") if EV.norm(c)]; T = EV.norm(r["text"]); hit = bool(cells) and all(c in T for c in cells)
            else:
                B = EV.bigrams(r["text"]); hit = bool(ev) and len(ev & B) / len(ev) >= 0.6
    rows.append({"id": i, "type": q["type"], "gold": gold, "cited": cp, "shown": [r["page"] for r in res], "on_gold_page": any(r["page"] == gold for r in res), "hit": bool(hit), "ans_ok": g["ok"], "ev": q["evidence"], "text": (res[0]["text"] if res else "")})
n = len(rows); print("questions", n)
print("cited page includes gold page:", sum(1 for r in rows if r["gold"] in r["cited"]))
print("highlight on gold page:", sum(1 for r in rows if r["on_gold_page"]), "| contains evidence:", sum(1 for r in rows if r["hit"]))
sub = [r for r in rows if r["gold"] in r["cited"]]
print("among those citing the gold page: highlight contains evidence:", sum(1 for r in sub if r["hit"]), "/", len(sub))
for t in ("body", "table"):
    s = [r for r in sub if r["type"] == t]; print(" ", t, sum(1 for r in s if r["hit"]), "/", len(s))
print("first source page = gold:", sum(1 for r in rows if r["cited"][:1] == [r["gold"]]), "| source pages per question:", round(sum(len(r["cited"]) for r in rows) / n, 2))
print("highlighted by clause (two pages or definition):", len(COMB), COMB)
print("citation rewritten:", len(FIX), "| wrong->right:", sum(1 for _, o, w, g in FIX if g not in o and w == g), "| right->wrong:", sum(1 for _, o, w, g in FIX if g in o and w != g), FIX)
json.dump(rows, open(f"{D}/engine/evidence_eval.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for r in [r for r in sub if not r["hit"]][:12]: print("MISS", r["id"], r["ev"][:30], "|", r["text"][:70])
