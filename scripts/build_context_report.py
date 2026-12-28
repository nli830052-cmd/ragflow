"""Stage page Day 2 ④ 맥락 붙이기. Inputs: chunks_C2c.jsonl, diag20_metrics.json, graded runs C2pW (without) / C2c (with context).
Output: report/단계7_맥락붙이기.html (+ Obsidian vault copy)."""
import html, json, os, random, re, shutil, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
D = r"C:\lyn\dify-lab\data\hansu"; R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
E = html.escape; J = lambda p: json.load(open(p, encoding="utf-8"))
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계6_가중치탐색.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = ".ctx{background:#f8fafc;border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:8px 0;font-size:13.5px;line-height:1.7}.ctx .cx{background:#fef3c7;border-radius:4px;padding:0 4px;font-weight:600}.ctx .tg{background:#e0e7ff;border-radius:4px;padding:0 4px}"
CH = [json.loads(l) for l in open(f"{D}/engine/chunks_C2c.jsonl", encoding="utf-8")]
M = J(f"{D}/engine/diag20_metrics.json"); G = {t: {x["id"]: x for x in J(f"{D}/qa_graded_gemma3n_e4b_{t}.json")} for t in ("C2pW", "C2c")}
PR = {"C2pW": None, "C2c": M["C2c"]}
ok = lambda t: sum(1 for x in G[t].values() if x["ok"]); src = lambda t: sum(1 for x in G[t].values() if x["grade"]["source"]["v"] == "ok")
tok = lambda t: statistics.median(x.get("prompt_tokens") or 0 for x in G[t].values())
r4 = lambda t: sum(1 for x in G[t].values() if isinstance(x["retrieval_rank"], int)); r1 = lambda t: sum(1 for x in G[t].values() if x["retrieval_rank"] == 1)
mrr = lambda t: sum(1 / x["retrieval_rank"] for x in G[t].values() if isinstance(x["retrieval_rank"], int)) / 108
sec = lambda i, b, t, st, inner: f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{E(t)}</h2><span class="st {"ok" if st == "완료" else "mid"}">{st}</span></div>{inner}</section>'
steps = lambda it: '<div class="steps">' + "".join(f'<div class="step"><div class="sn">{i}</div><div><div class="stt">{E(a)}<span class="tool">{E(b)}</span></div><div class="sd">{c}</div></div></div>' for i, (a, b, c) in enumerate(it, 1)) + "</div>"
kp = lambda it: '<div class="kgrid">' + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'>{b}</div><div class='ks'>{c}</div></div>" for a, b, c in it) + "</div>"
ex = next(r for r in CH if r["page"] == 48 and r["kind"] == "본문")
body = ex["content"].split("\n", 2)
ctx_ex = f"<div class='ctx'><span class='tg'>{E(body[0])}</span><br><span class='cx'>{E(body[1])}</span><br>{E(body[2][:150])}…</div>"
plain = f"<div class='ctx'><span class='tg'>{E(body[0])}</span><br>{E(body[2][:150])}…</div>"
random.seed(4); smp = random.sample([r for r in CH if r["kind"] in ("본문", "표")], 10)
st = "".join(f"<tr><td class='c'>{r['page']}쪽</td><td>{E(r['context'])}</td></tr>" for r in sorted(smp, key=lambda r: r["page"]))
diff = [i for i in sorted(G["C2c"]) if G["C2pW"][i]["ok"] != G["C2c"][i]["ok"]]
dt = "".join(f"<tr><td class='c'>#{i}</td><td>{E(G['C2pW'][i]['question'][:46])}</td><td class='c'>{'○' if G['C2pW'][i]['ok'] else '✕'}</td><td class='c'><b>{'○' if G['C2c'][i]['ok'] else '✕'}</b></td></tr>" for i in diff)
rows = [("정답 쪽이 상위 4개 안 (108문항)", r4("C2pW"), r4("C2c")), ("1위 적중", r1("C2pW"), r1("C2c")), ("MRR (1이면 늘 1위)", f"{mrr('C2pW'):.3f}", f"{mrr('C2c'):.3f}"),
        ("<b>답변 정답 (128문항)</b>", ok("C2pW"), ok("C2c")), ("출처 쪽 맞음", src("C2pW"), src("C2c")), ("LLM에 넣는 글 양 (토큰, 중앙값)", f"{tok('C2pW'):,.0f}", f"{tok('C2c'):,.0f}")]
tbl = "<table class='t'><tr><th>항목</th><th class='c'>맥락 없음 (현재)</th><th class='c'>맥락 붙임</th></tr>" + "".join(f"<tr><td>{a}</td><td class='c'>{x}</td><td class='c'><b>{y}</b></td></tr>" for a, x, y in rows) + "</table>"
s1 = sec("a", "1", "적용한 방법", "완료", f"""<p class="lead">조각 본문에 설비 이름이 없으면 질문과 잘 맞지 않을 수 있어서, 로컬 LLM(gemma3n)이 조각마다 <b>'이 부분이 무엇에 대한 내용인지' 한 문장</b>을 써서 조각 앞에 붙였습니다. 붙인 조각을 그대로 검색하고 LLM에게도 줍니다.</p>
{steps([("조각 {n}개마다 한 문장".format(n=len(CH)), "gemma3n, 위치(장·절·제목)와 본문만 보고", "설비 이름은 줄임말 없이 정식 이름으로, 본문에 없는 숫자는 쓰지 않도록 지시. 약 4분"),
        ("조각 앞에 붙임", "쪽 표시 바로 아래 '(맥락) …'", "벡터 검색, 키워드 검색, LLM 모두 이 문장을 함께 봄"),
        ("같은 시험", "128문항 · 1~20위 진단 · 자동 채점", "현재 설정(후보 20, 키워드 비중 0.6)에서 맥락 없음/있음만 다르게 비교")])}
<div class="cmp2"><div><h5>맥락 없음</h5>{plain}</div><div><h5>맥락 붙임</h5>{ctx_ex}</div></div>""")
s2 = sec("b", "2", "결과 — 맥락 없음 vs 맥락 붙임", "완료", f"""{tbl}
<div class="cgrid"><div class="cc d"><div class="l">1위 적중은 늘었음</div><small>{r1('C2pW')} → {r1('C2c')}. 정답 조각이 더 위로 올라옴.</small></div>
<div class="cc c"><div class="l">LLM이 읽는 상위 4개 안은 1 감소</div><small>{r4('C2pW')} → {r4('C2c')}. 4개 안 기준으로는 이득이 없음.</small></div>
<div class="cc c"><div class="l">답변은 늘지 않음</div><small>{ok('C2pW')} → {ok('C2c')}/128, 출처 쪽 {src('C2pW')} → {src('C2c')}. ±2 안이라 같은 수준이거나 약간 낮음.</small></div>
<div class="cc b"><div class="l">비용</div><small>LLM에 넣는 글 약 {100 * (tok('C2c') / tok('C2pW') - 1):.0f}% 증가. 청크 바꿀 때마다 약 4분 재생성.</small></div></div>
<h4>답변이 달라진 문항</h4><table class="t"><tr><th class='c'>번호</th><th>질문</th><th class='c'>맥락 없음</th><th class='c'>맥락 붙임</th></tr>{dt}</table>
<p class="subt">○ = 자동 채점 정답, ✕ = 오답. 답변 편차(±2) 안의 변화가 섞여 있음.</p>
<h4>생성된 맥락 문장 표본 10개</h4><table class="t"><tr><th class='c'>쪽</th><th>맥락 문장</th></tr>{st}</table>
<p class="subt">대부분 '…에 대한 설명이다' 식의 큰 주제 문장이라, 검색에 도움이 될 새 정보(설비 정식 이름 외)가 적습니다.</p>""")
s3 = sec("c", "3", "결론", "완료", """<p class="lead"><b>채택하지 않음(보류).</b> 정답 조각을 더 위로 올려 주는 효과(1위 적중 증가)는 있었지만, LLM이 읽는 상위 4개 안의 정답 비율과 답변 정답 수는 늘지 않았습니다. 청크가 쪽 단위로 이미 길어 맥락 없이도 주제가 잘 드러나고, 기획서 기준(효과가 확인될 때만 채택)에 못 미칩니다.</p>
<p>현재 엔진은 맥락 없는 쪽 단위 청크를 유지합니다. 문서가 길어지거나(2·3권) 조각이 작아지는 경우에 다시 시험해 볼 수 있도록 생성 스크립트(<code>engine_context.py</code>)는 남겨 둡니다.</p>""")
title = "Day 2 ④ 맥락 붙이기 — 조각마다 한 문장 설명"
side = [("a", "1", "적용한 방법"), ("b", "2", "맥락 없음 vs 붙임"), ("c", "3", "결론")]
two = lambda a, b: f"<div class='kv2'><small>없음</small> {a}</div><div class='kv2'><small>붙임</small> {b}</div>"
kpis = kp([("검색 4개 안", two(r4('C2pW'), r4('C2c')), "108문항"), ("검색 1위", two(r1('C2pW'), r1('C2c')), "108문항"), ("답변 정답", two(ok('C2pW'), ok('C2c')), "128문항"), ("결정", "<div class='kv2'>보류</div>", "효과 확인 안 됨")])
nav = "".join(f"<a href='#{a}'><b>{b}</b> {E(c)}</a>" for a, b, c in side)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title><style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d2c")}<div class="wrap"><nav><div class="logo">{E(title)}</div>{nav}</nav>
<main id="top"><h1>{E(title)}</h1><p class="subt">쪽 단위 청크 · 현재 검색 설정 · 128문항 · 2026-12-02</p>{kpis}{s1}{s2}{s3}<p class="subt">모든 시험은 127.0.0.1 밖으로 나가는 연결을 막은 상태(offline_guard)에서 실행했습니다.</p></main></div></body></html>"""
OUT = "단계7_맥락붙이기.html"
open(f"{R}/{OUT}", "w", encoding="utf-8").write(h); os.makedirs(VAULT, exist_ok=True); shutil.copy(f"{R}/{OUT}", VAULT); print("saved", OUT, round(len(h) / 1e3), "KB")
