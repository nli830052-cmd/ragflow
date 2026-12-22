"""단계39: 데이터 저장 구조와 질문→답 전 과정을 실제 캡처값으로 보여 주는 문서(반출 허용 두 매뉴얼만 예시로 사용)."""
import html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = re.search(r"EXTRA = \"\"\"(.*?)\"\"\"", open(r"C:\lyn\dify-lab\scripts\build_autorag_report.py", encoding="utf-8").read(), re.S).group(1)
T = json.load(open(r"C:\lyn\RAGFlow\ragflow\data\scan_v\EXACT\trace.json", encoding="utf-8"))
e = html.escape
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
def pre(s): return f"<pre style='background:#f6f8fa;border:1px solid #d0d7de;padding:10px;overflow:auto;white-space:pre-wrap;font-size:12.5px'>{e(s)}</pre>"
def det(t, s): return f"<details><summary>{t}</summary>{pre(s)}</details>"

flow = pre("""[파일]  --접수-->  [형식 판별]  --파서-->  [Parsed Mirror: 문서 1개 = JSON 1개, 안에 '단위(쪽·슬라이드·시트 구간·절)' 목록]
                                                        |  단위 1개 = 조각 1개 (맨 앞에 '[문서 N쪽]' 머리글)
                                                        v
                         [조각] --임베딩(bge-m3, 1024차원)--+--> [Qdrant 컬렉션: 점 1개 = 조각 1개]
                                 --Kiwi 형태소 → BM25 희소벡터-+     (dense + bm25 + 원문·쪽·문서 이름 payload)

질문 --> [되묻기/후속질문/어휘 검사] --> [질문 확장] --> 임베딩 + 형태소
        --> 벡터 검색 40 + 키워드 검색 40 (+ 글자 그대로 찾기) --> 점수 합산 상위 30
        --> 재순위(bge-reranker-v2-m3) --> 상위 4 --> 프롬프트 --> gemma3n(Ollama)
        --> 후처리(그림·단위·출처 쪽) --> 근거 줄 찾기 --> 답 + 출처 쪽""")
sep = table(["질문", "답"], [
    ["문서마다 처리 파이프라인이 따로 있나?", "<b>검색·답변 쪽은 하나입니다.</b> 어떤 컬렉션에 묻든 같은 코드(engine.py)가 같은 순서로 처리합니다. 문서 하나마다 따로 만든 검색기는 없습니다."],
    ["그럼 어디가 문서마다 다른가?", "<b>입력 쪽(파서)만 형식별로 다릅니다.</b> PDF 글자 / PDF 스캔(OCR→쪽 종류 판별→읽기 순서) / DOCX / XLSX / PPTX / HWP / 텍스트가 각자 파서를 거쳐 <b>같은 모양의 조각</b>이 되고, 그 뒤는 모두 같습니다."],
    ["문서는 어디에 저장되나?", "컬렉션 단위입니다. 한수원 교재 6권은 컬렉션 하나(<code>hansu_lib</code>, 1,677조각, 책마다 쪽 번호에 1000씩 더함). 두 매뉴얼은 <code>pump_ours</code>(18조각). 업로드 문서는 <code>library_live</code> 하나에 모두 들어갑니다. 시험마다 별도 컬렉션을 만들었습니다(scan_v_*, hansu_C2* 등 30여 개)."],
    ["문서끼리 섞이나?", "같은 컬렉션 안에서는 섞여서 검색됩니다. 문서는 쪽 번호(문서번호×1000+단위)와 payload의 <code>doc</code> 이름으로만 구분합니다. 지금 문서별로 검색 범위를 제한하는 기능은 교재 책 선택(books)뿐입니다."],
    ["교재와 새 문서의 처리는 같은가?", "<b>아닙니다.</b> 교재 조각은 교재 전용 제작 스크립트가 만들어 종류(본문·그림·표·표문장)와 장·절 정보가 있습니다. 새 문서 조각은 종류가 'page/text'이고 장·절은 문서에 제목이 있을 때만 있습니다. 또 아래 7절의 교재 전용 요소가 새 문서에도 그대로 적용됩니다."]])
store = (table(["층", "무엇이 저장되나", "어디", "실제 예(원심펌프 매뉴얼)"], [
    ["1 원본", "사용자 파일 그대로", "입력 폴더", "(절차-표준-020) 범용 원심펌프 정비.pdf, 117,963바이트"],
    ["2 장부(manifest)", "파일별 해시·문서번호·상태·단위 수·OCR 대기 쪽. 문서번호는 한 번 붙으면 안 바뀜", "state/manifest.json", "<code>status: indexed, doc_no: 2, format: pdf, units: 9, chunks: 9, ocr_pending: [], sha256: cfa1886b…</code>"],
    ["3 표준 변환(mirror)", "문서 1개 = JSON 1개. 단위마다 글, 제목, 표, 원본 위치, OCR 대기 표시", "state/mirror/&lt;doc_id&gt;.json", "<code>schema, doc_id, file, sha256, bytes, format: pdf, parser: pdf-text, units[9], ocr_pending</code>"],
    ["4 조각(chunk)", "엔진이 읽는 한 줄: id·문서·쪽·종류·내용. 내용 맨 앞에 '[문서 N쪽]'과 문서 이름", "메모리 → Qdrant", "<code>id 글로브밸브_p001, page 1001, kind text, doc 글로브밸브, content '[문서 1001쪽]\\n글로브밸브\\n유지보수절차서…'</code>"],
    ["5 색인(Qdrant 점)", "벡터 2개 + payload. 점 1개 = 조각 1개", "Qdrant 컬렉션", "dense 1024개 실수(코사인), bm25 희소벡터(예: 116개 낱말), payload 12개 항목"],
    ["6 교재 부속(교재만)", "책 목록·쪽 이미지·그림 파일·OCR 줄 위치", "library.json, page_img/, ocr_lines.json", "근거 줄 형광펜과 쪽 이미지 보기에 쓰임. 새 문서 컬렉션에는 없음"]])
         + "<h3>단위 JSON 한 개(원심펌프 6쪽, 실제 값)</h3>" + pre("""{"unit": 6, "kind": "page", "section": "", "text": "유지보수절차서\\n절차서 No.\\n유지보수절차-표준-020\\n범용 원심펌프 정비\\n개정번호\\n01\\n 9.1.4 펌프 몸체 인양 …",
 "tables": [], "ocr_pending": false, "source": {"unit": 6, "page": 6, "images": 1}}""")
         + "<h3>Qdrant 점 한 개(글로브밸브 1쪽, 실제 값)</h3>" + pre("""id: 0
vector.dense : 1024개 실수  [-0.059, 0.019, -0.026, -0.003, 0.005, …]        (bge-m3, 코사인)
vector.bm25  : 낱말 116개   {낱말번호: 점수} 예 {3235747: 1.09, 41411066: 1.09, 45993102: 1.46, …}   (검색 때 Qdrant가 IDF를 곱함)
payload      : chunk_id '글로브밸브_p001' | position 0 | page 1001 | doc '글로브밸브' | kind 'text' | chapter/section/heading/grade/user_id null
               content '[문서 1001쪽]\\n글로브밸브\\n유지보수절차서\\n절차서 No.\\n유지보수절차-표준-018\\nGlobe Valve 정비\\n개정번호\\n01\\n1.0  목    적 …'"""))
chunk = (table(["단계", "하는 일", "정해진 값"], [
    ["조각 만들기", "새 문서: 단위 1개 = 조각 1개(PDF 쪽, 슬라이드, 시트 40행, DOCX 절 최대 1,800자). 5자 미만이면 색인 안 함(OCR 대기 쪽). 앞에 '[문서 N쪽]'과 문서 이름·절 제목을 붙임. 교재는 전용 스크립트로 본문·그림·표 조각을 따로 만듦", "쪽 번호 N = 문서번호×1000 + 단위"],
    ["임베딩(의미를 담은 숫자 벡터)", "조각 글 전체를 로컬 서버(TEI)의 BAAI/bge-m3에 보내 1024차원 벡터를 받음. 16개씩 묶어 호출, 너무 길면 자름(truncate)", "dim 1024, 코사인"],
    ["키워드용 희소벡터", "Kiwi 형태소 분석 → 명사·어근·수사·영문·숫자·동사·형용사·부사만 남김(한 글자는 숫자·영문·'NNG'만 허용) → 낱말을 crc32로 번호화 → BM25의 tf 부분(k1 1.2, b 0.75, 평균 길이 보정)을 점수로 저장. IDF는 Qdrant가 검색할 때 곱함", "avgdl = 조각당 평균 낱말 수(색인 때 계산, 동기화 시 장부에 저장)"],
    ["저장", "점 id: 교재는 순번, 새 문서는 조각 id에서 만든 UUID(같은 조각을 다시 넣어도 덮어씀). 문서가 바뀌면 그 문서의 옛 점만 지우고 다시 넣음", "컬렉션은 dense 1개 + bm25 1개 벡터"]]))
def qtrace(i, x):
    d = lambda L: table(["#", "쪽", "문서", "점수", "앞부분"], [[k + 1, p["page"], e(p["doc"]), p["score"], e(p["head"])] for k, p in enumerate(L)])
    cand = table(["최종 순위", "쪽", "재순위 점수", "벡터 순위", "키워드 순위", "글자 그대로 찾기"], [[c["rank"], c["page"], c["rerank"], c["dense_rank"] or "-", c["sparse_rank"] or "-", "✔" if c["exact"] else ""] for c in x["candidates"]])
    st = "".join(f"<li><b>{e(a)}</b>: {e(b)}</li>" for a, b in x["stages"])
    s = x["steps"]
    return (f"<h3>질문 {i}. {e(x['question'])}</h3>"
            + table(["단계", "무슨 일이 일어났나", "이 질문에서 실제로 나온 값"], [
                ["0 질문 검사", "후속 질문 해석 → 되묻기 필요 여부 → <b>어휘 검사</b>(질문이 묻는 말이 문서 전체에 한 번도 없으면 모델 없이 거절)", "통과(거절 없음)"],
                ["1 질문 확장", "약어·일상어를 용어 사전으로 보강", e(x["expanded"])],
                ["2 임베딩 + 형태소", "질문을 1024차원 벡터로, 형태소로 쪼개 낱말 번호로", f"형태소 {len(x['tokens'])}개: {e(' / '.join(x['tokens']))}<br>낱말 번호: {x['token_ids']}<br>벡터 앞 6개: {x['dense_vec_head']}"],
                ["3 두 갈래 검색", "벡터 검색 상위 40 + 키워드 검색 상위 40. 각 결과를 0~1로 정규화해 <b>점수 = 0.4×벡터 + 0.6×키워드</b>", "아래 표 a, b"],
                ["4 글자 그대로 찾기", "질문의 식별자·절 번호·영문 용어를 조각 글에서 문자 그대로 찾아 후보에 추가(최대 5)", f"찾은 용어 {e(str(x['exact_terms']))} → {len(x['exact_hits'])}조각"],
                ["5 후보 30개", "합산 점수 상위 30(+글자 찾기 조각)을 재순위기로", f"이 컬렉션은 {len(x['candidates'])}개 이상 조각이 후보"],
                ["6 재순위", "bge-reranker-v2-m3가 (질문, 조각) 쌍마다 점수를 매겨 순서를 다시 정함. 1위와 0.1 이내인 후보는 질문에 이름이 나온 계통의 절을 앞에 둠(교재용)", "아래 표 c"],
                ["7 상위 4개", "재순위 상위 4조각만 모델에 줌", " / ".join(f"{c['page']}쪽({c['rerank']})" for c in x["top4"])],
                ["8 프롬프트", "시스템 메시지 = 컨텍스트 틀 + 4조각 글 + 지시문(prompt_v6), 사용자 메시지 = 질문", f"시스템 {x['prompt_system_chars']:,}자, 모델 입력 {x['prompt_tokens']:,}토큰"],
                ["9 모델", "Ollama gemma3n:e4b, 온도 0, 최대 1,024토큰, 문맥 8,192", f"생성 {x['gen_tokens']}토큰, 모델 {s['llm_s']}초"],
                ["10 후처리", "그림 처리 → 단위 고침 → 출처 쪽 고침 → 근거 줄 찾기", f"검색 {s['search_s']}초, 후처리 {s['post_s']}초, 전체 {x['sec']}초"]])
            + "<h4>a. 벡터 검색 상위 5</h4>" + d(x["dense_top5"]) + "<h4>b. 키워드(BM25) 검색 상위 5</h4>" + d(x["bm25_top5"])
            + "<h4>c. 합산·재순위 결과(상위 12개 후보)</h4>" + cand
            + det("모델에게 실제로 보낸 시스템 메시지 전문(4조각 포함)", x["prompt_system"]) + det("사용자 메시지", x["prompt_user"])
            + "<h4>d. 답이 단계마다 어떻게 바뀌었나</h4><ol>" + st + "</ol>"
            + f"<p><b>최종 답</b> {e(x['answer'])}<br><b>인용 쪽</b> {x['cited']} · 원본 위의 근거 줄 표시 {len(x['evidence'])}개</p>")
endo = "".join(qtrace(i + 1, x) for i, x in enumerate(T))
bug = ("<p>두 번째 질문을 처음 돌렸을 때 <b>0.0초에 '찾을 수 없습니다'로 거절</b>됐습니다. 정답이 있는 질문이었습니다. 원인은 어휘 검사가 질문 끝말 '단계'를 '문서에 없는 말'로 본 것입니다(두 매뉴얼은 '단계'를 쓰지 않고 번호로만 적음). '순서·과정'처럼 질문 틀 말인 '단계·절차·항목·사항·경우'를 검사에서 제외하도록 고쳤고, 답 없는 질문 10개는 계속 10/10 거절됩니다. 이 수정 후 131문항 전체 재측정은 하지 않았습니다.</p>")
issues = table(["#", "발견한 점", "근거", "영향"], [
    ["1", "<b>모든 컬렉션이 교재용 프롬프트를 씀</b>", "config.yaml의 prompt 파일 하나(prompt_v6)가 전 컬렉션에 적용됨. 첫 줄이 '원자력 계통 기초 교재에 대해 답하는 도우미'이고 live·sync에는 프롬프트를 바꾸는 코드가 없음", "새 문서에도 원자력 교재 도우미로 답함. 단계31에서 새 문서 정답이 낮았던 원인 후보. 아직 측정 안 함"],
    ["2", "교재 전용 후처리가 새 문서에도 적용", "그림 처리·단위 고침·표 쪽 고침·용어 사전·절 동점 처리(answer_fixes, evidence)가 컬렉션을 가리지 않음", "교재 용어 사전이 다른 문서 질문을 바꿀 수 있음(확인 필요)"],
    ["3", "근거 줄 표시가 새 문서에는 비어 있음", "질문 2에서 인용 쪽은 2개인데 근거 줄 표시는 0개. 줄 위치(ocr_lines.json)가 교재에만 있음", "새 문서는 쪽만 보이고 줄 강조가 없음"],
    ["4", "문서별 검색 범위 제한 없음", "같은 컬렉션의 모든 문서가 한꺼번에 검색됨(질문 1은 글로브밸브와 펌프 쪽이 같이 상위에 나옴)", "비슷한 문서가 늘면 서로 방해함. 문서별 컷은 시험 후보 4번"],
    ["5", "재순위 1위 점수가 낮은 질문의 신호를 쓰지 않음", "1위 점수 0.2 미만 52문항 중 30개만 적중, 0.8 이상은 248문항 중 245개", "근거 부족 판단에 쓸 수 있음(미적용)"]])
paths = table(["문서 형식", "입력 경로", "단위"], [
    ["PDF(글자 있음)", "글자 추출 → 쪽마다 1단위", "쪽"], ["PDF(스캔)", "글자 없는 쪽 감지 → OCR 대기 → GPU OCR(RapidOCR, 원본 그레이) → 쪽 종류 판별(문장·표·슬라이드·도면·빈 쪽) → 읽기 순서 복원 → 글", "쪽"],
    ["DOCX", "제목 기준 절, 표는 행·열 보존", "절(최대 1,800자)"], ["XLSX", "시트를 40행씩, 머리글 반복, 표 보존", "시트 구간"], ["PPTX", "슬라이드 제목·본문·표·노트", "슬라이드"],
    ["HWP/HWPX", "kordoc(오프라인)으로 마크다운 변환, 표는 글에 섞임", "절"], ["텍스트", "인코딩 판별 후 제목 기준 절", "절"]])
secs = [("a", "1", "전체 흐름 한 장", flow), ("b", "2", "문서마다 파이프라인이 따로인가", sep), ("c", "3", "데이터는 어떻게 저장되나", store), ("d", "4", "청킹·임베딩·희소벡터", chunk),
        ("e", "5", "형식별 입력 경로", paths), ("f", "6", "질문→답 내시경(실제 캡처 2건)", endo + "<h3>이번에 잡은 결함</h3>" + bug), ("g", "7", "내시경으로 확인된 문제점", issues)]
nav = "".join(f"<a href='#{i}'><b>{b}</b> {t}</a>" for i, b, t, _ in secs); body = "".join(sect(i, b, t, bd) for i, b, t, bd in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 5 — 내시경</title><style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d5o")}<div class="wrap"><nav><div class="logo">내시경</div>{nav}</nav>
<main id="top"><h1>Day 5 — 저장 구조와 질문→답 전 과정(내시경)</h1><p class="subt">문서가 어떻게 저장되고, 질문 하나가 답이 되기까지 어떤 값이 오가는지 실제 캡처로 정리했습니다. 예시는 반출이 허용된 두 매뉴얼입니다.</p>{body}</main></div></body></html>"""
out = f"{R}/단계39_내시경.html"; open(out, "w", encoding="utf-8").write(h); print("ok | dify:", len(re.findall("dify", h, re.I)), "의미 검색:", h.count("의미 검색"))
