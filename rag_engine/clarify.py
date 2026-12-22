"""대상이 빠진 질문 판별: 질문에 속성(길이·직경·무게…)만 있고 그 속성의 주인(기기·부품·계통 이름)이 없으면 되묻는다.
주인으로 치는 말: 속성·일반어를 뺀 명사/영문 약어/숫자 기호. Kiwi 품사만 쓰며 LLM을 부르지 않는다."""
import re

ATTR = {"길이", "직경", "외경", "내경", "지름", "무게", "중량", "재질", "밀도", "개수", "갯수", "수량", "압력", "온도", "도", "크기", "두께", "높이", "너비", "폭", "용량", "유량", "속도", "부피", "면적",
        "값", "수치", "정도", "얼마", "몇", "전체", "각각", "총", "것", "거", "뭐", "무엇", "이것", "그것", "여기", "cm", "mm", "kg", "개", "도", "kg/cm", "inch", "c", "f", "k", "m", "psia", "psig", "psi", "mwt", "mw", "gpm", "lbs", "gr", "kcal", "℃", "℉", "°c", "°f"}
# item words of the textbook tables (표2-2·2-3·2-5·2-8 항목 이름): what is measured, and the words that only qualify it ('설계온도' = 설계 + 온도)
ATTR |= {"설정치", "설정값", "설정", "치", "m³", "m3", "ft³", "cm²", "kg/cm²", "g/cm³", "m³/h", "lb", "in", "인치", "파운드", "톤"}   # units with ²·³ (Kiwi keeps them as one SL token)
ATTR |= {"출력", "열출력", "전기출력", "체적", "유동률", "운전압", "설계압", "설계", "정격", "운전", "정상", "이론", "평균", "개당", "최대", "최소", "이론밀도"}
# a kind of equipment alone does not name a thing: the textbook has dozens of pumps, valves, tanks ('펌프 용량은 얼마야?')
KINDS = {"펌프", "밸브", "탱크", "열교환기", "기기"}
_kiwi = None


def missing_subject(q):
    """True when the question names no thing, only an attribute (e.g. '직경은 얼마야?')."""
    global _kiwi
    if _kiwi is None:
        from kiwipiepy import Kiwi
        _kiwi = Kiwi()
    toks = [t for t in _kiwi.tokenize(q) if t.tag in ("NNG", "NNP", "NR", "SL", "XR") or t.tag == "SN" and False]
    owner = [t.form for t in toks if t.form.lower() not in ATTR and t.form not in KINDS]
    return not owner


KIND_EXAMPLES = {"탱크": ("체적제어탱크", "안전주입탱크", "재장전수탱크", "복수저장탱크"), "펌프": ("원자로냉각재펌프", "충전펌프", "보조급수펌프", "안전주입펌프"),
                 "밸브": ("안전밸브", "격리밸브", "살수밸브", "터빈밸브"), "열교환기": ("재생열교환기", "정지냉각열교환기", "기기냉각수열교환기", "비재생열교환기"), "기기": ("원자로냉각재펌프", "증기발생기", "가압기", "체적제어탱크")}


def ask_back(q):
    t = re.sub(r"\s", "", q)
    for kind, ex in KIND_EXAMPLES.items():                       # a kind of equipment alone: name the kind, give examples of that kind
        if kind in t:
            return f"문서에는 {kind}가 여러 개 있어 어떤 {kind}인지 알려 주셔야 합니다. 어떤 {kind}에 대한 질문인가요? (예: {', '.join(ex)})"
    return ("어떤 대상에 대한 질문인가요? 문서에는 같은 항목(길이·직경·무게·재질·개수·압력·온도 등)이 "
            "여러 기기와 부품에 나옵니다. 대상(예: 연료펠렛, 피복관, 원자로용기, 제어봉)을 함께 알려 주세요.")


# a term that names several different things in the textbook: the question must say which ('정지신호' = 원자로 정지신호 / 터빈 정지신호)
AMBIGUOUS = {"정지신호": ("원자로", "터빈")}


def ambiguous_term(q):
    """-> the ask-back text when the question uses a many-meaning term without naming one of its kinds, else ''."""
    t = re.sub(r"\s", "", q)
    for term, kinds in AMBIGUOUS.items():
        if term in t and not any(k in t for k in kinds):
            return f"문서에 '{term}'는 {', '.join(kinds)} 등 여러 가지가 있습니다. 어느 {term}를 말씀하시나요? (예: {kinds[0]} {term}, {kinds[1]} {term})"
    return ""


_THIS = re.compile(r"(?:^|\s)(?:이|그|저)\s*(?:원전|발전소|원자력발전소|발전기|계통|기기|설비|장치|탱크|펌프|밸브)(?:을|를|은|는|이|가|의|에|에서|도)?(?:\s|$)")


def points_at_nothing(q):
    """'이 원전을 짓는 데 …': 'this plant/system' with no name; the textbook has several (표준형, APR1400 …) and nothing says which is meant -> ask back."""
    return bool(_THIS.search(q))


def ask_which(q):
    return "'이/그/저'가 어떤 것인지 알 수 없습니다. 문서에는 같은 종류가 여러 개 나옵니다(예: 표준형 원전, APR1400, 한울·고리 호기). 이름을 함께 알려 주세요."
