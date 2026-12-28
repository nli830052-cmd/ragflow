"""Diagrams (HTML/CSS boxes + arrows) of how Dify is set up in this experiment. build_hansu_report.py inserts dify_html() into section 9."""

CSS = """.dg{background:#fff;border:1px solid #d5d9e2;border-radius:8px;padding:12px 14px;margin:12px 0}.dg h4{margin:0 0 8px;color:#1f3864}
.row{display:flex;align-items:stretch;flex-wrap:wrap;gap:6px;margin:6px 0}.bx{border:2px solid #4a7fd0;background:#eef4ff;border-radius:8px;padding:6px 10px;font-size:12.5px;line-height:1.5;min-width:130px;flex:1}
.bx b{display:block;color:#1f3864;margin-bottom:2px}.bx.g{border-color:#4aa66a;background:#eefaf1}.bx.o{border-color:#d08a30;background:#fff6e8}.bx.p{border-color:#8a5cc8;background:#f5efff}.bx.x{border-color:#999;background:#f3f3f3;border-style:dashed}
.ar{display:flex;align-items:center;font-size:20px;color:#1f3864;padding:0 2px}.cap{font-size:12px;color:#555;margin:2px 0 8px}.zone{border:2px dashed #7a8fb5;border-radius:10px;padding:8px;margin:6px 0;background:#fafcff}.zt{font-size:12px;font-weight:bold;color:#445;margin-bottom:4px}"""


def box(title, body, cls=""):
    return f'<div class="bx {cls}"><b>{title}</b>{body}</div>'


AR = '<div class="ar">▶</div>'


def dify_html():
    # --- A. what runs where
    a = ('<div class="dg"><h4>① 구성도: 무엇이 어디서 돌아가나 (모두 이 PC 안)</h4>'
         '<div class="zone"><div class="zt">Docker 안 — Dify (localhost:8080)</div><div class="row">'
         + box("dify-web / nginx", "화면(지식베이스, 챗 앱)과 접속 주소 8080", "")
         + box("dify-api / worker", "문서 청킹, 색인, 검색, 챗 처리의 본체", "")
         + box("db_postgres / redis", "지식베이스·앱 설정, 대화 기록, 작업 큐", "")
         + box("weaviate", "조각의 <b style='display:inline'>벡터</b>(숫자 배열)를 저장하는 벡터 DB", "g")
         + box("plugin_daemon", "모델 연결 플러그인(Ollama, TEI)을 실행", "p") + '</div></div>'
         '<div class="zone"><div class="zt">Docker 안 — 모델 서버 (GPU)</div><div class="row">'
         + box("tei-bge-m3-gpu", "<b style='display:inline'>임베딩</b> bge-m3<br>글을 벡터로 변환", "g")
         + box("tei-reranker-gpu", "<b style='display:inline'>리랭커</b> bge-reranker-v2-m3<br>찾은 조각을 관련도로 재정렬", "g") + '</div></div>'
         '<div class="zone"><div class="zt">Windows 위 (Docker 밖)</div><div class="row">'
         + box("Ollama", "<b style='display:inline'>LLM</b> gemma3n:e4b (채택) · qwen3:4b (비교)<br>답변 문장을 만듦", "o")
         + box("이미지 서버 127.0.0.1:8099", "그림 PNG를 제공 (파이썬 http.server)<br>답변의 <code>![그림](…png)</code>이 이 주소를 가리킴", "x")
         + box("처리 스크립트(Dify 밖)", "OCR, 표·그림 처리, 합본 만들기, 평가 스크립트", "x") + '</div></div>'
         '<div class="cap">GPU는 RTX 4060 8GB 한 장을 임베딩, 리랭커, LLM이 나눠 씁니다. 그래서 Docling(레이아웃 인식) 컨테이너는 임베딩과 동시에 켜지 않았습니다(메모리 부족으로 임베딩 서버가 죽은 적이 있음).</div></div>')
    # --- B. building a knowledge base
    b = ('<div class="dg"><h4>② 지식베이스를 만드는 흐름 (build_kb.py가 Dify 관리 API를 호출)</h4><div class="row">'
         + box("1. 합본 파일", "hansu_합본.txt 등<br>(쪽 머리표, 표, 그림 링크가 든 글 한 파일)", "x") + AR
         + box("2. 업로드", "Dify에 파일 올림<br>(쪽별이 아니라 106쪽이 한 파일)", "")
         + AR + box("3. 청킹 설정", "구분자: 빈 줄<br>최대 길이 512 또는 1024<br>겹침 10%<br>(부모-자식: 부모 1024 / 자식 256)", "")
         + AR + box("4. 전처리", "불필요한 공백 정리: <b style='display:inline'>켬</b><br>URL·이메일 제거: <b style='display:inline'>끔</b><br>(그림 링크를 지우지 않으려고)", "o")
         + AR + box("5. 임베딩", "bge-m3로 조각마다 벡터 생성<br>색인 방식: 고품질", "g")
         + AR + box("6. 저장", "Weaviate에 벡터 저장<br>색인 5~30초 후 완료", "g") + '</div>'
         '<div class="cap">이 방식으로 5개를 만들었습니다: 합본 512 / 합본 1024 / 구조분리 1024 / 합본 부모-자식 / 구조분리+표문장. 같은 합본을 다르게 자르거나 표 부분만 다르게 만든 것입니다. 화면 클릭이 아니라 스크립트라 같은 설정으로 다시 만들 수 있습니다.</div></div>')
    # --- C. answering a question
    c = ('<div class="dg"><h4>③ 질문에 답하는 흐름 (챗 앱 하나)</h4><div class="row">'
         + box("질문", "예: \"연료봉 전체 길이는 몇 cm야?\"", "x") + AR
         + box("1. 질문 벡터화", "bge-m3(TEI)로 질문을 벡터로 변환", "g") + AR
         + box("2. 벡터 검색", "Weaviate에서 비슷한 조각을 가져옴", "g") + AR
         + box("3. 리랭커", "bge-reranker-v2-m3가 관련도로 재정렬<br>상위 <b style='display:inline'>3~5개</b>만 남김 (최종 4개)", "g") + '</div><div class="row">'
         + box("4. 프롬프트 조립", "지시문(프롬프트 v2) + 남긴 조각 + 질문<br>지시: 문서 내용만 근거, 없으면 \"찾을 수 없습니다\", 그림을 요청했을 때만 이미지 줄 출력", "o") + AR
         + box("5. LLM", "Ollama의 gemma3n:e4b가 답 생성<br>(온도 0, 길이 한도 설정)", "o") + AR
         + box("6. 답변", "글 + (그림을 요청했으면) <code>![그림](http://127.0.0.1:8099/….png)</code>", "") + AR
         + box("7. 챗 화면", "Dify 화면이 이미지 링크를 그림으로 표시<br>(이미지 서버가 켜져 있어야 보임)", "x") + '</div>'
         '<div class="cap">하나의 챗 앱 설정(지식베이스, 리랭커, 상위 개수, LLM, 프롬프트)을 평가할 때마다 API로 바꿔서 같은 질문을 던졌습니다. 실험에서 바꾼 것: ① 지식베이스(청킹 방식) ② 상위 개수(3·4·5) ③ LLM(gemma3n, qwen3) ④ 프롬프트(v1, v2, v3).</div></div>')
    # --- D. where Dify is NOT used
    d = ('<div class="dg"><h4>④ 전체 작업 중 Dify가 맡은 부분</h4><div class="row">'
         + box("Dify 밖 (스크립트)", "0 진단 → 1 전처리 → 2 OCR(106쪽) → 3 표·그림 처리 → 합본 만들기 → 질문 세트", "x") + AR
         + box("Dify 안", "4 청킹 → (임베딩·색인) → 5 검색 → 6 답변(챗 앱)", "") + AR
         + box("Dify 밖", "평가 스크립트, 채점, 보고서 화면(HTML), 엑셀 기록", "x") + '</div>'
         '<div class="cap">Dify는 앞 단계 결과(합본)를 받아 \"검색과 답변\"을 맡았습니다. 스캔 PDF를 읽는 부분은 Dify가 아니라 별도 도구가 했습니다.</div></div>')
    return a + b + c + d
