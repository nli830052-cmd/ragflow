"""Stage page ④ 1~20위 검색 진단 + 오답 원인 분류 (same look as the other stage pages, shared top menu from stage_nav.py).
Inputs: data/hansu/engine/diag20_{E1,R1}.json (engine_diag20.py), diag20_metrics.json (engine_diag_metrics.py), graded answer runs E1/R1.
Output: report/단계4_검색진단.html (+ copy into the Obsidian vault folder of the stage)."""
import html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
D = r"C:\lyn\dify-lab\data\hansu"; R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
E = html.escape
J = lambda p: json.load(open(p, encoding="utf-8"))
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계3_재현시험.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = """.kv2{font-size:20px;font-weight:700;line-height:1.35}.kv2 small{font-size:12px;color:var(--sub);font-weight:600;margin-right:2px}.kv2 small+small{margin:0}
.mt td.c,.mt th.c{text-align:center}.mt tr.hl td{background:#eff6ff;font-weight:600}
.cgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px;margin:8px 0 18px}
.cc{border:1px solid var(--line);border-radius:12px;padding:12px 14px;background:#fff}.cc .n{font-size:28px;font-weight:800}.cc .l{font-weight:700;margin:2px 0 4px}.cc small{color:var(--sub)}
.cc.a{border-top:4px solid #64748b}.cc.b{border-top:4px solid #f59e0b}.cc.c{border-top:4px solid #dc2626}.cc.d{border-top:4px solid #16a34a}
.tag{display:inline-block;border-radius:6px;padding:0 7px;font-size:12px;font-weight:700;color:#fff}.tag.a{background:#64748b}.tag.b{background:#f59e0b}.tag.c{background:#dc2626}.tag.d{background:#16a34a}
.ex{display:grid;grid-template-columns:300px 1fr;gap:14px;align-items:start}.ex .ql{max-height:640px;overflow:auto;border:1px solid var(--line);border-radius:10px;background:#fff}
.ex .qi{padding:7px 10px;border-bottom:1px solid var(--line);cursor:pointer;font-size:13px;display:flex;gap:8px;align-items:center}.ex .qi:hover{background:#f8fafc}.ex .qi.on{background:#dbeafe}
.ex .qi .rk{min-width:52px;text-align:center;border-radius:6px;font-weight:700;font-size:12px;padding:1px 0}.rk.g{background:#dcfce7;color:#166534}.rk.y{background:#fef3c7;color:#92400e}.rk.r{background:#fee2e2;color:#991b1b}.rk.n{background:#f1f5f9;color:#64748b}
.ex .qi .qt{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.ex .qi .x{color:#dc2626;font-weight:700}
.ctl{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}.ctl button{border:1px solid var(--line);background:#fff;border-radius:8px;padding:5px 11px;font-size:13px;cursor:pointer}.ctl button.on{background:var(--acc);color:#fff;border-color:var(--acc)}
.dt{width:100%;border-collapse:collapse;font-size:12.5px;background:#fff}.dt th,.dt td{border-bottom:1px solid var(--line);padding:5px 6px;vertical-align:top}.dt th{background:#f8fafc;text-align:left;white-space:nowrap}
.dt tr.rel td{background:#dcfce7}.dt tr.cut td{border-bottom:3px solid #2563eb}.dt td.c{text-align:center}.sbar{height:8px;background:#e2e8f0;border-radius:4px;min-width:60px}.sbar span{display:block;height:8px;border-radius:4px;background:#2563eb}
.qh{border:1px solid var(--line);border-radius:10px;background:#fff;padding:10px 14px;margin-bottom:10px;font-size:13.5px}.qh b{font-size:14.5px}.qh .meta{color:var(--sub);margin-top:4px}
@media(max-width:900px){.ex{grid-template-columns:1fr}.ex .ql{max-height:300px}}"""

TN = {"body": "본문", "table": "표", "figure": "그림", "gap": "누락 보완", "ambiguous": "모호", "unanswerable": "답 없음"}
M = J(f"{D}/engine/diag20_metrics.json")
DG = {t: J(f"{D}/engine/diag20_{t}.json") for t in ("E1", "R1")}
GR = {t: {x["id"]: x for x in J(f"{D}/qa_graded_gemma3n_e4b_{t}.json")} for t in ("E1", "R1")}
ty = lambda r: "gap" if r["set"] == "gap" else r["type"]

# ---- 검색에서 놓친 문항 (현재 설정 4위 밖): 원인과 다음 조치 (diag20 순위를 보고 사람이 확인해 적음) ----
MISS = {
    59: ("정답 내용이 든 청크가 1위였지만 <b>쪽 표시가 없는 청크</b>라 맞은 것으로 판정되지 않음 (쪽 번호 없는 청크 7개 중 하나)", "청크 정비: 모든 청크에 쪽 번호 (R1에서는 1위로 해결)"),
    128: ("#59와 같음: 1위 청크가 정답 내용이지만 쪽 표시 없음", "청크 정비 (R1에서는 1위로 해결)"),
    65: ("벡터 검색 4위로 후보에는 들었지만 리랭커가 5위 밖으로 내림. 답은 81·83쪽 피복관 내용으로 맞힘", "후보 수·가중치 탐색"),
    70: ("'꼭대기 뚜껑'처럼 문서(상부헤드)와 다른 말. 벡터 20위 밖, 키워드 11위. 같은 내용(54개 스터드볼트)이 61쪽에도 있어 답은 맞음", "용어 사전(뚜껑→상부헤드) · 정답 쪽 기준에 61쪽 추가"),
    82: ("영어 질문이라 키워드 검색(한국어 낱말)에서 0개, 벡터 검색 13위 → 후보 4+4 밖. 넓게 찾으면 2위", "후보 수 늘리기 · 영어 질문을 한국어 용어로 넓히기"),
    60: ("벡터 13위·키워드 5위로 후보 4+4에 못 들어옴. 넓게 찾으면 2위", "후보 수 늘리기"),
}
# ---- 오답 원인 분류: B 후보·순위 / C LLM / D 채점 기준 (A 파싱·청크는 0건) ----
WRONG = {
    82: ("b", "정답 청크(83쪽)가 후보 4+4 밖 → 81쪽 내용으로 엉뚱하게 답함", "후보 수 늘리기 (넓게 찾으면 2위)"),
    41: ("c", "정답 표가 2위로 들어갔지만 표의 '그룹 합계' 44를 고름 (정답 수량 32)", "표 행을 문장으로도 넣기 · 합계/세부값 구분"),
    63: ("c", "1위 97쪽의 '제어봉 집합체 73개(전체)'를 고름. 정답은 2위 85쪽 '전강도 65개'", "합계/세부값 구분 (프롬프트·청크 문장화)"),
    26: ("c", "문서에 없는 '정격 용량'을 묻는데 거절하지 않고 다른 내용(최소유량)으로 답함", "거절 규칙 점검 (프롬프트)"),
    102: ("c", "'재질이 뭐야?'(대상 없음)에 되묻지 않고 원자로용기로 단정", "되묻기 규칙 점검 (프롬프트)"),
    108: ("c", "'온도는 몇 도야?'(대상 없음)에 되묻지 않고 단정", "되묻기 규칙 점검 (프롬프트)"),
    33: ("d", "답 '노심지지동체와 상부안내구조물'은 13쪽 문장 그대로 맞음. 채점 낱말이 '노심지지통'만 인정", "채점 낱말에 '노심지지동체' 추가"),
    72: ("d", "영어로 'steam generators' secondary side'라고 맞게 답함. 채점 낱말이 한국어 '증기발생기'만 인정 (177°C·350°F도 28쪽에 있음)", "영어 질문은 영어 낱말도 인정"),
    84: ("d", "'원자로냉각재펌프' 그림이 18쪽·46쪽 두 개 있음. 46쪽 그림을 붙임 (정답 기준은 18쪽만)", "같은 이름 그림은 둘 다 정답으로"),
    67: ("d", "52쪽에 이유가 두 가지(물 방출 감당 · 전열기 노출 방지). 앞의 것만 답함 → 부분 정답", "부분 정답 표시 · 사람 확인"),
}
R1_EXTRA = {45: ("c", "정답 그림(60쪽)이 2위였지만 62쪽 그림을 고름"), 73: ("c", "정답 47쪽 '단단(Single-Stage)형'이 1위였지만 '몇 대'로 답함")}
CAT = {"a": ("A", "20위 안에도 없음", "파싱·청크 문제"), "b": ("B", "20위 안, 4위 밖", "후보·순위 문제"), "c": ("C", "4위 안인데 답이 틀림", "LLM·프롬프트·표 형식"), "d": ("D", "답은 맞거나 부분 정답", "채점 기준이 좁음")}


def sec(id_, badge, t, st, inner):
    cls = {"완료": "ok", "적용": "ok", "남은 과제": "mid"}.get(st, "na")
    return f'<section id="{id_}"><div class="sh"><span class="badge">{badge}</span><h2>{E(t)}</h2><span class="st {cls}">{st}</span></div>{inner}</section>'


def steps(items):
    return '<div class="steps">' + "".join(f'<div class="step"><div class="sn">{i}</div><div><div class="stt">{E(a)}<span class="tool">{E(b)}</span></div><div class="sd">{c}</div></div></div>' for i, (a, b, c) in enumerate(items, 1)) + "</div>"


def kp(items): return '<div class="kgrid">' + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'>{b}</div><div class='ks'>{c}</div></div>" for a, b, c in items) + "</div>"


rk = lambda v: "—" if v in (None, "na") else v
e1, r1 = M["E1"], M["R1"]
nwrong = {t: sum(1 for x in GR[t].values() if not x["ok"]) for t in GR}
cnt = {k: sum(1 for v in WRONG.values() if v[0] == k) for k in CAT}

# ---------- 1. 방법 ----------
s1 = sec("a", "1", "진단 방법", "완료", f"""<p class="lead">③에서는 '정답 쪽이 상위 4개 안에 있나'만 봤습니다. 여기서는 검색 결과를 <b>1~20위까지</b> 펼쳐, 정답 청크가 몇 위에 있는지와 벡터·키워드 중 어느 쪽에서 찾았는지를 문항마다 기록했습니다. 그리고 틀린 답이 <b>검색 탓인지, LLM 탓인지, 채점 기준 탓인지</b> 나눴습니다.</p>
{steps([("현재 설정 그대로", "벡터 4 + 키워드 4 → 리랭커 → 상위 4개", "실제 답변에 들어가는 4개. ③과 같은 결과"),
        ("넓게 검색 (진단용)", "벡터 20 + 키워드 20 → 리랭커가 전부 다시 순위", "<b>진단할 때만 사용하고 실제 답변에는 쓰지 않음.</b> 현재 엔진에서 4위 밖으로 놓친 정답이 5~20위에 있었는지(순위 문제), 20위 밖이었는지(문서·청크 문제) 확인하려고 1~20위를 기록"),
        ("정답 청크 판정", "③과 같은 규칙", "본문·표 = 정답 쪽 표시 <code>[문서 N쪽]</code>가 든 청크, 그림 = 정답 그림 파일이 든 청크. 정답 쪽이 있는 108문항 대상 (모호·답 없음 20문항 제외)"),
        ("오답 원인 분류", "틀린 10문항을 한 문항씩 확인", "검색 순위 + 엔진 답변 + 문서 원문을 대조해 A~D로 분류"),
        ("두 청크 세트", "E1 · R1", "E1 = 기존 청크 178개 그대로, R1 = 표·용어 검수본 177개")])}
<h4>검색 지표 4가지</h4><table class="t"><tr><th>지표</th><th>뜻</th><th>예</th></tr>
<tr><td><b>@4</b></td><td>정답 청크가 상위 4개 안에 든 문항 수 — LLM이 실제로 보는 범위</td><td>108문항 중 103 → 5문항은 LLM이 정답 청크를 못 봄</td></tr>
<tr><td><b>@20</b></td><td>20위 안에라도 든 문항 수 — 후보를 늘리면 찾을 수 있는지</td><td>@20은 높은데 @4가 낮으면 '순위' 문제, @20도 낮으면 '문서·청크' 문제</td></tr>
<tr><td><b>MRR</b></td><td>정답이 평균적으로 얼마나 위에 있는지 (1위=1, 2위=0.5, 4위=0.25, 20위 밖=0의 평균)</td><td>1에 가까울수록 정답이 거의 1위</td></tr>
<tr><td><b>nDCG@10</b></td><td>정답 쪽 청크가 여러 개일 때, 그것들이 상위 10위 안에 얼마나 위쪽에 모였는지 (0~1)</td><td>정답 쪽이 청크 2개로 나뉜 경우 둘 다 위에 있어야 1</td></tr></table>""")

# ---------- 2. 지표 ----------
def mrow(name, key, hl=False):
    cells = "".join(f"<td class='c'>{M[t][key]['@1']}</td><td class='c'>{M[t][key]['@4']}</td><td class='c'>{M[t][key]['@20']}</td><td class='c'>{M[t][key]['MRR']:.3f}</td>" for t in ("E1", "R1"))
    return f"<tr class='{'hl' if hl else ''}'><td>{name}</td>{cells}</tr>"
mt = ("<table class='t mt'><tr><th rowspan=2>검색 방식</th><th colspan=4 class='c'>E1 (기존 청크)</th><th colspan=4 class='c'>R1 (검수본)</th></tr>"
      "<tr>" + "<th class='c'>1위</th><th class='c'>@4</th><th class='c'>@20</th><th class='c'>MRR</th>" * 2 + "</tr>"
      + mrow("현재 설정: 벡터 4 + 키워드 4 → 리랭커", "prod_rank", True) + mrow("넓게 (진단용): 벡터 20 + 키워드 20 → 리랭커", "wide_rank")
      + mrow("벡터 검색만 (bge-m3)", "dense_rank") + mrow("키워드 검색만 (Kiwi BM25)", "sparse_rank")
      + f"<tr><td>nDCG@10 (넓게 검색 기준)</td><td colspan=4 class='c'>{e1['nDCG@10']:.3f}</td><td colspan=4 class='c'>{r1['nDCG@10']:.3f}</td></tr></table><p class='subt'>108문항 기준. 실제 답변은 '현재 설정'으로만 만듭니다. '넓게'와 '벡터만·키워드만'은 비교를 위한 진단용입니다. 현재 설정은 후보가 최대 8개라 @20 = @4.</p>")
bt = "".join(f"<tr><td>{TN[k]}</td>" + "".join(f"<td class='c'>{M[t]['by_type'][k]['prod@4']}/{M[t]['by_type'][k]['n']}</td><td class='c'>{M[t]['by_type'][k]['wide@4']}</td><td class='c'>{M[t]['by_type'][k]['wide@20']}</td>" for t in ("E1", "R1")) + "</tr>" for k in ("body", "table", "figure"))
bt = ("<table class='t mt'><tr><th rowspan=2>질문 종류</th><th colspan=3 class='c'>E1</th><th colspan=3 class='c'>R1</th></tr><tr>" + "<th class='c'>현재 @4</th><th class='c'>넓게 @4</th><th class='c'>넓게 @20</th>" * 2 + "</tr>" + bt + "</table><p class='subt'>본문에는 누락 보완 질문 20개가 포함됩니다.</p>")
s2 = sec("b", "2", "결과 — 검색 지표", "완료", f"""{mt}
<div class="cgrid"><div class="cc"><div class="l">벡터·키워드는 서로 다른 문제를 찾음</div><small>벡터만 @4 {e1['dense_rank']['@4']}, 키워드만 {e1['sparse_rank']['@4']}인데 합치면 <b>{e1['prod_rank']['@4']}</b>. 한쪽만으로는 7~8문항을 놓침.</small></div>
<div class="cc"><div class="l">정답은 거의 다 20위 안에 있음</div><small>R1은 넓게 찾으면 <b>@20 {r1['wide_rank']['@20']}/108</b>. 놓친 문항은 문서에 없어서가 아니라 <b>후보 4+4에 못 들어와서</b>.</small></div>
<div class="cc"><div class="l">후보를 넓히면 @4도 오름</div><small>R1: 현재 {r1['prod_rank']['@4']} → 넓게 <b>{r1['wide_rank']['@4']}</b> (#60·#82가 2위로). Day 2에서 후보 수를 시험할 근거.</small></div>
<div class="cc"><div class="l">E1의 20위 밖 2문항은 청크 문제</div><small>#59·#128은 1위 청크가 정답 내용인데 쪽 표시가 없어 판정 실패. 쪽을 다시 붙인 R1에서는 모두 1위.</small></div></div>
<h4>질문 종류별</h4>{bt}""")

# ---------- 3. 검색에서 놓친 문항 ----------
def missrows(t):
    rows = [r for r in DG[t] if r["prod_rank"] is None]
    return "".join(f"<tr><td class='c'>#{r['id']}</td><td>{TN[ty(r)]}</td><td>{E(r['question'])}</td><td class='c'>{rk(r['dense_rank'])}</td><td class='c'>{rk(r['sparse_rank'])}</td><td class='c'><b>{rk(r['wide_rank'])}</b></td>"
                   f"<td class='c'>{'○' if GR[t][r['id']]['ok'] else '<span class=r>✕</span>'}</td><td><small>{MISS[r['id']][0]}</small></td><td><small>{E(MISS[r['id']][1])}</small></td></tr>" for r in rows)
mh = "<tr><th class='c'>번호</th><th>종류</th><th>질문</th><th class='c'>벡터<br>순위</th><th class='c'>키워드<br>순위</th><th class='c'>넓게<br>리랭크</th><th class='c'>답변</th><th>원인</th><th>다음 조치</th></tr>"
s3 = sec("c", "3", "검색에서 놓친 문항 (현재 설정 4위 밖)", "완료", f"""<p class="lead">순위의 '—'는 20위 밖입니다. 놓친 문항 대부분은 다른 쪽에 같은 내용이 있어 <b>답은 맞혔고</b>, 답까지 틀린 것은 #82 하나입니다.</p>
<h4>E1 — {sum(1 for r in DG['E1'] if r['prod_rank'] is None)}문항</h4><table class="t">{mh}{missrows('E1')}</table>
<h4>R1 — {sum(1 for r in DG['R1'] if r['prod_rank'] is None)}문항</h4><table class="t">{mh}{missrows('R1')}</table>""")

# ---------- 4. 오답 원인 ----------
cards = "".join(f"<div class='cc {k}'><div class='n'>{cnt[k]}</div><div class='l'><span class='tag {k}'>{a}</span> {b}</div><small>{c}</small></div>" for k, (a, b, c) in CAT.items())
dr = DG["E1"]; dmap = {r["id"]: r for r in dr}
order = sorted(WRONG, key=lambda i: ("bcd".index(WRONG[i][0]), i))
wt = "".join(f"<tr><td class='c'><span class='tag {WRONG[i][0]}'>{CAT[WRONG[i][0]][0]}</span></td><td class='c'>#{i}</td><td style='white-space:nowrap'>{TN[ty(GR['E1'][i])]}</td><td>{E(GR['E1'][i]['question'])}</td>"
             f"<td class='c'>{rk(dmap[i]['prod_rank']) if dmap[i]['prod_rank'] != 'na' else '해당 없음'}</td><td><small>{E(GR['E1'][i]['answer'][:90])}…</small></td><td><small>{E(WRONG[i][1])}</small></td><td><small>{E(WRONG[i][2])}</small></td></tr>" for i in order)
s4 = sec("d", "4", "결과 — 오답 원인 분류 (E1 오답 10문항)", "완료", f"""<div class="cgrid">{cards}</div>
<table class="t"><tr><th class='c'>분류</th><th class='c'>번호</th><th>종류</th><th>질문</th><th class='c'>정답 청크<br>순위</th><th>엔진 답변</th><th>원인</th><th>다음 조치</th></tr>{wt}</table>
<div class="cgrid"><div class="cc c"><div class="l">가장 큰 원인은 LLM (C, 5문항)</div><small>정답 청크를 받고도 <b>합계와 세부값을 헷갈림</b>(#41 44↔32, #63 73↔65), 거절·되묻기 실패(#26·#102·#108). 검색을 고쳐도 안 풀리는 문제.</small></div>
<div class="cc d"><div class="l">채점 기준 보정 (D, 4문항)</div><small>#33·#72·#84는 답이 문서와 맞음, #67은 부분 정답. 기준을 고치면 자동 채점 기준 <b>121~122/128</b> 수준 (사람 확인 필요).</small></div>
<div class="cc b"><div class="l">검색 때문에 틀린 것은 1문항 (B)</div><small>#82 영어 질문. 후보를 넓히면 2위로 들어옴.</small></div>
<div class="cc a"><div class="l">파싱·청크로 틀린 답은 0 (A)</div><small>정답 청크가 20위 안에도 없어서 틀린 문항은 없음.</small></div></div>
<p class="subt">R1은 이 10문항에 <b>#45</b>({E(R1_EXTRA[45][1])}), <b>#73</b>({E(R1_EXTRA[73][1])})이 더해져 12문항이며, 둘 다 C(LLM)입니다.</p>""")

# ---------- 5. 1~20위 진단 화면 ----------
def pack(t):
    out = []
    for r in DG[t]:
        g = GR[t][r["id"]]
        cause = (WRONG.get(r["id"]) or (R1_EXTRA.get(r["id"]) if t == "R1" else None) or (None,))[0] if not g["ok"] else None
        out.append({"id": r["id"], "ty": TN[ty(r)], "q": r["question"], "qx": r["query"] if r["query"] != r["question"] else "", "gold": r["gold"],
                    "p": r["prod_rank"], "w": r["wide_rank"], "d": r["dense_rank"], "s": r["sparse_rank"], "ok": g["ok"], "cause": cause,
                    "ans": g["answer"][:200], "top": [[x["rank"], x["page"], x["rerank"], x["dense_rank"], x["sparse_rank"], x["rel"], x["snippet"][:130]] for x in r["top"]]})
    return out
DATA = json.dumps({"E1": pack("E1"), "R1": pack("R1")}, ensure_ascii=False).replace("</", "<\\/")
JS = """<script>
const DATA=%s, CN={b:'B 후보·순위',c:'C LLM',d:'D 채점 기준'};
let set='E1', flt='all', cur=null;
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function cls(v){if(v==='na')return 'n'; if(v==null)return 'r'; return v<=4?'g':'y';}
function lab(v,lim){return v==='na'?'—':(v==null?(lim||20)+'위 밖':v+'위');}
function pass(x){if(flt==='all')return true; if(flt==='miss')return x.p===null; if(flt==='wrong')return !x.ok; if(flt==='wide')return x.p!=='na'&&x.w!==1; return x.ty===flt;}
function list(){const L=DATA[set].filter(pass); document.getElementById('cnt').textContent=L.length+'문항';
 document.getElementById('ql').innerHTML=L.map(x=>`<div class="qi${cur===x.id?' on':''}" data-id="${x.id}"><span class="rk ${cls(x.p)}" title="현재 설정 순위">${lab(x.p,4)}</span><span class="qt">#${x.id} ${esc(x.q)}</span>${x.ok?'':'<span class="x" title="오답">✕</span>'}</div>`).join('');
 document.querySelectorAll('#ql .qi').forEach(e=>e.onclick=()=>{cur=+e.dataset.id; list(); show();});
 if(cur==null||!L.find(x=>x.id===cur)){if(L.length){cur=L[0].id; list();} show();}}
function show(){const x=DATA[set].find(y=>y.id===cur), el=document.getElementById('dv'); if(!x){el.innerHTML='';return;}
 const mx=Math.max(...x.top.map(t=>t[2]),0.0001);
 const rows=x.top.map(t=>`<tr class="${t[5]?'rel':''} ${t[0]===4?'cut':''}"><td class="c"><b>${t[0]}</b></td><td class="c">${t[1]??'<span class=r>없음</span>'}</td><td><div class="sbar"><span style="width:${(100*Math.max(t[2],0)/mx).toFixed(0)}%%"></span></div><small>${t[2].toFixed(3)}</small></td><td class="c">${t[3]??'—'}</td><td class="c">${t[4]??'—'}</td><td class="c">${t[5]?'<b class=win>정답</b>':''}</td><td><small>${esc(t[6])}</small></td></tr>`).join('');
 el.innerHTML=`<div class="qh"><b>#${x.id} ${esc(x.q)}</b> <span class="tag ${x.cause||''}" style="${x.cause?'':'display:none'}">${CN[x.cause]||''}</span>
 <div class="meta">종류 ${x.ty} · 정답 기준 ${x.gold==null?'없음':(typeof x.gold==='number'?x.gold+'쪽':esc(x.gold))} · 현재 설정 <b>${lab(x.p,4)}</b> · 넓게 ${lab(x.w)} · 벡터만 ${lab(x.d)} · 키워드만 ${lab(x.s)}${x.qx?'<br>넓힌 질문: '+esc(x.qx):''}</div>
 <div class="meta">엔진 답변 ${x.ok?'<b class=win>○</b>':'<b class=r>✕</b>'}: ${esc(x.ans)}</div></div>
 <table class="dt"><tr><th>순위</th><th>쪽</th><th>리랭커 점수</th><th>벡터</th><th>키워드</th><th></th><th>청크 앞부분</th></tr>${rows}</table>
 <p class="subt">진단용으로 넓게 검색(벡터 20 + 키워드 20 → 리랭커)한 1~20위입니다 (실제 답변은 현재 설정 4+4 → 상위 4개). 초록 줄 = 정답 청크, 파란 선 위 = 상위 4개. 벡터·키워드 순위 '—'는 그쪽 20위 밖.</p>`;}
document.querySelectorAll('[data-set]').forEach(b=>b.onclick=()=>{set=b.dataset.set; document.querySelectorAll('[data-set]').forEach(c=>c.classList.toggle('on',c===b)); list();});
document.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>{flt=b.dataset.f; document.querySelectorAll('[data-f]').forEach(c=>c.classList.toggle('on',c===b)); cur=null; list();});
list();
</script>""" % DATA
s5 = sec("e", "5", "1~20위 진단 화면", "완료", """<p class="lead">왼쪽에서 문항을 고르면, 그 질문의 검색 결과 1~20위와 정답 청크 위치가 오른쪽에 나옵니다. 왼쪽 배지는 현재 설정에서의 정답 순위입니다 (초록 1~4위, 노랑 5위 이하, 빨강 20위 밖, 회색 해당 없음).</p>
<div class="ctl"><button data-set="E1" class="on">E1 기존 청크</button><button data-set="R1">R1 검수본</button><span style="width:14px"></span>
<button data-f="all" class="on">전체</button><button data-f="miss">검색 4위 밖</button><button data-f="wrong">오답</button><button data-f="wide">1위 아님</button>
<button data-f="본문">본문</button><button data-f="표">표</button><button data-f="그림">그림</button><button data-f="누락 보완">누락 보완</button><button data-f="모호">모호</button><button data-f="답 없음">답 없음</button><span class="subt" id="cnt" style="margin:0 0 0 8px"></span></div>
<div class="ex"><div class="ql" id="ql"></div><div id="dv"></div></div>""")

# ---------- 6. Day 2 ----------
todo = [("청크 정비", "쪽 표시 없는 청크 7개 → 블록 단위 JSON으로 모든 청크에 쪽 번호", "#59 · #128 (E1에서 쪽 없는 1위 청크)"),
        ("표 행 문장화", "표의 각 줄을 '초기노심 C1형 연료집합체 수량은 32개(그룹 합계 44개)' 같은 문장으로도 넣기", "#41 · #63 (합계와 세부값 혼동)"),
        ("후보 수·가중치 탐색", "벡터/키워드 후보 4+4 → 6+6 · 8+8 · 10+10, 리랭커 뒤 상위 개수 비교", f"#60 · #65 · #82 (R1 넓게 @4 {r1['prod_rank']['@4']}→{r1['wide_rank']['@4']})"),
        ("질문 넓히기 보강", "영어 질문 → 한국어 용어 추가, 쉬운 말 → 문서 용어 (뚜껑→상부헤드)", "#70 · #72 · #82"),
        ("채점 기준 v2", "동의어(노심지지동체)·영어 답 인정, 같은 이름 그림 둘 다 정답, 정답 쪽 여러 개 허용", "#33 · #72 · #84 · #70 · #65"),
        ("거절·되묻기", "프롬프트 규칙 점검 (Day 3 LTR 시험과 같이)", "#26 · #102 · #108")]
s6 = sec("f", "6", "Day 2에 할 일 (진단 결과에서 나온 것)", "남은 과제", "<table class='t'><tr><th>할 일</th><th>방법</th><th>근거 문항</th></tr>" + "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in todo) + "</table>")

title = "④ 1~20위 검색 진단 + 오답 원인 분류"
side = [("a", "1", "진단 방법"), ("b", "2", "검색 지표"), ("c", "3", "검색에서 놓친 문항"), ("d", "4", "오답 원인 분류"), ("e", "5", "1~20위 진단 화면"), ("f", "6", "Day 2 할 일")]
two = lambda a, b, n=None: (f"<div class='kv2'><small>E1</small> {a}{f'<small>/{n}</small>' if n else ''}</div>"
                            f"<div class='kv2'><small>R1</small> {b}{f'<small>/{n}</small>' if n else ''}</div>")
kpis = kp([("LLM에 정답 근거가 들어간 문항 (@4)", two(e1['prod_rank']['@4'], r1['prod_rank']['@4'], 108), "상위 4개 안에 정답 청크 · 현재 설정"),
           ("20위 안에라도 있는 문항 (@20)", two(e1['wide_rank']['@20'], r1['wide_rank']['@20'], 108), "진단용으로 후보를 넓게(20+20) 뽑았을 때"),
           ("정답 평균 순위 점수 (MRR)", two(f"{e1['prod_rank']['MRR']:.2f}", f"{r1['prod_rank']['MRR']:.2f}"), f"1이면 늘 1위 · 1위 적중 E1 {e1['prod_rank']['@1']} · R1 {r1['prod_rank']['@1']}"),
           ("정답 청크 몰림 점수 (nDCG@10)", two(f"{e1['nDCG@10']:.2f}", f"{r1['nDCG@10']:.2f}"), "참고용 · 정답 청크가 여럿일 때 모두 위쪽이면 1"),
           ("틀린 답 (E1)", f"<div class='kv2'>{nwrong['E1']}<small>/128</small></div>", f"원인: 검색 {cnt['b']} · LLM {cnt['c']} · 채점 기준 {cnt['d']}")])
nav = "".join(f"<a href='#{a}'><b>{b}</b> {E(c)}</a>" for a, b, c in side)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title>
<style>{CSS}{EXTRA}</style></head><body>{SN.topbar("s4")}<div class="wrap"><nav><div class="logo">{E(title)}</div>{nav}</nav>
<main id="top"><h1>{E(title)}</h1><p class="subt">128문항 · 정답 청크가 1~20위 중 어디에 있는지 · E1(기존 청크)과 R1(검수본) · 2026-12-01</p>{kpis}{s1}{s2}{s3}{s4}{s5}{s6}
<p class="subt">모든 시험은 127.0.0.1 밖으로 나가는 연결을 막은 상태(offline_guard)에서 실행했습니다.</p></main></div>{JS}</body></html>"""
OUT = "단계4_검색진단.html"
open(f"{R}/{OUT}", "w", encoding="utf-8").write(h); os.makedirs(VAULT, exist_ok=True); shutil.copy(f"{R}/{OUT}", VAULT)
print("saved", OUT, round(len(h) / 1e3), "KB")
