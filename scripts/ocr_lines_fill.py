"""형광펜용 줄 좌표(ocr_lines.json)에 빠진 본문 줄을 채운다. 검색용 청크에는 있는데 좌표 목록에는 없는 줄을, 앞뒤 줄 사이의 빈 높이에 넣는다
(OCR 재실행 없음, 자리는 추정). 다시 실행해도 같은 결과 (추정 줄은 지우고 새로 만든다). Usage: python -X utf8 scripts/ocr_lines_fill.py"""
import collections, json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
import evidence as EV
D = r"C:\lyn\dify-lab\data\hansu\engine"
P = json.load(open(D + r"\ocr_lines.json", encoding="utf-8"))
text = collections.defaultdict(list)
for l in open(D + r"\chunks_C2p.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r.get("kind") == "본문": text[str(r["page"])].append(r["content"])
added = []
for pg, page in P.items():
    L = [l for l in page["lines"] if not l.get("inferred")]
    B = [EV.bigrams(l["t"]) for l in L]

    def match(s):                                   # index of the OCR line holding this chunk line, else None
        b = EV.bigrams(s)
        if len(b) < 2: return next((i for i, l in enumerate(L) if EV.norm(l["t"]) == EV.norm(s) != ""), None)
        i = max(range(len(L)), key=lambda i: len(b & B[i]) / len(b), default=None)
        return i if i is not None and len(b & B[i]) / len(b) >= 0.6 else None

    new = []
    for chunk in text.get(pg, []):
        lines = [s for s in chunk.split("\n") if EV.norm(s) and not s.startswith("[문서")]
        m = [match(s) for s in lines]
        known = [k for k, i in enumerate(m) if i is not None]
        for a, b in zip(known, known[1:]):
            gap_lines = [s for s in lines[a + 1:b] if len(EV.norm(s)) > 6]
            if not gap_lines or m[b] != m[a] + 1: continue                  # only between two lines that are neighbours in the list
            prev, nxt = L[m[a]]["b"], L[m[b]]["b"]
            n = len(gap_lines); room = nxt[1] - prev[3]; h = prev[3] - prev[1]
            if room < n * h * 0.9 or room > (n + 1) * h * 2: continue        # the empty height must fit exactly these lines
            step = room / n
            for k, s in enumerate(gap_lines):
                y = prev[3] + k * step + max(step - h, 0) / 2
                x0, x1 = min(prev[0], nxt[0]), max(prev[2], nxt[2])
                if not any(x["t"] == s for x in new): new.append({"t": s, "b": [x0, round(y, 1), x1, round(y + min(h, step), 1)], "s": 0, "inferred": True})
    # first / last line of a page: only one neighbour is known, so place the line one line pitch above / below it
    long = [l["b"] for l in L if l["b"][2] - l["b"][0] > 350]
    if long:
        x0, x1 = (sorted(b[k] for b in long)[len(long) // 2] for k in (0, 2))
        for chunk in text.get(pg, []):
            lines = [s for s in chunk.split("\n") if EV.norm(s) and not s.startswith("[문서")]
            m = [match(s) for s in lines]
            known = [k for k, i in enumerate(m) if i is not None]
            if len(known) < 2: continue
            for k, step in ((known[0], -1), (known[-1], 1)):                    # walk away from the first / last known line
                base = L[m[k]]["b"]; h = 15.5; pitch = 22
                rest = lines[:k][::-1] if step < 0 else lines[k + 1:]
                for n, s in enumerate(rest[:2], 1):
                    if len(re.findall("[가-힣]", s)) < 8 or any(x["t"] == s for x in new): break
                    y = base[1] + step * n * pitch
                    if y < 55 or y + h > page["h"] - 90: break
                    if any(abs((l["b"][1] + l["b"][3]) / 2 - (y + h / 2)) < 12 for l in L + new): break      # the place is taken
                    new.append({"t": s, "b": [x0, round(y, 1), x1, round(y + h, 1)], "s": 0, "inferred": True})
    page["lines"] = sorted(L + new, key=lambda l: (l["b"][1] + l["b"][3]) / 2) if new else L
    added += [(int(pg), x["t"]) for x in new]
json.dump(P, open(D + r"\ocr_lines.json", "w", encoding="utf-8"), ensure_ascii=False)
print("added lines", len(added), "on pages", len({p for p, _ in added}))
for p, t in sorted(added)[:200]:
    if p == 104 or len(sys.argv) > 1: print(p, t)
