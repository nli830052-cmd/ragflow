"""Exact-string channel: identifiers, clause numbers and Latin terms named in the question are looked up literally in the chunk texts.

Dense and keyword (BM25) search blur look-alike strings: '6.3.11' vs '7.3.11', 'HR-2026-014' vs 'HR-2026-041', '공화-기행-06' vs '공화-기행-03'.
This channel adds the chunks that contain the literal string to the reranker's candidate list; the reranker still decides the order.
No model is used. Terms that occur in a large share of the chunks are ignored (they cannot tell chunks apart).
"""
import math, re

# patterns for strings that must match literally
PATTERNS = [
    r"[가-힣A-Za-z]{2,}-[가-힣A-Za-z]{2,}-\d+",          # 공화-기행-06, 유지보수절차-표준-020
    r"[A-Za-z]{1,6}[-_]\d[\w\-]*",                       # HR-2026-014, P-101
    r"\b[A-Za-z]{1,3}\d{1,4}[A-Za-z]?\b",                # C1, V12, P2
    r"\d+(?:\.\d+){2,}",                                 # clause numbers 6.3.11
    r"[\"“‘'「『]([^\"”’'」』]{2,40})[\"”’'」』]",            # quoted strings
    r"\b[A-Za-z][A-Za-z\-]{2,}(?:\s[A-Z][A-Za-z\-]{2,})*\b",  # Latin words / phrases: Red Tag, Blue Check, Jack-Up
]
STOP = {"the", "and", "for", "are", "what", "how", "why", "who", "pdf", "kv"}
MAX_DF = 0.2                    # a term in more than this share of the chunks is not discriminative
_cache = {"key": None, "rows": []}


def norm(s): return re.sub(r"\s+", "", (s or "").lower())


def terms_of(q):
    out = []
    for p in PATTERNS:
        for m in re.finditer(p, q):
            t = (m.group(1) if m.groups() else m.group(0)).strip()
            if len(t) >= 3 and t.lower() not in STOP and norm(t) not in [norm(x) for x in out]: out.append(t)
    # a phrase makes its parts redundant ('Red Tag' vs 'Red', 'Tag')
    return [t for t in out if not any(t != u and norm(t) in norm(u) for u in out)]


def _rows(engine):
    key = (engine.col, engine.qc.count(engine.col).count)
    if _cache["key"] != key:
        rows, off = [], None
        while True:
            pts, off = engine.qc.scroll(engine.col, limit=256, offset=off, with_payload=["content", "chunk_id", "page", "doc", "kind", "doc_id"], with_vectors=False)
            rows += [(p, norm(p.payload["content"])) for p in pts]
            if off is None: break
        _cache["key"], _cache["rows"] = key, rows
    return _cache["rows"]


def find(engine, q, k=5):
    """chunks (qdrant records) containing the literal terms of the question, best first; [] when the question names no such term"""
    terms = terms_of(q)
    if not terms: return []
    rows = _rows(engine); n = len(rows) or 1
    df = {t: sum(1 for _, txt in rows if norm(t) in txt) for t in terms}
    use = [t for t in terms if 0 < df[t] <= max(10, MAX_DF * n)]
    if not use: return []
    scored = []
    for p, txt in rows:
        hit = [t for t in use if norm(t) in txt]
        if hit: scored.append((len(hit), sum(math.log(n / df[t]) for t in hit), p))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    return [p for _, _, p in scored[:k]]
