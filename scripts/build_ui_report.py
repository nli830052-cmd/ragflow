"""Stage page Day 2 ⑤ 기본 UI (shared top menu). Output report/단계8_기본UI.html (+ Obsidian vault copy)."""
import html, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; E = html.escape
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계7_맥락붙이기.html", encoding="utf-8").read(), re.S).group(1)
sec = lambda i, b, t, st, inner: f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{E(t)}</h2><span class="st {"ok" if st == "완료" else "mid"}">{st}</span></div>{inner}</section>'
steps = lambda it: '<div class="steps">' + "".join(f'<div class="step"><div class="sn">{i}</div><div><div class="stt">{E(a)}<span class="tool">{E(b)}</span></div><div class="sd">{c}</div></div></div>' for i, (a, b, c) in enumerate(it, 1)) + "</div>"
kp = lambda it: '<div class="kgrid">' + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'>{b}</div><div class='ks'>{c}</div></div>" for a, b, c in it) + "</div>"
tr = lambda rows, head: "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
s1 = sec("a", "1", "화면 구성", "완료", f"""<p class="lead">엔진 API가 브라우저 화면까지 함께 보여 줍니다. <b>주소: <code>http://127.0.0.1:8100/</code></b> — 별도 설치가 없고, 인터넷 연결 없이 이 PC 안에서만 동작합니다.</p>
{tr([("대화", "질문을 입력하면 답변과 '참고한 쪽'이 나옵니다. 쪽 번호를 누르면 화면이 나뉘어 <b>왼쪽은 대화, 오른쪽은 원본 스캔 쪽</b>이 보입니다(앞뒤 쪽 넘기기, 확대·축소, 가운데 경계선으로 폭 조절, Esc로 닫기). 그림 질문이면 그림이 답변 안에 나오고, 누르면 크게 보입니다. 예시 질문 버튼 5개.", "일반 사용자"),
         ("피드백 버튼", "답변마다 👍 도움이 됨 / 👎 아쉬움, 근거 맞음 / 근거 틀림. 누르면 이 PC의 파일(feedback.jsonl)에 바로 저장됩니다.", "일반 사용자"),
         ("관리자: 검색 1~20위", "질문 하나의 검색 결과를 순위대로 표시: 쪽, 리랭커 점수 막대, 벡터 순위, 키워드 순위, 청크 앞부분. <b>파란 선 위 4개가 LLM에 전달</b>되고, 줄을 누르면 해당 쪽 원본이 열립니다. ④ 진단 화면을 실제 질문에 쓸 수 있게 한 것입니다.", "관리자·개발자"),
         ("피드백 기록", "쌓인 👍/👎·근거 평가를 최신순으로 표시(답변 하나에 한 줄). 틀린 사례는 다음 개선 시험의 질문으로 씁니다.", "관리자·개발자"),
         ("상태 표시줄", "Qdrant·임베딩·리랭커·LLM 연결 상태와 모델 이름. 하나라도 끊기면 빨간색으로 알려 줍니다.", "모두")], ["화면", "기능", "누가 쓰나"])}""")
s2 = sec("b", "2", "만든 방법", "완료", steps([("화면", "rag_engine/ui/index.html", "파일 하나(HTML+JS). 외부 라이브러리·글꼴·CDN을 쓰지 않아 오프라인에서 그대로 동작. 라이트/다크 자동"),
    ("API 추가", "rag_engine/api.py", "GET / (화면), POST /feedback, GET /feedback, /page_img/pNNN.jpg(원본 쪽), /figs/pNNN_N.png(그림). 기존 /search, /ask 유지"),
    ("원본 쪽 이미지", "data/hansu/page_img", "교재 PDF 106쪽을 이 PC에서 JPEG로 변환(110dpi, 8MB). 쪽 번호는 청크의 [문서 N쪽]과 같음"),
    ("그림 주소", "/figs", "답변 속 그림 주소(옛 이미지 서버 8099번)를 화면에서 /figs로 바꿔 보여 줌 → 별도 이미지 서버 불필요"),
    ("안전", "답변 글 escape", "답변은 HTML로 해석하지 않고, 우리 그림 파일 주소만 이미지로 변환")]))
s3 = sec("c", "3", "동작 확인", "완료", tr([("건강 확인", "Qdrant·임베딩·리랭커·LLM 모두 ok, 컬렉션 hansu_C2p"), ("질문 'C1형 연료집합체는 몇 개 장전돼?'", "답 <b>32개</b>, 출처 표2-9 93쪽 · 전체 2.9초 · 참고한 쪽 93·91·95 → 93쪽 원본(표2-9) 열림"),
    ("질문 '원자로냉각재펌프 그림 보여줘'", "그림 1-6(18쪽)이 답변 안에 표시됨"), ("질문 'RCP 몇 단이야?'", "'단단(Single-Stage)형', 47쪽"), ("피드백", "👍 + 근거 맞음 저장, 기록 탭에 표시"),
    ("관리자 1~20위", "'전강도 제어봉 집합체는 몇 개야?' → 후보 20개, 파란 선 위 4개 표시 (정답 85쪽은 6위: #63 오답의 원인이 화면에서 바로 보임)")], ["확인한 것", "결과"]) + "<p class='subt'>첫 질문은 모델을 올리는 시간이 포함되어 약 30초 걸리고, 이후는 보통 2~5초입니다.</p>")
s3b = sec("e", "5", "근거 위치 표시 (노란 형광펜)", "완료", f"""<p class="lead">답변 아래 <b>쪽 번호(✦ 표시)</b>를 누르면, 오른쪽에 열리는 원본 스캔 쪽에서 <b>답의 근거로 보이는 줄이 노랗게 칠해져</b> 열립니다. 사용자가 "이 답이 교재 어디에 있나"를 바로 확인할 수 있습니다.</p>
{steps([("줄 위치 확보", "기존 OCR 결과(줄마다 좌표)", "앞서 글자를 읽을 때 저장해 둔 106쪽 2,850줄의 네모 좌표를 꺼내 사용. 다시 OCR하지 않음"),
        ("근거 쪽 고르기", "답변이 말한 쪽 ∩ LLM에 준 쪽", "답변의 '출처: 문서 N쪽'. 없으면 1위 조각의 쪽"),
        ("근거 줄 찾기", "글자 2개 묶음(bigram) 겹침", "스캔 글자는 띄어쓰기·오타가 많아 낱말 비교 대신 글자 묶음으로 비교. 답에 나온 묶음은 2배 가중, 흔한 묶음은 약하게(IDF). 최고 줄 + 앞뒤 줄 + 다음 후보 2줄"),
        ("표는 행 단위", "'C1', '32' 같은 짧은 칸을 그대로 맞춤", "답·질문의 짧은 값과 같은 칸이 같은 높이에 2개 이상이면 그 행 전체를 칠함"),
        ("확신이 낮으면 표시 안 함", "점수 문턱", "엉뚱한 곳을 칠하는 것보다 쪽만 보여 주는 편이 안전")])}
<p class="subt">2026-12-04 수정: 답이 표를 인용하면 표의 해당 행만 칠하도록 고쳤습니다. 이어서 좌표 목록에 빠져 있던 본문 128줄을 채웠습니다. 정답 쪽을 인용한 65문항 중 49 → 61 (자세한 내용은 ⑥ 검증). 그 뒤 쪽의 첫 줄·마지막 줄을 채우고, 답의 핵심어가 인용한 쪽에 없으면 그 말이 있는 쪽도 근거 쪽에 올리도록 했습니다(정답 쪽 포함 65 → 77 / 89, 정답 문구 표시 73). 아래 76%는 고치기 전 수치입니다.</p>
<p class="subt">2026-12-04 추가 수정: 근거 쪽은 원문 대조 점수 순으로 최대 2개만 보여 주고, 모델이 적은 출처 번호가 틀리면 바로잡습니다(아래 설명보다 우선). 맨 앞 쪽이 정답인 문항 65 → 74 / 89.</p>
<p class="subt">2026-12-04: 줄 위치를 106쪽 전체 다시 읽기(150·200·300dpi)로 새로 만들었습니다. 위치 없는 본문 줄 53 → 6.</p>
<h4>근거 쪽만 앞에, 나머지는 접어 둠</h4>
<p>검색은 상위 4개 조각을 항상 LLM에 전달합니다. 답 아래에는 <b>근거 쪽</b>(답이 "출처: 문서 N쪽"으로 인용한 쪽)만 보여 주고, 인용하지 않은 쪽은 <b>"검색에서 함께 가져온 쪽 N개"</b>로 접어 둡니다(답이 틀렸을 때 LLM이 무엇을 읽었는지 확인하는 용도). 이 쪽들에는 줄 표시를 하지 않습니다. 글자 겹침만으로 고른 줄은 관련이 없는 경우가 많았기 때문입니다.</p>
<p class="subt">화면의 '쪽'은 PDF 쪽 번호입니다. 교재 아래쪽에 인쇄된 번호(예: PDF 51쪽 = 인쇄 -44-)와는 다릅니다.</p>
<h4>정확도 확인 — 시험 질문으로</h4>
<p>정답 쪽과 근거 문구가 적힌 시험 질문 89개로, 저장된 엔진 답변에 형광펜 기능만 돌려 확인했습니다 (LLM 재실행 없음). '칠한 줄 안에 정답 문구가 들어 있나'를 봤습니다.</p>
<table class="t"><tr><th>기준</th><th class='c'>결과</th></tr>
<tr><td>답변이 정답 쪽을 근거로 말한 질문 (89개 중)</td><td class='c'>65</td></tr>
<tr><td>그중 답이 맞은 질문</td><td class='c'>62</td></tr>
<tr><td><b>답이 맞은 질문에서 칠한 줄에 정답 문구가 들어 있음</b></td><td class='c'><b>47 / 62 (76%)</b></td></tr>
<tr><td>본문 / 표</td><td class='c'>32 / 40 · 15 / 22</td></tr></table>
<p class="subt">나머지는 정답 문구가 칠한 줄의 바로 옆 줄에 있거나(문장이 여러 줄), 표에서 숫자 칸이 길게 읽힌 경우입니다. 그래서 화면에 "자동 추정이라 어긋날 수 있다"는 안내를 붙였습니다. 답이 틀린 경우(#67, #72 등)에는 칠한 곳도 틀릴 수 있습니다.</p>""")
s4 = sec("d", "6", "실행 방법과 남은 것", "완료", """<div class="note"><b>실행</b>: <code>.venv-eval\\Scripts\\python -X utf8 scripts\\offline_guard.py rag_engine\\api.py</code> 후 브라우저에서 <code>http://127.0.0.1:8100/</code>. 인터넷이 막힌 상태(offline_guard)로 실행됩니다. 서버로 옮길 때는 <code>config.yaml</code>의 주소만 바꿉니다.</div>
<p><b>아직 없는 것(의도적으로 단순하게 시작)</b>: 로그인·권한(보안등급 필터 칸은 청크에 만들어 둠), 이전 대화를 기억하는 연속 질문, 답이 글자 단위로 나오는 스트리밍 표시, 관리자 화면의 접근 제한. 직접 써 보시고 불편한 점을 알려 주시면 고칩니다.</p>""")
title = "Day 2 ⑤ 기본 UI — 대화 · 원본 쪽 · 피드백 · 관리자 1~20위"
side = [("a", "1", "화면 구성"), ("b", "2", "만든 방법"), ("c", "3", "동작 확인"), ("e", "5", "근거 위치 표시"), ("d", "6", "실행 방법")]
kpis = kp([("주소", "<div class='kv2' style='font-size:16px'>127.0.0.1:8100</div>", "브라우저에서 열기"), ("탭", "<div class='kv2'>3개</div>", "대화 · 관리자 · 기록"), ("근거 형광펜", "<div class='kv2'>76%</div>", "답 맞은 질문 중 정답 줄 포함"), ("외부 연결", "<div class='kv2'>0건</div>", "CDN·글꼴 없음")])
nav = "".join(f"<a href='#{a}'><b>{b}</b> {E(c)}</a>" for a, b, c in side)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title><style>{CSS}</style></head><body>{SN.topbar("d2d")}<div class="wrap"><nav><div class="logo">{E(title)}</div>{nav}</nav>
<main id="top"><h1>{E(title)}</h1><p class="subt">엔진 API에 붙은 웹 화면 · 쪽 단위 청크 · 2026-12-02</p>{kpis}{s1}{s2}{s3}{s3b}{s4}<p class="subt">모든 처리는 127.0.0.1 안에서만 이루어집니다.</p></main></div></body></html>"""
OUT = "단계8_기본UI.html"
open(f"{R}/{OUT}", "w", encoding="utf-8").write(h); os.makedirs(VAULT, exist_ok=True); shutil.copy(f"{R}/{OUT}", VAULT); print("saved", OUT, round(len(h) / 1e3), "KB")
