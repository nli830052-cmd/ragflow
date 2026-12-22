"""Day 2 ② 청크 정비: block-level chunking of the reviewed KB text (kb_R1_검수반영.txt) with metadata.
 - blocks = '[문서 N쪽]' body / '[문서 N쪽 표]' / '[문서 N쪽 그림]'
 - removed: cover·notice·table-of-contents pages, blank pages, page-number lines ('- 86 -')
 - every chunk starts with its page tag (split pieces get the tag again), so no chunk is without a page
 - metadata per chunk: page, kind (본문/표/표문장/그림), chapter, section, heading path, grade (보안등급 칸, 지금은 비움)
 - tables: the table chunk + one '표 문장' chunk whose lines read each row as a sentence ('C1: 수량 32, 수량 그룹 합계 44 …')
 Two body strategies to compare:  --mode page  (one page = one chunk, split > 1024)
                                   --mode title (body cut at heading lines 1./가./(1)/(가), small pieces merged, never across a 2-level heading)
Usage: python -X utf8 scripts/engine_chunk2.py --mode page|title [--no-rowtext] <kb.txt> <out.jsonl>"""
import argparse, json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine_chunk import _split, SIZE
ap = argparse.ArgumentParser(); ap.add_argument("--mode", choices=["page", "title"], default="title"); ap.add_argument("--no-rowtext", action="store_true")
ap.add_argument("--overlap", type=int, default=0, help="page mode: borrow N chars from the neighbouring body pages (end of previous page / start of next page)")
ap.add_argument("src"); ap.add_argument("dst"); a = ap.parse_args()
HDR = re.compile(r"^\[문서 (\d+)쪽( 표| 그림)?\]")
PNUM = re.compile(r"^\s*-\s*\d+\s*-\s*$")
H_CH = re.compile(r"^제(\d+)장\s*(.+)"); H_SE = re.compile(r"^제(\d+)절\s*(.+)")
H_LV = [(1, re.compile(r"^\d+\.\s?[가-힣A-Za-z]")), (2, re.compile(r"^[가-하]\.\s?[가-힣A-Za-z]")), (3, re.compile(r"^\(\d+\)\s?[가-힣A-Za-z]")), (4, re.compile(r"^\([가-하]\)\s?[가-힣A-Za-z]"))]
import book_cfg
FRONT = book_cfg.B["front"]                       # 앞쪽(표지·안내·총 목차·장 목차·빈 쪽) 끝 쪽. None이면 아래에서 자동: 첫 '제N절' 본문 쪽의 앞까지


def is_toc(lines):
    ls = [l for l in lines if l.strip()]
    return bool(ls) and (any("목 차" in l or "목차" in l.replace(" ", "")[:4] for l in ls[:2]) or sum(1 for l in ls if re.search(r"\t\s*\d+\s*$", l)) >= max(1, len(ls) // 2))


# ---------- 1. blocks ----------
blocks, cur = [], None
for line in open(a.src, encoding="utf-8").read().split("\n"):
    m = HDR.match(line)
    if m:
        cur = {"page": int(m.group(1)), "kind": {"": "본문", " 표": "표", " 그림": "그림"}[m.group(2) or ""], "head": line, "lines": []}; blocks.append(cur)
    elif cur is not None:
        cur["lines"].append(line)
if FRONT is None:
    FRONT = next((b["page"] - 1 for b in blocks if b["kind"] == "본문" and any(re.match(r"^제\d+절\s*\S", l) and not re.search(r"(\t\s*\d+|…+\s*\d+|\s\d+)\s*$", l) for l in b["lines"]) and not is_toc(b["lines"])), 0)
    print("front pages (auto):", FRONT)
dropped = {"앞쪽(표지·목차)": 0, "목차 쪽": 0, "빈 쪽": 0, "뒤쪽(명단·이력·참고문헌·판권)": 0}
SKIP = set(book_cfg.B.get("skip") or [])
keep = []
for b in blocks:
    b["lines"] = [l for l in b["lines"] if not PNUM.match(l)]
    body = "\n".join(b["lines"]).strip()
    if b["page"] <= FRONT: dropped["앞쪽(표지·목차)"] += 1; continue
    if b["page"] in SKIP: dropped["뒤쪽(명단·이력·참고문헌·판권)"] += 1; continue
    if b["kind"] == "본문" and is_toc(b["lines"]): dropped["목차 쪽"] += 1; continue
    if b["kind"] == "본문" and len(re.sub(r"\s", "", body)) < 15: dropped["빈 쪽"] += 1; continue
    b["text"] = body; keep.append(b)

# ---------- 2. heading path (chapter / section / heading levels) ----------
SRC = open(a.src, encoding="utf-8").read()
CH_NAMES = {int(m.group(1)): m.group(2).strip() for m in re.finditer(r"^제(\d+)장\s*(\S[^\t\n]*?)\s*\t\s*\d+\s*$", SRC, re.M)}   # from 총 목차
TOCLINE = re.compile(r"(\t\s*\d+|…+\s*\d+)\s*$")
chap = lambda n, rest="": f"제{n}장 {CH_NAMES.get(n, rest)}".strip()
GANA = "가나다라마바사아자차카타파하"
LISTY = re.compile(r"^[-ㅇ○•·*O]")                                 # previous line was a list item (no sentence ending)
SENT_END = re.compile(r"([.!?)\]:”\"」]|다|음|함|임)\s*$")       # previous line closed a sentence/title
def marker(lv, s):                                                 # ordinal of the heading marker: '3.' -> 3, '다.' -> 3, '(2)' -> 2, '(나)' -> 2
    m = re.match(r"^\(?(\d+|[가-하])[.)]", s); v = m.group(1)
    return int(v) if v.isdigit() else GANA.index(v) + 1 if v in GANA else 0


# A line is a heading only if (1) it starts with a marker, (2) it is short, (3) the previous body line ended a sentence
# (scanned text wraps '있 / 다.' — that '다.' is not a heading) and (4) the marker continues the numbering of its level
# (first item, or previous + 1) — this rejects wrapped text that happens to start with '다.' or '2.'.
# chapter title pages: a page whose first line is '제N장 이름' (followed by its section list, so it is dropped as a contents page).
# The chapter starts there; without this a book that starts at 제3장 would be labelled 제1장 throughout.
CH_START = []
for b in blocks:
    first = next((l.strip() for l in b["lines"] if l.strip()), "")
    if b["kind"] == "본문" and (m := re.match(r"^제(\d+)장\s*(\S.*)$", first)) and not TOCLINE.search(first) and b not in keep:
        CH_START.append((b["page"], int(m.group(1)), m.group(2).strip()))
path = {"chapter": chap(1), "section": "", "h": {}, "num": {}}
prev = ""
for b in keep:
    while CH_START and CH_START[0][0] < b["page"]:
        _, cn, cname = CH_START.pop(0); path.update(chapter=chap(cn, cname), section="", h={}, num={})
    b["lines_meta"] = []
    top = True                                                     # first text line of a page block
    for l in b["lines"]:
        s = l.strip(); head = False
        if b["kind"] == "본문" and s and not TOCLINE.search(s):
            if m := re.match(r"^제(\d+)장\s*(.*)", s): path.update(chapter=chap(int(m.group(1)), m.group(2).strip()), section="", h={}, num={}); head = True
            elif m := H_SE.match(s): path.update(section=f"제{m.group(1)}절 {m.group(2).strip()}", h={}, num={}); head = True
            else:
                for lv, rx in H_LV:
                    if rx.match(s) and len(s) < 60 and (top or not prev or SENT_END.search(prev) or LISTY.match(prev)):
                        n = marker(lv, s)
                        if n == 1 or 0 < n - path["num"].get(lv, 0) <= 2:   # allow one skipped item (OCR lost it)
                            path["h"] = {k: v for k, v in path["h"].items() if k < lv}; path["h"][lv] = s
                            path["num"] = {k: v for k, v in path["num"].items() if k < lv}; path["num"][lv] = n; head = True
                        break
        if b["kind"] == "본문" and s: prev = s; top = False
        b["lines_meta"].append((l, path["chapter"], path["section"], " > ".join(path["h"][k] for k in sorted(path["h"])), head))
    b["chapter"], b["section"], b["heading"] = (b["lines_meta"][0][1:4] if b["lines_meta"] else (path["chapter"], path["section"], ""))


def meta(b, heading=None, kind=None):
    return {"page": b["page"], "kind": kind or b["kind"], "chapter": b["chapter"], "section": b["section"], "heading": heading if heading is not None else b["heading"], "grade": None}


def tagged(page, text, kind="본문"):          # every piece starts with its page tag (pieces of a long block get it again)
    tag = "[문서 %d쪽%s]" % (page, {"표": " 표", "그림": " 그림", "표문장": " 표 문장"}.get(kind, ""))
    return text if text.startswith(f"[문서 {page}쪽") else tag + "\n" + text


# ---------- 3. table rows as sentences ----------
def row_text(b):
    ls = b["text"].split("\n"); cap = ""
    for i, l in enumerate(ls):
        if l.startswith("[표 구조화]"): cap = re.sub(r"^\[?표\s?[\d-]+\]?\s*", lambda m: m.group(0), ls[i - 1]).strip() if i > 0 else ""; break
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in ls if l.strip().startswith("|") and not re.match(r"^\|\s*-{3}", l.strip())]
    if len(rows) < 2: return None
    hdr = [re.sub(r"\(병합 칸[^)]*\)", "", h).strip() for h in rows[0]]
    body = [r for r in rows[1:] if any(c not in ("", "-") for c in r)]
    # merged 'group total' columns (header says 합계/소계 and the same value repeats over rows) are not per-row values:
    # keep them out of the row sentences and state them once, grouped, so a row reads '수량 32' without a nearby '44'.
    grp = {j for j in range(1, len(hdr)) if re.search(r"합계|소계", hdr[j]) and len({r[j] for r in body if j < len(r)}) < len(body)}
    out = []
    for r in body:
        name = r[0] if r[0] not in ("", "-") else "전체 합계"
        cells = [f"{hdr[j]} {r[j]}" for j in range(1, min(len(r), len(hdr))) if j not in grp and r[j] not in ("", "-") and hdr[j]]
        if cells: out.append(f"{hdr[0]} {name}의 " + ", ".join(cells) + ".")
    for j in sorted(grp):
        hint = re.search(r"\(병합 칸:\s*([^)]*?)\s*묶음\)", rows[0][j])          # reviewer wrote the merged groups in the header
        if hint:
            first = {r[0]: r[j] for r in body if j < len(r)}
            gs = [g.strip() for g in hint.group(1).split("/")]
            out.append(f"참고: '{hdr[j]}'은 여러 행을 묶은 값이며 개별 행의 값이 아님 — " + ", ".join(f"{g} 묶음 {first.get(re.split(r'[~∼]', g)[0].strip(), '?')}" for g in gs) + ".")
            continue
        runs, prev = [], None
        for r in body:
            v = r[j] if j < len(r) else ""
            if runs and v == prev: runs[-1][0].append(r[0])
            else: runs.append(([r[0]], v))
            prev = v
        out.append(f"참고: '{hdr[j]}'은 여러 행을 묶은 값이며 개별 행의 값이 아님 — " + ", ".join(f"{'·'.join(dict.fromkeys(n for n in ns if n not in ('', '-'))) or '전체'} 묶음 {v}" for ns, v in runs) + ".")
    return (f"[문서 {b['page']}쪽 표 문장] {cap}\n" + "\n".join(out)) if out else None


# ---------- 4. chunks ----------
chunks = []
def add(text, m):
    for piece in _split(text, ["\n", ". ", " ", ""]) if len(text) > SIZE else [text]:
        chunks.append({"content": tagged(m["page"], piece.strip(), m["kind"]), **{"meta": m}})

if a.mode == "page":
    for b in keep:
        add(b["head"] + "\n" + b["text"] if b["kind"] != "본문" else f"[문서 {b['page']}쪽]\n{b['text']}", meta(b))
else:   # title: cut body text at heading lines; tables/figures stay their own chunks
    seg = None
    def flush():
        global seg
        if seg and re.sub(r"\s", "", "".join(seg["lines"])): seg_out.append(seg)
        seg = None
    seg_out = []
    for b in keep:
        if b["kind"] != "본문":
            flush(); seg_out.append({"block": b}); continue
        first = True
        for l, ch, se, hd, is_head in b["lines_meta"]:
            s = l.strip()
            if seg is None or is_head:
                flush(); seg = {"page": b["page"], "chapter": ch, "section": se, "heading": hd, "lines": [], "lv": next((lv for lv, rx in H_LV if rx.match(s)), 0)}
            elif first and seg["lines"]:
                seg["lines"].append(f"[문서 {b['page']}쪽]")       # page changes inside a segment: keep the tag inline
            first = False
            seg["lines"].append(l)
    flush()
    merged = []                                                    # merge tiny segments into the previous one (same 2-level heading, fits)
    for s in seg_out:
        if "block" in s: merged.append(s); continue
        txt = "\n".join(s["lines"]).strip()
        p = merged[-1] if merged else None
        if p and "block" not in p and len(re.sub(r"\s", "", txt)) < 200 and p["heading"].split(" > ")[:2] == s["heading"].split(" > ")[:2] and len(p["text"]) + len(txt) < SIZE:
            p["text"] += "\n" + txt; continue
        merged.append({**s, "text": txt})
    for s in merged:
        if "block" in s:
            b = s["block"]; add(b["head"] + "\n" + b["text"], meta(b))
        else:
            add(f"[문서 {s['page']}쪽]\n{s['text']}" if not s["text"].startswith("[문서") else s["text"],
                {"page": s["page"], "kind": "본문", "chapter": s["chapter"], "section": s["section"], "heading": s["heading"], "grade": None})
if not a.no_rowtext:
    for b in keep:
        if b["kind"] == "표" and (t := row_text(b)): add(t, meta(b, kind="표문장"))
    chunks.sort(key=lambda c: (c["meta"]["page"], {"본문": 0, "표": 1, "표문장": 2, "그림": 3}[c["meta"]["kind"]]) if a.mode == "page" else 0)

if a.overlap and a.mode == "page":                 # neighbour-page overlap: a sentence cut by the page break is whole in at least one chunk
    NL = chr(10)
    TAGRX = re.compile(r"^\[문서 \d+쪽[^\]]*\]\s*" + NL + "?")
    bodies = [c for c in chunks if c["meta"]["kind"] == "본문"]
    orig = [TAGRX.sub("", c["content"]).strip() for c in bodies]
    for k, c in enumerate(bodies):
        prev_ok = k > 0 and bodies[k - 1]["meta"]["page"] in (c["meta"]["page"], c["meta"]["page"] - 1)
        next_ok = k + 1 < len(bodies) and bodies[k + 1]["meta"]["page"] in (c["meta"]["page"], c["meta"]["page"] + 1)
        tag = TAGRX.match(c["content"]).group(0).strip()
        head = ("…" + orig[k - 1][-a.overlap:] + NL) if prev_ok and orig[k - 1] else ""
        tail = (NL + orig[k + 1][:a.overlap] + "…") if next_ok and orig[k + 1] else ""
        c["content"] = tag + NL + head + orig[k] + tail
with open(a.dst, "w", encoding="utf-8") as f:
    for i, c in enumerate(chunks, 1):
        f.write(json.dumps({"id": f"{a.mode[0]}{i:04d}", "doc": book_cfg.B["doc"], "position": i, "content": c["content"], **c["meta"]}, ensure_ascii=False) + "\n")
nopage = sum(1 for c in chunks if not re.match(r"\[문서 \d+쪽", c["content"]))
kinds = {}
for c in chunks: kinds[c["meta"]["kind"]] = kinds.get(c["meta"]["kind"], 0) + 1
L = sorted(len(c["content"]) for c in chunks)
print(json.dumps({"mode": a.mode, "chunks": len(chunks), "kinds": kinds, "dropped_blocks": dropped, "no_page_prefix": nopage, "len_median": L[len(L) // 2], "len_max": L[-1]}, ensure_ascii=False))
