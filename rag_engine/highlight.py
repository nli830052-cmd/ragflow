"""Evidence highlight for any PDF page: which text lines of the cited page hold the answer, and a PNG of the page with them marked.
Lines: text PDFs use the PDF's own line boxes (PyMuPDF); scanned pages use OCR boxes from ocr_run.py (pass lines=). Matching is by character bigrams
(idf-weighted over the page's lines; answer bigrams count double), like evidence.py, but needs no per-collection line file."""
import collections, io, math, re
import fitz
import evidence as EV


def pdf_lines(pdf, page_no):
    """[(text, (x0,y0,x1,y1))] in PDF points, reading order, for a 1-based page of a text PDF"""
    out = []
    for b in fitz.open(pdf)[page_no - 1].get_text("dict")["blocks"]:
        if b["type"] != 0: continue
        for l in b["lines"]:
            t = "".join(s["text"] for s in l["spans"]).strip()
            if t: out.append((t, tuple(l["bbox"])))
    return out


def locate(question, answer, lines, max_lines=6, rel=0.6):
    """indexes of the lines that carry the answer: the best-scoring ones (>= rel x best) plus a neighbour with overlap (a sentence wraps over lines)"""
    A = EV.bigrams(EV.clean_answer(answer)); Q = EV.bigrams(question)
    df = collections.Counter(); B = [EV.bigrams(t) for t, _ in lines]
    for b in B: df.update(set(b))
    n = len(lines) or 1; idf = lambda g: math.log((n + 1) / (df[g] + 1)) + 0.3
    sc = [sum(idf(g) * ((2 if g in A else 0) + (1 if g in Q else 0)) for g in set(b)) / math.sqrt(len(b) + 4) for b in B]
    best = max(sc, default=0)
    if best < 1.0: return []
    pick = sorted((i for i, s in enumerate(sc) if s >= rel * best), key=lambda i: -sc[i])[:max_lines]
    for i in list(pick):
        for j in (i - 1, i + 1):
            if 0 <= j < len(lines) and j not in pick and sc[j] >= 0.3 * best and len(pick) < max_lines + 2: pick.append(j)
    return sorted(pick)


def render(pdf, page_no, boxes, dpi=100):
    """PNG bytes of the page with translucent yellow boxes"""
    pg = fitz.open(pdf)[page_no - 1]
    for x0, y0, x1, y1 in boxes: pg.draw_rect(fitz.Rect(x0 - 2, y0 - 1, x1 + 2, y1 + 1), color=None, fill=(1, 0.9, 0), fill_opacity=0.45)
    return pg.get_pixmap(dpi=dpi).tobytes("png")
