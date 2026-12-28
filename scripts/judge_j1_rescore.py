"""Re-score J1 v2 judgments (no new LLM calls) with a tolerant evidence check:
the judge paraphrases a little ('2,815MIWth' -> '2,825 MWt', reordered figure labels), so exact-substring checking dropped true evidence.
v2b check: quote tokens (numbers, Hangul/Latin words >= 2 chars) -> pass if every number in the quote is in the chunk and at least one number exists,
or if >= 60% of the word tokens are in the chunk. A chunk the judge skipped (no judgment) is KEPT (dropping true evidence costs more than keeping noise)."""
import json, re
D = r"C:\lyn\dify-lab\data\hansu"
R = json.load(open(f"{D}/judge_j1_v2.json", encoding="utf-8")); S = {s["id"]: s for s in json.load(open(f"{D}/top20_sample.json", encoding="utf-8"))}
norm = lambda s: re.sub(r"[\s,]", "", (s or "")).lower()


def evidence_ok(quote, chunk):
    c = norm(chunk); toks = re.findall(r"[0-9]+(?:\.[0-9]+)?|[가-힣]{2,}|[A-Za-z]{2,}", quote or "")
    nums = [t for t in toks if t[0].isdigit()]; words = [t for t in toks if not t[0].isdigit()]
    if nums and all(norm(n) in c for n in nums): return True
    return bool(words) and sum(1 for w in words if norm(w) in c) / len(words) >= 0.6


for r in R["rows"]:
    for c in r["cells"]:
        text = next(k["text"] for k in S[r["id"]]["chunks"] if k["id"] == c["id"])
        if c["v2_model"] is None: c["v2b"] = True; continue
        c["v2b"] = bool(c["v2_model"]) and evidence_ok(c["quote"], text)
C = [c for r in R["rows"] for c in r["cells"]]
st = lambda k: {"gold_kept": sum(1 for c in C if c["gold"] and c[k]), "gold_dropped": sum(1 for c in C if c["gold"] and not c[k]),
                "wrong_kept": sum(1 for c in C if not c["gold"] and c[k]), "wrong_dropped": sum(1 for c in C if not c["gold"] and not c[k])}
R["summary"]["v2b"] = st("v2b"); print(json.dumps({k: R["summary"][k] for k in ("v1", "v2", "v2b")}, ensure_ascii=False))
for r in R["rows"]:
    for c in r["cells"]:
        if c["gold"] and not c["v2b"]: print("gold dropped", r["id"], c["id"], c["quote"][:80])
json.dump(R, open(f"{D}/judge_j1_v2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
