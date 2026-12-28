"""설명형 답의 완전성: data/hansu/explain/points.json의 요점을 답이 몇 개 담는지. 128문항·확인용 결과 파일에서 답을 읽는다.
Usage: python -X utf8 scripts/explain_score.py F5 [v1tag] [v2tag]"""
import json, re, sys
D = r"C:\lyn\dify-lab\data\hansu"; t = sys.argv[1]; t1 = sys.argv[2] if len(sys.argv) > 2 else t; t2 = sys.argv[3] if len(sys.argv) > 3 else "v2_" + t
A = {("128", x["id"]): x["answer"] for x in json.load(open(f"{D}/qa_all_gemma3n_e4b_{t}.json", encoding="utf-8"))}
A.update({("v1", x["id"]): x["answer"] for x in json.load(open(f"{D}/holdout/result_{t1}.json", encoding="utf-8"))})
A.update({("v2", x["id"]): x["answer"] for x in json.load(open(f"{D}/holdout/result_{t2}.json", encoding="utf-8"))})
P = json.load(open(f"{D}/explain/points.json", encoding="utf-8")); got = tot = full = 0; rows = []
for q in P:
    a = re.sub(r"\s", "", re.split(r"출처\s*[:：]", A[(q["set"], q["id"])])[0])
    hit = [p["name"] for p in q["points"] if re.search(p["re"], a)]; miss = [p["name"] for p in q["points"] if p["name"] not in hit]
    got += len(hit); tot += len(q["points"]); full += not miss
    rows.append({"set": q["set"], "id": q["id"], "question": q["question"], "hit": len(hit), "n": len(q["points"]), "miss": miss, "len": len(a), "answer": A[(q["set"], q["id"])]})
    print(f"{q['set']} {q['id']} {len(hit)}/{len(q['points'])} len{len(a)} miss {miss}")
print(f"points {got}/{tot} ({100*got/tot:.0f}%) | complete answers {full}/{len(P)} | mean length {sum(r['len'] for r in rows)/len(rows):.0f}")
json.dump({"tag": t, "points": got, "total": tot, "complete": full, "rows": rows}, open(f"{D}/explain/score_{t}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
