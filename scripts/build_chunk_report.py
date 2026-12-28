"""Stage page Day 2 ② 청크 정비 (same look as the other stage pages, shared top menu from stage_nav.py).
Inputs: chunks_{R1,C2p,C2t}.jsonl, diag20_metrics.json + diag20_*.json, graded answer runs R1/C2p/C2t.
Output: report/단계5_청크정비.html (+ copy into the Obsidian vault folder)."""
import html, json, os, re, shutil, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
D = r"C:\lyn\dify-lab\data\hansu"; R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
E = html.escape
J = lambda p: json.load(open(p, encoding="utf-8"))
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계4_검색진단.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = """.cmp2{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:8px 0 16px}.cmp2>div{border:1px solid var(--line);border-radius:12px;background:#fff;padding:12px 14px}
.cmp2 h5{margin:0 0 8px;font-size:15px}.ck{border:2px solid #2563eb;border-radius:8px;padding:7px 10px;margin:6px 0;background:#f8fbff;font-size:12.5px;line-height:1.55}
.ck .cm{display:block;color:#2563eb;font-weight:700;font-size:11.5px;margin-bottom:3px}.ck.t{border-color:#16a34a;background:#f6fef9}.ck.t .cm{color:#16a34a}
.ck .tg{background:#fef3c7;border-radius:4px;padding:0 3px}.ocr{font-family:ui-monospace,Consolas,monospace;font-size:12.5px;background:#f8fafc;border:1px solid var(--line);border-radius:8px;padding:8px 12px;line-height:1.7}
.ocr .bad{background:#fee2e2;color:#991b1b;font-weight:700}.ocr .ok{background:#dcfce7;color:#166534;font-weight:700}
.mtab td:first-child{white-space:nowrap;font-weight:600}.vs{display:grid;grid-template-columns:1fr 40px 1fr;gap:8px;align-items:center}.vs .ar{text-align:center;font-size:20px;color:#94a3b8}
.tb td,.tb th{text-align:center;font-size:12.5px;padding:6px 8px}.tb td.gc,.tb th.gc{background:#fee2e2;color:#991b1b;font-weight:700}.tb tr.c1 td{background:#fef9c3;font-weight:700}.tb tr.c1 td.gc{background:#fecaca}.tb td.q{outline:3px solid #ca8a04;outline-offset:-3px}
.try2{display:flex;flex-direction:column;gap:12px;margin:8px 0 16px}.try2 .tr{border-radius:12px;border:1px solid var(--line);background:#fff;padding:12px 16px}.try2 .bad2{border-left:5px solid #dc2626}.try2 .good2{border-left:5px solid #16a34a}
.try2 .th2{font-weight:700;margin-bottom:8px}.try2 .sent{background:#f8fafc;border-radius:8px;padding:8px 12px;font-size:13.5px;line-height:1.7;margin:4px 0}.try2 .sent.ref{background:#fffbeb}.try2 .bad{background:#fecaca;color:#991b1b;font-weight:700;border-radius:4px;padding:0 4px}
.try2 .gr{background:#e0e7ff;border-radius:4px;padding:0 4px}.try2 .res{margin-top:8px;font-size:14px}.try2 .res small{color:var(--sub);margin-left:6px}
@media(max-width:900px){.cmp2,.vs{grid-template-columns:1fr}}"""
SETS = [("R1", "R1 (기존 검수본)"), ("C2p", "쪽 단위"), ("C2t", "제목 단위")]
CH = {t: [json.loads(l) for l in open(f"{D}/engine/chunks_{t}.jsonl", encoding="utf-8")] for t, _ in SETS}
M = J(f"{D}/engine/diag20_metrics.json")
G = {t: {x["id"]: x for x in J(f"{D}/qa_graded_gemma3n_e4b_{t}.json")} for t, _ in SETS}
DG = {t: J(f"{D}/engine/diag20_{t}.json") for t, _ in SETS}
PG = re.compile(r"\[문서 (\d+)쪽")


def sec(id_, badge, t, st, inner):
    cls = {"완료": "ok", "남은 과제": "mid"}.get(st, "na")
    return f'<section id="{id_}"><div class="sh"><span class="badge">{badge}</span><h2>{E(t)}</h2><span class="st {cls}">{st}</span></div>{inner}</section>'


def steps(items):
    return '<div class="steps">' + "".join(f'<div class="step"><div class="sn">{i}</div><div><div class="stt">{E(a)}<span class="tool">{E(b)}</span></div><div class="sd">{c}</div></div></div>' for i, (a, b, c) in enumerate(items, 1)) + "</div>"


def kp(items): return '<div class="kgrid">' + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'>{b}</div><div class='ks'>{c}</div></div>" for a, b, c in items) + "</div>"


def ck(r, cls="", n=230):
    body = E(r["content"][:n]).replace("\n", " / ") + ("…" if len(r["content"]) > n else "")
    body = re.sub(r"(\[문서 \d+쪽[^\]]*\])", r"<span class='tg'>\1</span>", body)
    head = r.get("heading", "") or "—"
    return f"<div class='ck {cls}'><span class='cm'>{r['id']} · {len(r['content'])}자 · 제목: {E(head)}</span>{body}</div>"


ok = lambda t: sum(1 for x in G[t].values() if x["ok"])
src = lambda t: sum(1 for x in G[t].values() if x["grade"]["source"]["v"] == "ok")
tok = lambda t: statistics.median(x.get("prompt_tokens") or 0 for x in G[t].values())
nopage = lambda t: sum(1 for r in CH[t] if not PG.match(r["content"]))
front = lambda t: sum(1 for r in DG[t] for x in r["top"] if x["page"] and x["page"] <= 8)
lens = lambda t: statistics.median(len(r["content"]) for r in CH[t])
best = max(("C2p", "C2t"), key=lambda t: (M[t]["prod_rank"]["@4"] >= M["R1"]["prod_rank"]["@4"] - 1, ok(t), M[t]["prod_rank"]["@4"]))

# ---------- 1. 방법 ----------
s1 = sec("a", "1", "적용한 방법", "완료", f"""<p class="lead">R1 검수본(표 12개·용어 검수 반영)을 바탕으로 청크를 다시 만들었습니다. ④ 진단에서 나온 문제(쪽 번호 없는 청크, 표의 합계·세부값 혼동, 목차가 검색에 섞임)를 고치고, 자르는 방식 두 가지를 같은 시험으로 비교했습니다.</p>
{steps([("쓸모없는 쪽 빼기", "표지·안내·목차(1~8쪽), 빈 쪽", "표지 문구나 목차가 검색 후보로 올라와 자리를 차지하던 문제 제거"),
        ("모든 청크에 쪽 번호", "<code>[문서 N쪽]</code>", "긴 내용이 둘로 나뉘어도 조각마다 쪽 번호를 다시 붙임 → 쪽 번호 없는 청크 0개"),
        ("메타데이터(꼬리표)", "쪽·장·절·제목·종류·보안등급", "청크 글 옆에 따로 저장 (출처 표시, '2장만 검색' 같은 걸러내기, 1~20위 화면). 보안등급 칸은 만들어 두고 지금은 비움"),
        ("표를 문장으로도 넣기", "표 1개 → 표 청크 + '표 문장' 청크", "각 행을 'C1의 수량 32, …' 문장으로. 여러 행을 묶은 '그룹 합계' 칸은 행 문장에서 빼고 '참고' 한 줄로 따로 적음"),
        ("자르는 방식 비교", "쪽 단위 vs 제목 단위", "같은 128문항·1~20위 진단·자동 채점으로 비교")])}
<div class="note"><b>메타데이터와 '맥락 붙이기'는 다릅니다.</b> 메타데이터는 청크 <b>옆에</b> 저장하는 꼬리표(몇 쪽, 어느 제목 밑)이고 이 단계에서 붙였습니다. 맥락 붙이기는 로컬 LLM이 청크마다 '이 부분은 원자로냉각재펌프의 케이싱 재질을 설명한다' 같은 한 줄을 써서 청크 글 <b>앞에</b> 덧붙이는 것으로, 다음다음 단계(④ 맥락 붙이기)에서 효과를 재고 정합니다.</div>""")

# ---------- 2. 쪽 단위 vs 제목 단위 ----------
pick = lambda t, pages: [r for r in CH[t] if r.get("page") in pages and r.get("kind") == "본문"]
ex_p = "".join(ck(r, "", 260) for r in pick("C2p", (47, 48)))
ex_t = "".join(ck(r, "t", 150) for r in pick("C2t", (47, 48)))
s2 = sec("b", "2", "쪽 단위와 제목 단위 — 무엇이 다른가", "완료", f"""<p class="lead">두 방식은 <b>청크를 어디서 자르느냐</b>만 다릅니다. 아래는 같은 47~48쪽(원자로냉각재펌프)이 실제로 잘린 모습입니다. 노란 칸이 쪽 번호, 파란·초록 테두리 하나가 청크 하나입니다.</p>
<div class="cmp2"><div><h5>쪽 단위 — 한 쪽 = 청크 1개</h5>{ex_p}<p class="subt">1,024자를 넘는 쪽만 나눕니다.</p></div>
<div><h5>제목 단위 — 제목(1. / 가. / (1) / (가))마다 자름</h5>{ex_t}<p class="subt">너무 작은 조각은 같은 제목 밑 앞 조각에 합칩니다.</p></div></div>
<table class="t"><tr><th></th><th>쪽 단위</th><th>제목 단위</th></tr>
<tr><td>청크 수 · 길이(중앙값)</td><td>{len(CH['C2p'])}개 · {lens('C2p'):.0f}자</td><td>{len(CH['C2t'])}개 · {lens('C2t'):.0f}자</td></tr>
<tr><td>장점</td><td>한 쪽 내용이 다 들어 있어 검색에 잘 걸림</td><td>주제 하나만 들어 있어 LLM이 덜 헷갈리고, 출처 쪽이 정확함</td></tr>
<tr><td>단점</td><td>한 청크에 여러 주제가 섞임 (예: 48쪽에 케이싱·확산판·베어링)</td><td>너무 잘게 쪼개지면 정답이 여러 조각으로 흩어짐</td></tr></table>
<h4>제목 단위를 만들며 고친 점 — 스캔본 줄바꿈</h4>
<div class="vs"><div class="ocr">…펌프를 회전시키는 전동기가 설치되어 있<br><span class="bad">다.</span>원자로냉각재펌프는 원자로노심에서…</div><div class="ar">→</div>
<div class="ocr"><span class="ok">마.원자로냉각재펌프</span> ← 앞 줄이 문장 끝 + 번호 순서가 맞을 때만 제목<br>…설치되어 있다.원자로냉각재펌프는… ← 제목 아님, 자르지 않음</div></div>
<p>스캔본은 줄바꿈 때문에 '있다.'가 '있 / 다.'로 갈라집니다. 처음에는 줄 앞의 '다.'를 '가·나·다' 제목으로 잘못 알아 문장 중간에서 잘랐습니다. <b>앞 줄이 문장 끝(또는 쪽 시작·목록 줄)이고, 번호가 순서(가→나→다)대로일 때만 제목으로 인정</b>하도록 고친 뒤 다시 시험했습니다.</p>""")

# ---------- 3. 표 문장 ----------
row93 = next(r for r in CH["C2p"] if r.get("kind") == "표문장" and r["page"] == 93)
tbl93 = next(r for r in CH["C2p"] if r.get("kind") == "표" and r["page"] == 93)
q41 = {t: G[t][41] for t, _ in SETS}
cells = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
tl = [l for l in tbl93["content"].split(chr(10)) if l.startswith("|") and not re.match(r"^\|\s*-{3}", l)]
hdr = [re.sub(r"\(병합 칸[^)]*\)", "", h).strip() for h in cells(tl[0])]
short = ["연료집합체 형태", "수량", "수량 그룹 합계", "U-235 농축도", "연료봉 수", "독물질봉 수", "Gd₂O₃ 농축도"]
GC = 2                                               # merged 'group total' column index
trs = ""
for l in tl[1:]:
    c = cells(l); is_c1 = c[0] == "C1"
    tds = "".join(f"<td class='{'gc ' if k == GC else ''}{'q' if is_c1 and k == 1 else ''}'>{E(v)}</td>" for k, v in enumerate(c))
    trs += f"<tr class='{'c1' if is_c1 else ''}'>{tds}</tr>"
tbl_html = "<table class='t tb'><tr>" + "".join(f"<th class='{'gc' if k == GC else ''}'>{short[k] if k < len(short) else E(h)}</th>" for k, h in enumerate(hdr)) + f"</tr>{trs}</table>"
lines = row93["content"].split(chr(10))
c1_after = next(l for l in lines if "형태 C1의" in l).replace("연료집합체 형태 ", "")
note = next(l for l in lines if l.startswith("참고"))
c1_before = c1_after.replace("수량 32, ", "수량 32, <span class='bad'>수량 그룹 합계 44</span>, ")
grp = re.search(r"— (.*)\.$", note).group(1)
ans = lambda t: f"<b class='{'win' if q41[t]['ok'] else 'r'}'>{'○' if q41[t]['ok'] else '✕'}</b> {E(q41[t]['answer'].split(chr(10))[0][:40])}"
s3 = sec("c", "3", "표를 문장으로도 넣기 — #41 해결", "완료", f"""<div class="callout"><b>문제</b> — 질문 <b>#41 "C1형 연료집합체는 몇 개 장전돼?"</b> (정답 <b>32개</b>)<br>정답 표는 상위 4개에 잘 들어왔는데, LLM이 이웃 칸의 <b>44</b>를 읽고 "44개"라고 답했습니다.</div>
<h4>① 원래 표 (93쪽 표2-9)</h4>{tbl_html}
<p class="subt">노란 줄 = C1형, 빨간 칸 = '수량 그룹 합계'. <b>이 칸의 44는 C1 하나의 값이 아니라 C~C1 두 행을 묶은 합계</b>인데, 표를 글로 읽으면 C1 줄에서 32 바로 옆에 있어 헷갈립니다.</p>
<h4>② 표를 문장으로 풀어 넣기 — 두 번 시도</h4>
<div class="try2">
<div class="tr bad2"><div class="th2">1차 시도 — 합계를 행 문장에 그대로 넣음</div>
<div class="sent">연료집합체 형태 {c1_before}</div><div class="res">LLM 답변: <b class="r">✕ 44개</b> <small>합계가 수량 바로 옆에 있어 여전히 헷갈림</small></div></div>
<div class="tr good2"><div class="th2">2차 시도 — 합계 칸을 행 문장에서 빼고 '참고' 한 줄로 따로 적음</div>
<div class="sent">연료집합체 형태 {E(c1_after)}</div>
<div class="sent ref">{E(note.split(' — ')[0])} — <span class="gr">{E(grp)}</span></div>
<div class="res">LLM 답변: <b class="win">○ 32개</b> <small>행 문장에는 개별 값만 있고, 합계는 묶음 값이라고 따로 설명됨</small></div></div></div>
<h4>③ 결과 — #41 엔진 답변</h4>
<div class="cgrid">""" + "".join(f"<div class='cc {'d' if q41[t]['ok'] else 'c'}'><div class='l'>{n}</div><small>{ans(t)}</small></div>" for t, n in SETS) + """</div>
<div class="note"><b>정리</b> — 표 청크(원본 표)는 그대로 두고, 그 옆에 <b>'표 문장' 청크</b>를 하나 더 만들었습니다. 표를 글로 풀 때 여러 행을 묶은 칸(그룹 합계)은 개별 값과 섞이지 않게 <b>따로 분리해 설명</b>하는 것이 핵심입니다.</div>""")


# ---------- 4. 결과 ----------
rows = [("검색: 정답이 상위 4개 안 (108문항)", lambda t: f"{M[t]['prod_rank']['@4']}"), ("검색: 1위 적중", lambda t: f"{M[t]['prod_rank']['@1']}"),
        ("검색: 20위 안 (진단용 넓게 검색)", lambda t: f"{M[t]['wide_rank']['@20']}"), ("정답 청크 몰림 점수 (nDCG@10)", lambda t: f"{M[t]['nDCG@10']:.2f}"),
        ("<b>답변 정답 (128문항)</b>", lambda t: f"<b>{ok(t)}</b>"), ("출처 쪽 맞음", lambda t: f"{src(t)}"), ("LLM에 넣는 글 양 (토큰, 중앙값)", lambda t: f"{tok(t):,.0f}"),
        ("청크 수", lambda t: f"{len(CH[t])}"), ("쪽 번호 없는 청크", lambda t: f"{nopage(t)}"), ("20위 안에 나온 표지·목차 청크 (횟수)", lambda t: f"{front(t)}")]
rt = "<table class='t mtab'><tr><th>항목</th>" + "".join(f"<th class='c'>{n}</th>" for _, n in SETS) + "</tr>" + "".join(
    f"<tr><td>{a}</td>" + "".join(f"<td class='c'>{f(t)}</td>" for t, _ in SETS) + "</tr>" for a, f in rows) + "</table>"
diff = sorted({i for t in ("C2p", "C2t") for i in G[t] if G[t][i]["ok"] != G["R1"][i]["ok"]})
dt = "".join(f"<tr><td class='c'>#{i}</td><td>{E(G['R1'][i]['question'][:46])}</td>" + "".join(f"<td class='c'>{'○' if G[t][i]['ok'] else '<span class=r>✕</span>'}</td>" for t, _ in SETS) + "</tr>" for i in diff)
s4 = sec("d", "4", "결과 — 세 청크 세트 비교", "완료", f"""{rt}
<h4>답변 결과가 R1과 달라진 문항</h4><table class="t"><tr><th class='c'>번호</th><th>질문</th>""" + "".join(f"<th class='c'>{n}</th>" for _, n in SETS) + f"""</tr>{dt}</table>
<p class="subt">LLM 답변은 같은 설정에서도 1~2문항씩 흔들리므로, ±2 안의 차이는 같은 수준으로 봅니다.</p>""")

# ---------- 4b. 오버랩 시험 ----------
GO = {t: {x["id"]: x for x in J(f"{D}/qa_graded_gemma3n_e4b_{t}.json")} for t in ("C2pW", "C2o100", "C2o200")}
o4 = lambda t: sum(1 for x in GO[t].values() if isinstance(x["retrieval_rank"], int)); o1 = lambda t: sum(1 for x in GO[t].values() if x["retrieval_rank"] == 1)
oo = lambda t: sum(1 for x in GO[t].values() if x["ok"]); os_ = lambda t: sum(1 for x in GO[t].values() if x["grade"]["source"]["v"] == "ok")
ot = lambda t: statistics.median(x.get("prompt_tokens") or 0 for x in GO[t].values())
OV = [("C2pW", "오버랩 없음 (현재)"), ("C2o100", "100자"), ("C2o200", "200자")]
orow = [("정답 쪽이 상위 4개 안 (108문항)", o4), ("정답 조각이 1위", o1), ("<b>답변 정답 (128문항)</b>", oo), ("출처 쪽 맞음", os_), ("LLM에 넣는 글 양 (토큰)", lambda t: f"{ot(t):,.0f}")]
otbl = "<table class='t'><tr><th>항목</th>" + "".join(f"<th class='c'>{n}</th>" for _, n in OV) + "</tr>" + "".join(f"<tr><td>{a}</td>" + "".join(f"<td class='c'>{f(t)}</td>" for t, _ in OV) + "</tr>" for a, f in orow) + "</table>"
s4b = sec("f", "5", "이웃 쪽 글 겹치기(오버랩) 시험 — 효과 없음", "완료", f"""<p class="lead">쪽 단위로 자르면 쪽 끝에서 문장이 잘려 다음 쪽으로 이어지는 곳이 <b>32곳</b>(85개 쪽 경계 중) 있습니다. 이를 이어 주려고 각 조각 앞뒤에 <b>이웃 쪽의 글 100자 / 200자</b>를 붙여 시험했습니다.</p>
<div class="ocr">9쪽 끝: …원자로냉각재의 온도(약 327C)보다 2 &nbsp;|&nbsp; 10쪽 시작: O°C 정도 높은 편이다.<br>→ 10쪽 조각: <span class="ok">…327C)보다2</span> + 10쪽 본문 + <span class="ok">11쪽 처음 N자…</span></div>
{otbl}
<div class="cgrid"><div class="cc c"><div class="l">오버랩할수록 나빠짐</div><small>답변 120 → 112 → 106, 정답 조각 1위 86 → 86 → 75.</small></div>
<div class="cc c"><div class="l">출처 쪽이 크게 떨어짐</div><small>70 → 57 → 49. 조각 안에 이웃 쪽 글이 섞여 LLM이 어느 쪽 내용인지 헷갈림.</small></div>
<div class="cc"><div class="l">시험 질문에는 영향이 작았음</div><small>쪽 경계에서 답이 잘리는 시험 질문이 드물어 이득은 없고 부작용만 보임.</small></div></div>
<p><b>결정: 오버랩은 하지 않음.</b> 맥락 붙이기와 달리 '실제 글'을 붙이는 방법인데도 효과가 없었습니다. 끊긴 32곳만 골라 이어 붙이는 방법은 <b>현재 진행하지 않으며</b>, 실제 사용자 질문에서 쪽 경계 때문에 틀린 사례가 확인되면 그때 시험합니다.</p>""")
# ---------- 5. 결론 ----------
REC = {"C2p": "쪽 단위", "C2t": "제목 단위"}[best]
s5 = sec("e", "6", "결론과 다음 단계", "남은 과제", f"""<div class="cgrid"><div class="cc d"><div class="l">채택 제안: {REC}</div><small>검색 @4 {M[best]['prod_rank']['@4']} (R1 {M['R1']['prod_rank']['@4']}), 답변 {ok(best)}/128 (R1 {ok('R1')}). 기획서 기준 '검색 @4가 같거나 높음(±1)'과 '목차가 상위 20위에서 사라짐'을 함께 봄.</small></div>
<div class="cc"><div class="l">공통으로 해결</div><small>쪽 번호 없는 청크 0, 표지·목차 검색 노출 0, #41 표 합계 혼동.</small></div>
<div class="cc c"><div class="l">남은 문제</div><small>#63(본문의 전체 73개 vs 전강도 65개)은 청크로는 안 풀림 → 프롬프트 규칙에서 다룸.</small></div>
<div class="cc b"><div class="l">다음: ③ 가중치 탐색</div><small>채택한 청크로 키워드 비중 0.0~1.0, 후보 수(4+4 ~ 10+10)를 바꿔 가며 검색 지표를 비교.</small></div></div>""")

title = "Day 2 ② 청크 정비 — 쪽 단위 vs 제목 단위"
side = [("a", "1", "적용한 방법"), ("b", "2", "쪽 단위 vs 제목 단위"), ("c", "3", "표 문장 (#41)"), ("d", "4", "결과 비교"), ("f", "5", "오버랩 시험"), ("e", "6", "결론")]
two = lambda a, b: f"<div class='kv2'><small>쪽</small> {a}</div><div class='kv2'><small>제목</small> {b}</div>"
kpis = kp([("검색 @4 (108문항)", two(M['C2p']['prod_rank']['@4'], M['C2t']['prod_rank']['@4']), f"R1 {M['R1']['prod_rank']['@4']}"),
           ("답변 정답 (128문항)", two(ok('C2p'), ok('C2t')), f"R1 {ok('R1')}"), ("출처 쪽 맞음", two(src('C2p'), src('C2t')), f"R1 {src('R1')}"),
           ("쪽 번호 없는 청크", "<div class='kv2'>0</div>", f"R1 {nopage('R1')}개"), ("#41 표 합계 혼동", "<div class='kv2'>해결</div>", "C1형 32개")])
nav = "".join(f"<a href='#{a}'><b>{b}</b> {E(c)}</a>" for a, b, c in side)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title>
<style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d2a")}<div class="wrap"><nav><div class="logo">{E(title)}</div>{nav}</nav>
<main id="top"><h1>{E(title)}</h1><p class="subt">R1 검수본 기반 · 128문항 · 1~20위 진단 + 자동 채점 · 2026-12-01</p>{kpis}{s1}{s2}{s3}{s4}{s4b}{s5}
<p class="subt">모든 시험은 127.0.0.1 밖으로 나가는 연결을 막은 상태(offline_guard)에서 실행했습니다.</p></main></div></body></html>"""
OUT = "단계5_청크정비.html"
open(f"{R}/{OUT}", "w", encoding="utf-8").write(h); os.makedirs(VAULT, exist_ok=True); shutil.copy(f"{R}/{OUT}", VAULT)
print("saved", OUT, round(len(h) / 1e3), "KB", "| best", best)
