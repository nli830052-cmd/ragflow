"""답 없는 질문 막기: 질문이 묻는 말(질문어 '몇·얼마·뭐·어디 …' 바로 앞의 명사와 바로 뒤의 단위)이 교재 전체에 한 번도 나오지 않으면
LLM에 넘기지 않고 '문서에서 찾을 수 없습니다'로 답한다 (예: '모터 전압은 몇 kV야?' -> kV 없음, '냉각탑은 몇 개야?' -> 냉각탑 없음).
검색된 4조각이 아니라 교재 전체를 본다: '입구 냉각재 밀도'처럼 그 조각에는 말이 없어도 답이 있는 경우를 막지 않기 위해서다.
질문 틀 말(이유·종류·방식 …)과 시점 말(평상시 …)은 보지 않고, 일상어 사전에 걸린 질문은 검사하지 않는다(일상어는 원래 교재에 없는 말).
LLM을 쓰지 않으므로 답변 모델을 바꿔도 그대로 동작한다."""
import json, re
import clarify

QW = {"몇", "얼마", "뭐", "무엇", "어디", "어떤", "언제", "누구", "어느", "어떻게", "왜"}
FRAME = {"이유", "종류", "형식", "부품", "장치", "도움", "물건", "방식", "부분", "구성", "역할", "기능", "원리", "차이", "특징", "과정", "목적", "방법", "곳", "것", "거", "안", "위", "아래",
         "계통", "구조", "모양", "형태", "재질", "순서", "단계", "절차", "항목", "사항", "경우", "원인", "효과", "영향", "관계", "의미", "뜻", "정의", "내용", "시스템", "값", "수치", "정도", "총", "전체", "각각",
         "평상시", "평소", "정상시", "운전중", "사고시", "현재", "처음", "지금", "때", "후", "전", "중"}
SYN = {"시간": [d + u for d in "0123456789" for u in ("분", "초", "시간")], "인치": ["inch", '"', "”"], "파운드": ["lb", "lbs", "ib"], "톤": ["ton"], "도": ["°c", "°f", "℃", "℉"], "킬로그램": ["kg"], "센티": ["cm"], "퍼센트": ["%"], "리터": ["ℓ", "liter"]}
_doc = None; _spaced = None


_key = None; _loader = None


def bind(key, loader):
    """the words are looked up in the collection being asked, not in a fixed file: a new document must not be judged by the textbook's vocabulary.
    loader() returns the chunk texts of that collection; the cache is rebuilt whenever the key changes."""
    global _key, _loader, _doc, _spaced
    if key != _key: _key, _loader, _doc, _spaced = key, loader, None, None


def _contents():
    if _loader is not None: return list(_loader())
    from engine import CFG
    return [json.loads(l)["content"] for l in open(CFG["chunks"], encoding="utf-8")]


def _text():
    global _doc
    if _doc is None: _doc = re.sub(r"\s", "", "".join(_contents())).lower()
    return _doc


def _found(v):
    """two-letter words are looked up with the spaces kept: with spaces removed '증가 격납' contains '가격'"""
    global _spaced
    if len(v) > 2: return v in _text()
    if _spaced is None: _spaced = re.sub(r"\s+", " ", "".join(_contents())).lower()
    return v in _spaced


def asked(q):
    """the words a question asks about: the noun right before the question word and the unit right after it; without a question word, the last noun"""
    clarify.missing_subject("")
    toks = clarify._kiwi.tokenize(q); out = []
    for i, t in enumerate(toks):
        if t.form in QW or t.form.startswith("얼마"):   # '얼마나' is one token
            j = i - 1
            while j >= 0 and toks[j].tag in ("JX", "JKS", "JKO", "JKB", "JC", "SP"): j -= 1
            if j >= 0 and toks[j].tag in ("NNG", "NNP", "SL"): out.append(toks[j].form)
            if i + 1 < len(toks) and toks[i + 1].tag in ("SL", "NNB", "NNG") and toks[i + 1].form not in ("개", "가지", "번", "분"): out.append(toks[i + 1].form)
            return out
    # no question word ('안전 수칙은?', '날씨 알려줘'): the last noun before the closing particle/verb is what is asked
    rest = [t for t in toks if t.tag not in ("SF", "SP")]
    while rest and rest[-1].tag.startswith(("J", "E", "V", "XS")): rest.pop()
    return [rest[-1].form] if rest and rest[-1].tag in ("NNG", "NNP") else []


def missing(q, colloq=()):
    """asked words that appear nowhere in the textbook ([] = let the model answer)"""
    if colloq: return []
    return [a for a in asked(q) + named(q) if a not in FRAME and not any(_found(v) for v in [a.lower()] + SYN.get(a.lower(), []))]


def named(q):
    """proper nouns of the question (후쿠시마, 체르노빌 …): a name the textbook never mentions means the question is about something else -> not answerable from it"""
    clarify.missing_subject("")
    return [t.form for t in clarify._kiwi.tokenize(q) if t.tag == "NNP" and len(t.form) >= 3 and re.fullmatch(r"[가-힣]+", t.form)]
