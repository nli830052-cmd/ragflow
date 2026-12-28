"""Make 30 evaluation questions (6 types x 5) with a LOCAL model. Textbook text never leaves this PC.
The console shows only counts. Content goes to questions_local.json and review.html for a person to check.
Run: C:\\lyn\\dify-lab\\.venv-eval\\Scripts\\python.exe -X utf8 C:\\lyn\\dify-lab\\scripts\\offline_guard.py make_questions.py"""
import base64, html, json, os, random, re, sys, urllib.request

MODEL = "hf.co/bartowski/google_gemma-4-31B-it-GGUF:Q5_K_M"
OLLAMA = "http://127.0.0.1:11434"
D = r"C:\lyn\dify-lab\data\library"
HERE = os.path.dirname(os.path.abspath(__file__))
N = 5
rng = random.Random(30)

books = json.load(open(D + r"\library.json", encoding="utf-8"))
chunks = [json.loads(l) for l in open(D + r"\chunks.jsonl", encoding="utf-8")]
chunks = [c for c in chunks if c.get("page") is not None]


def image_file(page):
    b = max((b for b in books if b["base"] < page), key=lambda b: b["base"])
    return os.path.join(b["page_img"], f"p{page - b['base']:03d}.jpg")


def post(path, body):
    req = urllib.request.Request(OLLAMA + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=900))


def ask(prompt, images=None):
    schema = {"type": "object", "properties": {k: {"type": "string"} for k in ("question", "answer", "evidence")},
              "required": ["question", "answer", "evidence"]}
    msg = {"role": "user", "content": prompt}
    if images:
        msg["images"] = [base64.b64encode(open(f, "rb").read()).decode() for f in images]
    r = post("/api/chat", {"model": MODEL, "messages": [msg], "stream": False, "think": False, "format": schema,
                           "options": {"temperature": 0.2, "num_ctx": 16384, "num_predict": 800, "seed": 30}})
    return json.loads(r["message"]["content"])


RULE = ("당신은 원자력 교재로 시험 문제를 만드는 출제자입니다. 아래 자료만 근거로 한국어 질문 1개와 짧은 정답을 만드세요. "
        "질문은 자료를 보지 않은 사람도 무엇을 묻는지 알 수 있게 대상의 이름을 넣고, '위 자료', '이 표' 같은 말은 쓰지 마세요. "
        "정답의 값, 단위, 부품명은 자료 그대로 쓰세요. evidence에는 정답이 적힌 부분을 자료에서 글자 그대로 복사하세요.\n")
TASK = {
    "본문": "특정 조건이나 규격을 찾아야 하는 질문을 만드세요.",
    "표": "표에서 행과 열을 맞춰 값을 읽어야 하는 질문을 만드세요.",
    "수식": "수식의 변수 뜻을 묻거나, 숫자를 주고 계산하게 하는 질문을 만드세요. 계산 문제의 evidence는 수식입니다.",
    "도면·그림": "이미지의 그림이나 도면을 봐야 답할 수 있는 질문(치수, 부품명, 연결 관계)을 만드세요. 본문 글만으로 답할 수 있는 질문은 안 됩니다. evidence에는 그림에서 본 표기를 쓰세요.",
    "여러 문서": "자료 A와 자료 B를 모두 봐야 답할 수 있는 비교 질문을 만드세요. evidence는 자료 A에서 복사하세요.",
}
norm = lambda s: re.sub(r"\s+", "", s)
is_table = lambda c: c["content"].count("\n|") >= 3
is_formula = lambda c: re.search(r"[가-힣A-Za-z)\]]\s*=\s*[(가-힣A-Za-z0-9]", c["content"]) and not is_table(c)
is_figure = lambda c: re.search(r"\[문서 \d+쪽 그림\] \[그림", c["content"])
is_body = lambda c: len(c["content"]) > 500 and not is_table(c) and not is_figure(c)

pools = {"본문": [c for c in chunks if is_body(c)], "표": [c for c in chunks if is_table(c)],
         "수식": [c for c in chunks if is_formula(c)], "도면·그림": [c for c in chunks if is_figure(c) and os.path.exists(image_file(c["page"]))]}
by_section = {}
for c in chunks:
    if c.get("section") and is_body(c):
        by_section.setdefault((c.get("chapter"), c["section"]), {})[c["page"]] = c
pools["여러 문서"] = [rng.sample(list(v.values()), 2) for v in by_section.values() if len(v) >= 2]

caps = post("/api/show", {"model": MODEL}).get("capabilities", [])
out, failed = [], {}
for kind, pool in pools.items():
    rng.shuffle(pool)
    print(kind, "candidates", len(pool), flush=True)
    if kind == "도면·그림" and "vision" not in caps:
        print("  no vision support in this model: skipped")
        continue
    made = 0
    for item in pool:
        if made == N:
            break
        src = item if isinstance(item, list) else [item]
        text = "\n\n".join(f"[자료 {'AB'[i]}]\n{c['content']}" for i, c in enumerate(src))
        try:
            q = ask(RULE + TASK[kind] + "\n\n" + text, [image_file(src[0]["page"])] if kind == "도면·그림" else None)
        except Exception as e:
            failed[type(e).__name__] = failed.get(type(e).__name__, 0) + 1
            if sum(failed.values()) > 20:
                sys.exit(f"too many errors: {failed}")
            continue
        quoted = norm(q["evidence"]) and norm(q["evidence"]) in norm(text)
        if not q["question"] or not q["answer"] or (kind in ("본문", "표", "여러 문서") and not quoted):
            failed["not_quoted"] = failed.get("not_quoted", 0) + 1
            continue
        made += 1
        out.append(dict(q, no=len(out) + 1, type=kind, pages=[c["page"] for c in src], contexts=[c["content"] for c in src]))
    print("  made", made, flush=True)

# unanswerable: plausible questions whose answer the textbook does not have (a person must confirm)
seen = []
for c in rng.sample(pools["본문"], 15):
    if len(seen) == N:
        break
    try:
        q = ask("아래 자료의 대상에 대해, 현장에서 물을 만하지만 자료에는 답이 전혀 없는 한국어 질문 1개를 만드세요 "
                "(예: 가격, 제작사, 납기, 특정 날짜의 고장 이력). answer는 '문서에서 찾을 수 없습니다.', evidence는 빈 문자열.\n\n" + c["content"])
    except Exception as e:
        failed[type(e).__name__] = failed.get(type(e).__name__, 0) + 1
        continue
    if q["question"]:
        seen.append(q["question"])
        out.append(dict(q, answer="문서에서 찾을 수 없습니다.", evidence="", no=len(out) + 1, type="답 없음", pages=[], contexts=[c["content"]]))
print("답 없음 made", len(seen))

json.dump(out, open(os.path.join(HERE, "questions_local.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
esc = lambda s: html.escape(str(s))
parts = []
for q in out:
    imgs = "".join(f'<figure><img src="data:image/jpeg;base64,{base64.b64encode(open(image_file(p), "rb").read()).decode()}"><figcaption>{p}쪽</figcaption></figure>' for p in q["pages"])
    parts.append(f'<section><h2>{q["no"]}. [{q["type"]}] {esc(q["question"])}</h2><p><b>정답:</b> {esc(q["answer"])}</p><p><b>근거:</b> {esc(q["evidence"])}</p><p>확인: □ 맞음 □ 고침 □ 버림</p><div class="c">{imgs}</div></section>')
open(os.path.join(HERE, "review.html"), "w", encoding="utf-8").write(
    '<!doctype html><meta charset="utf-8"><title>평가 문항 확인</title><style>body{font-family:"Malgun Gothic",sans-serif;margin:24px}section{border-top:2px solid #444}.c{display:flex;gap:12px}figure{margin:0;flex:1;max-width:600px}img{width:100%}</style>' + "".join(parts))
print("total", len(out), "failed", failed)
