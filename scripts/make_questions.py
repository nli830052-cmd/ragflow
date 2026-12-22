"""Question-set draft for the Hansu scanned PDF. Evidence = short phrase that must appear (spaces ignored) in merged_all.txt; verifies each."""
import json, re
D = r"C:\lyn\dify-lab\data\hansu"
T = re.sub(r"\s+", "", open(f"{D}/merged_all.txt", encoding="utf-8").read())
Q = [
 # type, question, evidence, page
 ("body","격납건물 퍼지계통은 어떤 계통들로 구성돼?","대용적퍼지계통",26),
 ("body","대용적 퍼지계통은 언제 사용해?","핵연료재장전작업중격납건물의",26),
 ("body","안전주입계통의 목적은 뭐야?","노심을냉각하는수단",26),
 ("body","안전주입계통 중 수동적으로 작동하는 설비는?","수동적으로작동하는안전주입탱크",26),
 ("body","원자로보호계통의 안전채널은 보통 몇 개의 독립 채널로 구성돼?","네개의독립된채널",30),
 ("body","노심지지통의 스너버는 몇 개가 있고 어떤 역할을 해?","6개가있으며",70),
 ("body","원자로용기 입구노즐과 출구노즐은 각각 몇 개야?","4개의입구노",41),
 ("body","핵연료 펠렛은 몇 도에서 얼마나 소결해?","1700C에서12시간",81),
 ("body","핵분열성 기체는 정상 운전 중 펠렛 기공에 몇 % 존재해?","75%",81),
 ("body","스페이서 펠렛은 어떤 재질이야?","산화알루미늄재질의스페이서펠렛",81),
 ("body","지지격자는 안내관의 몇 개 지점에서 용접돼?","8개지점에서",87),
 ("body","제어봉 구동장치의 구동력은 어떻게 공급돼?","코일뭉치에의해공급",103),
 # tables
 ("table","원자로 노심 열출력은 몇 MWt야?","2,815",66),
 ("table","원자로 설계압력은 psia로 얼마야?","2,500(175.8)",66),
 ("table","원자로 냉각재 출구온도는 몇 °F야?","621.2(327.3)",66),
 ("table","연료펠렛의 직경은 몇 cm야?","0.826(0.325)",83),
 ("table","피복관 재질은 뭐야?","지르칼로이-4",83),
 ("table","연료봉 전체 길이는 몇 cm야?","409.36(161.168)",83),
 ("table","최하단 지지격자의 재질과 개당 무게는?","1.452kg",87),
 ("table","초기노심 연료집합체 장전에서 A형은 몇 개야?","|A|45|",93),
 # figures (expect image)
 ("figure","증기발생기 구조 그림 보여줘","p016_0",16),
 ("figure","원자로용기와 노심지지통 스너버 집합체 그림 보여줘","p070_0",70),
 ("figure","연료봉 구조 그림 보여줘","p081_0",81),
 ("figure","제어봉 구동장치 그림 보여줘","p103_0",103),
 ("figure","초기노심 장전모형 그림 보여줘","p093_0",93),
 # unanswerable
 ("unanswerable","원자로냉각재펌프의 정격 용량은 얼마야?",None,None),
 ("unanswerable","한수원의 올해 매출은?",None,None),
 ("unanswerable","오늘 서울 날씨 알려줘",None,None),
 ("unanswerable","이 교재의 저자는 누구야?",None,None),
 ("unanswerable","원자력발전소 직원이 지켜야 할 안전 수칙은?",None,None),
]

HARD = [
 ("body","최하단 스페이서 그리드에 인코넬-625를 쓰는 이유가 뭐야?","1,000°F이하에서연성과강도가좋고",90),
 ("body","원자로용기 안쪽 면은 부식 방지를 위해 무엇으로 덮여 있어?","오스테나이트스테인리스강",60),
 ("body","원자로 내부구조물은 어떤 두 가지로 나뉘어?","상부안내구조물뭉치",66),
 ("body","저온관에는 온도계측기가 전체 몇 개 설치돼 있어?","저온관전체12개",45),
 ("body","밀봉주입수 중 제어누설용으로 쓰이는 유량은 얼마야?","0.73m/hr(3.2gpm)",50),
 ("table","원자로 입구 쪽 냉각재 밀도는 얼마야?","45.9(0.735)",66),
 ("table","원자로 운전압력은 kg/cm2a로 얼마야?","2,250(158.2)",66),
 ("table","냉각재 총 유량은 gpm으로 얼마야?","330,000(90,010)",66),
 ("table","연료봉 플레넘 길이는 몇 cm야?","24.20(9.527)",83),
 ("table","독물질봉의 유효 길이는 몇 cm야?","342.9(135.0)",84),
 ("table","C1형 연료집합체는 몇 개 장전돼?","|C1|32|",93),
 ("table","지지격자는 연료집합체당 몇 개 들어가?","연료집합체당수|10개|1개",87),
 ("figure","홀다운링 그림이 있으면 보여줘","p075_0",75),
 ("figure","밀봉주입수가 흐르는 경로 그림 보여줘","p050_0",50),
 ("figure","원자로용기 전체 모습 그림 보여줘","p060_0",60),
 ("figure","하단 고정체가 어떻게 생겼는지 그림으로 보여줘","p090_0",90),
]
out = []
for set_, rows_ in (('basic', Q), ('hard', HARD)):
  for t, q, ev, p in rows_:
    ok = None if ev is None or t == "figure" else (re.sub(r"\s+", "", ev) in T)
    out.append({"id": len(out)+1, "type": t, "question": q, "evidence": ev, "page": p, "evidence_found": ok, "set": set_})
json.dump(out, open(f"{D}/questions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for o in out:
    if o["evidence_found"] is False: print("MISSING", o["id"], o["question"], o["evidence"])
print(len(out), "questions;", sum(1 for o in out if o["evidence_found"]), "evidence verified")
