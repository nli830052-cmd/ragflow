"""Open-source checks (run in .venv-eval, offline): jiwer CER, TEDS table similarity, Kiwi unknown-word check.
run:  .venv-eval\\Scripts\\python.exe -X utf8 scripts\\offline_guard.py scripts\\oss_check.py
Output: data/hansu/oss_check.json"""
import collections, difflib, json, re
import jiwer
from kiwipiepy import Kiwi
from table_recognition_metric import TEDS

D = r"C:\lyn\dify-lab\data\hansu"; KP = r"C:\lyn\kordoc-test\out\pages"
KM = open(r"C:\lyn\RAGFlow\ragflow\docs\kordoc\_markdown\한수원_원자력계통기초Ⅰ(표준형)1.md", encoding="utf-8").read()
kd = {}; prev = 0
for m in re.finditer(r"<!-- 원본 PDF (\d+)쪽 끝 -->", KM): kd[int(m.group(1))] = KM[prev:m.start()]; prev = m.end()
strip = lambda s: re.sub(r"\s+", "", s)
clean = lambda t: re.sub(r"<[^>]+>|!\[[^\]]*\]\([^)]*\)|\*\*|^\[문서 \d+쪽\]\n?", "", t)
out = {}


def lev(a, b):   # same function as ocr_gt_eval.py (our own CER)
    p = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        c = [i]
        for j, cb in enumerate(b, 1): c.append(min(p[j] + 1, c[-1] + 1, p[j - 1] + (ca != cb)))
        p = c
    return p[-1]


# ---------- 1. jiwer CER vs our own CER ----------
src = {"우리 방식": lambda n: open(f"{D}/ocr30_raw/p{n:03d}.txt", encoding="utf-8").read(),
       "kordoc gfm": lambda n: open(f"{KP}/p{n:03d}.md", encoding="utf-8").read(),
       "조합(최종)": lambda n: open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read()}
cer = []
for n in (26, 30):
    g = strip(open(f"{D}/gt/p{n:03d}.txt", encoding="utf-8").read())
    for name, f in src.items():
        h = strip(clean(f(n)))
        cer.append({"page": n, "method": name, "jiwer_cer": round(jiwer.cer(g, h), 4), "own_cer": round(lev(g, h) / len(g), 4)})
out["cer"] = cer
for r in cer: print("CER", r)

# ---------- 2. TEDS on the p93 table ----------
GT = """<html><body><table>
<tr><td>연료집합체 형태</td><td colspan="2">수 량</td><td>U-235 농축도(w/o)</td><td>연료집합체당 연료봉수</td><td>연료집합체당 독물질봉 수</td><td>Gd2O3 농축도(w/o)</td></tr>
<tr><td>A</td><td colspan="2">45</td><td>1.29</td><td>236</td><td>-</td><td>-</td></tr>
<tr><td>B</td><td>20</td><td rowspan="3">44</td><td>2.35</td><td>236</td><td>-</td><td>-</td></tr>
<tr><td>B1</td><td>8</td><td>2.36 / 1.28</td><td>176 / 52</td><td>8</td><td>4</td></tr>
<tr><td>B2</td><td>16</td><td>2.36</td><td>232</td><td>4</td><td>4</td></tr>
<tr><td>C</td><td>12</td><td rowspan="2">44</td><td>2.90 / 2.36</td><td>184 / 52</td><td>-</td><td>-</td></tr>
<tr><td>C1</td><td>32</td><td>2.90 / 2.35</td><td>176 / 52</td><td>8</td><td>4</td></tr>
<tr><td>D</td><td>12</td><td rowspan="3">44</td><td>3.34 / 2.87</td><td>184 / 52</td><td>-</td><td>-</td></tr>
<tr><td>D1</td><td>8</td><td>3.33 / 2.85</td><td>176 / 52</td><td>8</td><td>4</td></tr>
<tr><td>D2</td><td>24</td><td>3.33 / 2.90</td><td>128 / 100</td><td>8</td><td>4</td></tr>
<tr><td>-</td><td colspan="2">177</td><td>-</td><td>-</td><td>-</td><td>-</td></tr>
</table></body></html>"""


def md2html(md):
    ls = md.replace("\r", "").split("\n"); i = next(k for k, l in enumerate(ls) if l.strip().startswith("|")); j = i
    while j < len(ls) and ls[j].strip().startswith("|"): j += 1          # first contiguous table only
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in ls[i:j] if not re.match(r"^\|[\s\-|:]+\|$", l.strip())]
    return "<html><body><table>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table></body></html>"


def first_table_after(md, key):
    i = md.find(key); j = md.find("<table", i); k = md.find("</table>", j)
    return "<html><body>" + md[j:k + 8] + "</body></html>"


preds = {"우리 방식 (Markdown 표)": md2html(open(f"{D}/hybrid3b/p093_table_lines3.md", encoding="utf-8").read()),
         "kordoc gfm (Markdown 표)": md2html(open(f"{KP}/p093.md", encoding="utf-8").read()),
         "kordoc 기본 (HTML 병합 칸)": first_table_after(kd[93], "")}
norm_tbl = lambda h: re.sub(r"<td([^>]*)>\s*(.*?)\s*</td>", lambda m: "<td" + m.group(1) + ">" + re.sub(r"\s+", " ", m.group(2).replace("–", "-").replace("<br>", " ")) + "</td>", h, flags=re.S)
teds_full, teds_struct = TEDS(), TEDS(structure_only=True)
out["teds"] = []
for name, h in preds.items():
    r = {"method": name, "teds": round(teds_full(norm_tbl(h), GT), 3), "teds_struct": round(teds_struct(norm_tbl(h), GT), 3)}
    out["teds"].append(r); print("TEDS", r)

# ---------- 3. Kiwi unknown-word check ----------
kiwi = Kiwi()
HAN = re.compile(r"[가-힣]{2,}")


def words(text): return [w for w in re.findall(r"[가-힣A-Za-z0-9()·\-]+", text) if HAN.search(w)]


def oov_parts(w):
    return [t.form for t in kiwi.tokenize(w) if t.oov and re.fullmatch(r"[가-힣]{2,}", t.form)]


# document vocabulary: both OCR outputs of the whole volume -> unknown pieces seen >=2 times are treated as domain terms
alltext = ""
for n in range(1, 107):
    alltext += clean(open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read()) + chr(10)
piece_cnt = collections.Counter(p for w in words(alltext) for p in set(oov_parts(w)))
DOMAIN = {p for p, c in piece_cnt.items() if c >= 3}


def body_of(t):
    return "".join(L.strip() for L in t.split(chr(10)) if L.strip() and not L.startswith(("[문서", "|", "!", "[표 구조화]", "[그림", "[표")) and not re.fullmatch(r"-\s*\d+\s*-", L.strip()))


def flag_spans(text):
    """(start, end, piece) of Kiwi-unknown Hangul pieces that are rare in the document; text = joined body without spaces"""
    return [(t.start, t.start + t.len, t.form) for t in kiwi.tokenize(text) if t.oov and re.fullmatch(r"[가-힣]{2,}", t.form) and t.form not in DOMAIN]


def err_runs(ref, hyp):
    """character runs of hyp that differ from ref (replace/insert), Hangul-containing only"""
    return [(b1, b2) for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, ref, hyp, autojunk=False).get_opcodes()
            if op in ("replace", "insert") and re.search(r"[가-힣]", hyp[b1:b2])]


# validation: our OCR text vs kordoc reading (kordoc CER ~1% -> used as reference), all pages
tot_err = tot_caught = tot_flag = tot_flag_ok = 0; ex_c, ex_m, ex_f = [], [], []
for n in range(1, 107):
    o = strip(body_of(open(f"{D}/merged/p{n:03d}.txt", encoding="utf-8").read())); k = strip(body_of(open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read()))
    if len(o) < 50 or len(k) < 50: continue
    errs = err_runs(k, o); fl = flag_spans(o)
    hit = lambda a, b: any(a < e2 and e1 < b for e1, e2 in errs)
    tot_flag += len(fl); ok = [f for f in fl if hit(f[0], f[1])]; tot_flag_ok += len(ok)
    caught = [e for e in errs if any(f[0] < e[1] and e[0] < f[1] for f in fl)]
    tot_err += len(errs); tot_caught += len(caught)
    ex_c += [f"{n}쪽 {o[max(0, f[0]-3):f[1]+3]}" for f in ok][:2]; ex_f += [f"{n}쪽 {o[max(0, f[0]-3):f[1]+3]}" for f in fl if f not in ok][:2]
    ex_m += [f"{n}쪽 {o[max(0, e[0]-3):e[1]+3]}" for e in errs if e not in caught][:1]
val = {"err_runs": tot_err, "caught": tot_caught, "flags": tot_flag, "flags_on_errors": tot_flag_ok,
       "recall": round(tot_caught / max(1, tot_err), 3), "precision": round(tot_flag_ok / max(1, tot_flag), 3),
       "examples_caught": ex_c[:15], "examples_false": ex_f[:15], "examples_missed": ex_m[:15]}
print("KIWI-VAL", {k: v for k, v in val.items() if not k.startswith("examples")}); print(" caught", ex_c[:10]); print(" false", ex_f[:10]); print(" missed", ex_m[:10])
out["kiwi_val"] = val

# whole volume, final (hybrid) output: unknown words per page
vol = []
for n in range(1, 107):
    b = strip(body_of(open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read()))
    for a, e, piece in flag_spans(b): vol.append({"page": n, "piece": piece, "context": b[max(0, a - 6):e + 6]})
out["kiwi_volume"] = vol
out["domain_terms"] = len(DOMAIN)
print("volume flags", len(vol), "pages", len({v["page"] for v in vol}), "domain terms", len(DOMAIN))
json.dump(out, open(f"{D}/oss_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
