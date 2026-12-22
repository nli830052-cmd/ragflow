"""Day 2 ① LTR용 질문 생성: local gemma3n (Ollama, 127.0.0.1) reads one chunk (exact type) or two related chunks (multi type)
and writes a question whose answer is in the chunk. The source chunk is the gold evidence. Nothing leaves the PC.
Auto filters: answer text must appear in the chunk(s); question must not copy a long run of chunk text; no near-duplicates
(Kiwi-token Jaccard) among generated questions or against the 128 existing questions.
Output: data/hansu/gen/questions_gen_raw.jsonl (every attempt + filter verdict), questions_gen.json (kept, ids 1001~)
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/gen_questions.py [--exact 2] [--multi 60]"""
import argparse, json, os, random, re, sys, time, urllib.request
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
from engine import tokens, CFG
ap = argparse.ArgumentParser(); ap.add_argument("--exact", type=int, default=2, help="questions per chunk"); ap.add_argument("--multi", type=int, default=100)
ap.add_argument("--chunks", default=r"C:\lyn\dify-lab\data\hansu\engine\chunks_C2p.jsonl"); a = ap.parse_args()
D = r"C:\lyn\dify-lab\data\hansu"; OUT = f"{D}/gen"; os.makedirs(OUT, exist_ok=True)
random.seed(7)
PG = re.compile(r"\[문서 (\d+)쪽")
rows = [json.loads(l) for l in open(a.chunks, encoding="utf-8")]
last = None
for r in rows:                                    # page of a chunk = its first page tag, else the page the previous chunk ended on
    pp = [int(x) for x in PG.findall(r["content"])]
    r["page"] = pp[0] if pp else last; last = pp[-1] if pp else last
    body = re.sub(r"!\[[^\]]*\]\([^)]*\)|\[문서 \d+쪽[^\]]*\]", "", r["content"])
    r["usable"] = len(re.sub(r"\s", "", body)) >= 120 and r["page"] and r["page"] > 3 and r.get("kind") in (None, "본문", "표")   # skip cover, tiny, figure (OCR labels) and 표문장 chunks
use = [r for r in rows if r["usable"]]
NS = lambda s: re.sub(r"\s+", "", s or "")
old = []                                          # the 128 test questions: (tokens, gold page) — generated questions must not leak them
for f in ["questions.json", "questions_extra.json", "questions_amb.json", "questions_gap.json"]:
    old += [(set(tokens(q["question"])), q.get("page")) for q in json.load(open(f"{D}/{f}", encoding="utf-8"))]
VAGUE = re.compile(r"이유|왜|어떻게|설명|무엇을 의미|특징|기능|역할|목적")             # answers that do not reduce to one short value

EXACT = """다음은 원자력 교육 교재의 한 부분입니다.
<자료>
{c}
</자료>
이 자료만 보고 신입 직원이 물어볼 만한 질문 1개를 만드세요. 조건:
- 답이 자료 안에 그대로 있는 짧은 값이어야 합니다 (수치·개수·재질·형식·약어의 뜻·표의 값·그림 번호 중 하나). 이번 유형: {kind}
- 질문은 자료 문장을 그대로 베끼지 말고, 실제 사람이 묻듯 짧고 자연스럽게 쓰세요. 대상(설비 이름)은 꼭 넣으세요.
- answer에는 자료에 적힌 글자 그대로의 답(15자 이내)을 쓰세요.
JSON으로만 답하세요: {{"question": "...", "answer": "...", "kind": "{kind}"}}"""
MULTI = """다음은 원자력 교육 교재의 두 부분입니다.
<자료A>
{c1}
</자료A>
<자료B>
{c2}
</자료B>
두 자료에서 값을 하나씩 찾아야 답할 수 있는 질문 1개를 만드세요. 조건:
- 자료A에서 짧은 값 하나(수치·개수·재질·형식·이름), 자료B에서 짧은 값 하나를 묻습니다. 역할·이유·특징처럼 문장으로 답해야 하는 것은 묻지 마세요.
- 질문 형태: '(자료A의 대상)의 (항목)과 (자료B의 대상)의 (항목)은 각각 무엇인가요?' 처럼 한 문장으로, 값 두 개만 묻습니다.
- 질문은 자료 문장을 베끼지 말고 짧고 자연스럽게 쓰세요. '자료A', '자료B'라는 말은 질문에 쓰지 마세요.
- answer_a, answer_b에는 각 자료에 적힌 글자 그대로의 값(15자 이내)을 쓰세요.
JSON으로만 답하세요: {{"question": "...", "answer_a": "...", "answer_b": "..."}}"""
KINDS = ["수치·개수", "재질·형식", "약어·용어", "표의 값", "설치 위치·연결 대상"]


def llm(prompt):
    body = {"model": CFG["llm"]["model"], "messages": [{"role": "user", "content": prompt}], "stream": False, "format": "json",
            "options": {"temperature": 0.4, "num_predict": 256}}
    r = urllib.request.Request(CFG["llm"]["url"] + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.loads(json.loads(urllib.request.urlopen(r, timeout=300).read())["message"]["content"])


def copied(q, text, n=18):                      # question contains a run of >= n chars (no spaces) copied from the chunk
    qs, ts = NS(q), NS(text)
    return any(qs[i:i + n] in ts for i in range(0, max(0, len(qs) - n + 1)))


kept, seen = [], []
raw = open(f"{OUT}/questions_gen_raw.jsonl", "w", encoding="utf-8")


def in_chunk(ans, t, strict):                  # exact: answer text verbatim; multi: >= 60% of its Kiwi words in that chunk
    if strict: return NS(ans) in NS(t)
    w = set(tokens(ans)); return bool(w) and len(w & set(tokens(t))) / len(w) >= 0.6


def judge(rec, texts, answers, strict=True, pages=()):
    q = rec.get("question", "").strip()
    if not q or not all(answers): return "빈 값"
    if VAGUE.search(q) or re.search(r"자료\s?[AB]", q) or any(len(NS(x)) > 20 for x in answers): return "답이 짧은 값이 아님"
    for ans, t in zip(answers, texts):
        if not in_chunk(ans, t, strict): return "답이 청크에 없음"
    if any(NS(ans) in NS(q) for ans in answers): return "답이 질문에 들어 있음"
    if any(copied(q, t) for t in texts): return "청크 문장 베낌"
    tk = set(tokens(q))
    if not tk: return "빈 값"
    jac = lambda s: len(tk & s) / max(1, len(tk | s))
    if any(jac(s) >= 0.7 or (s_ans == NS(answers[0]) and jac(s) >= 0.4) for s, s_ans in seen): return "생성 질문끼리 중복"
    if any(jac(s) >= 0.7 or (pg in pages and jac(s) >= 0.35) for s, pg in old): return "시험 128문항과 겹침"
    seen.append((tk, NS(answers[0]))); return "통과"


t0 = time.time(); n_try = 0
jobs = [("exact", r, KINDS[(i + k) % len(KINDS)]) for i, r in enumerate(use) for k in range(a.exact)]
pairs = []
for i in range(len(use) - 1):                    # related pairs: neighbouring chunks on different pages + same-term pairs far apart
    for j in range(i + 1, min(i + 6, len(use))):
        if use[i]["page"] != use[j]["page"] and len(set(tokens(use[i]["content"])) & set(tokens(use[j]["content"]))) >= 8: pairs.append((use[i], use[j]))
random.shuffle(pairs); jobs += [("multi", p, None) for p in pairs[:a.multi]]
print("usable chunks", len(use), "jobs", len(jobs), flush=True)
for kind, src, sub in jobs:
    n_try += 1
    try:
        if kind == "exact":
            out = llm(EXACT.format(c=src["content"][:1500], kind=sub)); texts = [src["content"]]; answers = [out.get("answer", "")]
            gold = {"chunk_ids": [src["id"]], "pages": [src["page"]]}
        else:
            c1, c2 = src; out = llm(MULTI.format(c1=c1["content"][:1200], c2=c2["content"][:1200])); texts = [c1["content"], c2["content"]]
            answers = [out.get("answer_a", ""), out.get("answer_b", "")]; gold = {"chunk_ids": [c1["id"], c2["id"]], "pages": [c1["page"], c2["page"]]}
        v = judge(out, texts, answers, strict=True, pages=gold["pages"])
    except Exception as e:
        out, v, answers, gold = {}, f"오류 {e}", [], {}
    rec = {"kind": kind, "sub": sub, "question": out.get("question", ""), "answers": answers, **gold, "verdict": v}
    raw.write(json.dumps(rec, ensure_ascii=False) + "\n"); raw.flush()
    if v == "통과": kept.append(rec)
    if n_try % 20 == 0: print(n_try, "/", len(jobs), "kept", len(kept), f"{time.time() - t0:.0f}s", flush=True)
qs = [{"id": 1001 + i, "set": "gen", "type": "multi" if r["kind"] == "multi" else "exact", "sub": r["sub"], "question": r["question"], "answers": r["answers"],
       "chunk_ids": r["chunk_ids"], "pages": r["pages"]} for i, r in enumerate(kept)]
json.dump(qs, open(f"{OUT}/questions_gen.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("done tries", n_try, "kept", len(qs), "exact", sum(1 for q in qs if q["type"] == "exact"), "multi", sum(1 for q in qs if q["type"] == "multi"), f"{time.time() - t0:.0f}s", flush=True)
