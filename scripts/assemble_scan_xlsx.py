"""양면 스캔 PDF(44쪽)의 전체 읽기 결과(all44.json)를 문서(붙임)별 시트로 조립한다.
Usage: python -X utf8 scripts/assemble_scan_xlsx.py <all44.json> <titles.json> <out.xlsx>
- 제목이 읽힌 쪽부터 다음 제목 쪽 전까지 = 한 문서 = 한 시트(PBS 열이 있는 문서는 분야|FBS|PBS|설계역무)
- 점검할 칸 노란색, 원본 쪽(PDF 쪽) 마지막 행 아래 초록 선, 흔한 글자 오인식은 자동 교정하고 '자동 교정 내역' 시트에 남김"""
import sys, re, json, collections
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
DUMP, TIT, OUT = sys.argv[1:4]; USER = sys.argv[4] if len(sys.argv) > 4 else None       # USER: 사람이 고친 이전 엑셀(선택)
rows = json.load(open(DUMP, encoding="utf-8")); titles = {int(k): v for k, v in json.load(open(TIT, encoding="utf-8")).items() if v.strip()}
CONF = [("I", "L"), ("I", "R"), ("I", "1"), ("L", "1"), ("O", "0"), ("O", "D"), ("S", "5"), ("B", "8"), ("U", "I"), ("C", "G"), ("H", "N"), ("E", "F"), ("Q", "O")]
CS = {frozenset(p) for p in CONF}
src_ = open(r"C:\lyn\dify-lab\scripts\scan_table_to_xlsx.py", encoding="utf-8").read()
ns_ = {"re": re}; exec("def fix_zero" + src_.split("def fix_zero")[1].split("def fix_field")[0], ns_); fix_zero = ns_["fix_zero"]
learned = {}; reviewed = set()                                                       # 사람이 고친 설계역무 행(자동 교정 대상에서 뺌)
if USER:                                                               # 같은 행을 FBS 순서로 맞춰, 사람이 고친 글자를 우선 적용하고 확인한 칸은 노란색을 지운다
    import difflib
    from openpyxl import load_workbook
    uw = load_workbook(USER).worksheets[0]; urows = []
    for r in uw.iter_rows(min_row=3):
        if r[0].value is None and r[1].value is None and r[2].value is None: continue
        ylw = {k for k, c in zip(("분야", "FBS", "설계역무"), r[:3]) if str(c.fill.fgColor.rgb).endswith("FFF200")}
        urows.append((str(r[0].value or ""), str(r[1].value or ""), str(r[2].value or ""), ylw))
    # 사용자가 고치기 전에 내가 만든 엑셀을 다시 만들어(v2 단면 22쪽 + 뒷면 22쪽, 쪽 순서) 실제로 고친 단어만 배운다
    bw = load_workbook(r"C:\Users\user\Documents\Scan\도면FBS별_분야_FBS_설계역무_추출_v2.xlsx").worksheets[0]; brows = [r[2] for r in bw.iter_rows(min_row=3, values_only=True)]
    COUNTS = [35, 14, 23, 23, 23, 15, 34, 34, 34, 34, 34, 33, 33, 34, 33, 32, 32, 33, 35, 29, 33, 35]; old_pg = {}; k_ = 0
    for n_, c_ in enumerate(COUNTS, 1): old_pg[n_] = brows[k_:k_ + c_]; k_ += c_
    even_ = {}
    for r_ in json.load(open(r"C:\lyn\dify-lab\data\scan_x\new_even.json", encoding="utf-8")): even_.setdefault(r_[0], []).append(r_[3])
    base = []
    for pg_ in range(1, 45): base += old_pg[(pg_ + 1) // 2] if pg_ % 2 else even_.get(pg_, [])
    if len(base) == len(urows):
        for b_, u_ in zip(base, urows):
            b_, uu_ = fix_zero(b_ or ""), fix_zero(u_[2])                  # 기계적 보정은 양쪽에 똑같이 적용한 뒤 사람이 고친 것만 비교
            x_, y_ = b_.split(), uu_.split()
            if b_ != uu_ and len(x_) == len(y_):
                for xw, yw in zip(x_, y_):
                    if xw != yw and re.fullmatch(r"[A-Za-z]{4,}", xw) and re.fullmatch(r"[A-Za-z]{4,}", yw) and difflib.SequenceMatcher(None, xw, yw).ratio() >= 0.7: learned[xw] = yw
        print("사용자 수정에서 배운 단어", len(learned), list(learned.items())[:10])
    else: print("사용자 엑셀 행 수가 달라 단어 학습 생략", len(base), len(urows))
    norm = lambda x: re.sub(r"\s", "", str(x or "")).upper()
    sm = difflib.SequenceMatcher(None, [norm(r[2]) for r in rows], [norm(u[1]) for u in urows], autojunk=False)
    pairs = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1): pairs += list(zip(range(i1, i2), range(j1, j2)))
    rows = [list(r) for r in rows]; edits = cleared = 0
    for i, j in pairs:
        reviewed.add(i)                                                # 맞춘 행은 사용자가 본 글자이므로 자동 교정 대상에서 뺀다
        bad = set(x for x in (rows[i][4] or "").split(",") if x); ua, uf, ud, uy = urows[j]
        for key, idx, theirs in (("분야", 1, ua), ("FBS", 2, uf), ("설계역무", 3, ud)):
            if theirs != str(rows[i][idx] or ""):
                rows[i][idx] = theirs; bad.discard(key); edits += 1; reviewed.add(i)
            elif key in bad and key not in uy: bad.discard(key); cleared += 1; reviewed.add(i)
        rows[i][4] = ",".join(sorted(bad))
    print("사람 수정 반영: 맞춘 행", len(pairs), "/", len(rows), "(사용자 엑셀", len(urows), "행) 고친 칸", edits, "노란색 해제", cleared)
src_ = open(r"C:\lyn\dify-lab\scripts\scan_table_to_xlsx.py", encoding="utf-8").read()
ns_ = {"re": re}; exec("def fix_zero" + src_.split("def fix_zero")[1].split("def fix_field")[0], ns_); fix_zero = ns_["fix_zero"]
final_words = {w for r in rows for w in re.findall(r"[A-Za-z]{4,}", r[3] or "")}
learned.setdefault("FINRSH", "FINISH")                                 # 사용자가 직접 지적한 오인식
learned_log = []
def _t2(m):
    w = m.group(0)
    if w != "I&C": learned_log.append((cur_pg[0], w, "I&C", "사용자 지시(일괄)"))
    return "I&C"
cur_pg = [0]
rows = [list(r) for r in rows]
for r in rows:
    cur_pg[0] = r[0]
    r[3] = fix_zero(r[3] or "")
    def _t(m, r=r):                                                     # 사용자 지시: GUIDELINE 철자, I&C 표기는 모든 행에 일괄 적용
        w = m.group(0); n = ("GUIDELINE" + m.group(2)) if m.group(1) is not None else "I&C"
        if n != w: learned_log.append((r[0], w, n, "사용자 지시(일괄)"))
        return n
    r[3] = re.sub(r"\bGUIDE([LUIN]{2,5})E(S?)\b|(?<![A-Za-z0-9])[1Il]?&\s?C\b", lambda m: _t(m) if m.group(1) is not None else _t2(m), r[3])
    def _l(m, r=r):
        w = m.group(0)
        if w in learned: learned_log.append((r[0], w, learned[w])); return learned[w]
        return w
    r[3] = re.sub(r"[A-Za-z]{4,}", _l, r[3])                           # 사람이 고친 단어는 같은 오인식이 있는 다른 행에도 적용
rowid = {id(r): n for n, r in enumerate(rows)}
cnt = collections.Counter(w for r in rows for w in re.findall(r"[A-Z]{4,}", r[3] or ""))
def near(w):                                                          # 한 글자만 다르고 그 글자쌍이 흔한 오인식이며 이웃 낱말이 훨씬 흔하면 그 낱말
    best = None
    for v, c in cnt.items():
        if len(v) != len(w) or v == w or c < 3 or c < 3 * cnt[w]: continue
        d = [(x, y) for x, y in zip(w, v) if x != y]
        if len(d) == 1 and frozenset(d[0]) in CS and (best is None or c > cnt[best]): best = v
    return best
fixmap = {"FINRSH": "FINISH"}
for w in list(cnt):
    if cnt[w] <= 2 and w not in fixmap:
        v = near(w)
        if v: fixmap[w] = v
log = []
def fix_words(d, pg):
    def sub(m):
        w = m.group(0)
        if w in fixmap: log.append((pg, w, fixmap[w])); return fixmap[w]
        return w
    return re.sub(r"[A-Z]{4,}", sub, d)
PBSMAP = str.maketrans({"∠": "7", "E": "3", "ε": "3", "L": "7", "Z": "2", "O": "0", "D": "0", "S": "5", "B": "8", "I": "1", "l": "1", "o": "0"})
def fix_pbs(v):                                                        # PBS는 세 자리 숫자. 0이 앞에 붙은 값(037 등)은 글자 인식이 180도 돌려 읽어 '∠E0'처럼 거꾸로 나온다
    v = re.sub(r"\s", "", str(v or ""))
    if re.fullmatch(r"\d{3}", v): return v, False
    if "∠" in v or re.fullmatch(r"LE0", v):                           # ∠E0 → 뒤집어 읽으면 0E∠ → 037
        r = v[::-1].translate(PBSMAP)
        if re.fullmatch(r"\d{3}", r): return r, False
    f = v.translate(PBSMAP)
    return (f, True) if re.fullmatch(r"\d{3}", f) else (v, True)
docs = []                                                              # [(제목, 첫 쪽, 마지막 쪽)]
for pg in range(1, 45):
    if pg in titles: docs.append([titles[pg], pg, pg])
    elif docs: docs[-1][2] = pg
Y = PatternFill("solid", fgColor="FFF200"); G = PatternFill("solid", fgColor="D9D9D9"); thin = Side(style="thin", color="000000"); BD = Border(left=thin, right=thin, top=thin, bottom=thin); GREEN = Side(style="thick", color="00B050")
wb = Workbook(); wb.remove(wb.active); chk_rows = []; names = []
def sheet_name(t, k):
    m = re.search(r"\(([^()]*)\)\s*$", t)
    return f"소요MH 산정({m.group(1)})"[:31] if m else "도면 FBS별 소요MH"
for k, (title, p0, p1) in enumerate(docs, 1):
    items = [r for r in rows if p0 <= r[0] <= p1]; has_pbs = any(r[5] is not None for r in items)
    heads = ["분야", "FBS"] + (["PBS"] if has_pbs else []) + ["설계역무"]; nc = len(heads)
    nm = sheet_name(title, k); w = wb.create_sheet(nm); names.append(nm)
    w.merge_cells(start_row=1, start_column=1, end_row=1, end_column=nc); w["A1"] = re.sub(r"^붙임\.?\s*", "붙임. ", title); w["A1"].font = Font(bold=True, size=13)
    w["A1"].alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); w.row_dimensions[1].height = 28
    for j, h in enumerate(heads, 1):
        c = w.cell(2, j, h); c.font = Font(bold=True); c.fill = G; c.border = BD; c.alignment = Alignment(horizontal="center", vertical="center")
    for n, (pg, a, f, d, notes, pbs) in enumerate(items):
        d = (d or "") if rowid[id(items[n])] in reviewed else fix_words(d or "", pg); bad = set(x for x in (notes or "").split(",") if x)
        if pbs is not None:
            pbs, flag_ = fix_pbs(pbs)
            if flag_: bad.add("PBS")
            else: bad.discard("PBS")
        vals = [a, f] + ([pbs] if has_pbs else []) + [d]; keys = ["분야", "FBS"] + (["PBS"] if has_pbs else []) + ["설계역무"]
        w.append(vals); rw = w.max_row; last = n + 1 == len(items) or items[n + 1][0] != pg
        for j, key in enumerate(keys, 1):
            c = w.cell(rw, j); c.border = Border(left=thin, right=thin, top=thin, bottom=GREEN if last else thin)
            c.alignment = Alignment(horizontal="left" if key == "설계역무" else "center", vertical="center", wrap_text=(key == "설계역무"))
            if key in bad: c.fill = Y
            if key in ("PBS", "FBS", "분야"): c.number_format = "@"          # 텍스트 칸: 039를 입력해도 39로 바뀌지 않음
        if last: w.cell(rw, nc + 1, f"← PDF {pg}쪽 끝").font = Font(color="00B050", bold=True)
        if bad: chk_rows.append([nm, pg, rw, a, f, pbs, d, ", ".join(x for x in keys if x in bad)])
    widths = {"분야": 8, "FBS": 10, "PBS": 8, "설계역무": 72}
    for j, h in enumerate(heads, 1): w.column_dimensions[chr(64 + j)].width = widths[h]
    for j, h in enumerate(heads, 1):
        if h in ("PBS", "FBS", "분야"):
            w.column_dimensions[chr(64 + j)].number_format = "@"
            for rr in range(w.max_row + 1, w.max_row + 301): w.cell(rr, j).number_format = "@"          # 아래로 새로 입력하는 칸도 텍스트
    w.column_dimensions[chr(65 + nc)].width = 16; w.freeze_panes = "A3"
ck = wb.create_sheet("점검 필요 목록"); ck.append(["시트", "PDF 쪽", "시트 행", "분야", "FBS", "PBS", "설계역무", "점검 칸"])
for c in ck[1]: c.font = Font(bold=True); c.fill = G
for r in chk_rows: ck.append(r)
for col, wd in zip("ABCDEFGH", (34, 8, 8, 8, 10, 8, 60, 16)): ck.column_dimensions[col].width = wd
ck.freeze_panes = "A2"
lg = wb.create_sheet("자동 교정 내역"); lg.append(["PDF 쪽", "읽은 글자", "교정", "근거"])
for c in lg[1]: c.font = Font(bold=True); c.fill = G
for r in log: lg.append(list(r) + ["규칙(비슷한 글자)"])
for r in learned_log: lg.append(list(r) if len(r) == 4 else list(r) + ["사용자 수정에서 학습"])
for col, wd in zip("ABC", (8, 22, 22)): lg.column_dimensions[col].width = wd
wb.save(OUT); print("저장", OUT, "시트", names, "행", len(rows), "점검 행", len(chk_rows), "자동 교정", len(log), "종류", len({(a, b) for _, a, b in log}))
print("교정 목록:", sorted({(a, b) for _, a, b in log})[:40])
