"""Stage page 단계14: Day 4 — 대상 빠진 질문 되묻기 (hand-written summary of 단계10~13). Usage: python -X utf8 scripts/build_clarify_report.py"""
import os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
secs = [("m", "방법", "적용 방법", "<p>질문에 <b>속성만 있고 그 속성의 주인(기기·부품·계통 이름)이 없으면</b> 검색·답변을 하지 않고 되묻습니다. 한국어 형태소 분석(Kiwi)으로 명사를 뽑아 길이·직경·무게·재질·개수·압력·온도 같은 속성어를 뺀 뒤 남는 명사가 없으면 되묻는 규칙이며, LLM은 부르지 않습니다(코드: <code>rag_engine/clarify.py</code>). 되물음 문구: '어떤 대상에 대한 질문인가요? … 대상(예: 연료펠렛, 피복관, 원자로용기, 제어봉)을 함께 알려 주세요.'</p>"),
        ("r", "1", "결과", table(["항목", "적용 전", "적용 후"], [["전체 정답 (128)", "110", "<b>121</b>"], ["모호 질문 (10)", "0", "<b>10</b>"], ["본문·표", "61·23 (64·25)", "61·23 (변화 없음)"], ["답 없음", "9/10", "9/10"], ["응답 시간 중앙값", "2.8초", "2.8초"]]) + "<p>달라진 문항은 모호 질문 10개와 84번(그림 질문, 같은 설정에서도 LLM 답이 달라지는 문항)입니다. 되묻기 때문에 나빠진 문항은 없습니다.</p>"),
        ("c", "2", "오탐 확인", "<p>질문 253개(사람 128 + 생성 125) 전체에 규칙을 적용해 되묻기가 걸린 것은 모호 질문 10개뿐이었습니다. 다만 이 10개는 규칙을 만들 때 본 질문이므로, 새 질문에서 오탐(대상이 있는데 되묻는 경우)이 없는지는 사용하며 계속 확인해야 합니다. 또 '외경은 몇 cm야?'처럼 앞 대화에 대상이 있는 후속 질문도 지금은 되묻습니다. 멀티턴을 넣으면 달라집니다.</p>")]
nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Day 4 — 대상 빠진 질문 되묻기</title><style>{CSS}</style></head><body>{SN.topbar("d4a")}<div class="wrap"><nav><div class="logo">되묻기</div>{nav}</nav>
<main id="top"><h1>Day 4 — 대상 빠진 질문 되묻기</h1><p class="subt">모호한 질문(대상 없이 속성만 묻는 질문)에 답을 고르지 않고 되묻도록 했습니다.</p>{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
open(f"{R}/단계15_되묻기.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계15_되묻기.html", VAULT); print("dify:", len(re.findall("dify", h, re.I)))
