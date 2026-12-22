"""Variant of the structure-separated merged text where every table row is rewritten as a sentence carrying subject, item, value and source (table caption + page).
Output: data/hansu/merged_struct_sent.txt (+ kbfiles/hansu_합본_구조분리_표문장.txt)"""
import re, shutil
D = r"C:\lyn\dify-lab\data\hansu"
txt = open(f"{D}/merged_struct.txt", encoding="utf-8").read()
paras = txt.split("\n\n"); out = []; ntab = 0; nsent = 0
clean = lambda c: re.sub(r"\s+", " ", c).strip()
for p in paras:
    m = re.match(r"\[문서 (\d+)쪽 표\]\n(.*)", p, re.S)
    if not m: out.append(p); continue
    n = m.group(1); lines = m.group(2).split("\n")
    cap = ""; rows = []
    for L in lines:
        if L.startswith("|"):
            if re.match(r"^\|[\s\-|]+\|$", L): continue
            rows.append([clean(c) for c in L.strip().strip("|").split("|")])
        elif L.startswith("[표 구조화]"): continue
        elif L.strip() and not cap: cap = clean(L)
    cap = re.sub(r"[<>\[\]]", "", cap).strip() or "표"
    cap = re.sub(r"^(표\s*\d+-\d+)", lambda m: m.group(1).replace(" ", "") + " ", cap).strip()
    ntab += 1; sents = []
    if not rows: out.append(p); continue
    hdr = rows[0]; body = rows[1:]
    multi = sum(1 for c in hdr if c) >= 3 or (not hdr[0] and sum(1 for c in hdr if c) >= 2)
    if not multi and hdr and hdr[0]: body = rows; hdr = []     # no real header row: first row is data
    for r in body:
        r = r + [""] * (len(hdr) - len(r))
        if multi:
            lab = r[0]
            parts = [f"{hdr[i]} {r[i]}" for i in range(1, len(r)) if r[i] and r[i] != "-" and i < len(hdr) and hdr[i]]
            if lab or parts: sents.append(f"{lab}: " + ", ".join(parts) + ".")
        else:
            cells = [c for c in r if c]
            if len(cells) >= 2: sents.append(f"{' '.join(dict.fromkeys(cells[:-1]))}: {cells[-1]}.")
    if not multi and hdr and any(hdr): sents.insert(0, f"(열: {' / '.join(c for c in hdr if c)})")
    nsent += len(sents)
    out.append(f"[문서 {n}쪽 표] {cap}\n" + "\n".join(f"[{cap}, {n}쪽] {s}" for s in sents))
res = "\n\n".join(out)
open(f"{D}/merged_struct_sent.txt", "w", encoding="utf-8").write(res)
shutil.copy(f"{D}/merged_struct_sent.txt", f"{D}/kbfiles/hansu_합본_구조분리_표문장.txt")
print("tables", ntab, "sentences", nsent, "chars", len(res))
