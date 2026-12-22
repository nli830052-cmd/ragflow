import json, re, sys
strip = lambda s: re.sub(r"\s+", "", s)
pages = [strip(p["text"]) for p in json.load(open("data/river_pages.json", encoding="utf-8"))]
g = json.load(open("eval/golden.json", encoding="utf-8"))
bad = 0
for q in g["questions"]:
    for ev in q["evidence"]:
        hit = [i+1 for i, t in enumerate(pages) if ev in t]
        ok = hit == [q["gold_page"]]
        if not ok: bad += 1
        print(("OK  " if ok else "BAD ") + q["id"], "gold", q["gold_page"], "found_on", hit[:8])
print("problems:", bad)
