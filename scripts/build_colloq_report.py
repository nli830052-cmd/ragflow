"""Stage page 단계20: 일상어 사전 (F2 -> F3). Usage: python -X utf8 scripts/build_colloq_report.py"""
import html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; D = r"C:\lyn\dify-lab\data\hansu"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; E = html.escape
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
DI = json.load(open(f"{D}/colloq/dict.json", encoding="utf-8"))["entries"]
H2 = {x["id"]: x for x in json.load(open(f"{D}/holdout/result_F2.json", encoding="utf-8"))}; H3 = {x["id"]: x for x in json.load(open(f"{D}/holdout/result_F3.json", encoding="utf-8"))}
for H in (H2, H3): H["H10"]["ok"] = False                       # m3 unit error, see 단계19
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
para = [[i, E(H3[i]["question"]), "O" if H2[i]["ok"] else "X", "O" if H3[i]["ok"] else "X", E(H3[i]["answer"].replace("\n", " ")[:110])] for i in H3 if H3[i]["type"] == "paraphrase"]
ok2, ok3 = sum(x["ok"] for x in H2.values()), sum(x["ok"] for x in H3.values())
secs = [("m", "방법", "적용 방법", "<p>교재에 2번 이상 나오는 계통·기기 용어 85개를 뽑고, 이 PC의 LLM이 원문 문장만 보고 일상 표현 후보 255개를 냈습니다. 후보는 참고만 하고, 원문 근거가 있는 좁은 표현만 골라 <b>용어 43개 · 단어 조합 규칙 66개</b>로 사전을 만들었습니다(예: 오-링 후보 '고무 링'은 원문이 은도금 인코넬이라 뺌, '물 저장 탱크'처럼 넓은 말은 뺌). 질문이 규칙에 맞으면 교재 용어를 검색 질문 뒤에 <b>덧붙입니다</b>(원래 질문은 그대로).</p>"
         + table(["일상 표현(규칙 예)", "덧붙는 교재 용어", "원문 근거"], [[E(e["patterns"][0]), E(e["term"]), E(e["evidence"])] for e in DI[:12]]) + f"<p>전체 {len(DI)}개: <code>data/hansu/colloq/dict.json</code> (만든 이유: make_dict.py). 끄기: 환경변수 RAG_COLLOQ=0.</p>"),
        ("r", "1", "결과", table(["시험", "사전 없음(F2)", "사전 있음(F3)"], [["128문항", "121/128", "120/128 (84번만 바뀜: 그림 두 개 중 선택, 원래 흔들리던 문항)"], ["확인용 35 (참고)", f"{ok2}/35", f"{ok3}/35"], ["그중 다른 표현", "2/5", "4/5"]])
         + table(["번호", "질문", "F2", "F3", "F3 답"], para)),
        ("d", "2", "해석", "<p>① 128문항 점수는 유지됐습니다(1문항 차이는 반복 실행 잡음 범위). ② 일상어 질문은 2/5 → 4/5로, '54개의 오-링'처럼 지어내던 답이 '2개의 오-링'으로 바뀌었습니다. ③ 남은 H20은 검색은 맞는 쪽 근처로 갔지만 '안전주입계통'이라고 답해 정답 키(비상노심냉각계통)와 다릅니다. 교재상 안전주입계통은 비상노심냉각계통의 한 부분이라 반만 맞은 답입니다. ④ <b>이 확인용 질문의 오답을 본 뒤 사전을 만들었으므로 35문항 점수는 부풀려진 값</b>입니다. 실제 효과는 새 확인용 질문으로 다시 재야 합니다. ⑤ 사전에 없는 표현은 못 잡으므로, 검증 대시보드의 '검색 점수 낮음' 질문을 모아 사전을 늘립니다.</p>")]
nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
kp = [("128문항", "121 → 120", "유지 (잡음 범위)"), ("다른 표현", "2/5 → 4/5", "참고값 (누수)"), ("확인용 35", f"{ok2} → {ok3}", "참고값"), ("사전", f"{len(DI)}개 용어", "규칙 66개")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 4 — 일상어 사전</title><style>{CSS}</style></head><body>{SN.topbar("d4f")}<div class="wrap"><nav><div class="logo">일상어 사전</div>{nav}</nav>
<main id="top"><h1>Day 4 — 일상어 사전 (쉬운 말 → 교재 용어)</h1><p class="subt">교재 용어를 모르는 사용자가 평소 말로 물어도 맞는 쪽을 찾도록, 검색 질문에 교재 용어를 덧붙입니다.</p>{k}{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
open(f"{R}/단계20_일상어사전.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계20_일상어사전.html", VAULT)
print("ok", ok2, ok3, "dify:", len(re.findall("dify", h, re.I)))
