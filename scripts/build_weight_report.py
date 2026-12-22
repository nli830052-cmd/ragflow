"""Stage page Day 2 ③ 가중치 탐색 (shared top menu from stage_nav.py).
Inputs: data/hansu/engine/weights_C2p.json (engine_weight_search.py), graded answer runs C2p (before) / C2pW (after).
Output: report/단계6_가중치탐색.html (+ copy into the Obsidian vault folder)."""
import html, json, os, re, shutil, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
D = r"C:\lyn\dify-lab\data\hansu"; R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
E = html.escape
J = lambda p: json.load(open(p, encoding="utf-8"))
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계5_청크정비.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = """.hm td{text-align:center;font-variant-numeric:tabular-nums;min-width:38px}.hm th{text-align:center}.hm td.lab{text-align:left;font-weight:600;white-space:nowrap}
.guide{background:#f0f9ff;border:1px solid #bae6fd;border-radius:10px;padding:10px 16px;margin:6px 0 14px;font-size:14px}.guide ul{margin:6px 0 2px 18px;padding:0}.guide li{margin:3px 0}
.ex3{display:flex;flex-direction:column;gap:6px;margin:10px 0 16px;font-size:14px}.pt{display:inline-block;min-width:44px;text-align:center;border-radius:6px;font-weight:800;padding:1px 6px;margin-right:8px}.pt.good{background:#bfdbfe}.pt.mid{background:#e0e7ff}.pt.bad{background:#f1f5f9}
details{margin:8px 0 14px}summary{cursor:pointer;font-weight:700;color:var(--acc)}
.hm td.pick{outline:3px solid #2563eb;outline-offset:-3px;font-weight:800}"""
W = J(f"{D}/engine/weights_C2p.json")["res"]
G = {t: {x["id"]: x for x in J(f"{D}/qa_graded_gemma3n_e4b_{t}.json")} for t in ("C2p", "C2pW")}
PICK = (0.6, 20)


def sec(id_, badge, t, st, inner):
    cls = {"완료": "ok", "남은 과제": "mid"}.get(st, "na")
    return f'<section id="{id_}"><div class="sh"><span class="badge">{badge}</span><h2>{E(t)}</h2><span class="st {cls}">{st}</span></div>{inner}</section>'


def steps(items):
    return '<div class="steps">' + "".join(f'<div class="step"><div class="sn">{i}</div><div><div class="stt">{E(a)}<span class="tool">{E(b)}</span></div><div class="sd">{c}</div></div></div>' for i, (a, b, c) in enumerate(items, 1)) + "</div>"


def kp(items): return '<div class="kgrid">' + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'>{b}</div><div class='ks'>{c}</div></div>" for a, b, c in items) + "</div>"


def heat(metric, lo, hi):
    def color(v):
        f = max(0, min(1, (v - lo) / ((hi - lo) or 1)))
        return f"background:rgba(37,99,235,{0.08 + 0.55 * f:.2f})"
    ws = [x / 10 for x in range(11)]
    rows = [("리랭커 없음 (상위 4개 그대로)", 4, False)] + [(f"후보 {n}개 → 리랭커", n, True) for n in (8, 10, 20, 40)]
    h = "<table class='t hm'><tr><th>설정 \\ 키워드 비중</th>" + "".join(f"<th>{w:.1f}</th>" for w in ws) + "</tr>"
    for lab, n, rr in rows:
        cells = []
        for w in ws:
            g = next(x for x in W["grid"] if abs(x["w"] - w) < 1e-9 and x["n"] == n and x["rerank"] == rr)
            v = g[metric]; pick = " pick" if (w, n) == PICK and rr else ""
            cells.append(f"<td class='{pick.strip()}' style='{color(v)}'>{v if metric != 'MRR' else f'{v:.3f}'}</td>")
        h += f"<tr><td class='lab'>{lab}</td>{''.join(cells)}</tr>"
    return h + "</table>"


b = W["baseline"]; p = next(x for x in W["grid"] if x["w"] == PICK[0] and x["n"] == PICK[1] and x["rerank"])
ok = lambda t: sum(1 for x in G[t].values() if x["ok"])
src = lambda t: sum(1 for x in G[t].values() if x["grade"]["source"]["v"] == "ok")
ms = lambda t: statistics.median(x["search_ms"] or 0 for x in G[t].values())
sec_ = lambda t: statistics.median(x["sec"] for x in G[t].values())
over = lambda t: sum(1 for x in list(G[t].values())[1:] if x["sec"] > 20)

s1 = sec("a", "1", "적용한 방법", "완료", f"""<p class="lead">벡터 검색과 키워드 검색 결과를 <b>어떤 비율로 섞을지</b>(키워드 비중)와, 리랭커에 <b>몇 개를 넘길지</b>(후보 수)를 바꿔 가며 검색 성적을 비교했습니다. LLM은 쓰지 않고 검색만 시험했습니다.</p>
{steps([("한 번만 검색", "벡터 40개 + 키워드 40개, 리랭커 점수", f"정답 쪽이 있는 {W['n']}문항마다 한 번 검색해 저장 → 설정 55가지를 저장값으로 계산"),
        ("섞는 점수", "(1 − 비중) × 벡터 + 비중 × 키워드", "각 점수는 0~1로 맞춘 뒤 섞음. 비중 0.0 = 벡터만, 1.0 = 키워드만"),
        ("후보 수", "섞은 점수 상위 8 · 10 · 20 · 40개 → 리랭커 → 상위 4개", "리랭커 없이 섞은 점수 상위 4개를 그대로 쓰는 경우도 비교"),
        ("기준선", "지금 엔진: 벡터 4 + 키워드 4 → 리랭커", f"상위 4개 안 {b['@4']}, 1위 {b['@1']}, MRR {b['MRR']:.3f}"),
        ("답변 확인", "고른 설정으로 128문항 답변 + 자동 채점", "검색이 나아져도 답변이 떨어지지 않는지 확인")])}""")

s2 = sec("b", "2", "결과 — 설정별 검색 성적", "완료", f"""<div class="guide"><b>이 표를 읽는 법</b>
<ul><li><b>가로(열)</b> = 키워드 비중. 벡터 검색과 키워드 검색을 섞는 비율입니다. <b>0.0 = 벡터만, 1.0 = 키워드만, 0.6 = 벡터 40% + 키워드 60%</b></li>
<li><b>세로(행)</b> = 리랭커에게 넘기는 후보 수. 맨 윗줄은 리랭커 없이 섞은 점수 상위 4개를 그대로 쓴 경우입니다.</li>
<li><b>칸의 숫자</b> = {W['n']}문항 중 <b>정답 청크가 상위 4개 안에 들어온 문항 수</b>. 클수록 좋고(최대 {W['n']}), 색이 진할수록 좋습니다. 상위 4개는 LLM이 실제로 읽는 범위입니다.</li>
<li><b>파란 테두리</b> = 채택한 설정 (후보 20개, 키워드 비중 0.6).</li></ul></div>
<h4>정답 청크가 상위 4개 안에 든 문항 수 ({W['n']}문항 중)</h4>{heat('@4', 93, 104)}
<div class="ex3"><div><span class="pt good">104</span> 후보 20개 × 비중 0.6 — 채택. 108문항 중 104문항에서 정답 청크가 LLM에게 감</div>
<div><span class="pt mid">101</span> 후보 8개 × 비중 0.0 — 벡터만 쓰고 후보도 적으면 101문항</div>
<div><span class="pt bad">93</span> 리랭커 없음 × 비중 1.0 — 키워드만 쓰고 리랭커도 없으면 93문항 (가장 나쁨)</div></div>
<details><summary>다른 지표 보기: 10위 안 · MRR</summary>
<h4>정답 청크가 10위 안에 든 문항 수 (4위 밖이어도 10위까지 보면)</h4>{heat('@10', 93, 108)}
<h4>MRR — 정답이 평균적으로 얼마나 위에 있는지 (1이면 늘 1위)</h4>{heat('MRR', 0.74, 0.88)}</details>
<h4>표에서 알 수 있는 것</h4>
<div class="cgrid"><div class="cc c"><div class="l">리랭커는 꼭 필요</div><small>리랭커를 빼면 1위 적중이 {b['@1']} → 최대 80으로 떨어짐.</small></div>
<div class="cc b"><div class="l">벡터·키워드를 섞어야 함</div><small>후보가 적을 때 벡터만(0.0)이나 키워드만(1.0)은 성적이 떨어짐. 0.5~0.7이 가장 좋음.</small></div>
<div class="cc d"><div class="l">후보 20개면 정답이 모두 10위 안</div><small>10위 안 {b['@10']} → {p['@10']}/{W['n']}. 상위 4개 안은 {b['@4']} → {p['@4']} (+1).</small></div>
<div class="cc"><div class="l">효과는 작음</div><small>지금 설정이 이미 최고치 근처. 가중치로 얻는 개선은 1문항 수준.</small></div></div>""")

rt = [("검색: 상위 4개 안 (108문항)", "103", f"{p['@4']}"), ("답변 정답 (128문항)", ok("C2p"), ok("C2pW")), ("출처 쪽 맞음", src("C2p"), src("C2pW")),
      ("검색 시간 (중앙값)", f"{ms('C2p') / 1000:.2f}초", f"{ms('C2pW') / 1000:.2f}초"), ("답변 시간 (중앙값)", f"{sec_('C2p'):.1f}초", f"{sec_('C2pW'):.1f}초"),
      ("20초 초과 (첫 질문 제외)", over("C2p"), over("C2pW"))]
WHY = {26: "문서에 없는 값인데 거절하지 않고 다른 내용으로 답함 (LLM 편차, 검색 순위는 그대로)", 77: "정답 쪽을 1위로 찾았는데 LLM이 답을 틀리게 씀 (검색 순위는 그대로)",
       86: "정답 쪽을 3위로 찾았는데 '찾을 수 없다'고 답함 (검색 순위는 그대로)", 33: "새로 맞음", 45: "새로 맞음", 71: "새로 맞음"}
diff = sorted(i for i in G["C2p"] if G["C2p"][i]["ok"] != G["C2pW"][i]["ok"])
s3 = sec("c", "3", "결과 — 채택 설정으로 답변 확인", "완료", "<table class='t'><tr><th>항목</th><th class='c'>이전 (벡터 4 + 키워드 4)</th><th class='c'>채택 (후보 20, 비중 0.6)</th></tr>" + "".join(
    f"<tr><td>{a}</td><td class='c'>{x}</td><td class='c'><b>{y}</b></td></tr>" for a, x, y in rt) + "</table>"
    + "<h4>답변이 달라진 문항</h4><table class='t'><tr><th class='c'>번호</th><th>질문</th><th class='c'>이전</th><th class='c'>채택</th><th>이유</th></tr>" + "".join(
    f"<tr><td class='c'>#{i}</td><td>{E(G['C2p'][i]['question'][:50])}</td><td class='c'>{'○' if G['C2p'][i]['ok'] else '✕'}</td><td class='c'><b>{'○' if G['C2pW'][i]['ok'] else '✕'}</b></td><td><small>{E(WHY.get(i, ''))}</small></td></tr>" for i in diff)
    + "</table><p class='subt'>○ = 자동 채점 정답, ✕ = 오답. 새로 맞은 것 3개, 새로 틀린 것 3개로 합계는 같습니다. 새로 틀린 3개는 정답 청크의 순위가 이전과 같아, 검색이 아니라 LLM 답변이 흔들린 것으로 봅니다(±2 안은 같은 수준). 첫 질문은 모델을 올리는 시간이 포함돼 20초 기준에서 뺐습니다.</p>")

s4 = sec("d", "4", "결론", "완료", f"""<p class="lead"><b>채택: 후보 20개, 키워드 비중 0.6</b> (엔진 설정 <code>fetch_k 40 · keyword_weight 0.6 · candidates 20 · top_n 4</code>). 검색은 정답이 모두 10위 안에 들어오도록 좋아졌고, 답변은 {ok('C2pW')}/128로 같으며, 검색 시간은 약 {(ms('C2pW') - ms('C2p')) / 1000:.2f}초 늘었습니다.</p>
<p>남은 오답은 검색보다 LLM 쪽(합계와 세부값 혼동 #63, 거절·되묻기)이 큽니다. 다음 단계 ④ 맥락 붙이기와 Day 3 LTR은 이 설정을 기준선으로 비교합니다.</p>""")

title = "Day 2 ③ 가중치 탐색 — 키워드 비중 · 후보 수"
side = [("a", "1", "적용한 방법"), ("b", "2", "설정별 검색 성적"), ("c", "3", "답변 확인"), ("d", "4", "결론")]
kpis = kp([("채택 설정", "<div class='kv2'>후보 20 · 0.6</div>", "키워드 비중 0.6"), ("상위 4개 안", f"<div class='kv2'>{b['@4']} → {p['@4']}</div>", f"/{W['n']}문항"),
           ("10위 안", f"<div class='kv2'>{b['@10']} → {p['@10']}</div>", f"/{W['n']}문항"), ("답변 정답", f"<div class='kv2'>{ok('C2p')} → {ok('C2pW')}</div>", "/128문항"),
           ("검색 시간", f"<div class='kv2'>{ms('C2p') / 1000:.2f} → {ms('C2pW') / 1000:.2f}초</div>", "중앙값")])
nav = "".join(f"<a href='#{a}'><b>{b_}</b> {E(c)}</a>" for a, b_, c in side)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title>
<style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d2b")}<div class="wrap"><nav><div class="logo">{E(title)}</div>{nav}</nav>
<main id="top"><h1>{E(title)}</h1><p class="subt">쪽 단위 청크 · 검색 {W['n']}문항(55가지 설정) + 답변 128문항 · 2026-12-01</p>{kpis}{s1}{s2}{s3}{s4}
<p class="subt">모든 시험은 127.0.0.1 밖으로 나가는 연결을 막은 상태(offline_guard)에서 실행했습니다.</p></main></div></body></html>"""
OUT = "단계6_가중치탐색.html"
open(f"{R}/{OUT}", "w", encoding="utf-8").write(h); os.makedirs(VAULT, exist_ok=True); shutil.copy(f"{R}/{OUT}", VAULT)
print("saved", OUT, round(len(h) / 1e3), "KB")
