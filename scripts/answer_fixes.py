"""Answer-side fixes (round 1, 2026-11-27), applied around the Dify chat call in qa_run.py --fixes.
In production these belong in a Dify chatflow: query expansion = Code node before retrieval, figure post-processing = Code node after the LLM.
  expand_query(q)            : abbreviations defined in the document ('원자로냉각재펌프(RCP …)') -> append the full name to the query
  fix_figure(q, ans, chunks) : figure questions end with exactly one valid image line (best caption match among retrieved figure chunks);
                               refusals and non-figure questions get none; broken '[그림 p.N](url)' links repaired"""
import collections, glob, re
D = r"C:\lyn\dify-lab\data\hansu"

_txt = "".join(open(p, encoding="utf-8").read() for p in sorted(glob.glob(f"{D}/hybrid_kordoc/p*.txt")))
_nos = re.sub(r"\s+", "", _txt)


def _term(eojeol):
    """suffix of the word before '(' that is a real term: maximise count x length^3 (prefers the full term over generic tails like 계통)"""
    best, bs = None, 0
    for k in range(len(eojeol) - 2):
        suf = eojeol[k:]; c = _nos.count(suf)
        if c >= 2 and c * len(suf) ** 3 > bs: best, bs = suf, c * len(suf) ** 3
    return best


_pairs = collections.Counter()
for m in re.finditer(r"([가-힣]+)\s?\(([A-Z]{2,6})(?![A-Za-z])", _txt):
    t = _term(m.group(1))
    if t and len(t) >= 3: _pairs[(m.group(2), t)] += 1
ABBR_AUTO = {}
for (ab, full), c in _pairs.most_common():
    ABBR_AUTO.setdefault(ab, full)
# human-checked corrections against the original context (2026-11-30, data/hansu/abbr_review.json): fix wrong names, drop non-abbreviations
import json as _json, os as _os
ABBR_REVIEW = {k: v for k, v in _json.load(open(f"{D}/abbr_review.json", encoding="utf-8")).items() if not k.startswith("_")} if _os.path.exists(f"{D}/abbr_review.json") else {}
ABBR = {}
for ab, full in ABBR_AUTO.items():
    r = ABBR_REVIEW.get(ab, {"action": "ok"})
    if r["action"] == "drop": continue
    ABBR[ab] = r["to"] if r["action"] == "fix" else full


# term dictionary of every '한글(English)' pair (scripts/build_term_dict.py, human review in Obsidian): used entries only
# (status 검수, or 자동 without warnings). English terms in a question get their Korean term appended (English questions over a Korean document).
_TD = _json.load(open(f"{D}/term_dict.json", encoding="utf-8"))["terms"] if _os.path.exists(f"{D}/term_dict.json") else {}
TERMS = {v["en"]: v["ko"] for v in _TD.values() if v["status"] == "검수" or (v["status"] == "자동" and not v["flags"])}
for _k, _v in _TD.items():                      # abbreviations found only by the wider dictionary (e.g. CPC)
    if _v["kind"] == "약어" and _k not in ABBR and _k not in ABBR_REVIEW and _v["en"] in TERMS: ABBR[_k] = _v["ko"]
for _p in sorted(glob.glob("C:/lyn/dify-lab/data/books/*/abbr.json")):      # 다른 책의 약어 사전 (검토본); 1권 1부 사전이 우선
    for ab, full in _json.load(open(_p, encoding="utf-8")).items():
        if not ab.startswith("_"): ABBR.setdefault(ab, full)
_have = {re.sub(r"\s+", "", t).lower() for t in TERMS}
for _p in sorted(glob.glob("C:/lyn/dify-lab/data/books/*/terms.json")):     # 다른 책의 한글-영어 용어 (검토본); 1권 1부 사전이 우선
    for en, ko in _json.load(open(_p, encoding="utf-8")).items():
        if not en.startswith("_") and re.sub(r"\s+", "", en).lower() not in _have: TERMS[en] = ko; _have.add(re.sub(r"\s+", "", en).lower())
_EN = sorted((t for t in TERMS if _TD.get(t, _TD.get(t.upper(), {})).get("kind") != "약어"), key=len, reverse=True)
_ENRX = re.compile(r"(?<![A-Za-z])(" + "|".join(re.escape(t).replace(r"\ ", r"\s*") for t in _EN) + r")(?:e?s)?(?![A-Za-z])", re.I) if _EN else None   # plural: 'tube support plates'
_ENKEY = {re.sub(r"\s+", "", t).lower(): t for t in _EN}


def expand_query(q):
    # (?<![A-Za-z]) instead of \b: also expands an abbreviation followed by a Korean particle ('RDT는')
    add = [ABBR[w] for w in dict.fromkeys(re.findall(r"(?<![A-Za-z])[A-Z]{2,6}(?![A-Za-z])", q)) if w in ABBR and ABBR[w] not in q]
    if _ENRX:                                   # longest English terms first, e.g. 'Reactor Coolant Pump' before 'Pump'
        for m in _ENRX.finditer(q):
            ko = TERMS[_ENKEY[re.sub(r"\s+", "", m.group(1)).lower()]]
            if ko not in q and ko not in add: add.append(ko)
    for t in colloq_terms(q):
        if t not in q and t not in add: add.append(t)
    return q + (" (" + ", ".join(add) + ")" if add else "")


_CQ = _json.load(open(f"{D}/colloq/dict.json", encoding="utf-8"))["entries"] if _os.path.exists(f"{D}/colloq/dict.json") and _os.environ.get("RAG_COLLOQ", "1") != "0" else []
_CQ = [(e["term"], [re.compile(p) for p in e["patterns"]]) for e in _CQ]


def colloq_terms(q):
    """textbook terms for everyday wording ('뚜껑 쪽 새는 걸 막는 고리' -> '오-링 밀봉장치'); reviewed dictionary data/hansu/colloq/dict.json, RAG_COLLOQ=0 turns it off"""
    s = re.sub(r"\s+", "", q)
    return [t for t, ps in _CQ if any(p.search(s) for p in ps)]


FIGQ = re.compile(r"그림|도면|사진|보여|생겼|단면도|구조도|figure|diagram|show", re.I)
REFUSE = re.compile(r"찾을\s*수\s*없|cannot find|not (?:found|available)", re.I)
IMG = re.compile(r"!\[[^\]]*\]\((http[^)]+)\)")
BROKEN = re.compile(r"(?<!!)\[(그림 p\.\d+)\]\((http[^)]+\.png)\)")
FIGBLK = re.compile(r"\[문서 (\d+)쪽 그림\] ([^\n]*)\n(!\[[^\]]*\]\((http[^)]+)\))")


def _words(s):
    """words with a closing particle taken off ('구조물은' -> '구조물'), so they can be found inside a caption"""
    return {re.sub(r"(으로|에서|은|는|이|가|을|를|의|로|도|와|과)$", "", w) if len(w) > 2 else w for w in re.findall(r"[가-힣]{2,}|[A-Za-z]{3,}", s)}


def fix_figure(q, ans, chunks):
    """figure requests: show the figure(s) of the chunks that match the question's words.
    several close matches -> all of them (up to 3, best first); the model refused but a matching figure exists -> the figure;
    nothing matches -> say so. Questions that do not ask for a figure lose any image line."""
    ans = BROKEN.sub(lambda m: f"![{m.group(1)}]({m.group(2)})", ans)
    if not FIGQ.search(q): return IMG.sub("", ans).strip()
    figs, seen = [], set()
    for rank, c in enumerate(chunks):
        for b in FIGBLK.finditer(c.get("content", "")):
            if b.group(4) in seen: continue
            seen.add(b.group(4)); cap, _, labels = b.group(2).partition(" | 그림 안 글자: ")
            figs.append({"rank": rank, "page": b.group(1), "caption": cap, "labels": labels, "md": b.group(3), "url": b.group(4)})
    qw = _words(FIGQ.sub(" ", q))
    inn = lambda w, t: w in re.sub(r"\s+", "", t)                 # caption '상부안내구조물집합체' contains the question words '상부안내구조물', '집합체'
    score = lambda f: sum(inn(w, f["caption"]) for w in qw) * 3 + sum(inn(w, f["labels"]) for w in qw)
    for f in figs: f["score"] = score(f); f["cap"] = sum(inn(w, f["caption"]) for w in qw)
    have = IMG.findall(ans); named = set(re.findall(r"(\d+)\s*쪽", IMG.sub("", ans)))
    for f in figs:
        if f["url"] in have: f["score"] += 1                       # the model's own pick wins a tie
        if f["page"] in named: f["score"] += 1                     # the page the answer names (a tie-breaker: the model sometimes names a wrong page)
    figs = sorted(figs, key=lambda f: (-f["score"], f["rank"]))
    text = IMG.sub("", ans).strip()
    if REFUSE.search(text) and figs and figs[0]["score"] < 3: figs = []   # the model found nothing and no figure matches the words: do not show a random one
    if not figs:
        return (text + "\n" if text and not REFUSE.search(text) else "") + "요청하신 내용의 그림은 문서에서 찾지 못했습니다."
    top_cap = max(f["cap"] for f in figs)                          # figures whose caption names as many of the question's words as the best one are shown too
    pick = [f for f in figs if f["score"] >= 3 and (f["score"] >= figs[0]["score"] * 0.8 or f["cap"] == top_cap)][:3] or figs[:1]
    if REFUSE.search(text): text = "요청하신 그림입니다." if len(pick) == 1 else "관련 그림이 여러 개 있습니다."
    head = "" if len(pick) == 1 else "\n관련 그림 " + str(len(pick)) + "개: " + ", ".join(f"{f['caption'].strip() or '그림'} ({f['page']}쪽)" for f in pick)
    return text + head + "\n" + "\n".join(f["md"] for f in pick)

if __name__ == "__main__":
    print(len(ABBR), {k: ABBR[k] for k in list(ABBR)[:25]})
    print(expand_query("RCP 몇 단?"))


# ---- unit pairs: tables give one value in two units ('ft³ / m³ | 10,008 /283.4', 'gpm(m³/h) | 330,000(90,010)', '0.907kg( 2.0 lbs )').
# A model sometimes writes the first value with the second unit ('10,008 m³'); the table pair says which number belongs to which unit.
_U = r"(?:m³/h(?:r)?|m3/h|m³|m3|ft³|ft3|gpm|psia|psig|kg/cm²a?|kg/cm2a?|kg/m²|lbs?|Ib|kg|cm|inch|in|°F|°C|℉|℃|g/cm³|gr/cm³|lb/ft³|Ib/ft³|BTU/Ib|lb/hr|1b/hr)"
_N = r"\d[\d,]*(?:\.\d+)?"
def _nu(u): return {"m3": "m³", "ft3": "ft³", "℉": "°F", "℃": "°C", "Ib": "lb", "lbs": "lb", "1b/hr": "lb/hr", "in": "inch", "kg/cm2": "kg/cm²", "kg/cm2a": "kg/cm²", "kg/cm²a": "kg/cm²", "m3/h": "m³/h", "m³/hr": "m³/h", "gr/cm³": "g/cm³", "Ib/ft³": "lb/ft³"}.get(u, u)
def _num(n): return n.replace(",", "")
def _fmt(n): return f"{int(n):,}" if n.isdigit() and len(n) > 3 else n


def unit_pairs(chunks):
    """[(value, unit, other value, other unit)] read from table rows in the chunks"""
    out = []
    for c in chunks:
        for line in (c.get("content") or "").split("\n"):
            cells = [x.strip() for x in line.strip().strip("|").split("|")]
            us = None
            for x in cells:
                m = re.search(rf"({_U})\s*[/(]\s*({_U})\s*\)?\s*$", x)
                if m: us = (_nu(m.group(1)), _nu(m.group(2)))
                v = re.fullmatch(rf"({_N})\s*[/(]\s*({_N})\s*\)?", x.replace(" ", ""))
                if us and v: out += [(_num(v.group(1)), us[0], _num(v.group(2)), us[1])]
                w = re.fullmatch(rf"({_N})({_U})\(({_N})({_U})\)", x.replace(" ", ""))
                if w: out += [(_num(w.group(1)), _nu(w.group(2)), _num(w.group(3)), _nu(w.group(4)))]
    return out


def fix_units(ans, chunks):
    """'10,008 m³' where the table pairs 10,008 with ft³ and 283.4 with m³ -> '283.4 m³'"""
    P = unit_pairs(chunks)
    if not P: return ans
    def sub(m):
        n, u = _num(m.group(1)), _nu(m.group(2))
        for a, ua, b, ub in P:
            if n == a and u == ub and ua != ub: return f"{_fmt(b)} {m.group(2)}"
            if n == b and u == ua and ua != ub: return f"{_fmt(a)} {m.group(2)}"
        return m.group(0)
    return re.sub(rf"({_N})\s*({_U})(?![A-Za-z/²³])", sub, ans)
