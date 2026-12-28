"""Development journal for Obsidian: calendar note + one note per day (callout timeline) + template + Bases view."""
import calendar, datetime, os
V = r"C:\lyn\2026_RAG\2026_RAG\개발일지"; DD = os.path.join(V, "일별")
S = "[[2026-11-26 스캔PDF RAG 실험 정리/00_RAG 조사 인덱스|실험 정리]]"
DAYS = {
"2026-11-19": ("스캔 PDF 진단 · OCR · 표 처리 시작", "진단 OCR 표", [
  ("진단", "info", "문서 진단", "한수원 원자력계통기초 I(106쪽)이 글자 0자인 순수 스캔본임을 확인. OCR이 출발점으로 결정."),
  ("OCR", "example", "RapidOCR 설치·시험", "PP-OCRv5 한국어 모델로 2쪽 시험 → 29쪽 표본 OCR."),
  ("전처리", "warning", "원본 vs 이진화", "처음엔 육안으로 이진화가 낫다고 했으나, 정답 5쪽 대조 결과 이진화가 오히려 나빠 **원본 채택**(정정)."),
  ("표", "example", "Docling 표 구조 + RapidOCR 글자 결합", "Docling 단독은 '/' 등을 놓쳐 결합 방식(방법 2) 채택. 93쪽 칸 정확도 57% → 84%."),
  ("표", "question", "표 쪽 판정 → 사용자 확인", "자동 판정 화면을 만들어 사용자가 표/그림/목차를 확인. 표 12쪽 확정."),
  ("표", "example", "선 기반 칸 검출", "병합 칸이 많은 표(83·84·97쪽) 빈 칸을 줄이기 위해 표 선으로 격자 검출."),
]),
"2026-11-20": ("그림 조각 · Dify 첫 사용 · OCR 106쪽 완료", "그림 Dify LLM", [
  ("표", "example", "선 기반 칸 검출을 나머지 표 8쪽에 적용", ""),
  ("그림", "example", "그림 위치 판정(Docling 레이아웃) 106쪽", "그림 52개(48쪽) 탐지."),
  ("그림", "example", "캡션·그림 안 글자 추출 → 그림 단위 조각 + 이미지 링크", "답변에 사진을 붙이기 위한 준비. 캡션 약 87% 읽힘."),
  ("Dify", "info", "그림 조각으로 시험용 지식베이스·챗 앱 생성", "**Dify 첫 사용.** 챗 화면에서 그림이 실제로 표시되는 것을 사용자가 확인."),
  ("장애", "bug", "임베딩 서버 재시작 반복", "Docling과 동시 실행 시 메모리 부족(종료 137). Docling을 끄고 해결 → 동시 실행 금지 규칙."),
  ("LLM", "example", "gemma3n vs qwen3 그림 출력 비교", "qwen3는 생각이 길어 빈 응답 다수(토큰 한도). 채점은 </think> 뒤만."),
  ("OCR", "success", "나머지 77쪽 OCR → 106쪽 전부 완료", ""),
]),
"2026-11-24": ("합본 · 청킹 · 검색 · 답변 평가 · 보고서", "합본 청킹 검색 답변 보고서", [
  ("합본", "success", "본문+표+그림을 쪽 순서 한 문서로(합본)", "106쪽, 표 12·그림 52 삽입."),
  ("질문", "example", "질문 세트 30 → 46 → 108개", "본문·표·그림·답 없음·대상 불명확, 문체 다양화."),
  ("청킹", "success", "청킹 4종 비교", "**구조분리 1024**(표·그림을 별도 문단)가 가장 좋음(41/41)."),
  ("검색", "example", "벡터 vs 리랭커", "리랭커가 1순위 정확도(hit@1)를 올림."),
  ("답변", "success", "gemma3n 채택, 프롬프트 v2, top_k 4", "gemma3n 43/46 vs qwen3 36/46. 불필요한 그림 첨부 11 → 1~2건."),
  ("평가", "example", "답변 평가 심화(8요소 채점, 사람 채점 칸)", "값은 맞아도 대상·출처 지적이 많다는 것을 발견."),
  ("정정", "warning", "프롬프트 v3 시험 무효", "v3 코드가 적용되지 않은 채 돌린 것을 나중에 발견(11-25 정정)."),
  ("표", "example", "표 후처리: '-' 복원, 놓친 글자 복원", "93쪽 70/70, 머리글 2/7 → 5/7."),
  ("보고", "info", "HTML 보고서·질문답변 화면·문서목록 Excel", "단계별 상세(이미지), 오픈소스 목록, Dify 설명."),
  ("기타", "note", "표지 관리번호 가리기(PDF 3권)", ""),
]),
"2026-11-25": ("프롬프트 v4 · 하이브리드 검색 · 처리 결과 캐시(DB)", "프롬프트 검색 캐시 DB", [
  ("정정", "warning", "프롬프트 v3 시험 무효 처리", "같은 설정에서도 답이 조금씩 달라짐 → 1~2문항 차이는 노이즈로 봄."),
  ("답변", "success", "프롬프트 v4 + 쪽 표시(C8)", "지적 없는 본문·표 답 16 → 52, 대상 누락 6 → 1."),
  ("검색", "example", "하이브리드(키워드+벡터) 검색", "이점 확인 안 됨(hit@5 84 → 85)."),
  ("캐시", "success", "쪽 내용 해시 캐시(SQLite) 구축", "같은 PDF 재실행 106/106 적중, 가린 사본 105/106 적중."),
  ("DB", "info", "DB 저장 방향 정리 + DB 화면 캡처", "OCR 캐시만 구현, 나머지는 제안."),
  ("보고", "note", "이동용 보고서 zip, hit@N·청킹 크기 설명 추가", ""),
]),
"2026-11-26": ("kordoc 비교 · 오프라인 확인 · Obsidian 정리", "kordoc 오프라인 Obsidian", [
  ("kordoc", "example", "동료 kordoc 결과와 비교", "본문은 kordoc이 정확(CER 1.3% vs 13.1%), 표·그림은 우리가 나음."),
  ("Obsidian", "info", "보관함에 실험 정리 폴더 생성", "00~12 노트, kordoc 비교 폴더."),
  ("kordoc", "success", "kordoc 직접 설치 → gfm(Markdown 표) 오프라인 재변환", "모델은 처음 실행 때 내려받는 방식. 표 질문 19 → 24/25."),
  ("오프라인", "success", "우리 방식 구성요소별 오프라인 재실행", "OCR·Docling·임베딩·리랭커·합본 결과 동일. Docling은 모델 경로 지정 필수."),
  ("정정", "warning", "kordoc 제목 인식 재확인", "제목 64개 중 진짜 5개 → '제목은 kordoc이 낫다'를 정정."),
  ("비교", "info", "이미지 비교 9쪽", "원본 | kordoc 기본 | kordoc gfm | 우리."),
  ("조합", "example", "조합 시험 시작(본문 kordoc + 표·그림 우리)", "kordoc 글줄 위치 받아 조합 합본 작성."),
]),
"2026-11-27": ("조합 시험 결론 · 파싱 비교 HTML · 개발일지 시작", "조합 결론 HTML", [
  ("장애", "bug", "Docker 꺼짐 → 재시작", "PC 재시작으로 보임. Dify·임베딩 정상 복구, 그림 서버 재시작."),
  ("조합", "success", "조합 결과", "108문항 95(우리 96), 그림 14/19, 검색 hit@5 65."),
  ("조합", "success", "우리 OCR이 놓친 문장 질문 20개", "우리 3 → 조합 17. 우리 방식은 틀린 값을 지어내기도 함(42 → 175.8)."),
  ("조합", "info", "반대 방향 확인", "kordoc이 놓친 실제 문장 0줄(우리만 읽은 줄은 잡음 15줄)."),
  ("결론", "success", "결론 노트 갱신", "**스캔본은 본문 = kordoc, 표·그림 = 우리 방식.**"),
  ("보고", "info", "파싱 비교 HTML(큰 글자)", "kordoc 비교/이미지 비교/파싱비교.html."),
  ("오프라인", "warning", "전체 오프라인 일괄 시험 준비 중단", "Ollama 방화벽 규칙에 관리자 권한 필요(현재 권한 없음). 진행 방법 결정 필요."),
  ("일지", "note", "개발일지(달력 + 일별 타임라인) 시작", "이 노트."),
]),
}
ICON = {"info": "ℹ️", "success": "✅", "warning": "⚠️", "bug": "🐞", "example": "🧪", "question": "❓", "note": "📝"}

for d, (title, tags, items) in DAYS.items():
    lines = ["---", f"날짜: {d}", f"제목: {title}", f"태그: [{', '.join(tags.split())}]", f"항목수: {len(items)}", "tags: [개발일지]", "---",
             f"# {d} · {title}", "", f"> [!abstract] 오늘 요약", f"> {title}. 항목 {len(items)}개. 관련: {S}", "", "## 타임라인", "",
             "> 시간 기록은 없어서 **진행 순서대로** 적었습니다. 근거: 실험 기록 Excel(시행기록)과 대화 내용.", ""]
    for i, (cat, kind, head, body) in enumerate(items, 1):
        lines += [f"> [!{kind}]- {i}. [{cat}] {head}" if body else f"> [!{kind}] {i}. [{cat}] {head}"]
        if body: lines += [f"> {body}"]
        lines += [""]
    lines[-1:] = ["", "## 메모", "- ", ""]
    open(os.path.join(DD, f"{d}.md"), "w", encoding="utf-8").write("\n".join(lines))

def cal(y, m):
    out = [f"### {y}년 {m}월", "", "| 일 | 월 | 화 | 수 | 목 | 금 | 토 |", "|:-:|:-:|:-:|:-:|:-:|:-:|:-:|"]
    c = calendar.Calendar(firstweekday=6)
    for week in c.monthdatescalendar(y, m):
        row = []
        for day in week:
            if day.month != m: row.append(" "); continue
            k = day.isoformat()
            row.append(f"**[[{k}\|{day.day}]]** 🟢" if k in DAYS else str(day.day))
        out.append("| " + " | ".join(row) + " |")
    return out

body = ["---", "tags: [개발일지]", "---", "# 📅 RAG 개발일지 달력", "",
        "> [!tip] 사용법", "> 🟢 표시된 날짜를 누르면 그날의 타임라인이 열립니다. 새 날은 `_템플릿_일지`를 복사해 `일별/YYYY-MM-DD.md`로 만들면 달력에 링크가 생깁니다(달력 표는 수동 갱신).", ""]
body += cal(2026, 11) + [""] + cal(2026, 12) + ["", "## 날짜별 한 줄 요약", ""]
for d, (title, tags, items) in DAYS.items(): body.append(f"- **[[{d}]]** — {title} ({len(items)}건)")
body += ["", "## 진행 단계 한눈에", "", "```mermaid", "timeline", "    title 스캔 PDF RAG 개발 흐름"]
for d, (title, tags, items) in DAYS.items(): body.append(f"    {d[5:]} : {title}")
body += ["```", "", "## 표로 보기 (Bases)", "", "`개발일지.base` 파일을 열면 일별 노트가 표로 정리되어 보입니다(Obsidian 기본 Bases 기능)."]
open(os.path.join(V, "00_개발일지 달력.md"), "w", encoding="utf-8").write("\n".join(body))

open(os.path.join(V, "_템플릿_일지.md"), "w", encoding="utf-8").write("""---
날짜: YYYY-MM-DD
제목: 오늘 한 일 한 줄
태그: []
항목수: 0
tags: [개발일지]
---
# YYYY-MM-DD · 오늘 한 일 한 줄

> [!abstract] 오늘 요약
> 

## 타임라인

> [!example]- 1. [분류] 한 일
> 내용·결과

> [!success]- 2. [분류] 끝낸 일
> 결과

> [!warning]- 3. [정정] 틀렸다가 바로잡은 것
> 무엇을, 왜

> [!bug]- 4. [장애] 문제와 해결
> 원인, 해결

## 메모
- 
""")
open(os.path.join(V, "개발일지.base"), "w", encoding="utf-8").write("""filters:
  and:
    - file.inFolder("개발일지/일별")
views:
  - type: table
    name: 일별 개발일지
    order:
      - file.name
      - 제목
      - 태그
      - 항목수
    sort:
      - property: file.name
        direction: DESC
""")
print(sorted(os.listdir(V)), sorted(os.listdir(DD)))
