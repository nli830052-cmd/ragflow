"""Cell-level accuracy of the p93 table vs a hand-made grid (Claude's transcription, not yet reviewed by the user).
Compares whitespace-stripped text per cell for the 10 data rows x 7 columns (header row reported separately)."""
import json, re
D = r"C:\lyn\dify-lab\data\hansu"
HEAD = ["연료집합체형태", "수량", "수량", "U-235농축도(w/o)", "연료집합체당연료봉수", "연료집합체당독물질봉수", "Gd2O3농축도(w/o)"]
ROWS = [["A", "45", "45", "1.29", "236", "-", "-"], ["B", "20", "44", "2.35", "236", "-", "-"], ["B1", "8", "44", "2.36/1.28", "176/52", "8", "4"],
        ["B2", "16", "44", "2.36", "232", "4", "4"], ["C", "12", "44", "2.90/2.36", "184/52", "-", "-"], ["C1", "32", "44", "2.90/2.35", "176/52", "8", "4"],
        ["D", "12", "44", "3.34/2.87", "184/52", "-", "-"], ["D1", "8", "44", "3.33/2.85", "176/52", "8", "4"], ["D2", "24", "44", "3.33/2.90", "128/100", "8", "4"],
        ["-", "177", "177", "-", "-", "-", "-"]]
n = lambda s: re.sub(r"\s+", "", s or "")


def md_grid(path):
    rows = []
    for l in open(path, encoding="utf-8").read().split("\n"):
        if l.strip().startswith("|"):
            c = [x for x in l.strip().strip("|").split("|")]
            if all(re.fullmatch(r"\s*-+\s*", x) for x in c): continue
            rows.append([n(x) for x in c])
    return rows


src = {"Docling 배율4 (EasyOCR 글자)": md_grid(f"{D}/docling_de4/p093.md"),
       "결합A: 칸 잘라 읽기": md_grid(f"{D}/hybrid/p093_table_nl.md"),
       "결합B: 전체 OCR 후 칸 배정": md_grid(f"{D}/hybrid/p093_table_full.md"),
       "선 기반 칸 검출": md_grid(f"{D}/hybrid/p093_table_lines.md")}
res = {}
for name, g in src.items():
    ok = tot = 0; slash_ok = slash_tot = 0; dash_ok = dash_tot = 0
    for i, row in enumerate(ROWS):
        got = g[i + 1] if i + 1 < len(g) else []
        for k, want in enumerate(row):
            gv = got[k] if k < len(got) else ""
            tot += 1; ok += n(want) == gv
            if "/" in want: slash_tot += 1; slash_ok += n(want) == gv
            if want == "-": dash_tot += 1; dash_ok += gv == "-"
    hh = g[0] if g else []
    hok = sum(n(w) == (hh[k] if k < len(hh) else "") for k, w in enumerate(HEAD))
    res[name] = {"data_cells_exact": f"{ok}/{tot}", "pct": round(ok / tot, 3), "slash_cells": f"{slash_ok}/{slash_tot}", "dash_cells": f"{dash_ok}/{dash_tot}", "header_exact": f"{hok}/7"}
    print(name, res[name])
json.dump(res, open(f"{D}/table_cell_scores.json", "w"), ensure_ascii=False, indent=1)
