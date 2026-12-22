"""Stage page 단계22: 교재에 없는 말로 묻는 질문 거절(coverage.py). Usage: python -X utf8 scripts/build_notindoc_report.py"""
import os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
secs = [("m", "방법", "적용 방법", "<p>질문이 묻는 말(질문어 '몇·얼마·뭐·어디' 바로 앞의 명사와 바로 뒤의 단위)이 <b>교재 전체에 한 번도 나오지 않으면</b> 답변 모델에 넘기지 않고 '문서에서 찾을 수 없습니다'로 답합니다. LLM을 쓰지 않는 규칙이라 답변 모델을 바꿔도 그대로 동작합니다.</p>"
         + table(["시도", "결과"], [["① 검색된 4조각에 그 말이 없으면 거절", "답 없는 질문 12개를 모두 걸렀지만 답 있는 질문 13개도 막음 ('이유·종류·방식' 같은 질문 틀 말, '인치'↔inch, 표에 '밀도'라는 말 없이 값만 있는 경우)"],
                                   ["② 교재 전체에 없을 때만 + 질문 틀 말 제외 + 단위 같은 뜻 표기", "답 없는 질문 15개 중 9개 거름, 잘못 막은 것 2개('평상시', 일상어 '고리')"],
                                   ["③ 시점 말 제외 + 일상어 사전에 걸린 질문은 검사 안 함 (적용)", "잘못 막은 것 0개"]])),
        ("r", "1", "결과", table(["시험", "전", "후"], [["128문항", "120", "120 (바뀐 문항 없음)"], ["멀티턴 시나리오", "24/25", "24/25"], ["확인용 1차", "33/35", "33/35"], ["확인용 2차", "25/35", "<b>27/35</b> (N01 '모터 전압 몇 kV' → 거절, A01 '체적은 몇 m³' → 되물음: m³ 단위 수정)"]])),
        ("w", "2", "덧붙임: 일상어 질문 — LLM이 질문을 교재 용어로 바꿔 함께 검색", "<p>검색 점수가 낮은 것과 오답은 잘 겹치지 않았습니다(정답 쪽을 못 찾은 12개 중 리랭커 점수 0.2 미만은 4개). LLM(gemma3n)이 질문을 교재 용어로 바꿔 원래 질문과 함께 검색해 보았습니다(검색만, 정답 쪽 4위 안).</p>" + table(["방식", "128문항", "확인용 1차", "확인용 2차"], [["원래", "85/89", "22/23", "15/22"], ["점수 0.3 미만일 때만 바꿔 함께 검색", "85/89", "22/23", "15/22"], ["항상 바꿔 함께 검색", "85/89", "18/23", "15/22"]]) + "<p>효과 없음. 작은 모델이 바꾼 질문이 엉뚱했습니다(예: RCP → '원심력 증폭기', 복수기 → '핵분열 연쇄 반응 제어 장치', 뚜껑의 고리 → '격납건물 콘크리트 구조물의 밸브 밀봉 장치'). 맞힌 것과 틀린 것이 상쇄되어 적용하지 않았습니다. 큰 모델로 바꾸면 scripts/rewrite_search_eval.py로 다시 잽니다.</p>"),
        ("l", "3", "한계", "<p>'펌프 정격 <b>용량</b>', '건설 <b>비용</b>'처럼 교재 다른 곳에 나오는 말로 물으면 이 규칙으로 못 거릅니다(128문항 26번이 그대로 틀림). 이런 경우는 답변 모델이 판단해야 하며, 큰 모델에서 좋아질 부분입니다. 규칙을 지금까지의 답 없는 질문을 보며 만들었으므로 실제 효과는 새 질문에서 다시 봐야 합니다. 검증 대시보드에는 어떤 말이 교재에 없어서 거절했는지 남습니다.</p>")]
nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
kp = [("답 없는 질문 거름", "9/15", "LLM 없이"), ("잘못 막은 질문", "0", "128 + 확인용 70"), ("확인용 2차", "25 → 27", "/35"), ("128문항", "120 → 120", "유지")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 4 — 답 없는 질문</title><style>{CSS}</style></head><body>{SN.topbar("d4h")}<div class="wrap"><nav><div class="logo">답 없는 질문</div>{nav}</nav>
<main id="top"><h1>Day 4 — 교재에 없는 것을 묻는 질문 거절</h1><p class="subt">답이 없는데 비슷한 내용으로 답하는 것(가장 위험한 오답)을 모델과 상관없는 규칙으로 줄였습니다.</p>{k}{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
open(f"{R}/단계22_답없는질문.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계22_답없는질문.html", VAULT)
print("dify:", len(re.findall("dify", h, re.I)))
