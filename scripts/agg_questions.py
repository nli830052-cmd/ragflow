"""Sealed test set (ids 109+): comparison / listing / multi-value questions. Written AFTER the tuning rounds; run once, do not tune on it.
Writes data/hansu/questions_agg.json"""
import json, re
D = r"C:\lyn\dify-lab\data\hansu"
T = re.sub(r"\s+", "", open(f"{D}/merged_all.txt", encoding="utf-8").read())
# (style, question, evidence phrases (all must be in doc), answer regexes, page)
Q = [
 ("비교", "연료봉과 독물질봉의 유효 길이는 각각 얼마야?", ["381.01(150.1)", "342.9(135.0)"], ["381", "342\.9"], "83·84"),
 ("비교", "지지격자와 최하단 지지격자는 재질이 어떻게 달라?", ["지르칼로이-4", "인코넬-625"], ["지르칼로이", "인코넬"], 87),
 ("비교", "지지격자와 최하단 지지격자는 개당 무게가 각각 얼마야?", ["0.907kg", "1.452kg"], ["0\.907", "1\.452"], 87),
 ("비교", "원자로 입구와 출구의 냉각재 온도는 각각 몇 °C야?", ["564.5(296)", "621.2(327.3)"], ["296", "327"], 66),
 ("비교", "냉각재 입구와 출구의 밀도는 각각 얼마야?", ["45.9(0.735)", "41.2(0.660)"], ["0\.735", "0\.660|0\.66"], 66),
 ("비교", "원자로 설계압력과 운전압력은 각각 얼마야?", ["2,500(175.8)", "2,250(158.2)"], ["2,?500|175\.8", "2,?250|158\.2"], 66),
 ("비교", "연료펠렛 직경과 피복관 외경은 각각 몇 cm야?", ["0.826(0.325)", "0.97(0.382)"], ["0\.826", "0\.97"], 83),
 ("비교", "연료펠렛과 스페이서 펠렛은 재질이 어떻게 달라?", ["UO2", "산화알루미늄재질의스페이서펠렛"], ["UO|우라늄", "알루미늄"], "81·83"),
 ("비교", "A형과 D2형 연료집합체의 연료봉 수는 각각 몇 개야?", ["|A|45|45|1.29|236|", "|D2|24|44|3.33/2.90|128/100|"], ["236", "128"], 93),
 ("나열", "초기노심에서 연료집합체당 독물질봉이 8개인 형은 어떤 것들이야?", ["|B1|8|44|2.36/1.28|176/52|8|4|", "|C1|32|44|2.90/2.35|176/52|8|4|", "|D1|8|44|3.33/2.85|176/52|8|4|", "|D2|24|"], ["B1", "C1", "D1", "D2"], 93),
 ("나열", "안전주입계통을 구성하는 설비를 모두 말해줘.", ["고압안전주입계통과저압안전주입계통", "수동적으로작동하는안전주입탱크"], ["고압", "저압", "안전주입탱크"], 26),
 ("나열", "격납건물 퍼지계통은 몇 가지로 구성되고 각각 무엇이야?", ["대용적퍼지계통", "소용적퍼지계통", "원자로냉각재상실사"], ["대용적", "소용적", "상실"], 26),
]
out = []
for i, (style, q, ev, keys, pg) in enumerate(Q, 109):
    miss = [e for e in ev if re.sub(r"\s+", "", e) not in T]
    out.append({"id": i, "type": "aggregate", "style": style, "question": q, "evidence": ev, "keys": keys, "page": pg if isinstance(pg, int) else None, "evidence_found": not miss, "set": "agg", "missing": miss})
json.dump(out, open(f"{D}/questions_agg.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out), "questions; evidence OK", sum(o["evidence_found"] for o in out)); [print("MISSING", o["id"], o["missing"]) for o in out if o["missing"]]
