"""Stage page 단계14: Day 3 최종 검수 (hand-written summary of 단계10~13). Usage: python -X utf8 scripts/build_final_report.py"""
import os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
secs = [
 ("a", "1", "결과 종합", table(["항목", "결과", "판단"], [
   ["기준 점수 (Jev 없음, 128문항, 엄격 채점)", "110/128 (모호 10문항 제외 110/118), 중앙값 2.8초", "기준으로 확정"],
   ["Jev식 판정 계층 (gemma3n 판정)", "111/128, 중앙값 12.4초 (약 4.4배), 판정이 오답을 거의 못 잡음", "기본은 끔, 화면에서 선택"],
   ["LTR 순위 모델 (XGBoost, 233문항 교차검증)", "상위 4개 안에 정답: 기준선 0.963 / 사람 정답 학습 0.954 / 자동 판정 학습 0.926", "도입하지 않음"]])),
 ("b", "2", "왜 효과가 작았나", "<p>1권은 106쪽, 조각 약 164개라 검색 후보 80개 안에 정답이 항상 들어 있고(233문항 전부) 현재 엔진이 이미 96% 수준입니다. 고칠 오류가 적어 개선이 잡음에 묻혔을 가능성이 있습니다. 이는 측정한 사실이 아니라 결과에서 추론한 것입니다. 또 이번 판정은 진짜 Jev(확률을 내는 전용 모델)가 아니라 gemma3n 참/거짓 판정이어서 진짜 Jev의 효과는 알 수 없습니다.</p>"),
 ("c", "3", "재시험 조건", "<p>문서가 여러 권이 되고 질문이 300개 이상 쌓이면 같은 방법으로 다시 잽니다(<code>ltr_collect.py</code>, <code>ltr_train.py</code>, <code>engine_qa_run.py --jev</code>). 그 전까지는 Jev식 판정과 LTR을 도입하지 않습니다.</p>"),
 ("d", "4", "남은 약점과 Day 4 보류 항목", table(["항목", "내용", "예상"], [
   ["대상이 빠진 질문 되묻기", "모호 질문 0/10, 가장 큰 점수 손실", "1일"], ["설명 답 항목 빠뜨림", "기능이 여러 개인데 하나만 답함 (id 1109 유형)", "0.5일"],
   ["그림 대화형 안내", "없는 그림 요청 시 있는 그림 안내", "0.5일"], ["멀티턴", "'외경은?' 같은 후속 질문", "0.5~1일"]]) + "<p>틀린 답(63·77번 등)은 답을 쓰는 모델의 한계로, 판정 계층으로도 줄지 않았습니다.</p>")]
nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Day 3 — 최종 검수</title><style>{CSS}</style></head><body>{SN.topbar("d3d")}<div class="wrap"><nav><div class="logo">최종 검수</div>{nav}</nav>
<main id="top"><h1>Day 3 — 최종 검수</h1><p class="subt">1권(원자력계통기초 I) 오프라인 RAG: 기준 점수, Jev식 판정, LTR 결과를 합친 결론.</p>{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
open(f"{R}/단계14_최종검수.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계14_최종검수.html", VAULT); print("dify:", len(re.findall("dify", h, re.I)))
