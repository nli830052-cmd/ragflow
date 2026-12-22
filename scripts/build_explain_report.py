"""Stage page 단계23: 설명형 답의 완전성 (요점 포함률, F5 -> F6). Usage: python -X utf8 scripts/build_explain_report.py"""
import html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; D = r"C:\lyn\dify-lab\data\hansu"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; E = html.escape
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
a, b = (json.load(open(f"{D}/explain/score_{t}.json", encoding="utf-8")) for t in ("F5", "F6"))
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, s, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{s}</span><h2>{t}</h2></div>{body}</section>'
rows = [[E(x["question"]), f"{x['hit']}/{x['n']}", f"{y['hit']}/{y['n']}", E(", ".join(y["miss"]) or "-")] for x, y in zip(a["rows"], b["rows"])]
ex = next(y for y in b["rows"] if y["id"] == 61); ex0 = next(x for x in a["rows"] if x["id"] == 61)
secs = [("m", "방법", "재는 방법과 원인", "<p>설명형 질문 16개(왜·어떻게·역할·구성, 용어만 친 질문)마다 교재 원문에서 꼭 들어가야 할 요점 2~5개(모두 52개)를 정하고, 답이 몇 개를 담는지 셌습니다. 지금까지의 채점은 정답 단어 하나만 봐서 빠뜨린 내용이 점수에 잡히지 않았습니다.</p>"
         "<p>빠뜨린 요점 12개가 <b>전부 답변 모델에 준 조각 안에 있었습니다</b>. 검색이 아니라 프롬프트('간결하게, 첫 줄은 완전한 한 문장으로', 값 질문용 형식)가 원인이었습니다.</p>"
         "<p><b>적용:</b> 값 질문은 그대로 두고, 설명형 질문일 때만 '문서에 나온 요점을 빠짐없이 2~4문장으로, 문서에 없는 내용은 덧붙이지 말 것'을 덧붙입니다(그림 요청·잡담 제외).</p>"),
        ("r", "1", "결과", table(["항목", "전", "후"], [["요점 포함", f"{a['points']}/{a['total']} ({100*a['points']/a['total']:.0f}%)", f"<b>{b['points']}/{b['total']} ({100*b['points']/b['total']:.0f}%)</b>"], ["요점을 빠짐없이 담은 답", f"{a['complete']}/16", f"<b>{b['complete']}/16</b>"],
          ["답 평균 길이(글자)", f"{sum(r['len'] for r in a['rows'])//16}", f"{sum(r['len'] for r in b['rows'])//16}"], ["128문항", "120", "122 (67번 설명형 정답, 84번 그림은 원래 흔들리던 문항)"], ["확인용 1차 / 2차", "33 / 27", "33 / 28"]])
         + f"<p>예) {E(ex['question'])}<br>전: {E(ex0['answer'][:120])}<br>후: {E(ex['answer'][:220])}</p>" + table(["질문", "전", "후", "아직 빠진 요점"], rows)),
        ("l", "2", "한계", "<p>요점은 Claude가 원문에서 정했고 사람 검토는 받지 않았습니다. 답이 길어진 만큼 지어낸 문장이 섞이는지는 요점 점수로 잡히지 않아, 검증 대시보드의 '근거 없는 숫자' 경고로 지켜봅니다.</p>")]
nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
kp = [("요점 포함", f"{100*a['points']//a['total']}% → {100*b['points']//b['total']}%", "52개"), ("빠짐없는 답", f"{a['complete']} → {b['complete']}", "/16"), ("128문항", "120 → 122", "떨어진 것 없음"), ("원인", "프롬프트", "조각에는 다 있었음")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{x}</div><div class='kv'><div class='kv2'>{y}</div></div><div class='ks'>{z}</div></div>" for x, y, z in kp) + "</div>"
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 4 — 설명형 답</title><style>{CSS}</style></head><body>{SN.topbar("d4i")}<div class="wrap"><nav><div class="logo">설명형 답</div>{nav}</nav>
<main id="top"><h1>Day 4 — 설명형 답의 완전성</h1><p class="subt">'왜·어떻게' 질문에 한 문장만 답해 요점을 빠뜨리던 문제를 재고 고쳤습니다.</p>{k}{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
open(f"{R}/단계23_설명형답.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계23_설명형답.html", VAULT)
print("dify:", len(re.findall("dify", h, re.I)))
