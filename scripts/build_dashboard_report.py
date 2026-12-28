"""Stage page 단계18: 관리자 검증 대시보드 소개 (screenshots data/hansu/engine/admin_*.png). Usage: python -X utf8 scripts/build_dashboard_report.py"""
import base64, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; D = r"C:\lyn\dify-lab\data\hansu\engine"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
img = lambda f: f"<img src='data:image/png;base64,{base64.b64encode(open(os.path.join(D, f), 'rb').read()).decode()}' style='width:100%;border:1px solid #cbd5e1'>"
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
secs = [("m", "방법", "기록하는 것", table(["단계", "기록"], [["질문", "입력, 멀티턴으로 바뀐 질문, 검색용 확장 질문, 대화 번호·턴"], ["검색", "후보 20개의 쪽·리랭커 점수·벡터 순위·키워드 순위"],
          ["답변 모델 입력", "모델에 준 조각 4개 전체 내용, 모델·프롬프트 파일, 입력·출력 토큰"], ["답", "LLM 원래 답 → 그림 처리 → 출처 쪽 고침 → 그림 출처 고침 (바뀐 단계만)"],
          ["시간", "질문 바꾸기·검색·LLM·후처리 단계별 초"], ["사람", "👍/👎, 근거 맞음/틀림, 관리자 검토(문제없음·문제·시험 질문으로)와 메모"]])
          + "<p>대화 한 번이 한 줄로 <code>data/hansu/feedback/turns.jsonl</code>에 쌓이고 이 PC 밖으로 나가지 않습니다. LangSmith는 기본이 클라우드 서비스라 쓰지 않았고, 같은 수준의 단계별 기록을 엔진에 직접 넣었습니다. 주소: <code>http://127.0.0.1:8100/admin</code> (대화 화면 상단 '검증 대시보드 ↗')</p>"),
        ("w", "1", "자동 경고", table(["경고", "조건", "의미"], [["오류", "답을 만들다 실패", "바로 고칠 것"], ["근거 없는 숫자", "답의 숫자가 검색된 조각에 없음", "지어낸 값일 수 있음"],
          ["물은 항목이 답에 없음", "질문의 항목어(용량·재질·직경 …)가 답에 없음", "다른 것을 답했을 수 있음. 128문항에서 오답 26번을 잡고 맞는 답 3개에 잘못 붙음"],
          ["근거 쪽 없음", "답했는데 근거 쪽이 없음", ""], ["검색 점수 낮음", "1위 조각의 리랭커 점수 0.2 미만", "검색이 엉뚱했을 수 있음"], ["느림", "20초 초과", ""],
          ["되물음 반복", "같은 대화에서 되물음 두 번 연속", "사용자가 막힘"], ["거절 / 질문 바꿈", "찾을 수 없습니다 / 멀티턴 재작성", "맞게 했는지 확인"], ["사용자 👎·근거 틀림", "피드백", ""]])
          + "<p>경고는 틀렸다는 판정이 아니라 사람이 먼저 볼 턴을 고르는 표시입니다. 숫자 없이 엉뚱한 설명을 하는 오답(예: 정격 용량 질문에 최소유량 설명)은 '근거 없는 숫자'로는 못 잡아 '물은 항목이 답에 없음'을 더했습니다.</p>"),
        ("s", "2", "화면", "<p><b>목록</b>: 경고 종류로 거르고, 확인 안 한 경고부터 봅니다.</p>" + img("admin_list.png") + "<p><b>한 턴의 전체 흐름</b>: 질문 → 검색 후보 → 모델에 준 조각 → 답이 만들어진 과정 → 단계별 시간.</p>" + img("admin_trace.png")),
        ("f", "3", "함께 고친 것", "<p>단계별 시간 기록으로 '서버를 켠 직후 첫 질문 31.9초'의 원인이 LLM 모델 올리기(21.7초)와 형태소 분석기·줄 위치 자료 읽기(약 10초)임을 확인했습니다. 서버를 켤 때 질문 하나를 미리 돌리는 예열을 넣어 첫 질문이 2.1초가 됐습니다.</p>")]
nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 4 — 검증 대시보드</title><style>{CSS}</style></head><body>{SN.topbar("d4d")}<div class="wrap"><nav><div class="logo">검증 대시보드</div>{nav}</nav>
<main id="top"><h1>Day 4 — 관리자 검증 대시보드</h1><p class="subt">사용자 대화를 단계별로 기록하고, 문제가 될 만한 턴에 자동 경고를 붙여 개발자가 먼저 보게 합니다.</p>{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
open(f"{R}/단계18_검증대시보드.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계18_검증대시보드.html", VAULT)
print("dify outside images:", len(re.findall("dify", re.sub(r"data:image/[^']+", "", h), re.I)))
