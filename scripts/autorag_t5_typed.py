"""T5: 타입 질문(예/아니오 확률) 판정 — 로컬 gemma3n 으로 (a) 답 전 '근거로 답할 수 있나', (b) 답 후 '답이 근거에 뒷받침되나'"""
import json, re, time, urllib.request
R = [json.loads(l) for l in open("data/eval100/results.jsonl", encoding="utf-8")]
def ask(state, question):
    body = {"model": "gemma3n:e4b", "stream": False, "format": "json", "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 40},
            "messages": [{"role": "system", "content": "당신은 판단만 한다. 상태를 읽고 질문에 대한 '예' 확률(0~1)만 JSON {\"yes\": 숫자} 로 답한다."},
                         {"role": "user", "content": f"[상태]\n{state}\n\n[질문]\n{question}"}]}
    r = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t = json.loads(urllib.request.urlopen(r, timeout=300).read())["message"]["content"]
    m = re.search(r"([01](?:\.\d+)?)", t); return float(m.group(1)) if m else None, t
out = []
for n, r in enumerate(R, 1):
    ev = "\n\n".join(t["text"][:1500] for t in r["top"]); a = r["answer"]
    pa, ta = ask(f"사용자 질문: {r['q']}\n\n검색된 근거:\n{ev}", "이 근거만으로 사용자 질문에 답할 수 있습니까?")
    pb, tb = (None, "") if r["refused"] or r["asked_back"] else ask(f"사용자 질문: {r['q']}\n\n검색된 근거:\n{ev}\n\n답변: {a}", "답변의 내용이 모두 근거에 의해 뒷받침됩니까?")
    out.append({"id": r["id"], "type": r["type"], "ok": r["ok"], "refused": r["refused"], "asked_back": r["asked_back"], "answerable": bool(r["lib_pages"]), "p_answerable": pa, "p_support": pb})
    if n % 20 == 0: print(n, time.strftime("%H:%M:%S"), flush=True)
json.dump(out, open("data/autorag/t5_typed.json", "w", encoding="utf-8"), ensure_ascii=False)
def auc(pos, neg):
    pos = [x for x in pos if x is not None]; neg = [x for x in neg if x is not None]
    if not pos or not neg: return None
    w = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg); return w / (len(pos) * len(neg))
A = [x for x in out]
print("(a) 답할 수 있는 질문 vs 답없음·모호: AUC", auc([x["p_answerable"] for x in A if x["answerable"]], [x["p_answerable"] for x in A if not x["answerable"]]),
      "n", sum(x["answerable"] for x in A), sum(not x["answerable"] for x in A))
B = [x for x in out if x["p_support"] is not None]
print("(b) 맞은 답 vs 틀린 답: AUC", auc([x["p_support"] for x in B if x["ok"]], [x["p_support"] for x in B if not x["ok"]]), "n", sum(x["ok"] for x in B), sum(not x["ok"] for x in B))
for th in (0.3, 0.5, 0.7, 0.9):
    fl = [x for x in B if x["p_support"] < th]; print(f"(b) 임계값 {th}: 의심으로 걸린 답 {len(fl)}개 중 실제 틀린 답 {sum(not x['ok'] for x in fl)}개 / 틀린 답 전체 {sum(not x['ok'] for x in B)}개")
