"""Kiwi typo-correction check on the final output: words Kiwi would correct (e.g. 범프 -> 펌프), whole volume. Offline.
Validation: the same check on our OCR, compared with kordoc reading as reference (does a correction point to a real error?)."""
import collections, json, re
from kiwipiepy import Kiwi
D = r"C:\lyn\dify-lab\data\hansu"; kiwi = Kiwi()
skip = ("[문서", "|", "!", "[표 구조화]")
def body(p): return [L for L in open(p, encoding="utf-8").read().split("\n")[1:] if L.strip() and not L.startswith(skip)]
def fixes(line):
    out = []
    for t in kiwi.tokenize(line, typos="basic_with_continual_and_lengthening"):
        if t.typo_cost > 0 and re.search(r"[가-힣]", t.form):
            raw = line[t.start:t.start + t.len]
            if raw != t.form and re.search(r"[가-힣]", raw): out.append((raw, t.form))
    return out
res = collections.Counter(); where = collections.defaultdict(set)
for n in range(1, 107):
    for L in body(f"{D}/hybrid_kordoc/p{n:03d}.txt"):
        for raw, fix in fixes(L): res[(raw, fix)] += 1; where[(raw, fix)].add(n)
top = [{"raw": r, "fix": f, "count": c, "pages": sorted(where[(r, f)])[:12]} for (r, f), c in res.most_common()]
print("distinct corrections", len(top), "total", sum(res.values()))
for x in top[:40]: print(x["count"], x["raw"], "->", x["fix"], x["pages"][:6])
json.dump(top, open(f"{D}/kiwi_typo_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
