"""멀티턴 시험: 정답을 아는 기존 질문(괄호 안 id)을 2~3턴 대화로 나눠 묻고, 마지막 답을 그 질문의 정답 키로 채점한다.
화면과 같게 최근 3턴(바뀐 질문, 답 앞 200자, 되물음 여부)을 넘긴다.
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/multiturn_eval.py  -> data/hansu/multiturn/result.json"""
import json, re, sys, time
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
from engine import Engine
S = [  # (kind, turns, keys of the last answer)
 ("대상 이어받음", ["피복관 재질은 뭐야?", "두께는 몇 cm야?"], ["0\.0635"]),
 ("대상 이어받음", ["연료펠렛의 직경은 몇 cm야?", "밀도는 gr/cm³로 얼마야?"], ["10\.44"]),
 ("대상 이어받음", ["최하단 지지격자는 무슨 재질이야?", "개당 무게는?"], ["1\.452"]),
 ("대상 이어받음", ["연료봉 전체 길이는 몇 cm야?", "무게는 대략 얼마야?"], ["2\.6"]),
 ("대상 이어받음", ["원자로 입구관의 내부직경은 몇 cm야?", "온도는 몇 °C야?"], ["296"]),
 ("되물음 답", ["직경은 얼마야?", "연료펠렛"], ["0\.826"]),
 ("되물음 답", ["재질이 뭐야?", "피복관이요"], ["지르칼로이|Zircaloy"]),
 ("되물음 답", ["밀도는 얼마야?", "연료펠렛"], ["10\.44"]),
 ("되물음 답", ["무게는 얼마야?", "연료봉 하나"], ["2\.6"]),
 ("되물음 답", ["개수가 몇 개야?", "부분강 제어봉"], ["8개|8 개"]),
 ("지시어", ["정지냉각계통에는 정지냉각열교환기가 몇 대 있어?", "그럼 그 계통은 원자로냉각재 온도를 몇 도에서 몇 도까지 낮춰?"], ["17[67]", "52"]),
 ("지시어", ["C1형 연료집합체는 몇 개 장전돼?", "그럼 D2형은?"], ["24"]),
 ("지시어", ["저온관에는 온도계측기가 전체 몇 개 설치돼 있어?", "그럼 고온관에는 유로당 몇 개야?"], ["3개|세 개"]),
 ("지시어", ["원자로냉각재펌프는 어떤 형식이야?", "그거 확산판 날개는 몇 개야?"], ["11"]),
 ("지시어", ["가압기는 어떤 재질로 만들어졌어?", "그럼 정상운전 중 그 안은 물과 증기가 각각 몇 %씩 차 있어?"], ["50"]),
 ("지시어", ["안전주입계통의 목적은 뭐야?", "그중 수동적으로 작동하는 설비는?"], ["안전주입탱크"]),
 ("3턴", ["직경은 얼마야?", "연료펠렛", "밀도는?"], ["10\.44"]),
 ("3턴", ["피복관 재질은 뭐야?", "두께는 몇 cm야?", "그럼 연료펠렛의 직경은?"], ["0\.826"]),
 ("3턴", ["원자로용기 입구노즐과 출구노즐은 각각 몇 개야?", "상부헤드의 관통부와 스터드볼트는 각각 몇 개야?", "그럼 HJTC용 관통부는?"], ["2개|두 개"]),
 ("주제 바꿈", ["연료펠렛의 밀도는 얼마야?", "그럼 피복관 두께는?"], ["0\.0635"]),
 ("주제 바꿈", ["피복관 재질은 뭐야?", "RCP 몇 단?"], ["단단|1단|Single|한 단"]),
 ("주제 바꿈", ["연료펠렛의 직경은 몇 cm야?", "가압기는 어떤 재질로 만들어졌어?"], ["탄소강"]),
 ("주제 바꿈", ["C1형 연료집합체는 몇 개 장전돼?", "터빈 발전기의 출력은 몇 MW야?"], ["REFUSE"]),
 ("주제 바꿈", ["신연료는 어디에 저장돼?", "신연료저장고의 저장용량은 어느 정도로 설계돼 있어?"], ["1회분"]),
 ("주제 바꿈", ["RCS가 뭐야?", "격납건물 퍼지계통은 어떤 계통들로 구성돼?"], ["대용적", "소용적"]),
]
E = Engine(); out = []
for kind, turns, keys in S:
    hist, log = [], []
    for q in turns:
        r = E.ask(q, history=hist); hist.append({"q": r["question"], "a": r["answer"][:200], "asked_back": r["asked_back"]})
        log.append({"asked": q, "resolved": r["question"], "how": r["resolved_by"], "answer": r["answer"], "sec": r["sec"]})
    a = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", log[-1]["answer"]); body = re.sub(r"\s+", "", a)
    ok = bool(re.search(r"찾을\s*수\s*없", a)) if keys == ["REFUSE"] else all(re.search(k, body) for k in keys)
    out.append({"kind": kind, "turns": log, "keys": keys, "ok": ok}); print(("O" if ok else "X"), kind, "|", log[-1]["resolved"], "|", log[-1]["how"], "|", a.replace("\n", " ")[:90], f"{log[-1]['sec']}s", flush=True)
json.dump(out, open(r"C:\lyn\dify-lab\data\hansu\multiturn\result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", sum(x["ok"] for x in out), "/", len(out), {k: f"{sum(x['ok'] for x in out if x['kind'] == k)}/{sum(x['kind'] == k for x in out)}" for k in dict.fromkeys(x["kind"] for x in out)})
