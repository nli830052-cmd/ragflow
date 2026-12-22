"""Heading structure for the final parse (meeting item 4): detect the document's own numbering levels and write Markdown.
  제N장 -> #, 제N절 -> ##, 1. -> ###, 가. -> ####, (1) -> #####, (가) -> ######   ([학습목표]/[핵심요약] -> bold label)
Filters (to avoid turning sentences into headings):
  - heading text must be short (<= 32 chars without spaces) and must NOT end like a sentence (…다. / …다)
  - a line starting with '다.' / '나.' etc. right after a line that did not finish a sentence is a wrapped sentence, not a heading
  - table-of-contents lines ('…' + page number) are plain text
  - numbered lines that are sentences become list items ('- (2) …')
Body lines of one paragraph are joined (OCR line breaks removed).
Outputs:
  data/hansu/hansu_1권_제목구조.md                  (Markdown for people / meeting item 4)
  data/hansu/kbfiles/hansu_제목구조_구조분리.txt     (KB file: one block per section, each block starts with page + heading path)
  data/hansu/heading_list.json                       (detected headings, for checking)"""
import json, re
D = r"C:\lyn\dify-lab\data\hansu"
LV = [(1, re.compile(r"^제\s?(\d+)\s?장\s*(.*)$")), (2, re.compile(r"^제\s?(\d+)\s?절\s*(.*)$")),
      (3, re.compile(r"^(\d{1,2})\s?\.\s?(?!\d)(.+)$")), (4, re.compile(r"^([가-하])\s?\.\s?(.+)$")),
      (5, re.compile(r"^\((\d{1,2})\)\s?(.+)$")), (6, re.compile(r"^\(([가-하])\)\s?(.+)$"))]
LABEL = re.compile(r"^\[(학습목표|핵심요약)\]$")
END = re.compile(r"다\s*[.。]?\s*$|[.。]\s*$")
TOC = re.compile(r"…|·{3,}|\.{4,}|	\s*\d{1,3}\s*$")
FOOT = re.compile(r"^-\s*\d+\s*-$")
sq = lambda s: re.sub(r"\s+", "", s)


GA = "가나다라마바사아자차카타파하"


def classify(line, prev_open, nxt="", expect4=None):
    """-> ('h', level, num, title) | ('li', text) | None"""
    if TOC.search(line): return None
    for lv, rx in LV:
        m = rx.match(line)
        if not m: continue
        num, title = m.group(1), m.group(2).strip()
        if lv == 4 and prev_open and num != expect4: return None   # '다.' continuing a wrapped sentence (unless it is the next letter in sequence)
        if lv in (1, 2) and not title: return ("h", lv, num, "")   # '제2장' alone: title may be on next line
        if not title: return None
        if len(sq(title)) > 32 or END.search(title): return ("li", line)
        if lv >= 3 and nxt and len(sq(title)) >= 16 and not re.search(r"[.。:)\]]\s*$", title) and END.search(nxt) and not any(r.match(nxt) for _, r in LV):
            return ("li", line)                                       # wrapped sentence: '(1) ...' continues on the next line
        return ("h", lv, num, title)
    return None


def merged_header(md):
    """repeated adjacent header cells = one merged header over two columns. If the 2nd column repeats the same value over
    consecutive rows it is a merged (row-spanning) subtotal column -> say so in the header so the LLM does not read it per row"""
    lines = md.split("\n"); hi = next((i for i, l in enumerate(lines) if l.startswith("|")), None)
    if hi is None: return md
    hdr = [c.strip() for c in lines[hi].strip().strip("|").split("|")]
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines[hi + 2:] if l.startswith("|")]
    for j in range(1, len(hdr)):
        if hdr[j] and hdr[j] == hdr[j - 1]:
            col = [r[j] for r in rows if j < len(r)]
            rep = sum(1 for a, b in zip(col, col[1:]) if a and a == b)
            hdr[j] = f"{hdr[j]}(병합 칸: 여러 행 묶음 합계)" if rep >= 2 else f"{hdr[j]}(2)"
    lines[hi] = "| " + " | ".join(hdr) + " |"
    return "\n".join(lines)


def join(a, b):
    """OCR line wrap: Korean text wraps mid-word, so Hangul-Hangul joins without a space (avoids '확 산판')"""
    return a + ("" if re.search(r"[가-힣]$", a) and re.match(r"[가-힣]", b) else " ") + b


blocks = []      # (kind, page, payload)  kind: h / p / li / label / table / fig / pagebreak
heads = []
prev_open = False; started = False; last4 = None; in_summary = False
for n in range(1, 107):
    lines = open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read().split("\n")[1:]
    blocks.append(("page", n, None)); i = 0
    while i < len(lines):
        L = lines[i].strip(); i += 1
        if not L or FOOT.match(L): continue
        if L.startswith("[표 구조화]") or L.startswith("|"):
            tb = [] if L.startswith("|") else [L]
            if L.startswith("|"): tb.append(L)
            while i < len(lines) and lines[i].startswith("|"): tb.append(lines[i]); i += 1
            body = "\n".join(tb)
            # keep the table title with the table: nearest preceding caption block ([표 N-M] …), skipping page markers
            for back in range(1, 4):
                if len(blocks) < back: break
                k0 = blocks[-back][0]
                if k0 == "cap": body = blocks.pop(-back)[2] + "\n" + body; break
                if k0 in ("h", "table", "fig", "p", "li"): break
            blocks.append(("table", n, merged_header(body))); prev_open = False; continue
        if L.startswith("[문서") and "그림]" in L:
            fb = [L]
            if i < len(lines) and lines[i].startswith("!["): fb.append(lines[i]); i += 1
            blocks.append(("fig", n, "\n".join(fb))); prev_open = False; continue
        if (L.startswith("[표") and not L.startswith("[표 구조화]")) or re.match(r"^[<〈(]\s*표\s*\d+\s*[-−–]\s*\d+\s*[>〉)]", L):
            L = re.sub(r"^[<〈(]\s*표\s*(\d+)\s*[-−–]\s*(\d+)\s*[>〉)]\s*", lambda m: "[표" + m.group(1) + "-" + m.group(2) + "] ", L)
            blocks.append(("cap", n, L)); prev_open = False; continue
        if LABEL.match(L): blocks.append(("label", n, L)); prev_open = False; in_summary = "핵심요약" in L; continue
        expect4 = GA[GA.index(last4) + 1] if last4 and last4 in GA[:-1] else "가"
        c = classify(L, prev_open, lines[i].strip() if i < len(lines) else "", expect4)
        if c and c[0] == "h" and in_summary and c[1] >= 3: c = ("li", L)    # numbered review items after [핵심요약]
        if c and c[0] == "h" and not started and c[1] > 2: c = None   # front matter before the first 제N장/제N절
        if c and c[0] == "h" and c[1] <= 2: started = True; in_summary = False
        if c and c[0] == "h" and c[1] <= 3: last4 = None
        if c and c[0] == "h" and c[1] == 4: last4 = c[2]
        if c and c[0] == "h":
            _, lv, num, title = c
            if lv in (1, 2) and not title and i < len(lines) and lines[i].strip() and not TOC.search(lines[i]) and not classify(lines[i].strip(), False) and len(sq(lines[i])) <= 20:
                title = lines[i].strip(); i += 1
            if lv == 1 and not title and blocks and blocks[-1][0] == "p" and len(sq(blocks[-1][2])) <= 12:
                title = blocks.pop()[2]                                    # chapter title printed above '제N장'
            blocks.append(("h", n, (lv, num, title))); heads.append({"page": n, "level": lv, "num": num, "title": title}); prev_open = False; continue
        if c and c[0] == "li": blocks.append(("li", n, L)); prev_open = not bool(re.search(r"[.。]\s*$", L)); continue
        # body text: join to the previous paragraph when that one did not end a sentence
        if blocks and blocks[-1][0] in ("p", "li") and prev_open: blocks[-1] = (blocks[-1][0], blocks[-1][1], join(blocks[-1][2], L))
        else: blocks.append(("p", n, L))
        prev_open = not bool(re.search(r"[.。:)]\s*$", L))

# ---- Markdown for people ----
md = ["# 원자력계통기초 I (스캔 106쪽) — 파싱 결과 (제목 구조)", ""]
for k, n, x in blocks:
    if k == "page": md.append(f"<!-- 문서 {n}쪽 -->")
    elif k == "h":
        lv, num, title = x; label = {1: f"제{num}장 ", 2: f"제{num}절 ", 3: f"{num}. ", 4: f"{num}. ", 5: f"({num}) ", 6: f"({num}) "}[lv]
        md += ["", "#" * lv + " " + label + title, ""]
    elif k == "label": md += ["", f"**{x}**", ""]
    elif k == "li": md.append("- " + x)
    elif k in ("table", "fig", "cap"): md += ["", x, ""]
    else: md += [x, ""]
open(f"{D}/hansu_1권_제목구조.md", "w", encoding="utf-8").write(re.sub(r"\n{3,}", "\n\n", "\n".join(md)))

# ---- KB file: one block per section with page + heading path ----
path = {}; out = []; cur = []; cur_page = 1; last_page_in_block = 1


def path_str(): return " > ".join(path[k] for k in sorted(path))


def flush():
    global cur
    if any(t.strip() for t in cur): out.append("\n".join(cur).strip())
    cur = []


page = 1
for k, n, x in blocks:
    if k == "page": page = n; (cur.append(f"[문서 {n}쪽]") if cur else None); continue
    if k == "h":
        flush(); lv, num, title = x
        for d in [d for d in path if d >= lv]: path.pop(d)
        path[lv] = {1: f"제{num}장 ", 2: f"제{num}절 ", 3: f"{num}. ", 4: f"{num}. ", 5: f"({num}) ", 6: f"({num}) "}[lv] + title
        cur = [f"[문서 {page}쪽] [위치: {path_str()}]"]; continue
    if k in ("table", "fig"):
        flush(); out.append(f"[문서 {page}쪽] [위치: {path_str()}]\n{x}"); cur = [f"[문서 {page}쪽] [위치: {path_str()}] (이어서)"]; continue
    if not cur: cur = [f"[문서 {page}쪽] [위치: {path_str() or '앞부분'}]"]
    cur.append(("- " + x) if k == "li" else x)
flush()
open(f"{D}/kbfiles/hansu_제목구조_구조분리.txt", "w", encoding="utf-8").write("\n\n".join(out))
json.dump(heads, open(f"{D}/heading_list.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print("headings", len(heads), Counter(h["level"] for h in heads), "blocks", len(out), "max block chars", max(len(b) for b in out))
