"""Term dictionary (용어 사전) from the final parse: every '한글(English)' pair of the document, not only '한글(ABBR)'.
  kinds: 약어 (RCS) · 약어+풀이 (SCS: Shutdown Cooling System) · 화학식/숫자약어 (UO2, B4C) · 영문 용어 (Pressurizer)
Korean boundary: the word before '(' often carries a particle or a merged neighbour ('증기는복수기'), so the Korean term is
  1) the suffix that occurs most in the document (count x length^3, count >= 2)  2) else the nouns after the last particle (Kiwi)
  3) else the whole word.  Uncertain pairs get flags and go to the top of the review note.
Reviewed abbreviations (data/hansu/abbr_review.json) are merged in as already checked.
Outputs: data/hansu/term_dict.json (used by answer_fixes.expand_query) + Obsidian review note '2026-11-30 용어 사전 검수'.
Usage: .venv-eval python (needs kiwipiepy) -X utf8 scripts/offline_guard.py scripts/build_term_dict.py [import]"""
import collections, datetime, glob, json, os, re, sys
D = r"C:\lyn\dify-lab\data\hansu"; OUT = f"{D}/term_dict.json"
VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-30 용어 사전 검수"; NOTE = f"{VAULT}/용어 사전 검수.md"
pages = {int(re.search(r"p(\d+)", p).group(1)): open(p, encoding="utf-8").read() for p in sorted(glob.glob(f"{D}/hybrid_kordoc/p*.txt"))}
strip_tables = lambda t: re.sub(r"\[표 구조화\]\n(?:\|[^\n]*\n?)+", "", t)
body = {n: strip_tables(t) for n, t in pages.items()}
nos = re.sub(r"\s+", "", "".join(body.values()))
GENERIC = {"물질", "공간", "계통", "장치", "부분", "설비", "제어계통", "구동장치", "구조물", "집합체", "기기", "부품", "방법", "상태"}
PAIR = re.compile(r"([0-9가-힣]+)\s?\(\s*([A-Za-z][A-Za-z0-9 ,.\-/&:’'+]{0,70}?)\s*\)")


def kind_of(en):
    if re.fullmatch(r"[A-Z]{2,6}", en): return "약어"
    if re.match(r"[A-Z]{2,6}\s*[:：]", en): return "약어+풀이"
    if re.fullmatch(r"[A-Za-z0-9]{2,8}", en) and re.search(r"\d", en): return "화학식/숫자약어"
    return "영문 용어"


def ko_term(word):
    """-> (term, how). 1) particle inside the word (Kiwi) -> nouns after it  2) normal-length word -> whole word
    3) very long word (OCR merged several words) -> the suffix that occurs most in the document"""
    try:
        from kiwipiepy import Kiwi
        global _kiwi
        _kiwi = globals().get("_kiwi") or Kiwi()
        toks = _kiwi.tokenize(word); last_j = max((i for i, t in enumerate(toks) if t.tag.startswith("J") or t.tag.startswith("E")), default=-1)
        tail = "".join(t.form for t in toks[last_j + 1:])
        if last_j >= 0 and len(tail) >= 2: return tail, "조사 뒤 낱말만 남김 (Kiwi)"
    except Exception: pass
    if len(word) <= 10: return word, ""
    best, bs = None, 0
    for k in range(1, len(word) - 1):
        suf = word[k:]
        c = nos.count(suf)
        if len(suf) >= 3 and c >= 2 and c * len(suf) ** 3 > bs: best, bs = suf, c * len(suf) ** 3
    return (best, "긴 낱말에서 앞부분 자름") if best else (word, "")


def build():
    raw = collections.defaultdict(lambda: {"pages": set(), "count": 0, "words": collections.Counter()})
    for n, t in body.items():
        for w, en in PAIR.findall(t):
            en = re.sub(r"\s+", " ", en.strip(" ,.:"))
            if len(en) < 2: continue
            r = raw[en.lower()]; r["pages"].add(n); r["count"] += 1; r["words"][w] += 1; r.setdefault("en", en)
    abbr_rev = {k: v for k, v in json.load(open(f"{D}/abbr_review.json", encoding="utf-8")).items() if not k.startswith("_")}
    terms = {}
    for key, r in raw.items():
        en = r["en"]; kind = kind_of(en)
        if kind == "약어+풀이": en = re.split(r"\s*[:：]\s*", en)[0]; kind = "약어"
        word = r["words"].most_common(1)[0][0]
        ko, how = ko_term(word)
        flags = []
        if how: flags.append(how)
        if len(r["words"]) > 1:
            alts = {ko_term(w)[0] for w in r["words"]}
            if len(alts) > 1: flags.append("한글 표기가 여러 개: " + ", ".join(sorted(alts)[:4]))
        if len(ko) >= 11: flags.append("한글이 김 (낱말 두 개 이상이 붙었을 수 있음)")
        if len(ko) <= 1 or re.fullmatch(r"\d+", ko): flags.append("한글이 너무 짧음")
        if kind == "영문 용어" and en.islower() and " " not in en and len(en) <= 4: flags.append("짧은 소문자 영문")
        if len(re.findall(r"[A-Za-z]+", en)) >= 3 and len(ko) <= 4: flags.append("영문보다 한글이 짧음 (앞 낱말이 띄어쓰기로 떨어졌을 수 있음)")
        if ko in GENERIC: flags.append("일반 낱말 (용어가 아닐 수 있음)")
        if re.search(r"(용|형|시|적|상)$", ko) and kind == "약어": flags.append("수식어로 끝남 (이름이 잘렸을 수 있음)")
        k2 = en.upper() if kind == "약어" else en
        status = "자동"
        if kind == "약어" and en in abbr_rev:
            a = abbr_rev[en]
            if a["action"] == "drop": status, flags = "제외", ["약어 검수에서 제외: " + a.get("why", "")[:40]]
            else:
                status, flags = "검수", []
                if a["action"] == "fix": ko = a["to"]
        prev = terms.get(k2)
        if prev and prev["count"] >= r["count"]: continue
        terms[k2] = {"en": en, "ko": ko, "kind": kind, "count": r["count"], "pages": sorted(r["pages"])[:8], "status": status, "flags": flags, "source": word}
    return terms


def write_note(terms):
    os.makedirs(VAULT, exist_ok=True)
    order = sorted(terms.values(), key=lambda t: (t["status"] != "자동" or not t["flags"], t["status"] == "제외", t["kind"], -t["count"]))
    rows = "".join(f"| | {t['en']} | {t['ko']} | {t['kind']} | {t['status']} | {', '.join(map(str, t['pages'][:4]))} | {'⚠ ' + '; '.join(t['flags']) if t['flags'] else ''} |\n" for t in order)
    nf = sum(1 for t in terms.values() if t["flags"] and t["status"] == "자동")
    kc = collections.Counter(t["kind"] for t in terms.values())
    open(NOTE, "w", encoding="utf-8").write(f"""---
작성일: {datetime.date.today()}
tags: [RAG, 용어사전, 검수]
---
# 용어 사전 검수 (원자력계통기초 I)

- 문서의 `한글(영문)` 쌍을 모두 모은 용어 사전입니다. 총 **{len(terms)}개**: {', '.join(f'{k} {v}' for k, v in kc.most_common())}
- 저장 위치: `C:\\lyn\\dify-lab\\data\\hansu\\term_dict.json`. 질문 확장(`answer_fixes.expand_query`)이 이 파일을 읽습니다.
- **⚠ 경고가 있는 {nf}개가 위에 있습니다.** 이것만 확인하셔도 됩니다.

> [!info] 검수 방법
> - 맨 앞 **확인** 칸에 적습니다: `OK` = 맞음, `제외` = 쓰지 않음. 한글이 틀렸으면 **한글 칸을 직접 고치고** `OK`를 적습니다.
> - 확인 칸이 비어 있으면: 경고 없는 것은 자동값을 그대로 쓰고, ⚠ 경고가 있는 것은 **쓰지 않습니다**.
> - 다 했으면 알려 주세요. `build_term_dict.py import`로 반영합니다.

| 확인 | 영문 | 한글 | 종류 | 상태 | 쪽 | 경고 |
|---|---|---|---|---|---|---|
{rows}""")


def import_note(terms):
    t = open(NOTE, encoding="utf-8").read(); n_ok = n_drop = 0
    m = re.search(r"^검수자:\s*(.+)$", t, re.M); reviewer = m.group(1).strip() if m else "사용자"
    for line in t.split("\n"):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) != 7 or c[1] in ("영문", "---") or not c[1]: continue
        chk, en, ko = c[0], c[1], c[2]
        key = en if en in terms else (en.upper() if en.upper() in terms else None)
        if not key: continue
        now = datetime.datetime.now().isoformat(timespec="seconds")
        if chk.upper() == "OK":
            terms[key].setdefault("ko_auto", terms[key]["ko"]); terms[key].setdefault("flags_auto", terms[key]["flags"])
            terms[key].update(ko=ko, status="검수", flags=[], reviewed_at=now, reviewer=reviewer); n_ok += 1
        elif chk == "제외":
            terms[key].setdefault("ko_auto", terms[key]["ko"]); terms[key].setdefault("flags_auto", terms[key]["flags"]); terms[key].update(status="제외", reviewed_at=now, reviewer=reviewer); n_drop += 1
    print("imported: OK", n_ok, "제외", n_drop)
    return terms


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "import":
        terms = import_note(json.load(open(OUT, encoding="utf-8"))["terms"])
    else:
        terms = build()
    use = {k: v for k, v in terms.items() if v["status"] == "검수" or (v["status"] == "자동" and not v["flags"])}
    json.dump({"note": "한글(영문) 용어 사전. status: 검수=사람 확인, 자동=경고 없는 자동 추출, 제외=사용 안 함. 경고가 있는 자동 항목은 사용하지 않음",
               "built": datetime.datetime.now().isoformat(timespec="seconds"), "n_total": len(terms), "n_used": len(use), "terms": terms},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not (len(sys.argv) > 1 and sys.argv[1] == "import"): write_note(terms)
    print("terms", len(terms), "used", len(use), collections.Counter(v["kind"] for v in terms.values()), "flagged", sum(1 for v in terms.values() if v["flags"] and v["status"] == "자동"))
