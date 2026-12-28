"""Stage 3: one self-contained HTML: question, answer, DeepEval scores and the original textbook page with the evidence lines marked."""
import base64, difflib, html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
D = r"C:\lyn\dify-lab\data"
OUT = r"C:\lyn\ragflow\deepeval_평가\평가결과.html"

load = lambda p: json.load(open(p, encoding="utf-8"))
rows = load(os.path.join(HERE, "scores.json"))
picked = {p["id"]: p for p in load(os.path.join(HERE, "picked.json"))}
ocr = load(D + r"\library\ocr_lines.json")
review = load(os.path.join(HERE, "review.json")) if os.path.exists(os.path.join(HERE, "review.json")) else {}
# table rows are matched by their numbers, not by the evidence sentence
TERMS = {8: ["8개지", "점에서각각의"], 14: ["마찰열", "자로냉각재를가열"], 17: ["총냉각재유량", "330,000"], 19: ["45.9(0.735)", "41.2(0.660)"]}
NAMES = {"correctness": "정확성", "answer_relevancy": "답변 관련성", "faithfulness": "근거 충실성",
         "contextual_precision": "검색 정밀도", "contextual_recall": "검색 재현율"}
norm = lambda s: re.sub(r"\s+", "", s)
esc = lambda s: html.escape(str(s))


def marks(no, page, evidence):
    ev, hits = norm(evidence), []
    for line in page["lines"]:
        t = norm(line["t"])
        if no in TERMS:
            hit = any(k in t for k in TERMS[no])
        else:
            m = difflib.SequenceMatcher(None, t, ev, autojunk=False).find_longest_match(0, len(t), 0, len(ev))
            hit = m.size >= min(10, len(ev)) or (len(t) >= 6 and m.size >= 0.8 * len(t))
        if hit:
            hits.append(line["b"])
    return hits


parts, missing = [], []
for r in rows:
    page = ocr[str(r["gold_page"])]
    boxes = marks(r["no"], page, picked[r["id"]]["evidence"])
    if not boxes:
        missing.append(r["no"])
    img = base64.b64encode(open(D + rf"\hansu\page_img\p{r['gold_page']:03d}.jpg", "rb").read()).decode()
    over = "".join(f'<i style="left:{x0 / page["w"] * 100:.2f}%;top:{y0 / page["h"] * 100:.2f}%;width:{(x1 - x0) / page["w"] * 100:.2f}%;height:{(y1 - y0) / page["h"] * 100:.2f}%"></i>' for x0, y0, x1, y1 in boxes)
    scores = "".join(f'<tr class="{"bad" if v["score"] is None or v["score"] < 0.5 else ""}"><th>{NAMES[k]}</th><td>{"-" if v["score"] is None else v["score"]}</td><td><details><summary>채점 이유</summary>{esc(v["reason"])}</details></td></tr>' for k, v in r["scores"].items())
    rv = review.get(str(r["no"]))
    verdict = f'<p class="rv {esc(rv["v"])}"><b>원문 대조: {esc(rv["v"])}</b> {esc(rv["note"])}</p>' if rv else ""
    group = "조정에 쓴 질문" if r["group"] == "tuned" else "처음 보는 바꿔 말한 질문"
    parts.append(f'''<section id="q{r["no"]}"><h2>{r["no"]}. {esc(r["question"])}</h2><div class="cols">
<div><p class="meta">{group} · 검색된 쪽 {", ".join(map(str, r["pages"]))} · 정답 쪽 {r["gold_page"]} · {r["sec"]}초</p>
<h3>엔진 답변</h3><p>{esc(r["answer"])}</p><h3>정답(원문 기준)</h3><p>{esc(r["reference"])}</p>{verdict}<table>{scores}</table></div>
<figure><div class="page"><img src="data:image/jpeg;base64,{img}" alt="교재 {r["gold_page"]}쪽">{over}</div><figcaption>교재 원문 {r["gold_page"]}쪽 (노란색: 근거 부분)</figcaption></figure></div></section>''')

summary = ""
for k, name in NAMES.items():
    vals = [r["scores"][k]["score"] for r in rows if r["scores"][k]["score"] is not None]
    summary += f"<tr><th>{name}</th><td>{sum(vals) / len(vals):.2f}</td><td>{sum(v >= 0.5 for v in vals)} / {len(vals)}</td></tr>"
count = {}
for v in review.values():
    count[v["v"]] = count.get(v["v"], 0) + 1
tally = " · ".join(f"{k} {n}" for k, n in count.items())

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(f'''<!doctype html><html lang="ko"><meta charset="utf-8"><title>DeepEval 평가 결과</title><style>
body{{font-family:"Malgun Gothic",sans-serif;margin:24px;line-height:1.6;color:#222}} table{{border-collapse:collapse;margin:8px 0}} th,td{{border:1px solid #ccc;padding:4px 10px;text-align:left;vertical-align:top}}
.cols{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:24px;align-items:start}} section{{border-top:2px solid #444;margin-top:32px}} .meta{{color:#666}}
figure{{margin:0}} .page{{position:relative;border:1px solid #999}} .page img{{width:100%;display:block}} .page i{{position:absolute;background:rgba(255,230,0,.35);outline:1px solid #e0a800}}
tr.bad th,tr.bad td{{background:#fde8e8}} .rv{{padding:8px;border-radius:4px;background:#eee}} .rv.맞음{{background:#e6f4e6}} .rv.틀림{{background:#fde8e8}} .rv.부분{{background:#fff3d6}}
@media(max-width:900px){{.cols{{grid-template-columns:1fr}}}}</style>
<h1>DeepEval 평가: 20문항</h1><p>채점 모델: qwen3.8:27b (이 PC) · 답변 모델: gemma3n:e4b · 통과 기준 0.5</p>
<table><tr><th>지표</th><th>평균</th><th>통과</th></tr>{summary}</table><p>원문 대조 결과: {tally or "없음"}</p>
<p>{" ".join(f'<a href="#q{r["no"]}">{r["no"]}</a>' for r in rows)}</p>{"".join(parts)}</html>''')
print("written", OUT, "no marks:", missing)
