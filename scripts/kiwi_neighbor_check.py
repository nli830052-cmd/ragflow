"""Systematic-misread check: a word Kiwi does not know (OOV) that becomes a known Kiwi word appearing in the same
document when ONE syllable is changed to a similar-looking syllable (jamo distance <= 2). e.g. 범프(unknown) ~ 펌프(known, in doc).
Offline. Output data/hansu/kiwi_neighbor_check.json"""
import collections, json, re
from kiwipiepy import Kiwi
D = r"C:\lyn\dify-lab\data\hansu"; kiwi = Kiwi()
CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"; JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
def jamo(c):
    o = ord(c) - 0xAC00
    return (o // 588, (o % 588) // 28, o % 28) if 0 <= o < 11172 else None
def syl_dist(a, b):
    x, y = jamo(a), jamo(b)
    return 9 if not x or not y else sum(1 for i in range(3) if x[i] != y[i])
skip = ("[문서", "|", "!", "[표 구조화]")
def lines(p): return [L for L in open(p, encoding="utf-8").read().split("\n")[1:] if L.strip() and not L.startswith(skip)]
oov, known = collections.Counter(), collections.Counter(); pages = collections.defaultdict(set)
for n in range(1, 107):
    for L in lines(f"{D}/hybrid_kordoc/p{n:03d}.txt"):
        for t in kiwi.tokenize(L):
            if not re.fullmatch(r"[가-힣]{2,}", t.form) or not t.tag.startswith("NN"): continue
            (oov if t.oov else known)[t.form] += 1
            if t.oov: pages[t.form].add(n)
out = []
for w, c in oov.items():
    for v, kc in known.items():
        if len(v) != len(w) or v == w: continue
        diff = [(a, b) for a, b in zip(w, v) if a != b]
        if len(diff) == 1 and syl_dist(*diff[0]) <= 2:
            out.append({"word": w, "count": c, "known_neighbor": v, "neighbor_count": kc, "pages": sorted(pages[w])[:12]})
out.sort(key=lambda x: -x["count"])
print("OOV nouns", len(oov), "suspects", len(out), "total occurrences", sum(x["count"] for x in out))
for x in out[:40]: print(x["count"], x["word"], "~", x["known_neighbor"], f"({x['neighbor_count']})", x["pages"][:6])
json.dump(out, open(f"{D}/kiwi_neighbor_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
