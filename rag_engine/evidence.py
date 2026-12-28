"""근거 위치 찾기: which OCR lines of a cited page hold the evidence for an answer (for the yellow highlight on the original scan).
Lines come from ocr_lines.json (RapidOCR boxes in PDF points). Matching is by character bigrams (OCR text has glued words and typos, so word matching
is too brittle): score = idf-weighted bigram overlap between a line and (answer + question), answer bigrams count double."""
import json, math, os, re, collections

HERE = os.path.dirname(os.path.abspath(__file__))
_OCR = None


def _ocr_path():
    from engine import CFG
    return CFG.get("ocr_lines") or os.path.join(os.path.dirname(HERE), "data", "hansu", "engine", "ocr_lines.json")


def load(path=None):
    global _OCR
    if _OCR is None:
        _OCR = {int(k): v for k, v in json.load(open(path or _ocr_path(), encoding="utf-8")).items()}
        df = collections.Counter()
        for p in _OCR.values():
            for l in p["lines"]: df.update(bigrams(l["t"]))
        n = sum(len(p["lines"]) for p in _OCR.values())
        _OCR["_idf"] = {b: math.log((n + 1) / (c + 1)) + 0.3 for b, c in df.items()}
        text = " ".join(l["t"] for k, p in _OCR.items() if k != "_idf" for l in p["lines"])
        _OCR["_alias"] = {(m.group(1), norm(m.group(2))) for m in re.finditer(r"([가-힣]{2,10})\s?\(([A-Za-z][A-Za-z \-]{4,40})\)", text)}
    return _OCR


def norm(s): return re.sub(r"[^0-9A-Za-z가-힣.%°]", "", (s or "").replace("℃", "°C").replace("℉", "°F")).lower()   # '℃' is one character: without this '99℃' and the OCR line '99°C' never match


def bigrams(s):
    t = norm(s)
    return {t[i:i + 2] for i in range(len(t) - 1)} if len(t) > 1 else set()


def clean_answer(a):
    a = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", a or "")
    a = re.sub(r"출처\s*[:：].*", " ", a, flags=re.S)             # drop the '출처: 문서 47쪽' tail
    return re.sub(r"\[문서 \d+쪽[^\]]*\]", " ", a)


def cited_pages(answer, chunk_pages):
    """pages the answer names ('문서 47쪽', '18쪽') that are among the pages given to the LLM; else the top-ranked chunk's page."""
    named = [int(x) for x in re.findall(r"(\d+)\s*쪽", answer or "")]
    pages = [p for p in dict.fromkeys(named) if p in chunk_pages]
    return pages or [p for p in chunk_pages[:1]]


_KIWI = None


def nouns(text):
    """content words (nouns, foreign words, numbers of 2+ characters), normalised"""
    global _KIWI
    if _KIWI is None:
        from kiwipiepy import Kiwi
        _KIWI = Kiwi()
    return {norm(t.form) for t in _KIWI.tokenize(text or "") if t.tag in ("NNG", "NNP", "SL", "SN") and len(norm(t.form)) >= 2}


def new_terms(question, answer):
    """what the answer adds to the question — the asked value ('은도금', '인코넬')"""
    q = norm(question)
    return {t for t in nouns(clean_answer(answer)) if t not in q}


def page_strength(question, answer, chunks):
    """{page: 0..1}: how much of what the question and answer talk about (nouns, rare ones weigh more) sits within 3 neighbouring lines of a
    chunk of that page. Uses the search text, which is better than the positioned OCR lines."""
    ocr = load()
    every = [norm("".join(l["t"] for l in p["lines"])) for k, p in ocr.items() if isinstance(k, int)]
    terms = nouns(question) | nouns(clean_answer(answer))
    w = {t: math.log((len(every) + 1) / (sum(t in x for x in every) + 1)) + 0.2 for t in terms}
    total = sum(w.values()) or 1
    out = {}
    for page, content in chunks:
        L = [norm(x) for x in content.split(chr(10)) if not x.startswith("[문서")]
        best = max((sum(v for t, v in w.items() if t in "".join(L[max(i - 1, 0):i + 2])) / total for i in range(len(L))), default=0)
        out[page] = max(out.get(page, 0), best)
    return out


def source_pages(question, answer, chunks, keep=0.92, max_pages=2, band=0.8):
    """-> pages to show as the source, strongest first. chunks = [(page, content)] as given to the LLM. The page the model names is not
    trusted on its own (it often names the neighbouring chunk); it only breaks near ties. Among pages close in strength, the one whose printed
    lines hold the answer best (the line score of locate) comes first: neighbouring pages talk about the same nouns, but only one writes the fact."""
    pages = list(dict.fromkeys(p for p, _ in chunks))
    if not pages: return []
    st = page_strength(question, answer, chunks); cited = cited_pages(answer, pages)
    order = sorted(pages, key=lambda p: -(st[p] + (0.03 if p in cited else 0)))
    close = [p for p in order if st[p] >= band * st[order[0]]]
    if len(close) > 1:
        line = {p: max((e["score"] for e in locate(question, answer, [p])), default=0) for p in close}
        order = sorted(close, key=lambda p: -(line[p] + (0.5 if p in cited else 0))) + [p for p in order if p not in close]
        top = line[order[0]]
        return [p for p in order if st[p] >= keep * st[order[0]] or line.get(p, 0) >= 0.9 * top][:max_pages]
    return [p for p in order if st[p] >= keep * st[order[0]]][:max_pages]


CLAUSE = re.compile(r"이며|으며|하며|되며|하고|하는데|,\s|\.\s|" + chr(10))


def support(B, lines):
    """-> (share of the bigrams B found, (first, end)) for the best run of up to 3 neighbouring lines; the shortest run among equals"""
    runs = [(len(B & bigrams("".join(lines[i:i + n]))) / len(B), -n, -i) for n in (1, 2, 3) for i in range(max(len(lines) - n + 1, 0))]
    if not runs: return 0.0, (0, 0)
    best = max(r[0] for r in runs)
    c, n, i = max((r for r in runs if r[0] >= best - 0.03), key=lambda r: (r[1], r[0]))
    return c, (-i, -i - n)


DEFINE = re.compile(r"^\s*\S{2,20}?\s?(이란|란|[이가은는])\s?(뭐야|뭔가요|무엇(인가요|입니까|이야)?)?\s*\?*\s*$")   # one term + 뭐야: 'RCS가 뭐야?'


def combined(question, answer, chunks, shown, strong=0.65, gap=0.25):
    """An answer put together from two pages (a definition, typically): one clause is clearly written on a page that the first source page does
    not hold. -> ([first page, that page], {page: [clause bigrams written there]}). A definition question answered from one page: that page's
    clearly written clauses. Otherwise (shown, {}) and the caller uses locate."""
    if not shown: return shown, {}
    text = {}
    for p, content in chunks: text.setdefault(p, []).extend(x for x in content.split(chr(10)) if x.strip() and not x.startswith("[문서"))
    cl = [B for B in map(bigrams, CLAUSE.split(clean_answer(answer))) if len(B) >= 10]
    if not cl: return shown, {}
    cov = [{p: support(B, L)[0] for p, L in text.items()} for B in cl]
    first = shown[0]
    far = [(max(c.values()) - c.get(first, 0), max(c, key=c.get)) for c in cov if max(c.values()) >= strong]
    far = [x for x in far if x[0] >= gap]
    if len(cl) < 2 or not far:
        own = [B for B, c in zip(cl, cov) if c.get(first, 0) >= strong]
        return shown, ({first: own} if own and DEFINE.search(question.strip()) else {})
    pages = [first, max(far)[1]]
    attrib = {p: [B for B, c in zip(cl, cov) if c.get(p, 0) >= strong and c.get(p, 0) >= max(c.get(x, 0) for x in pages) - 0.1] for p in pages}
    return (pages, attrib) if all(attrib.values()) else (shown, {})


def locate_clauses(attrib):
    """highlight, on each page, the neighbouring lines that hold the clauses written there (same shape as locate)"""
    ocr = load(); out = []
    for pg, cl in attrib.items():
        P = ocr.get(pg)
        if not P: continue
        L = P["lines"]; pick = set()
        for B in cl:
            c, (a, b) = support(B, [l["t"] for l in L])
            if c >= 0.5: pick |= set(range(a, b))
        if pick: out.append({"page": pg, "w": P["w"], "h": P["h"], "boxes": [L[i]["b"] for i in sorted(pick)], "text": " / ".join(L[i]["t"] for i in sorted(pick)), "score": 1.0})
    return out


def add_value_pages(question, answer, chunks, cited, max_pages=3):
    """A value the answer states (a number with its unit: '60년', '452.755cm') that none of the source pages holds but another retrieved page does:
    that page is a source too (the model named only one page for an answer put together from two). -> cited, extended."""
    NQ = norm(question)
    facts = {m.group(0) for m in re.finditer(r"\d[\d,]*\.?\d*\s*(?:개월|년|%|cm|mm|kg|m|ppb|ppm|gpm|psia|psig|MW|kW|kV|VAC|VDC|ℓ|°C|℃|°F|℉|inch|인치|개|대|초|분|시간)", clean_answer(answer))}
    facts = [norm(f) for f in facts if norm(f) not in NQ]
    text = {}
    for pg, content in chunks: text[pg] = text.get(pg, "") + norm(content)
    out = list(cited)
    for f in facts:
        if any(f in text.get(pg, "") for pg in out): continue
        own = [pg for pg in text if f in text[pg] and pg not in out]
        if own and len(out) < max_pages: out.append(own[0])
    return out


def fix_table_pages(answer, chunks):
    """-> (answer, pages): a source line names a table and a page ('출처: 표2-2, 문서 4224쪽' or '출처: 3권 1부 211쪽 표 5-3'); the table's own page wins when a retrieved
    chunk holds '<표2-2>' (the model copies one page number onto every source). One table per line is corrected; pages = the table pages found, in answer order."""
    pages, lines = [], []
    for line in answer.split(chr(10)):
        nos = {re.sub(r"\s", "", m) for m in re.findall(r"표\s*(\d+\s*-\s*\d+)", line)}
        if len(nos) == 1 and re.search(r"\d+\s*쪽", line):
            no = next(iter(nos))
            own = [pg for pg, txt in chunks if re.search(r"<\s*표\s*" + re.escape(no) + r"\s*>", re.sub(r"\s*-\s*", "-", txt))]
            if own:
                if own[0] not in pages: pages.append(own[0])
                book_page = bool(re.search(r"\d권", line))      # '3권 1부 211쪽' counts pages inside the book, '문서 4211쪽' is the library page number
                line = re.sub(r"\d+(?=\s*쪽)", str(own[0] % 1000 if book_page else own[0]), line)
        lines.append(line)
    return chr(10).join(lines), pages


def fix_citation(answer, chunk_pages, shown, strength_ok):
    """when none of the pages the model names is among the shown source pages, write the strongest one instead"""
    named = [int(x) for x in re.findall(r"(\d+)\s*쪽", answer)]
    if not strength_ok or not shown or not named or "![" in answer or set(named) & set(shown): return answer
    return re.sub(r"\d+(?=\s*쪽)", str(shown[0]), answer)


def tokens_of(*texts):                                    # exact short tokens (numbers, type names like C1, units) that must match a table cell
    toks = set()
    for t in texts:
        for w in re.findall(r"[A-Za-z]+[0-9]*|[0-9]+(?:[.,][0-9]+)?|[가-힣]+", t or ""):   # 'C1형' -> C1, 형 ; '32개' -> 32, 개
            w = norm(w)
            if 1 <= len(w) <= 8: toks.add(w)
    return toks


def locate(question, answer, pages, max_lines=5, min_rel=0.7, min_score=1.0, neigh_rel=0.3):
    """-> [{page, w, h, boxes:[[x0,y0,x1,y1]...], text}] for each page that has convincing lines.
    Body text: the best-scoring lines plus their neighbours (a sentence wraps over lines). Table cells: short OCR lines equal to a token of the
    answer/question (e.g. 'C1', '32') are matched exactly and the whole table row (same height) is highlighted."""
    ocr = load(); idf = ocr["_idf"]
    ans = clean_answer(answer); A, Q = bigrams(ans), bigrams(question)
    TA, TQ = tokens_of(ans), tokens_of(question)
    NA, from_table = norm(ans), bool(re.search(r"표\s*\d", answer or ""))
    decimals = set(re.findall(r"\d+\.\d+", NA))
    value = lambda n: any(d in decimals for d in re.findall(r"\d+\.\d+", n))      # the cell repeats a decimal of the answer ('1.452kg(3.2 1bs)': OCR typos)
    NQ = norm(question)
    stem = lambda n: re.sub(r"[a-z]+$", "", n)                                   # 'norm' drops the parentheses: '나트륨(ppb)' -> '나트륨ppb' -> 나트륨
    label = lambda n: bool(re.fullmatch(r"[가-힣]{2,6}", stem(n))) and (stem(n) in NQ or stem(n) in NA)     # row/column name followed by a particle or a unit ('재질과' -> 재질, '나트륨(ppb)' -> 나트륨)
    qcell = lambda n: len(n) <= 10 and any(q in n for q in quantities)           # a short table cell with a quantity of the answer ('4대/ Unit')
    core = lambda n: re.sub(r"[^\d.]", "", n).strip(".") if len(n) <= 12 and re.fullmatch(r"[≤≥<>~±+\-]*\d[\d.,]*", n) else ""   # '≤20' -> 20 : a cell that is just a number with a sign
    terms = {w[:3] for w in re.findall(r"[가-힣]{3,}", question)}
    english = {en for ko, en in ocr["_alias"] if any(ko.endswith(t) or t.startswith(ko) for t in terms)}
    quantities = set(re.findall(r"\d+(?:\.\d+)?[가-힣]", NA)); numbers = set(re.findall(r"\d+(?:\.\d+)?", NA))
    asked = new_terms(question, answer)
    figs = {x for x in re.findall(r"\d[\d,]*\.?\d*", NA) if len(x.strip(",.")) >= 2 and x.strip(",.") not in NQ}   # numbers the answer states ('17', '4,500'): OCR spells the unit differently ('17㎥'), the number survives
    out = []
    for pg in pages:
        P = ocr.get(pg)
        if not P: continue
        L = P["lines"]; sc = [0.0] * len(L)
        for i, l in enumerate(L):
            B = bigrams(l["t"])
            if len(norm(l["t"])) > 6 and B:
                hit = sum(idf.get(b, 0.5) * (2.0 if b in A else 1.0) for b in B if b in A or b in Q)
                sc[i] = hit / math.sqrt(sum(idf.get(b, 0.5) for b in B))
                sc[i] += 2.0 * sum(t in norm(l["t"]) for t in asked)      # lines holding the asked value come first
                sc[i] += 1.5 * sum(f in norm(l["t"]) for f in figs)       # ... and lines holding a number of the answer
        # table cells: exact short-token matches (answer token counts more), or a whole cell the answer repeats ('인코넬-625' splits into two tokens)
        cells = []
        for i, l in enumerate(L):
            n = norm(l["t"])
            if n and ((2 <= len(n) <= 6 and (n in TA or n in TQ)) or (4 <= len(n) <= 20 and n in NA) or (len(n) <= 20 and value(n)) or label(n) or (core(n) and core(n) in numbers) or qcell(n)): cells.append(i)
        cell_best = {i: (2.0 if norm(L[i]["t"]) in TA or norm(L[i]["t"]) in NA or value(norm(L[i]["t"])) or qcell(norm(L[i]["t"])) else 1.0) + (0.5 if re.search(r"\d", L[i]["t"]) else 0) for i in cells}
        # a row is a table row when >= 2 distinct matched cells share the same height
        found = []
        if len(cells) >= 2:
            yc_of = lambda i: (L[i]["b"][1] + L[i]["b"][3]) / 2
            rows = []                                                  # cells sharing a height (within 6pt of the row's first cell)
            for i in sorted(cells, key=yc_of):
                if rows and yc_of(i) - yc_of(rows[-1][0]) <= 8: rows[-1].append(i)
                else: rows.append([i])
            holds = lambda idx: any(value(norm(L[i]["t"])) or qcell(norm(L[i]["t"])) or (norm(L[i]["t"]) in NA and re.search(r"\d", L[i]["t"])) for i in idx)
            seen = set()
            vals = lambda idx: {norm(L[i]["t"]) for i in idx if value(norm(L[i]["t"])) or qcell(norm(L[i]["t"])) or (norm(L[i]["t"]) in NA and re.search(r"\d", L[i]["t"]))}
            for idx in sorted(rows, key=lambda r: (not holds(r), -sum(cell_best[i] for i in r))):   # rows with a value of the answer first
                if len({norm(L[i]["t"]) for i in idx}) < 2 and not (holds(idx) or any(cell_best[i] >= 2.0 and len(norm(L[i]["t"])) >= 3 and not core(norm(L[i]["t"])) and norm(L[i]["t"]) not in NQ for i in idx)): continue
                if found and (not holds(idx) or not (vals(idx) - seen)): continue   # after the best row, only rows holding another value the answer repeats
                seen |= vals(idx)
                yc = sum((L[i]["b"][1] + L[i]["b"][3]) / 2 for i in idx) / len(idx)
                found.append({j for j, l in enumerate(L) if abs((l["b"][1] + l["b"][3]) / 2 - yc) <= 7})
                if len(found) == 4: break
        # a table row named in English for a Korean term of the question ('부분강' -> 'Part Strength'): mark the whole block of that label
        for i, l in enumerate(L):
            if not (from_table and norm(l["t"]) in english): continue
            top, bottom = l["b"][1], l["b"][3]
            for m in sorted(L, key=lambda m: m["b"][1]):                   # lines of the same label cell below it ('P1, P2')
                if 0 <= m["b"][1] - bottom + 4 <= 8 and m["b"][0] < l["b"][2] and m["b"][2] > l["b"][0]: bottom = m["b"][3]
            block = {j for j, m in enumerate(L) if top - 4 <= (m["b"][1] + m["b"][3]) / 2 <= bottom + 2}
            if any(quantities & set(re.findall(r"\d+(?:\.\d+)?[가-힣]", norm(L[j]["t"]))) for j in block): found = [block]; break
        picked = set().union(*found) if found else set()
        best = max(sc) if sc else 0
        if found and from_table and numbers:
            for i in sorted(range(len(L)), key=lambda i: -sc[i]):
                n = norm(L[i]["t"])
                if len(n) > 20 and numbers <= set(re.findall(r"\d+(?:\.\d+)?", n)) and any(t in n for t in terms):
                    picked |= {j for j in (i, i + 1) if j < len(L)}; break
        if best >= min_score and not (found and from_table):             # otherwise: the most similar lines
            order = sorted(range(len(L)), key=lambda i: -sc[i])
            for rank, i in enumerate(order[:3]):
                if sc[i] >= min_rel * best:
                    picked.add(i)
                    for j in (i - 1, i + 1):                                # a sentence wraps over lines: always take the best line's neighbours
                        if 0 <= j < len(L) and (rank == 0 or sc[j] >= neigh_rel * best): picked.add(j)
        picked = {i for i in picked if not re.fullmatch(r"\s*-\s*\d+\s*-\s*", L[i]["t"])}      # never the printed page number
        if not picked: continue
        best_i = max(picked, key=lambda i: sc[i])
        pick = sorted(sorted(picked, key=lambda i: (abs(i - best_i) > 1, -sc[i]))[:max(max_lines, 24) if found else max_lines])
        out.append({"page": pg, "w": P["w"], "h": P["h"], "boxes": [L[i]["b"] for i in pick], "text": " / ".join(L[i]["t"] for i in pick), "score": round(max(best, max(cell_best.values(), default=0)), 2)})
    return out


def prune(question, answer, cited, ev):
    """-> (cited, ev): the page whose highlighted lines hold the most of what the answer states (its numbers, the terms it adds to the question) first;
    a page whose highlight holds clearly less is dropped (a heading line is not evidence). Unchanged when the answer states nothing to look for."""
    if len(ev) < 2: return cited, ev
    NA, NQ = norm(clean_answer(answer)), norm(question)
    look = {x.strip(",.") for x in re.findall(r"\d[\d,]*\.?\d*", NA) if len(x.strip(",.")) >= 2 and x.strip(",.") not in NQ} | {norm(t) for t in new_terms(question, answer) if len(norm(t)) >= 2}
    if not look: return cited, ev
    share = lambda e: sum(t in norm(e["text"]) for t in look) / len(look)
    top = max(share(e) for e in ev)
    if top < 0.3: return cited, ev
    ev = sorted([e for e in ev if share(e) >= 0.5 * top], key=lambda e: -share(e))
    return [e["page"] for e in ev] + [p for p in cited if p not in {e["page"] for e in ev}], ev


SHOWN_FIG = re.compile(r"!\[[^\]]*\]\([^)]*/p(\d{3})_\d+\.png\)")
FIG_CAPTION = re.compile(r"\[문서 (\d+)쪽 그림\] ([^" + chr(10) + r"|]*)[^" + chr(10) + r"]*" + chr(10) + r"!\[[^\]]*\]\(([^)]+)\)")


BOOKS = ["b11", "b12", "b21", "b22", "b31", "b32"]


def picture_box(page, answer):
    """frame of the figure shown on a library page (layout scan of its book, [x0, y0, x1, y1] from the top-left); the picture the answer's image file names (p025_1.png -> the second)"""
    try:
        d = json.load(open(rf"C:\\lyn\\dify-lab\\data\\books\\{BOOKS[page // 1000]}\\docling_layout\\p{page % 1000:03d}.json", encoding="utf-8"))
    except Exception: return None
    pics = d.get("pictures") or []
    if not pics: return None
    m = re.search(r"p%03d_(\d+)\.png" % (page % 1000), answer); k = int(m.group(1)) if m else 0
    b = pics[k if k < len(pics) else 0]["bbox"]; H = d["page"]["height"]
    return [b["l"] - 4, H - b["t"] - 4, b["r"] + 4, H - b["b"] + 26]          # +26 below: the caption line


def figure_sources(answer, chunks, cited, evidence):
    """An answer that shows a figure: the figure's page is the first source (the model often names another figure or page than the one shown),
    the page of the written explanation stays second if it has a highlight. The '출처:' line is rewritten to the shown figure.
    -> (answer, cited, evidence, figure pages); unchanged with [] when no figure is shown."""
    numbers, url_page, titles = {}, {}, {}
    for _, content in chunks:
        for page, caption, url in FIG_CAPTION.findall(content):
            titles[int(page)] = re.sub(r"\[?그림\s*[\d\-]+\]?", "", caption)
            url_page[url.split("/figs/")[-1].split("8099/")[-1]] = int(page)      # engine page of the figure (책이 여럿이면 파일 이름의 쪽과 다름)
            n = re.search(r"그림\s*(\d+-\d+)", caption)
            if n and url in answer: numbers[int(page)] = n.group(1)
    shown = list(dict.fromkeys(url_page.get(m.group(0).split("8099/")[-1].split("/figs/")[-1].rstrip(")"), int(m.group(1))) for m in re.finditer(r"[^(\s]*/p(\d{3})_\d+\.png\)", answer)))
    if not shown: return answer, cited, evidence, []
    src = "출처: " + ", ".join((f"그림 {numbers[p]}, " if p in numbers else "그림, ") + f"문서 {p}쪽" for p in shown)
    answer = re.sub(r"출처\s*[:：][^" + chr(10) + r"!]*", src, answer) if re.search(r"출처\s*[:：]", answer) else answer.replace("![", src + chr(10) + "![", 1)
    ocr = load(); marks = []
    for p in shown:                                            # on the figure page, mark the caption line
        L = ocr.get(p, {}).get("lines", [])
        hit = [l for l in L if p in numbers and re.search(r"그림" + numbers[p].replace("-", "") + r"(?!\d)", norm(l["t"]))]
        if not hit and titles.get(p):                          # the line-position OCR misread the number ('그림2-2'): the line that best repeats the caption's words is the caption
            T = bigrams(norm(titles[p]))
            cap_len = len(norm(titles[p])) + 10                # a caption line is about as long as the caption: a body line that merely repeats its words is not it
            best = max(((len(T & bigrams(norm(l["t"]))) / len(T), i) for i, l in enumerate(L) if len(norm(l["t"])) <= cap_len), default=(0, -1)) if T else (0, -1)
            if best[0] >= 0.5: hit = [L[best[1]]]
        if hit: marks.append({"page": p, "w": ocr[p]["w"], "h": ocr[p]["h"], "boxes": [hit[-1]["b"]], "text": hit[-1]["t"], "score": 1.0})
        elif ocr.get(p) and picture_box(p, answer):                      # no caption line in the line OCR at all: frame the figure itself
            marks.append({"page": p, "w": ocr[p]["w"], "h": ocr[p]["h"], "boxes": [picture_box(p, answer)], "text": "(그림 전체)", "score": 1.0})
    text = [e for e in evidence if e["page"] not in shown][:max(2 - len(shown), 0)]
    return answer, shown + [e["page"] for e in text], marks + text, shown
