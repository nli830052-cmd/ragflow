"""Day 2 ④ 맥락 붙이기: local gemma3n writes ONE short Korean sentence per chunk that says what the chunk is about (which equipment/system,
abbreviations spelled out), using only the chunk text + its heading path. The sentence is put right after the page tag of the chunk, so it is
searched (vector + keyword) and read by the LLM together with the chunk. Output chunks_C2c.jsonl (same fields + 'context').
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/engine_context.py"""
import json, re, sys, time, urllib.request
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
from engine import CFG
D = r"C:\lyn\dify-lab\data\hansu\engine"
rows = [json.loads(l) for l in open(f"{D}/chunks_C2p.jsonl", encoding="utf-8")]
PROMPT = """다음은 원자력발전소 교육 교재의 한 부분입니다.
위치: {path}
<본문>
{c}
</본문>
이 부분이 무엇에 대한 내용인지 한국어 한 문장(60자 이내)으로 쓰세요. 조건:
- 어떤 설비·계통에 대한 어떤 내용인지 쓰세요. 설비 이름은 줄임말 없이 정식 이름으로 쓰세요 (예: RCP → 원자로냉각재펌프).
- 본문에 없는 숫자나 사실은 쓰지 마세요. 본문 내용을 요약하되 답을 길게 베끼지 마세요.
JSON으로만 답하세요: {{"context": "..."}}"""


def llm(prompt):
    body = {"model": CFG["llm"]["model"], "messages": [{"role": "user", "content": prompt}], "stream": False, "format": "json", "options": {"temperature": 0, "num_predict": 120}}
    r = urllib.request.Request(CFG["llm"]["url"] + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.loads(json.loads(urllib.request.urlopen(r, timeout=300).read())["message"]["content"]).get("context", "").strip()


TAG = re.compile(r"^(\[문서 \d+쪽[^\]]*\])\s*\n?")
t0, out = time.time(), []
for n, r in enumerate(rows, 1):
    m = TAG.match(r["content"]); tag = m.group(1) if m else ""; body = r["content"][m.end():] if m else r["content"]
    path = " > ".join(x for x in (r.get("chapter"), r.get("section"), r.get("heading")) if x) or "(없음)"
    try: ctx = llm(PROMPT.format(path=path, c=body[:1500])).replace("\n", " ")[:120]
    except Exception as e: ctx = ""; print("ERR", r["id"], e, flush=True)
    if not r.get("kind") == "표문장" and ctx:
        new = f"{tag}\n(맥락) {ctx}\n{body}"
    else: new = r["content"] if not ctx else f"{tag}\n(맥락) {ctx}\n{body}"
    out.append({**r, "content": new, "context": ctx})
    if n % 20 == 0: print(n, "/", len(rows), f"{time.time() - t0:.0f}s", flush=True)
with open(f"{D}/chunks_C2c.jsonl", "w", encoding="utf-8") as f:
    for r in out: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("done", len(out), "empty", sum(1 for r in out if not r["context"]), f"{time.time() - t0:.0f}s")
