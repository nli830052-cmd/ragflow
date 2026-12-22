"""멀티턴: 후속 질문을 앞 대화(최근 3턴)를 보고 혼자서도 뜻이 통하는 질문으로 바꾼다. 검색·답변은 바뀐 질문으로 평소대로 한다.
  1) 되물음에 대한 답 ("피복관이요")        -> 앞 질문 + 대상:      "피복관의 직경은 얼마야?"     (규칙)
  2) 대상 없이 속성만 ("외경은 몇 cm야?")    -> 직전 질문의 대상 + 질문: "피복관의 외경은 몇 cm야?"   (규칙)
  3) 지시어 ("그건 / 그럼 ~은?")            -> 이 PC의 LLM이 한 문장으로 다시 씀                    (1~3초)
LLM에는 앞 질문 하나만 준다(답은 주지 않음). 기록은 화면이 보내며 서버에는 저장하지 않는다. 예전 답은 대상을 찾는 데만 쓰고 근거로 쓰지 않는다.
history: [{"q": 바뀐 질문, "a": 답 앞부분, "asked_back": bool}] (오래된 것부터)"""
import json, re, urllib.request
import clarify

TURNS = 3
POINTER = re.compile(r"^\s*(그럼|그러면|그건|그거|그것|그게|이건|이거|저건|거기)|(그것|그거|그건|거기)[은는이가을를의에]")
QWORD = {"뭐", "무엇", "얼마", "몇", "어디", "언제", "누구", "어떻게", "왜"}
REWRITE = """당신은 질문 재작성기입니다. 마지막 질문을 앞 질문을 보지 않아도 뜻이 통하는 질문 한 문장으로 바꾸세요.
규칙: '그럼', '그거', '그건', '그 계통', '그 안' 같은 말을 앞 질문에 나온 대상 이름으로 바꾸고, 빠진 내용(무엇을 묻는지)은 앞 질문에서 가져오세요. 답하지 마세요.

예시
앞 질문: 반차는 몇 시간이야?
마지막 질문: 그럼 반반차는?
재작성: 반반차는 몇 시간이야?

예시
앞 질문: A펌프의 유량은 얼마야?
마지막 질문: 그거 정격 압력은?
재작성: A펌프의 정격 압력은 얼마야?

예시
앞 질문: 1호기 냉각탑은 몇 개야?
마지막 질문: 그럼 2호기에는 몇 개씩 있어?
재작성: 2호기에는 냉각탑이 몇 개씩 있어?

앞 질문: {prev}
마지막 질문: {q}
재작성:"""


def subject(q):
    """the thing a question is about: the naming words before the first topic / subject / 'and' particle, widened to whole words
    ('최하단 지지격자의 재질과 개당 무게는?' -> '최하단 지지격자', 'C1형 연료집합체는 몇 개 장전돼?' -> 'C1형 연료집합체')"""
    clarify.missing_subject("")                      # loads Kiwi
    sp = []
    for t in clarify._kiwi.tokenize(q):
        if t.tag in ("JX", "JKS", "JC") and sp: break
        if t.tag in ("NNG", "NNP", "NR", "SL", "XR") and t.form.lower() not in clarify.ATTR and t.form not in QWORD: sp.append((t.start, t.start + t.len))
    if not sp: return ""
    a = q.rfind(" ", 0, sp[0][0]) + 1
    s = re.sub(r"(의|은|는|이|가|을|를)$", "", q[a:sp[-1][1]]).strip()
    s = re.sub(r"의 \S+$", "", s)                                        # '…저장고의 저장', '…핵연료의 농축': the last '의 X' is what is asked about
    return re.sub(r"\s+(그림|사진|도면|이유|형식|구조|기능|역할|종류|원리|구성)$", "", s)


def _llm(cfg, q, prev):
    body = {"model": cfg["model"], "messages": [{"role": "user", "content": REWRITE.format(prev=prev, q=q)}], "stream": False, "options": {"temperature": 0, "num_predict": 80}}
    r = urllib.request.Request(cfg["url"] + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    out = json.loads(urllib.request.urlopen(r, timeout=300).read())["message"]["content"].strip().split("\n")[0].strip().strip('"')
    out = re.sub(r"^(재작성\s*[:：]\s*)?(그럼|그러면)\s+", "", out)
    return out if 2 < len(out) < 200 else q


GENERIC = {"값", "수치", "정도", "얼마", "몇", "전체", "각각", "총", "것", "거", "뭐", "무엇", "이것", "그것", "여기", "개", "도"}


def _asks_attr(q):
    """the question names a real attribute (두께, 직경, 재질 …), not only '몇 개 / 얼마'"""
    clarify.missing_subject("")
    return any(t.form in clarify.ATTR and t.form not in GENERIC and t.tag.startswith("NN") for t in clarify._kiwi.tokenize(q))


def resolve(q, history, cfg):
    """-> (question to search and answer, how: '' | '되물음 답' | '새 대상' | 'LLM 재작성' | '대상 이어받음' | '물음 이어받음')"""
    hist = [h for h in (history or []) if h.get("q")][-TURNS:]
    if not hist: return q, ""
    last = hist[-1]
    if last.get("asked_back") and not clarify.missing_subject(q) and not re.search(r"[?？]|뭐|얼마|몇", q):
        s = subject(q)
        if s: return f"{s}의 {last['q']}", "되물음 답"
    m = re.match(r"\s*(그럼|그러면)\s+(.+)", q)
    if m and not re.search(r"그것|그거|그건|거기|그\s", m.group(2)) and subject(m.group(2)) and _asks_attr(m.group(2)):
        return m.group(2), "새 대상"                  # '그럼 피복관 두께는?': names its own thing and what is asked -> no rewrite
    if POINTER.search(q):
        prev = next((h["q"] for h in reversed(hist) if not h.get("asked_back")), "")
        if prev: return _llm(cfg, q, prev), "LLM 재작성"
    if clarify.missing_subject(q) and (_asks_attr(q) or re.search(r"[?？]|뭐|얼마|몇|어디|언제|어떻게|왜|알려", q)):   # not '고마워'
        for h in reversed(hist):
            s = "" if h.get("asked_back") else subject(h["q"])
            if s: return f"{s}의 {q}", "대상 이어받음"
    if not last.get("asked_back") and _bare(q):
        s = subject(last["q"])
        if s and s in last["q"]: return last["q"].replace(s, _keep_owner(s, _bare(q)), 1), "물음 이어받음"
    return q, ""


def _keep_owner(prev, new):
    """'기기냉각수펌프' -> '보충펌프는?': both are 펌프, so the new one belongs to the same system -> '기기냉각수 보충펌프'
    (only when a passage names both and its section is the owner's system, e.g. '1차기기 냉각수계통'; 보충펌프 is in several systems)"""
    k = 0
    while k < min(len(prev), len(new)) and prev[-1 - k] == new[-1 - k]: k += 1
    owner = prev[:len(prev) - k].strip()
    if k < 2 or len(owner) < 2 or owner in new: return new
    import json as _j, coverage as _c
    rows = [_j.loads(l) for l in open(_c._chunks_path(), encoding="utf-8")]
    sec = lambda r: re.sub(r"\s", "", r.get("section") or "")
    if not any(prev in r["content"] and new in r["content"] and owner.replace(" ", "") in sec(r) for r in rows): return new
    return f"{owner} {new}"


def _bare(q):
    """'제어봉집합체는?' -> '제어봉집합체': only a thing is named, nothing is asked (no attribute, no question word); else ''"""
    m = re.fullmatch(r"\s*(.{2,30}?)\s*(은|는|이요|요)?\s*[?？]?\s*", q)
    if not m or re.search(r"[?？]?$", q) is None: return ""
    t = m.group(1)
    if any(w in t for w in QWORD) or _asks_attr(t) or clarify.missing_subject(t) or POINTER.search(t) or " " in t.strip() and len(t.split()) > 3: return ""
    return t.strip()
