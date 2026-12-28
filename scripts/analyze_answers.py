"""Automatic (coarse) metrics for generated answers + a local review sheet.
Metrics per model:
  ctx_hit        evidence phrase is inside the retrieved top-N context (retrieval did its job)
  refusal        answer says the document has no answer
  false_refusal  refused although ctx_hit (model failed to use available evidence)
  correct_refusal on unanswerable questions, refused
  ev_overlap     share of the evidence's character bigrams found in the answer (rough proxy, NOT correctness)
  cites          answer carries a [n] citation
Usage: python -X utf8 scripts/analyze_answers.py [glob pattern]
"""
import glob, html, json, re, statistics, sys

strip = lambda s: re.sub(r"[\s|#*]+", "", s)
REFUSE = re.compile(r"찾을\s*수\s*없|알\s*수\s*없|제공되지\s*않|확인되지\s*않|언급되어\s*있지\s*않|없습니다\.?$")


def bigrams(s):
    s = strip(s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def analyze(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    out = []
    for r in rows:
        ans = r["answer"]
        ctx = strip(" ".join(s["text"] for s in r["sources"]))
        ev = r.get("evidence")
        ctx_hit = bool(ev) and any(strip(e) in ctx for e in ev)
        empty = not ans.strip()
        refusal = (not empty) and bool(REFUSE.search(ans.strip())) and len(ans) < 120
        ov = None
        if ev:
            b = bigrams(ev[0]); ab = bigrams(ans)
            ov = len(b & ab) / max(1, len(b))
        out.append({**r, "ctx_hit": ctx_hit, "refusal": refusal, "empty": empty, "ev_overlap": ov, "cites": bool(re.search(r"\[\d+\]", ans))})
    return out


def summarize(name, rows):
    ans_q = [r for r in rows if r["type"] != "unanswerable"]
    un = [r for r in rows if r["type"] == "unanswerable"]
    hit = [r for r in ans_q if r["ctx_hit"]]
    s = {"model": name, "n_answerable": len(ans_q), "n_unanswerable": len(un),
         "empty_answer_rate": round(sum(r["empty"] for r in rows) / len(rows), 3),
         "ctx_hit_rate": round(len(hit) / max(1, len(ans_q)), 3),
         "false_refusal_when_ctx_hit": round(sum(r["refusal"] for r in hit) / max(1, len(hit)), 3),
         "no_usable_answer_when_ctx_hit": round(sum(r["refusal"] or r["empty"] for r in hit) / max(1, len(hit)), 3),
         "ev_overlap_mean_when_ctx_hit": round(statistics.mean([r["ev_overlap"] for r in hit if not r["refusal"] and not r["empty"]] or [0]), 3),
         "correct_refusal_on_unanswerable": round(sum(r["refusal"] for r in un) / max(1, len(un)), 3) if un else None,
         "cites_rate": round(statistics.mean(r["cites"] for r in rows), 3),
         "gen_s_mean": round(statistics.mean(r["t_generate_s"] for r in rows), 1),
         "gen_s_p95": round(sorted(r["t_generate_s"] for r in rows)[int(0.95 * len(rows)) - 1], 1),
         "answer_chars_mean": round(statistics.mean(len(r["answer"]) for r in rows))}
    return s


def sheet(models):
    """models: {name: rows}. Side-by-side answers per question for human grading."""
    names = list(models)
    by_q = {}
    for n, rows in models.items():
        for r in rows: by_q.setdefault(r["id"], {"q": r["q"], "type": r["type"], "page": r["gold_page"], "ev": r.get("evidence"), "ans": {}})["ans"][n] = r
    cards = []
    for qid, d in by_q.items():
        cols = "".join(f'<div class="col"><div class="mn">{html.escape(n)}</div><div class="ans">{html.escape(d["ans"][n]["answer"])}</div>'
                       f'<div class="meta">ctx_hit={d["ans"][n]["ctx_hit"]} · {d["ans"][n]["t_generate_s"]}s</div></div>' for n in names if n in d["ans"])
        src = "".join(f'<li>[{s["rank"]}] {html.escape(s["text"][:260])}</li>' for s in d["ans"][names[0]]["sources"])
        cards.append(f'<section><div class="meta"><b>{qid}</b> · {html.escape(d["type"] or "")} · 정답 {d["page"] or "문서에 없음"}쪽</div><div class="q">{html.escape(d["q"])}</div>'
                     f'<div class="ev">근거 문구: {html.escape((d["ev"] or ["(없음: 모른다고 답해야 함)"])[0])}</div><div class="row">{cols}</div>'
                     f'<details><summary>검색된 문서(상위 4개)</summary><ol>{src}</ol></details></section>')
    open("viewer/answers_review.html", "w", encoding="utf-8").write(f'''<!doctype html><meta charset="utf-8"><title>답변 검토</title>
<style>body{{font-family:system-ui,"Malgun Gothic",sans-serif;max-width:1200px;margin:0 auto;padding:16px;background:#f5f6f8;color:#222}}section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:10px 14px;margin:10px 0}}
.q{{font-size:17px;font-weight:600;margin:6px 0}}.ev{{font-size:13px;color:#555;margin-bottom:8px}}.meta{{color:#777;font-size:12px}}.row{{display:flex;gap:10px}}.col{{flex:1;min-width:0;background:#fafafa;border:1px solid #e3e3e3;border-radius:6px;padding:8px}}
.mn{{font-weight:600;font-size:12px;color:#245;margin-bottom:4px}}.ans{{white-space:pre-wrap;font-size:14px}}li{{font-size:12px;color:#444;margin:3px 0}}summary{{cursor:pointer;color:#245;margin-top:6px}}@media(max-width:900px){{.row{{flex-direction:column}}}}</style>
<h2>답변 검토 ({len(by_q)}문항)</h2><p>모델별 답변을 나란히 봅니다. 정답 근거 문구와 비교해 맞는지, 지어낸 내용은 없는지 확인해 주세요. (문서 내용이 들어 있어 로컬에만 있습니다.)</p>{"".join(cards)}''')
    print("viewer/answers_review.html", len(by_q), "questions")


if __name__ == "__main__":
    pat = sys.argv[1] if len(sys.argv) > 1 else "eval/answers/*_gen__*.jsonl"
    models = {}
    for f in sorted(glob.glob(pat)):
        name = re.search(r"gen__(.+?)__", f).group(1)
        models[name] = analyze(f)
    summ = [summarize(n, r) for n, r in models.items()]
    json.dump(summ, open("eval/answers/_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for s in summ: print(json.dumps(s, ensure_ascii=False))
    sheet(models)
