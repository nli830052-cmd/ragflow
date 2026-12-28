"""일상어 사전 후보: 교재 전문 용어마다 원문 문장을 붙이고, 이 PC의 LLM이 사람들이 쓸 법한 일상 표현 후보를 낸다. 사람이 검토해 승인한 짝만 검색에 쓴다.
확인용 질문(holdout)은 보지 않는다. -> data/hansu/colloq/candidates.json
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/colloq_candidates.py"""
import json, os, re, urllib.request
from collections import Counter
D = r"C:\lyn\dify-lab\data\hansu"; OUT = f"{D}/colloq"; os.makedirs(OUT, exist_ok=True)
C = [json.loads(l) for l in open(f"{D}/engine/chunks_C2p.jsonl", encoding="utf-8")]
SUF = "계통|장치|설비|구조물|집합체|펌프|밸브|탱크|용기|배관|노즐|발생기|가압기|열교환기|냉각기|저장고|저장조|계측기|피복관|헤드|플랜지|지지격자|안내관|복수기|터빈|격납건물|베어링|스프링"
DROP = {"자로용기", "기발생기", "어봉집합체", "료집합체", "보조계통", "관련계통", "제어계통", "냉각재계통", "감시계통", "보조설비", "계측설비", "감시설비", "격납건물계통",
        "지지구조물", "안내구조물", "베어링", "스프링", "냉각재펌프", "취급계통", "원전연료집합체", "발전기계통", "내부구조물"}
EXTRA = ["오-링", "피복관", "연료펠렛", "가압기", "복수기", "제어봉", "원자로노심", "신연료저장고", "노심보호용 판스프링"]
cnt = Counter()
for c in C:
    for m in re.finditer(r"(?:(?<=[\s(\[·,'\"“‘])|^)([가-힣]{1,14}(?:" + SUF + r"))(?=[\s)은는이가을를의에과와도로,.·(]|$)", c["content"], re.M):
        cnt[m.group(1)] += 1
terms = [k for k, v in cnt.most_common() if v >= 2 and len(k) >= 3 and k not in DROP and not re.search(r"(은|는|을|를|의|에서|으로|하는|되는|하여|있고)", k)]
terms += [t for t in EXTRA if t not in terms]


def sentences(term):
    """original sentences that say what the term is or does (definition / purpose first), with their page"""
    key = re.compile(re.escape(term).replace("\\-", "-?") if term != "오-링" else r"오-?링|O-Ring")
    out = []
    for c in C:
        for s in re.split(r"(?<=[.다])\s+|\n", c["content"]):
            if key.search(s) and 15 <= len(s) <= 220: out.append((c["page"], s.strip()))
    good = re.compile(r"위하여|위해|역할|기능|방지|막|제거|공급|보호|지지|냉각|설치|으로 구성|이란|이다")
    out.sort(key=lambda x: (not good.search(x[1]), len(x[1])))
    return out[:3]


PROMPT = """원자력발전소 교재의 전문 용어와 그 용어가 나오는 원문 문장입니다.
원자력을 잘 모르는 사람이 이 대상을 가리키며 질문할 때 쓸 법한 쉬운 일상 표현을 3개 쓰세요.
규칙: 원문 문장에 나온 생김새·위치·하는 일에 근거한 표현만 쓰세요. 원문에 없는 기능을 지어내지 마세요. 각 표현은 2~8단어의 명사구입니다. 전문 용어를 그대로 쓰지 마세요.
JSON으로만 답하세요: {{"일상어": ["...", "...", "..."]}}

용어: {term}
원문:
{src}"""


def llm(term, src):
    body = {"model": "gemma3n:e4b", "messages": [{"role": "user", "content": PROMPT.format(term=term, src=src)}], "stream": False, "format": "json", "options": {"temperature": 0, "num_predict": 150}}
    r = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try: return [x.strip() for x in json.loads(json.loads(urllib.request.urlopen(r, timeout=300).read())["message"]["content"]).get("일상어", []) if isinstance(x, str) and x.strip()][:3]
    except Exception: return []


res = []
for i, t in enumerate(terms, 1):
    ss = sentences(t)
    if not ss: continue
    cand = [c for c in llm(t, "\n".join(f"- ({p}쪽) {s}" for p, s in ss)) if c.replace(" ", "") != t]
    res.append({"term": t, "count": cnt.get(t, 0), "sources": [{"page": p, "text": s} for p, s in ss], "candidates": cand})
    print(i, t, cand, flush=True)
json.dump(res, open(f"{OUT}/candidates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("terms", len(res), "pairs", sum(len(r["candidates"]) for r in res))
