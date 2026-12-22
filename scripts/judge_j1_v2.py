"""J1 (chunk relevance) judge, stricter criteria — gemma3n:e4b, same 24-question sample as judge_bench.py (v1 results there).
v2 changes:
  1. relevant only if the chunk contains the ANSWER itself (the asked value/name/material/count/figure), not just the topic
  2. the subject must match (same system/component; a similar sentence about another system = false)
  3. the judge must copy the answer text from the chunk ('quote'); the program checks the quote really is in the chunk
     (spaces ignored) -> relevant=true with a quote that is not in the chunk is turned into false (cannot invent evidence)
  4. figure questions: relevant only if the chunk holds the requested figure (caption / figure link of that thing)
Output data/hansu/judge_j1_v2.json.  Run: python -X utf8 scripts/offline_guard.py scripts/judge_j1_v2.py"""
import json, re, time, urllib.request
D = r"C:\lyn\dify-lab\data\hansu"; M = "gemma3n:e4b"
S = json.load(open(f"{D}/top20_sample.json", encoding="utf-8"))
V1 = {r["id"]: r for r in json.load(open(f"{D}/judge_bench.json", encoding="utf-8"))[M]["rows"]}
sq = lambda s: re.sub(r"\s+", "", s or "")
SCHEMA = {"type": "object", "properties": {"judgments": {"type": "array", "items": {"type": "object", "properties": {
    "chunk_id": {"type": "string"}, "subject_match": {"type": "boolean"}, "has_answer": {"type": "boolean"}, "quote": {"type": "string"},
    "relevant": {"type": "boolean"}}, "required": ["chunk_id", "subject_match", "has_answer", "quote", "relevant"]}}}, "required": ["judgments"]}
RULES = """당신은 엄격한 근거 판정기입니다. 질문과 문서 조각들을 보고, 조각마다 아래 순서로 판정하세요.
1) subject_match: 조각이 질문이 묻는 '바로 그 대상'(같은 계통·같은 기기·같은 부품)에 대한 내용인가? 이름이 비슷한 다른 계통·다른 기기면 false.
2) has_answer: 질문이 묻는 '답 자체'(숫자·개수·이름·재질·이유·구성 등)가 조각에 글자로 적혀 있는가? 주제만 같고 답이 없으면 false.
   그림을 보여 달라는 질문이면, 그 대상의 그림(그림 제목 또는 그림 링크 .png)이 조각에 있을 때만 true.
3) quote: has_answer가 true면 답이 들어 있는 부분을 조각에서 글자 그대로 20~80자 복사하세요. 바꿔 쓰지 마세요. false면 빈 문자열.
4) relevant: subject_match와 has_answer가 모두 true일 때만 true.
확실하지 않으면 false로 하세요. 모든 조각을 빠짐없이 판정하고 JSON만 출력하세요."""


def chat(prompt):
    body = {"model": M, "messages": [{"role": "user", "content": prompt}], "format": SCHEMA, "stream": False,
            "options": {"temperature": 0, "num_predict": 900}, "keep_alive": "10m"}
    t = time.time()
    r = json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(body).encode(),
                                                                  headers={"Content-Type": "application/json"}), timeout=600).read())
    try: return json.loads(r["message"]["content"]), time.time() - t, r.get("load_duration", 0) / 1e9
    except Exception: return None, time.time() - t, 0


rows = []
for i, s in enumerate(S):
    parts = [f"[{c['id']}]\n{c['text'][:1500]}" for c in s["chunks"]]
    out, sec, load = chat(RULES + f"\n\n질문: {s['question']}\n\n" + "\n\n".join(parts))
    if out is None: out, sec2, _ = chat(RULES + f"\n\n질문: {s['question']}\n\n" + "\n\n".join(parts)); sec += sec2
    J = {str(j.get("chunk_id")): j for j in (out or {}).get("judgments", [])}
    cells = []
    for c in s["chunks"]:
        j = J.get(c["id"], {}); q = sq(j.get("quote"))
        quote_ok = bool(q) and q[:60] in sq(c["text"])
        pred = bool(j.get("relevant")) and quote_ok          # program check: no copied evidence -> not relevant
        cells.append({"id": c["id"], "gold": c["gold"], "v1": next((x["pred"] for x in V1[s["id"]]["j1"] if x["id"] == c["id"]), None),
                      "v2_model": j.get("relevant"), "quote_ok": quote_ok, "v2": pred, "quote": j.get("quote", "")})
    rows.append({"id": s["id"], "type": s["type"], "question": s["question"], "sec": round(sec - (load if i == 0 else 0), 2), "json_ok": out is not None, "cells": cells})
    print(s["id"], round(sec, 1), [(c["gold"], c["v1"], c["v2"]) for c in cells], flush=True)


def stat(key):
    C = [c for r in rows for c in r["cells"]]
    return {"gold_kept": sum(1 for c in C if c["gold"] and c[key]), "gold_dropped": sum(1 for c in C if c["gold"] and not c[key]),
            "wrong_kept": sum(1 for c in C if not c["gold"] and c[key]), "wrong_dropped": sum(1 for c in C if not c["gold"] and not c[key]),
            "agree": sum(1 for c in C if bool(c[key]) == c["gold"]), "n": len(C)}


summ = {"v1": stat("v1"), "v2": stat("v2"), "v2_model_only": stat("v2_model"), "sec_median": sorted(r["sec"] for r in rows)[len(rows) // 2],
        "json_fail": sum(1 for r in rows if not r["json_ok"])}
print("==", json.dumps(summ, ensure_ascii=False))
json.dump({"summary": summ, "rows": rows}, open(f"{D}/judge_j1_v2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
