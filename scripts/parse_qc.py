"""Per-page automatic parsing-quality check (no ground truth needed).
Signals per page:
  A uncovered  : text-like ink on the scan that no OCR line box covers (= possibly missed body lines)
  B lowconf    : OCR lines with confidence < 0.80
  C disagree   : body lines where the two OCRs (kordoc, ours) read clearly different text (match 0.6~0.9)
  D oddchar    : odd tokens (Korean word with a stray latin letter, replacement char, rare syllables)
  E table      : table problems (repeated header cells, ragged rows, empty cells, odd tokens)
  F caption    : figure/table caption numbering gaps or duplicates (document-wide)
  G pageno     : printed page number does not follow the sequence
Checks the final hybrid output (kordoc body + our tables/figures) and, as validation, our-OCR-only output.
Output: data/hansu/parse_qc.json"""
import collections, difflib, json, os, re, sqlite3
import fitz, numpy as np
from PIL import Image
from scipy import ndimage

D = r"C:\lyn\dify-lab\data\hansu"; KJ = r"C:\lyn\kordoc-test\out\json"
PDF = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"
DPI = 100; S = DPI / 72.0
doc = fitz.open(PDF); N = doc.page_count
sq = lambda t: re.sub(r"\s+", "", t)

# ---- our OCR line boxes from the cache DB (pt) ----
db = sqlite3.connect(r"C:\lyn\dify-lab\data\cache\pipeline.sqlite")
ours_ocr = {}
for page, res in db.execute("select p.page, c.result from page_cache c join doc_pages p on p.page_hash=c.page_hash "
                            "where p.doc_id=1 and c.version='rapidocr-ppocrv5-ko-mobile|gray|dpi200|v1'"):
    r = json.loads(res); ours_ocr[page] = [(min(x for x, _ in L["box"]), min(y for _, y in L["box"]), max(x for x, _ in L["box"]), max(y for _, y in L["box"]), L["text"], L["score"]) for L in r["lines"]]


def kordoc_lines(n):
    j = json.load(open(f"{KJ}/p{n:03d}.json", encoding="utf-8"))
    ol = j["ocrLines"][0]; sc = ol["scale"]
    return [(L["box"]["x"] / sc, L["box"]["y"] / sc, (L["box"]["x"] + L["box"]["w"]) / sc, (L["box"]["y"] + L["box"]["h"]) / sc, L["text"], L["confidence"]) for L in ol["lines"]]


def layout_regions(n):
    p = f"{D}/docling_layout/p{n:03d}.json"
    if not os.path.exists(p): return []
    j = json.load(open(p, encoding="utf-8")); H = j["page"]["height"]; out = []
    for it in j["pictures"] + j["tables"]:
        b = it["bbox"]; out.append((b["l"], H - b["t"], b["r"], H - b["b"]))
    return out


def ink_mask(n):
    pix = doc[n - 1].get_pixmap(dpi=DPI, colorspace=fitz.csGRAY)
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width)
    return a < 150, a


def uncovered(ink, boxes, regions):
    """connected text-like ink blobs (pt boxes) not covered by any OCR box nor a figure/table region"""
    m = ink.copy(); h, w = m.shape
    m[: int(25 * S)] = 0; m[-int(25 * S):] = 0; m[:, : int(25 * S)] = 0; m[:, -int(25 * S):] = 0   # scan edges
    for x0, y0, x1, y1 in [b[:4] for b in boxes] + regions:
        pad = 3
        m[max(0, int((y0 - pad) * S)): int((y1 + pad) * S), max(0, int((x0 - pad) * S)): int((x1 + pad) * S)] = 0
    dil = ndimage.binary_dilation(m, structure=np.ones((3, 15)))      # join letters of a line horizontally
    lab, k = ndimage.label(dil); out = []
    for sl in ndimage.find_objects(lab):
        hh = (sl[0].stop - sl[0].start) / S; ww = (sl[1].stop - sl[1].start) / S
        ink_px = m[sl].sum()
        if 6 <= hh <= 22 and ww >= 40 and ink_px > 60:                 # looks like a text line (pt)
            out.append((sl[1].start / S, sl[0].start / S, sl[1].stop / S, sl[0].stop / S))
    return out


def inside(L, regs):
    cx, cy = (L[0] + L[2]) / 2, (L[1] + L[3]) / 2
    return any(x0 - 5 <= cx <= x1 + 5 and y0 - 5 <= cy <= y1 + 5 for x0, y0, x1, y1 in regs)


def best_ratio(s, text):
    if s in text: return 1.0
    return max([difflib.SequenceMatcher(None, s, text[i:i + len(s)]).ratio() for i in range(0, max(1, len(text) - len(s)), 3)] or [0])


FIX = {k: v for k, v in json.load(open(f"{D}/ocr_fix_dict.json", encoding="utf-8")).items() if not k.startswith("_")}


def fixw(t):   # same confirmed-misread dictionary as the final output, so both OCRs are compared on equal terms
    for a, b in FIX.items(): t = t.replace(a, b)
    return t


def body_lines(path):
    return [L.strip() for L in open(path, encoding="utf-8").read().split("\n")[1:] if L.strip() and not L.startswith(("[", "|", "!"))]


# ---- doc-wide syllable frequency (for rare-syllable check) ----
ALL = "".join(open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read() for n in range(1, N + 1))
SYL = collections.Counter(c for c in ALL if "가" <= c <= "힣")
ODD = re.compile(r"[가-힣][a-z][가-힣]|[가-힣][a-z](?=\s+[가-힣])|\ufffd|[□■◆◇]{2,}")


def odd_tokens(text):
    out = [m.group(0) for m in ODD.finditer(text)]
    return out


def table_checks(text):
    probs = []
    for blk in re.findall(r"(?:^\|.*\|$\n?)+", text, re.M):
        rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in blk.strip().split("\n") if not re.match(r"^\|[\s\-|:]+\|$", r)]
        if len(rows) < 2: continue
        hdr = rows[0]
        dup = [hdr[i] for i in range(1, len(hdr)) if hdr[i] and hdr[i] == hdr[i - 1]]
        if dup: probs.append(f"머리글 칸 반복: {', '.join(dup)}")
        if len({len(r) for r in rows}) > 1: probs.append("행마다 칸 수가 다름")
        cells = [c for r in rows[1:] for c in r]; empty = sum(1 for c in cells if not c)
        if cells and empty / len(cells) > 0.15: probs.append(f"빈 칸 {empty}/{len(cells)}")
        odd = [t for r in rows for c in r for t in odd_tokens(c)]
        if odd: probs.append(f"이상 글자: {', '.join(sorted(set(odd))[:5])}")
        # column-sum check: last row as total
        last = rows[-1]
        for ci in range(1, len(hdr)):
            vals = [r[ci] for r in rows[1:-1] if ci < len(r)]
            if ci < len(last) and re.fullmatch(r"\d+", last[ci] or "") and vals and all(re.fullmatch(r"\d+", v) for v in vals):
                if sum(map(int, vals)) != int(last[ci]): probs.append(f"합계 불일치 '{hdr[ci]}': {sum(map(int, vals))}≠{last[ci]}")
    return probs


# ---- captions (document-wide numbering) ----
CAP = re.compile(r"\[(그림|표)\s*(\d+)\s*-\s*(\d+)\]")
caps = collections.defaultdict(list)
for n in range(1, N + 1):
    capl = [L for L in open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read().split("\n") if re.match(r"^(\[문서 \d+쪽 그림\] )?\[(그림|표)\s*\d", L) and not re.match(r"^\[(그림|표)[^\]]*\]\s*(과|와|에|에서|은|는|을|를|의|참조)", L)]
    for m in (m for L in capl for m in CAP.finditer(re.sub(r"^\[문서 \d+쪽 그림\] ", "", L).split(" | 그림 안 글자")[0])):
        caps[(m.group(1), int(m.group(2)))].append((int(m.group(3)), n))
cap_issue = collections.defaultdict(list)
for (kind, ch), lst in caps.items():
    seen = {}
    for num, n in lst: seen.setdefault(num, set()).add(n)
    nums = sorted(seen)
    for a, b in zip(nums, nums[1:]):
        if b - a > 1:
            nb = min(seen[b]); cap_issue[nb].append(f"{kind}{ch}-{a+1}~{b-1} 없음(앞뒤 쪽 확인)")
    for num, ps in seen.items():
        if len(ps) > 1:
            for p in ps: cap_issue[p].append(f"{kind}{ch}-{num} 여러 쪽에 있음")

# ---- printed page numbers ----
pno = {}
for n in range(1, N + 1):
    t = open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read().strip().split("\n")
    m = re.fullmatch(r"-\s*(\d+)\s*-.*", t[-1].strip()) if t else None
    pno[n] = int(m.group(1)) if m else None
pno_issue = {}; prev = None
for n in range(1, N + 1):
    v = pno[n]
    if v is None: continue
    if prev and not (0 < v - pno[prev] <= n - prev):
        pno_issue[n] = f"인쇄 쪽번호 {pno[prev]}({prev}쪽) 다음이 {v} — " + ("쪽 빠짐 의심" if v - pno[prev] > n - prev else "순서 어긋남")
    prev = n
OFF = None

pages = []
for n in range(1, N + 1):
    ink, _ = ink_mask(n); regs = layout_regions(n)
    kl = kordoc_lines(n); ol = ours_ocr.get(n, [])
    hyb = open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read()
    kb = body_lines(f"{D}/hybrid_kordoc/p{n:03d}.txt"); ob = [fixw(L) for L in body_lines(f"{D}/merged/p{n:03d}.txt")]
    k_all, o_all = sq("".join(kb)), sq("".join(ob))
    disagree = [L for L in kb if len(sq(L)) >= 10 and 0.6 <= best_ratio(sq(L), o_all) < 0.9]
    # reference for validation: lines kordoc read that our OCR lacks (match < 0.6)
    ours_missed = [L for L in kb if len(sq(L)) >= 10 and best_ratio(sq(L), o_all) < 0.6]
    rec = {
        "page": n,
        "hyb": {"uncovered": uncovered(ink, kl, regs), "lowconf": [L[4] for L in kl if L[5] < 0.80 and len(sq(L[4])) >= 4 and not inside(L, regs) and not re.fullmatch(r"-\s*\d+\s*-", L[4].strip())],
                "nocap": (["캡션 없는 그림 %d개" % hyb.count("(캡션 없음)")] if "(캡션 없음)" in hyb else []) + ["캡션 모양 이상: " + m.group(1)[:30] for m in re.finditer(r"^\[문서 \d+쪽 그림\] (?!\[(?:그림|표)\s*\d+-\d+\]|\(캡션 없음\))(.*)", hyb, re.M)],
                "disagree": disagree, "odd": sorted(set(odd_tokens("\n".join(kb)))), "table": table_checks(hyb),
                "caption": cap_issue.get(n, []),
                "pageno": [pno_issue[n]] if n in pno_issue else []},
        "ours": {"uncovered": uncovered(ink, ol, regs), "lowconf": [L[4] for L in ol if L[5] < 0.80 and len(sq(L[4])) >= 4 and not inside(L, regs)]},
        "ref_ours_missed": len(ours_missed),
    }
    pages.append(rec)

json.dump({"pages": pages}, open(f"{D}/parse_qc.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", f"{D}/parse_qc.json")
