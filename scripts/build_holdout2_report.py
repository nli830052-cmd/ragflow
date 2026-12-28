"""Stage page 단계21: 확인용 2차(처음 보는 35문항)로 일상어 사전 효과 측정 + 1차 오답 유형 수정(되묻기 항목어·물음 이어받음·단위 짝) 효과. Usage: python -X utf8 scripts/build_holdout2_report.py"""
import html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; D = r"C:\lyn\dify-lab\data\hansu"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; E = html.escape
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
L = lambda f: {x["id"]: x for x in json.load(open(f"{D}/{f}", encoding="utf-8"))}
v1 = {t: L(f"holdout/result_{t}.json") for t in ("F2", "F3", "F4")}; v2 = {t: L(f"holdout/result_v2_{t}.json") for t in ("F2", "F3", "F4")}
for t in v1: v1[t]["H10"]["ok"] = v1[t]["H10"]["ok"] if t == "F4" else False          # F2/F3: m3 unit error (단계19); F4: unit fix
TY = {"paraphrase": "일상어", "unit": "단위", "ambiguous": "모호", "multiturn": "멀티턴", "unanswerable": "답 없음", "body": "본문", "table": "표", "short": "짧은 질문"}
def cnt(S, ty=None): return f"{sum(x['ok'] for x in S.values() if ty is None or x['type'] == ty)}/{sum(1 for x in S.values() if ty is None or x['type'] == ty)}"
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
r2 = [[TY[t], cnt(v2["F2"], t), cnt(v2["F3"], t), cnt(v2["F4"], t)] for t in ("paraphrase", "unit", "ambiguous", "multiturn", "unanswerable")] + [["<b>전체</b>", cnt(v2["F2"]), cnt(v2["F3"]), f"<b>{cnt(v2['F4'])}</b>"]]
r1 = [[TY[t], cnt(v1["F3"], t), cnt(v1["F4"], t)] for t in ("paraphrase", "table", "ambiguous", "multiturn")] + [["<b>전체</b>", cnt(v1["F3"]), cnt(v1["F4"])]]
ch = [[i, TY[x["type"]], E(x["question"]), "X → O" if x["ok"] else "O → X", E(x["answer"].replace("\n", " ")[:100])] for i, x in v2["F4"].items() if x["ok"] != v2["F3"][i]["ok"]]
left = [[i, TY[x["type"]], E(x["question"]), E(x["answer"].replace("\n", " ")[:90])] for i, x in v2["F4"].items() if not x["ok"] and x["type"] != "paraphrase"]
secs = [("m", "방법", "시험 방법", "<p>확인용 2차 35문항(일상어 17·단위 5·모호 4·멀티턴 6·답 없음 3)을 새로 만들었습니다. <b>일상어 질문은 이 PC의 LLM이 교재 문장만 보고 썼고</b>(사전 규칙을 아는 사람이 쓰면 규칙에 맞춰 쓰게 되므로), 답이 하나로 정해지는 것만 원문과 대조해 골랐습니다. 나머지는 교재 표·본문에서 기존 질문과 겹치지 않게 썼습니다.</p>"
         "<p>① 사전 없음(F2) ↔ 사전 있음(F3)으로 일상어 사전 효과를 재고, ② 1차 확인용에서 틀린 유형을 고친 뒤(F4) 다시 쟀습니다. 고칠 때는 1차 오답만 봤습니다. 단, 2차 오답 목록을 ①에서 한 번 봤으므로 완전히 처음 보는 측정은 아닙니다.</p>"),
        ("a", "1", "일상어 사전 효과 (처음 보는 질문)", f"<p>일상어 {cnt(v2['F2'], 'paraphrase')} → {cnt(v2['F3'], 'paraphrase')}. 17개 중 사전 규칙에 걸린 질문은 4개였고 모두 사전 없이도 맞던 질문입니다. 사람들의 표현('뜨거운 물질이 너무 눌리는 것', '원자로에서 나오는 힘의 양')이 너무 다양해 단어 조합 사전으로는 거의 잡히지 않습니다. 사전은 해가 없어 유지하고, 다음 수단으로 <b>검색 점수가 낮을 때만 LLM이 질문을 교재 용어로 바꿔 다시 검색</b>하는 방법을 시험합니다.</p>"),
        ("b", "2", "고친 것", table(["유형", "방법", "예"], [["되묻기", "교재 표의 항목 이름(출력·열출력·체적·운전압·설계압)과 앞꾸밈말(설계·정격·운전·이론·개당 …)을 항목어로 추가", "'출력은 얼마야?', '설계온도 알려줘' → 되물음"],
          ["멀티턴", "대상만 말한 후속 질문은 앞 질문의 물음을 이어받음 (물음 이어받음). 질문이 아닌 말('고마워')에 대상을 붙이던 버그 수정", "'연료집합체는 몇 개야?' → '제어봉집합체는?' = '제어봉집합체는 몇 개야?'"],
          ["단위", "표의 값-단위 짝(ft³ / m³ | 10,008 / 283.4)을 읽어, 답이 짝을 바꿔 쓰면 맞는 값으로 고침. LLM 없음", "'10,008 m³' → '283.4 m³'"]])),
        ("r", "3", "결과", "<p><b>확인용 2차 (처음 보는 세트)</b></p>" + table(["유형", "사전 없음", "사전 있음", "+ 유형 수정"], r2) + "<p>바뀐 문항</p>" + table(["번호", "유형", "질문", "변화", "답"], ch)
         + "<p><b>확인용 1차 (고칠 때 본 세트, 참고)</b></p>" + table(["유형", "수정 전", "수정 후"], r1) + "<p>128문항 120 → 120, 멀티턴 시나리오 24/25 → 24/25 (떨어진 것 없음).</p>"),
        ("l", "4", "남은 문제", table(["번호", "유형", "질문", "답"], left) + "<p>A01 '체적은 몇 m³야?': 'm³'가 단위로 인식되지 않아 되묻지 않음(단위 목록에 ²·³ 붙은 단위가 빠짐) → 이 세트를 보고 찾은 것이라 고치되 이 세트 점수에는 넣지 않습니다. M05 '증기 체적은?': '증기'를 대상으로 봐서 가압기를 이어받지 못함. 일상어 7개: 검색이 교재 용어로 연결하지 못함(다음 단계).</p>")]
nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
kp = [("확인용 2차", f"{cnt(v2['F2'])} → {cnt(v2['F4'])}", "처음 보는 35문항"), ("일상어 사전", f"{cnt(v2['F2'], 'paraphrase')} → {cnt(v2['F3'], 'paraphrase')}", "효과 거의 없음"), ("단위·멀티턴", f"{cnt(v2['F3'], 'unit')}→{cnt(v2['F4'], 'unit')} · {cnt(v2['F3'], 'multiturn')}→{cnt(v2['F4'], 'multiturn')}", "유형 수정 효과"), ("128문항", "120 → 120", "유지")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 4 — 확인용 2차</title><style>{CSS}</style></head><body>{SN.topbar("d4g")}<div class="wrap"><nav><div class="logo">확인용 2차</div>{nav}</nav>
<main id="top"><h1>Day 4 — 확인용 2차: 일상어 사전 효과와 유형 수정</h1><p class="subt">처음 보는 질문으로 일상어 사전과 되묻기·멀티턴·단위 수정의 효과를 쟀습니다.</p>{k}{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
open(f"{R}/단계21_확인용2차.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계21_확인용2차.html", VAULT)
print(cnt(v2["F2"]), cnt(v2["F3"]), cnt(v2["F4"]), "v1", cnt(v1["F3"]), cnt(v1["F4"]), "dify:", len(re.findall("dify", h, re.I)))
