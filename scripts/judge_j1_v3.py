"""J1 (chunk relevance) judge v3 — gemma3n:e4b, same 24-question sample (v1: judge_bench.py, v2: judge_j1_v2.py).
Why v3: v2 (strict prompt + exact quote check) removed 25 more noise chunks but also dropped 4 true evidence chunks, because
 (a) gemma sometimes skipped a chunk (no judgment), (b) it lightly rewrites the copied quote ('2,815MIWth' -> '2,825 MWt'),
 (c) figure questions were judged on text chunks.
v3 changes:
 1. JSON schema with one REQUIRED key per chunk (c1..c4) -> the judge cannot skip a chunk
 2. figure questions (그림/figure/보여): a chunk without a figure link (.png) is not relevant (program rule, no LLM)
 3. tolerant evidence check: every number of the quote is in the chunk, or >= 60% of its words are (spaces/commas ignored)
 4. prompt: subject rule with generic examples (not taken from the test questions)
Scoring labels: auto gold (evidence phrase / gold figure file in the chunk) + manually verified extra evidence chunks found while
checking v2 (other figures of the same thing, OCR spelling variants); ambiguous questions are excluded (no single answer).
Output data/hansu/judge_j1_v3.json.  Run: python -X utf8 scripts/offline_guard.py scripts/judge_j1_v3.py"""
import json, re, time, urllib.request
D = r"C:\lyn\dify-lab\data\hansu"; M = "gemma3n:e4b"
S = json.load(open(f"{D}/top20_sample.json", encoding="utf-8"))
V2 = {r["id"]: r for r in json.load(open(f"{D}/judge_j1_v2.json", encoding="utf-8"))["rows"]}
EXTRA = {(93, "c1"): "51쪽 [그림 2-7] 가압기 — 같은 대상의 다른 그림", (21, "c2"): "43쪽 [그림 2-3] 증기발생기 — 같은 대상의 다른 그림",
         (84, "c1"): "46쪽 [그림 1-4] 원자로냉각재펌프 — 같은 대상의 다른 그림", (14, "c2"): "57쪽 표2-2 설계압력 2,500 psia",
         (82, "c4"): "'지르카로이-4' (OCR 표기 차이, 정답 문구는 '지르칼로이-4')"}
AMB = {"ambiguous"}
FIG_Q = re.compile(r"그림|figure|도면|보여", re.I)
RULES = """당신은 엄격한 근거 판정기입니다. 질문과 문서 조각들을 보고, 조각마다 아래 순서로 판정하세요.
1) subject_match: 조각이 질문이 묻는 '바로 그 대상'에 대한 내용인가?
   - 같은 계통·같은 기기·같은 부품이어야 합니다. 이름 일부가 같아도 다른 대상이면 false.
   - 예: 질문이 '안전주입펌프의 유량'인데 조각이 '충전펌프의 유량'이면 false.
   - 예: 질문이 '특정 종류(예: 부분강도)의 개수'인데 조각이 '전체 개수'나 '다른 종류의 개수'만 말하면 false.
2) has_answer: 질문이 묻는 '답 자체'(숫자·개수·이름·재질·이유·구성 등)가 조각에 글자로 적혀 있는가? 주제만 같고 답이 없으면 false.
3) quote: has_answer가 true면 답이 들어 있는 부분을 조각에서 글자 그대로 20~80자 복사하세요. 바꿔 쓰지 마세요. false면 빈 문자열.
4) relevant: subject_match와 has_answer가 모두 true일 때만 true.
확실하지 않으면 false로 하세요. JSON만 출력하세요."""
norm = lambda s: re.sub(r"[\s,]", "", (s or "")).lower()


def evidence_ok(quote, chunk):
    c = norm(chunk); toks = re.findall(r"[0-9]+(?:\.[0-9]+)?|[가-힣]{2,}|[A-Za-z]{2,}", quote or "")
    nums = [t for t in toks if t[0].isdigit()]; words = [t for t in toks if not t[0].isdigit()]
    if nums and all(norm(n) in c for n in nums): return True
    return bool(words) and sum(1 for w in words if norm(w) in c) / len(words) >= 0.6


def schema(ids):
    one = {"type": "object", "properties": {"subject_match": {"type": "boolean"}, "has_answer": {"type": "boolean"}, "quote": {"type": "string"},
                                            "relevant": {"type": "boolean"}}, "required": ["subject_match", "has_answer", "quote", "relevant"]}
    return {"type": "object", "properties": {i: one for i in ids}, "required": ids}


def chat(prompt, sch):
    body = {"model": M, "messages": [{"role": "user", "content": prompt}], "format": sch, "stream": False,
            "options": {"temperature": 0, "num_predict": 900}, "keep_alive": "10m"}
    t = time.time()
    r = json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(body).encode(),
                                                                  headers={"Content-Type": "application/json"}), timeout=600).read())
    try: return json.loads(r["message"]["content"]), time.time() - t, r.get("load_duration", 0) / 1e9
    except Exception: return None, time.time() - t, 0


rows = []
for i, s in enumerate(S):
    ids = [c["id"] for c in s["chunks"]]; figq = bool(FIG_Q.search(s["question"])) or s["type"] == "figure"
    prompt = RULES + f"\n\n질문: {s['question']}\n\n" + "\n\n".join(f"[{c['id']}]\n{c['text'][:1500]}" for c in s["chunks"])
    out, sec, load = chat(prompt, schema(ids))
    if out is None: out, s2, _ = chat(prompt, schema(ids)); sec += s2
    cells = []
    for c in s["chunks"]:
        j = (out or {}).get(c["id"]) or {}
        if not j: pred, why = True, "판정 없음 → 유지"
        elif figq and ".png" not in c["text"]: pred, why = False, "그림 질문인데 그림 아님 (규칙)"
        elif not j.get("relevant"): pred, why = False, "판정기: 관련 없음"
        elif not evidence_ok(j.get("quote"), c["text"]): pred, why = False, "복사한 근거가 조각에 없음"
        else: pred, why = True, "근거 확인"
        label = c["gold"] or (s["id"], c["id"]) in EXTRA
        v2c = next(x for x in V2[s["id"]]["cells"] if x["id"] == c["id"])
        cells.append({"id": c["id"], "gold_auto": c["gold"], "label": label, "extra": EXTRA.get((s["id"], c["id"])), "v1": v2c["v1"], "v2": v2c["v2"],
                      "v3": pred, "why": why, "quote": j.get("quote", "")})
    rows.append({"id": s["id"], "type": s["type"], "question": s["question"], "sec": round(sec - (load if i == 0 else 0), 2), "json_ok": out is not None, "cells": cells})
    print(s["id"], round(sec, 1), [(c["label"], c["v1"], c["v2"], c["v3"]) for c in cells], flush=True)


def stat(key):
    C = [c for r in rows if r["type"] not in AMB for c in r["cells"]]
    return {"근거_유지": sum(1 for c in C if c["label"] and c[key]), "근거_버림": sum(1 for c in C if c["label"] and not c[key]),
            "잡음_유지": sum(1 for c in C if not c["label"] and c[key]), "잡음_제거": sum(1 for c in C if not c["label"] and not c[key]), "n": len(C)}


summ = {k: stat(k) for k in ("v1", "v2", "v3")}
summ["v3_sec_median"] = sorted(r["sec"] for r in rows)[len(rows) // 2]; summ["v3_json_fail"] = sum(1 for r in rows if not r["json_ok"])
print("==", json.dumps(summ, ensure_ascii=False))
json.dump({"summary": summ, "extra_labels": {f"{k[0]}{k[1]}": v for k, v in EXTRA.items()}, "rows": rows},
          open(f"{D}/judge_j1_v3.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
