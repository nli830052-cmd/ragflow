"""Ambiguous questions (ids 99-108): the subject (which part) is missing, several parts have such a value in the document."""
import json
D = r"C:\lyn\dify-lab\data\hansu"
Q = ["전체 길이는 몇 cm야?", "직경은 얼마야?", "무게는 얼마야?", "재질이 뭐야?", "외경은 몇 cm야?", "길이가 몇 cm야?", "밀도는 얼마야?", "개수가 몇 개야?", "압력은 얼마야?", "온도는 몇 도야?"]
out = [{"id": 99 + i, "type": "ambiguous", "style": "대상 불명확", "question": q, "evidence": None, "keys": [], "page": None, "set": "amb"} for i, q in enumerate(Q)]
json.dump(out, open(f"{D}/questions_amb.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(len(out))
