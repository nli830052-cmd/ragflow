"""Summary table (console, numbers only) and report.html (answers side by side, for a person)."""
import html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
load = lambda n: json.load(open(os.path.join(HERE, n), encoding="utf-8"))
KEYS = {"gemma4": "Gemma 4 31B", "qwen38": "Qwen3.8 27B", "qwen36": "Qwen3.6 35B-A3B"}
rows, scores = load("inputs.json"), load("scores.json")
ans = {k: load(f"answers_{k}.json") for k in KEYS}
refused = re.compile(r"찾을 수 없|확인할 수 없|알 수 없|명시(되어|돼)\s*있지|나와\s*있지|언급(되어|돼)\s*있지|정보(가|는)\s*없")
mean = lambda v: f"{sum(v) / len(v):.2f}" if v else "-"


def sc(key, mode, name, only=None):
    return [v for r in rows if only is None or r["type"] == only
            for v in [scores.get(f"{key}|{mode}|{r['no']}", {}).get(name, {}).get("score")] if v is not None]


table = [["지표"] + list(KEYS.values())]
for label, mode, name in (("정확도 (정답 근거 직접 입력)", "gold", "correct"), ("정확도 (전체 RAG)", "rag", "correct"),
                          ("충실도 (전체 RAG)", "rag", "faithful"), ("그림 문항 정확도 (이미지 입력)", "image", "correct")):
    table.append([label] + [mean(sc(k, mode, name)) for k in KEYS])
for t in ("본문", "표", "수식", "도면·그림", "여러 문서", "답 없음"):
    table.append([f"  RAG 정확도: {t}"] + [mean(sc(k, "rag", "correct", t)) for k in KEYS])
refusal = []
for k in KEYS:
    a = {(x["no"], x["mode"]): x["answer"] for x in ans[k]["rows"]}
    none = [r for r in rows if r["type"] == "답 없음"]
    refusal.append(f"{sum(bool(refused.search(a.get((r['no'], 'rag'), ''))) for r in none)}/{len(none)}")
table.append(["거절 (답 없음, 전체 RAG)"] + refusal)
for label, f in (("첫 응답까지 (초)", "first_s"), ("답변 전체 (초)", "total_s"), ("초당 토큰", "tok_s")):
    table.append([label] + [mean([x[f] for x in ans[k]["rows"] if x["mode"] == "rag" and "error" not in x]) for k in KEYS])
table.append(["모델 메모리 (GB, 32K 문맥)"] + [ans[k]["meta"]["size_gb"] for k in KEYS])
table.append(["그중 GPU (GB)"] + [ans[k]["meta"]["vram_gb"] for k in KEYS])
for line in table:
    print(" | ".join(map(str, line)))

esc = lambda s: html.escape(str(s))
tab = "<table>" + "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in line) + "</tr>" for line in table) + "</table>"
parts = []
for r in rows:
    cols = ""
    for k, name in KEYS.items():
        cell = f"<h4>{name}</h4>"
        for x in ans[k]["rows"]:
            if x["no"] == r["no"]:
                s = scores.get(f"{k}|{x['mode']}|{r['no']}", {})
                badge = " · ".join(f"{n} {v['score']}" for n, v in s.items())
                why = "<br>".join(esc(v["reason"]) for v in s.values())
                cell += f"<p><b>{x['mode']}</b> ({badge})<br>{esc(x['answer'])}</p><details><summary>채점 이유</summary>{why}</details>"
        cols += f"<div>{cell}</div>"
    parts.append(f"<section><h3>{r['no']}. [{r['type']}] {esc(r['question'])}</h3><p><b>정답:</b> {esc(r['reference'])}</p><div class='c'>{cols}</div></section>")
open(os.path.join(HERE, "report.html"), "w", encoding="utf-8").write(
    "<!doctype html><meta charset='utf-8'><title>LLM 비교 결과</title><style>body{font-family:'Malgun Gothic',sans-serif;margin:24px;line-height:1.5}td{border:1px solid #bbb;padding:4px 10px}table{border-collapse:collapse}section{border-top:2px solid #444}.c{display:grid;grid-template-columns:1fr 1fr 1fr;gap:16px}</style>"
    "<h1>LLM 3종 비교</h1><p>채점: gpt-oss:120b (DeepEval GEval, 모델 이름 가림) · temperature 0 · 32K · thinking 끔</p>" + tab + "".join(parts))

# markdown copy (user wants every comparison result as .md)
cell = lambda s: str(s).replace("|", "\\|").replace("\n", "<br>")
md = ["# LLM 3종 비교 결과", "", "채점: gpt-oss:120b (DeepEval GEval, 모델 이름 가림) · temperature 0 · 32K · thinking 끔", "",
      "| " + " | ".join(map(cell, table[0])) + " |", "|---|" + "---|" * len(KEYS)]
md += ["| " + " | ".join(map(cell, line)) + " |" for line in table[1:]]
for r in rows:
    md += ["", f"## {r['no']}. [{r['type']}] {r['question']}", "", f"**정답:** {r['reference']}", "", "| 방식 | " + " | ".join(KEYS.values()) + " |", "|---|" + "---|" * len(KEYS)]
    for mode, label in (("gold", "정답 근거 직접 입력"), ("rag", "전체 RAG"), ("image", "이미지 입력")):
        got = []
        for k in KEYS:
            a = next((x["answer"] for x in ans[k]["rows"] if x["no"] == r["no"] and x["mode"] == mode), None)
            s = scores.get(f"{k}|{mode}|{r['no']}", {})
            got.append(None if a is None else cell(a) + "".join(f"<br>**{n} {v['score']}**" for n, v in s.items()))
        if any(g is not None for g in got):
            md.append(f"| {label} | " + " | ".join(g or "-" for g in got) + " |")
open(os.path.join(HERE, "report.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
