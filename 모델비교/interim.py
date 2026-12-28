"""Side-by-side page of the answers finished so far (no scores yet). Console shows speed/memory numbers only."""
import html, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
load = lambda n: json.load(open(os.path.join(HERE, n), encoding="utf-8"))
NAMES = {"gemma4": "Gemma 4 31B", "qwen38": "Qwen3.8 27B"}
MODES = {"gold": "정답 근거 직접 입력", "rag": "전체 RAG", "image": "이미지 입력"}
esc = lambda s: html.escape(str(s))
rows = load("inputs.json")
ans = {k: load(f"answers_{k}.json") for k in NAMES}

head = "<tr><th></th>" + "".join(f"<th>{n}</th>" for n in NAMES.values()) + "</tr>"
for label, f in (("첫 응답까지(초)", "first_s"), ("답변 전체(초)", "total_s"), ("초당 토큰", "tok_s")):
    vals = []
    for k in NAMES:
        v = [x[f] for x in ans[k]["rows"] if x["mode"] == "rag" and "error" not in x]
        vals.append(f"{sum(v) / len(v):.2f}")
    head += f"<tr><td>{label}</td>" + "".join(f"<td>{v}</td>" for v in vals) + "</tr>"
    print(label, dict(zip(NAMES, vals)))
for label, f in (("모델 메모리(GB)", "size_gb"), ("그중 GPU(GB)", "vram_gb")):
    head += f"<tr><td>{label}</td>" + "".join(f"<td>{ans[k]['meta'][f]}</td>" for k in NAMES) + "</tr>"
    print(label, {k: ans[k]["meta"][f] for k in NAMES})

parts = []
for r in rows:
    cols = ""
    for k, name in NAMES.items():
        cell = "".join(f"<p><b>{MODES[x['mode']]}</b><br>{esc(x['answer'])}</p>" for x in ans[k]["rows"] if x["no"] == r["no"])
        cols += f"<div><h4>{name}</h4>{cell}</div>"
    parts.append(f"<section><h3>{r['no']}. [{r['type']}] {esc(r['question'])}</h3><p class='ref'><b>정답:</b> {esc(r['reference'])}</p><div class='c'>{cols}</div></section>")
open(os.path.join(HERE, "answers_2models.html"), "w", encoding="utf-8").write(
    "<!doctype html><meta charset='utf-8'><title>답변 중간 결과</title><style>body{font-family:'Malgun Gothic',sans-serif;margin:24px;line-height:1.6}table{border-collapse:collapse}td,th{border:1px solid #bbb;padding:4px 12px}section{border-top:2px solid #444}.ref{background:#eef6ee;padding:8px}.c{display:grid;grid-template-columns:1fr 1fr;gap:20px}p{white-space:pre-wrap}</style>"
    "<h1>Gemma 4 · Qwen3.8 답변 (채점 전)</h1><table>" + head + "</table>" + "".join(parts))

# markdown copy (user wants every comparison result as .md)
cell = lambda s: str(s).replace("|", "\\|").replace("\n", "<br>")
md = ["# Gemma 4 · Qwen3.8 답변 (채점 전)", "", "| 항목 | " + " | ".join(NAMES.values()) + " |", "|---|" + "---|" * len(NAMES)]
for label, key, f in (("첫 응답까지(초)", "rows", "first_s"), ("답변 전체(초)", "rows", "total_s"), ("초당 토큰", "rows", "tok_s"), ("모델 메모리(GB)", "meta", "size_gb"), ("그중 GPU(GB)", "meta", "vram_gb")):
    vals = []
    for k in NAMES:
        if key == "meta":
            vals.append(str(ans[k]["meta"][f]))
        else:
            v = [x[f] for x in ans[k]["rows"] if x["mode"] == "rag" and "error" not in x]
            vals.append(f"{sum(v) / len(v):.2f}")
    md.append(f"| {label} | " + " | ".join(vals) + " |")
for r in rows:
    md += ["", f"## {r['no']}. [{r['type']}] {r['question']}", "", f"**정답:** {r['reference']}", "", "| 방식 | " + " | ".join(NAMES.values()) + " |", "|---|" + "---|" * len(NAMES)]
    for mode, label in MODES.items():
        got = [next((x["answer"] for x in ans[k]["rows"] if x["no"] == r["no"] and x["mode"] == mode), None) for k in NAMES]
        if any(g is not None for g in got):
            md.append(f"| {label} | " + " | ".join(cell(g or "-") for g in got) + " |")
open(os.path.join(HERE, "answers_2models.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
