"""Extra, more varied questions (ids 47+). Each: type, style, question, evidence phrase (checked in merged_all.txt, spaces ignored), answer regexes (all must appear in the answer, spaces ignored), page.
Writes data/hansu/questions_extra.json"""
import json, re
D = r"C:\lyn\dify-lab\data\hansu"
T = re.sub(r"\s+", "", open(f"{D}/merged_all.txt", encoding="utf-8").read())
IMG = "http://127.0.0.1:8099/"
# (type, style, question, evidence, answer-regexes, page)
Q = [
 ("body", "정의·개념", "PWR은 무슨 약자이고 어떤 핵연료를 써?", "PressurizedWaterReactor", ["Pressurized|가압경수로", "저농축|우라늄"], 9),
 ("body", "정의·개념", "RCS가 뭐야?", "ReactorCoolantSystem", ["원자로냉각재계통|Reactor Coolant"], 9),
 ("body", "수치", "가압경수로 핵연료의 농축도는 보통 몇 %야?", "2~5%", ["2~5|2-5|2에서 5"], 9),
 ("body", "재질", "노심지지동체 집합체의 재질이 뭐야?", "오스테나이트스테인레스강", ["오스테나이트"], 14),
 ("body", "역할·목적", "기기냉각수계통은 방사능 오염 방지에 어떤 역할을 해?", "중간방벽역할", ["중간방벽|방벽"], 22),
 ("body", "절차·방법", "농축폐액은 운송이나 처분을 위해 어떻게 처리해?", "건조처리", ["건조"], 24),
 ("body", "구성", "보조급수계통은 어떤 펌프가 몇 대로 구성돼 있어?", "2대의전동기구동", ["2대", "전동기|터빈"], 28),
 ("body", "이유·목적", "보조급수계통은 비상 냉각 시 무엇을 제거하려고 증기발생기에 급수해?", "붕괴열", ["붕괴열"], 28),
 ("body", "정의·개념", "노내핵계측기는 어떤 종류의 검출기야?", "자기전원공급형", ["자기전원|Self-powered|Self powered"], 32),
 ("body", "수치", "원자로냉각재계통의 일정 압력은 kg/cm2로 얼마야?", "158.2kg/cm2", ["158\\.2"], 56),
 ("body", "수치", "계통 압력이 설계압력의 몇 % 이상 오르면 가압기 안전밸브가 작동해?", "110%이상", ["110"], 56),
 ("body", "구성", "원자로냉각재펌프는 어떤 형식이야?", "단단(Single-Stage)형", ["수직", "단단|Single"], 47),
 ("body", "수치", "원자로냉각재펌프 축밀봉에는 기계식 밀봉장치가 몇 개 쓰여?", "3개의기계식밀봉장치", ["3개|세 개|3단"], 49),
 ("body", "수치", "원자로용기 상부헤드의 관통부와 스터드볼트는 각각 몇 개야?", "54개의스터드볼트", ["84", "54"], 79),
 ("body", "이유·목적", "원자로용기 상부헤드의 두 O링 사이에 누설 탐지용 관을 둔 이유가 뭐야?", "누설탐지용관", ["누설"], 64),
 ("body", "수치", "연료집합체는 몇 × 몇 배열이야?", "16×16의정방배열", ["16"], 84),
 ("body", "수치", "전강도 제어봉 집합체는 몇 개야?", "65개의전강도제어봉집합체", ["65"], 85),
 ("body", "수치", "연료의 유효 길이는 몇 cm(몇 인치)야?", "381cm(150\")", ["381"], 95),
 ("body", "재질", "연료봉 피복관에는 어떤 재질을 써?", "ZIRLO", ["지르|Zircaloy|ZIRLO"], 95),
 ("body", "수치", "원자로심에 장전되는 연료집합체는 몇 다발이야?", "177다발", ["177"], 91),
 ("body", "이유·목적", "가압기 안의 물 체적을 충분히 두는 이유가 뭐야?", "전열기가노출되지", ["전열기"], 52),
 ("body", "구성", "제어봉 구동장치 압력 하우징은 어떤 뭉치들로 구성돼?", "전동기하우징뭉치와상부압력하우징뭉치", ["전동기", "상부압력"], 104),
 ("body", "역할·목적", "원자로냉각재계통의 기능 중 냉각유량과 관련된 것은 뭐야?", "냉각유량을제공한다", ["냉각"], 38),
 ("body", "구어체", "원자로 꼭대기 뚜껑은 뭘로 고정해?", "54개의스터드볼트", ["스터드"], 79),
 ("body", "구어체", "가압기는 압력을 어떻게 일정하게 유지해?", "침수형전열기", ["전열기|살수"], 56),
 ("body", "영어 질문", "What does the auxiliary feedwater system supply water to?", "증기발생기의2차측에급수를공급", ["증기발생기"], 28),
 ("body", "짧은 질문", "RCP 몇 단?", "단단(Single-Stage)형", ["단단|1단|Single|한 단"], 47),
 ("table", "표 값", "연료펠렛의 밀도는 gr/cm³로 얼마야?", "10.44", ["10\\.44"], 83),
 ("table", "표 값", "피복관 두께는 몇 cm야?", "0.0635(0.025)", ["0\\.0635"], 83),
 ("table", "표 값", "연료봉 하나의 무게는 대략 얼마야?", "약2.6", ["2\\.6"], 83),
 ("table", "표 값", "냉각재 입구 온도는 몇 °C야?", "564.5(296)", ["296"], 66),
 ("table", "표 값", "냉각재 출구 쪽 엔탈피(kcal/kg)는 얼마야?", "645(358.3)", ["358\\.3"], 66),
 ("table", "표 값", "독물질 혼합 펠렛에서 Gd2O3의 이론밀도는 얼마야?", "7.41", ["7\\.41"], 84),
 ("table", "표 값", "D2형 연료집합체는 몇 개 장전돼?", "|D2|24|", ["24"], 93),
 ("table", "표 값", "B1형 연료집합체의 U-235 농축도는?", "|B1|8|44|2.36/1.28|", ["2\\.36"], 93),
 ("table", "영어 질문", "What material is the fuel cladding made of?", "지르칼로이-4", ["지르칼로이|Zircaloy|zirconium|Zirc"], 83),
 ("table", "구어체", "최하단 지지격자는 무슨 재질이야?", "인코넬-625", ["인코넬"], 87),
 ("figure", "그림 요청", "원자로냉각재펌프 그림 보여줘", "p018_0", [], 18),
 ("figure", "그림 요청", "가압기 구조 그림 보여줘", "p020_0", [], 20),
 ("figure", "그림 요청", "원자로 전체 단면 그림 좀 보여줘", "p040_0", [], 40),
 ("figure", "그림 요청", "하부헤드와 원자로용기 몸통 그림 보여줘", "p062_0", [], 62),
 ("figure", "그림 요청", "원자로용기 내부 구조물은 어떻게 생겼어? 그림으로 보여줘", "p068_0", [], 68),
 ("figure", "그림 요청", "상부안내구조물 집합체 그림 보여줘", "p074_0", [], 74),
 ("figure", "그림 요청", "표준형 연료집합체 구조 그림 보여줘", "p085_0", [], 85),
 ("figure", "그림 요청", "원자로심 단면도 보여줘", "p092_0", [], 92),
 ("figure", "그림 요청", "전강도 제어봉 집합체 구조 그림이 있어?", "p101_0", [], 101),
 ("figure", "영어 질문", "Show me the figure of the pressurizer.", "p020_0", [], 20),
 ("unanswerable", "답 없음", "후쿠시마 사고의 원인은 뭐야?", None, [], None),
 ("unanswerable", "답 없음", "한수원 본사는 어디에 있어?", None, [], None),
 ("unanswerable", "답 없음", "터빈 발전기의 출력은 몇 MW야?", None, [], None),
 ("unanswerable", "답 없음", "원자로 한 기의 건설 비용은 얼마야?", None, [], None),
 ("unanswerable", "답 없음", "점심 메뉴 추천해줘", None, [], None),
]
out = []
for i, (t, style, q, ev, keys, pg) in enumerate(Q, 47):
    ok = None if (ev is None or t == "figure") else (re.sub(r"\s+", "", ev) in T)
    out.append({"id": i, "type": t, "style": style, "question": q, "evidence": ev, "keys": keys, "page": pg, "evidence_found": ok, "set": "extra"})
json.dump(out, open(f"{D}/questions_extra.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
bad = [o for o in out if o["evidence_found"] is False]
print(len(out), "extra questions; evidence verified", sum(1 for o in out if o["evidence_found"]), "missing", [(o["id"], o["question"], o["evidence"]) for o in bad])
