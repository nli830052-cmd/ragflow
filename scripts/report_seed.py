"""One-off: build the experiment registry (report/experiments.json) from the Excel trial log (rows 1-49)
plus the 11-26/27 experiments recorded in Obsidian. After this, new tests are added with report_add.py."""
import json, os
import openpyxl

V = r"C:\lyn\dify-lab\viewer"; VA = r"C:\lyn\2026_RAG\2026_RAG"
O1 = VA + r"\2026-11-26 스캔PDF RAG 실험 정리\첨부"; OK = VA + r"\2026-11-26 kordoc 비교"
OC = VA + r"\2026-11-26 조합 시험\첨부"; OF = VA + r"\2026-11-26 우리방식 오프라인 재실행\첨부"; OQ = VA + r"\2026-11-27 파싱 품질 자동점검\img"
IMG = {
    1: [(V + r"\hansu_overview\s0_scan_p26.png", "스캔 원본 26쪽 — 글자 레이어 없음")],
    2: [(V + r"\hansu_img\p070.jpg", "70쪽 — 영문 라벨 그림 + 한글 캡션")],
    6: [(V + r"\hansu_overview\s2_ocr_p26.png", "26쪽 OCR 결과(초록 상자 = 읽은 줄)")],
    7: [(V + r"\hansu_overview\s1_raw_crop.png", "원본(회색조)"), (V + r"\hansu_overview\s1_bin_crop.png", "비침 제거·이진화")],
    9: [(V + r"\hansu_gt\p26.png", "정답 텍스트를 만든 26쪽")],
    11: [(V + r"\hansu_overview\s3_layout_p93.png", "93쪽 Docling 레이아웃(표·그림 영역)")],
    12: [(V + r"\hansu_overview\s3_table_grid_p93.png", "93쪽 표 칸 격자 + OCR 글자 결합")],
    13: [(V + r"\hansu_tbl\p93.png", "표로 판정된 쪽 예(93쪽)")],
    17: [(V + r"\hansu_tbl\p97.png", "빈 칸이 많던 97쪽 표")],
    18: [(V + r"\hansu_tbl\p83.png", "선 기반 칸 검출 후 83쪽 표")],
    20: [(V + r"\hansu_overview\s3_layout_p93.png", "그림·표 영역 판정 예(93쪽)")],
    22: [(V + r"\hansu_overview\s3_figure_p93.png", "그림 조각(캡션 + 그림 안 글자 + 이미지)")],
    23: [(V + r"\hansu_fig\p70_0.png", "저장된 그림 이미지(70쪽)")],
    33: [(O1 + r"\c1_청킹_비교.png", "청킹 × 검색 방식 hit@N")],
    34: [(O1 + r"\c1_청킹_비교.png", "청킹 × 검색 방식 hit@N")],
    35: [(O1 + r"\c2_LLM_비교.png", "LLM 비교 (gemma3n vs qwen3)")],
    45: [(OK + r"\첨부\08_표93_우리.png", "93쪽 표 — 우리 방식 결과")],
    46: [(OK + r"\첨부\08_표93_우리.png", "93쪽 표 — 놓친 글자 복원 후")],
    47: [(O1 + r"\c3_프롬프트v4_효과.png", "프롬프트 v4 효과")],
    48: [(O1 + r"\c4_하이브리드.png", "하이브리드 검색 비교")],
    49: [(O1 + r"\db_cache_hit_log.png", "캐시 적중 기록"), (O1 + r"\db_tbl_page_cache.png", "page_cache 표")],
}
wb = openpyxl.load_workbook(r"C:\lyn\dify-lab\RAG_스캔문서_실험기록.xlsx", read_only=True)
ex = []
for r in list(wb["시행기록"].iter_rows(values_only=True))[1:]:
    if r[0] is None: continue
    no = int(r[0]); title = str(r[3] or "")
    status = "정정" if "[정정]" in title or "무효" in title else (str(r[7]) if r[7] else "완료")
    ex.append({"no": no, "date": str(r[1])[:10], "stage": str(r[2] or ""), "title": title,
               "process": [x for x in [str(r[4] or ""), ("도구: " + str(r[5])) if r[5] else ""] if x],
               "results": [str(r[6] or "")], "conclusion": str(r[8] or ""), "status": status,
               "images": [{"path": p, "caption": c} for p, c in IMG.get(no, [])]})

NEW = [
    dict(date="2026-11-26", stage="비교", title="kordoc 결과(동료 변환본)와 우리 방식 파싱 비교",
         process=["같은 1권 106쪽에 대해 동료가 kordoc으로 변환한 Markdown과 우리 합본을 비교", "정답 2쪽 CER, 93쪽 표 칸 정확도, 같은 108문항 답변 점수 비교"],
         results=["본문 CER: kordoc 26쪽 1.3% / 우리 13.1%, 30쪽 1.2% / 6.9%", "93쪽 표 데이터 칸: 우리 70/70, kordoc 60~62/70 ('-' 칸 13/13 vs 5/13)",
                  "표 질문: kordoc HTML 표 19/25, 우리 24/25 → 표 모양(HTML vs Markdown)이 점수를 좌우"],
         conclusion="본문 글자는 kordoc, 표·그림은 우리 방식이 낫다", images=[(OK + r"\첨부\01_본문_CER.png", "본문 CER"), (OK + r"\첨부\03_표93_정확도.png", "93쪽 표 정확도"), (OK + r"\첨부\05_답변_비교_v2.png", "답변 비교(v2)")]),
    dict(date="2026-11-26", stage="비교", title="kordoc 직접 설치·오프라인 실행·Markdown 표(gfm) 재변환",
         process=["kordoc v4.25.20을 이 PC에 설치, 첫 실행에서만 OCR 모델을 내려받음", "네트워크를 막고(block-net) 106쪽을 쪽별로 재변환(--ocr --table-format gfm)"],
         results=["인터넷 차단 상태에서 정상 동작", "gfm 표로 바꾸자 표 질문 19 → 24/25", "그림 질문은 0/19 (그림 조각·이미지 없음)"],
         conclusion="kordoc도 처음 모델 다운로드 후에는 오프라인 동작. 지식베이스에는 Markdown 표가 유리", images=[(OK + r"\첨부\06_답변_비교_v4.png", "답변 비교(v4)"), (OK + r"\첨부\04_검색_비교.png", "검색 비교")]),
    dict(date="2026-11-26", stage="비교", status="정정", title="[정정] kordoc 제목(H1/H2) 인식 확인",
         process=["kordoc이 제목(#)으로 표시한 64곳을 원본과 대조"],
         results=["진짜 제목은 5개(제N절)뿐, 나머지 약 59개는 그림 안 글자·잡음", "'1. 계통 개요', '가.' 같은 번호 제목은 인식 못 함"],
         conclusion="앞서 'kordoc이 제목을 잘 읽는다'고 한 것은 틀림 — 스캔본에서는 제목 정보를 쓰지 않음", images=[(OK + r"\이미지 비교\p010_비교.png", "10쪽 — 그림 안 글자를 제목으로 잘못 표시")]),
    dict(date="2026-11-26", stage="비교", title="원본 vs kordoc vs 우리 방식 이미지 비교 (9쪽)",
         process=["본문·제목·그림·표 유형별 9쪽을 골라 원본 스캔과 세 결과를 나란히 배치"],
         results=["26쪽: kordoc은 마지막 문장까지 읽고 띄어쓰기 유지, 우리는 끝 줄 누락", "93쪽: 표는 우리가 '-'까지 복원, kordoc은 빈 칸"],
         conclusion="사람이 눈으로 확인한 결과도 '본문 kordoc, 표·그림 우리'와 일치", images=[(OK + r"\이미지 비교\p026_비교.png", "26쪽 비교"), (OK + r"\이미지 비교\p093_비교.png", "93쪽 비교")]),
    dict(date="2026-11-26", stage="오프라인", title="우리 방식 오프라인 재실행 (구성요소별)",
         process=["OCR: 파이썬 소켓 차단 후 106쪽 재실행", "Docling: --network none 컨테이너에서 10쪽", "임베딩·리랭커: 인터넷 없는 내부 도커 네트워크에서 새로 기동"],
         results=["OCR 106쪽 글줄 기존과 완전히 같음 (7.6분)", "Docling 영역 IoU 1.0", "임베딩 코사인 1.0, 리랭커 점수 동일"],
         conclusion="구성요소별로는 오프라인 동작 확인. 전체 한 번에(끝에서 끝까지)와 Dify 자체는 미확인 — Ollama 방화벽 규칙에 관리자 권한 필요", images=[(OF + r"\01_오프라인_확인_요약.png", "오프라인 확인 요약")]),
    dict(date="2026-11-26", stage="조합", title="조합 시험 — 본문은 kordoc, 표·그림은 우리 방식",
         process=["kordoc을 오프라인으로 쪽별 실행해 글줄 글자+위치를 받음(--ocr-lines --format json)", "그림·표 영역 안 글줄은 빼고 우리 표·그림 조각을 끼워 넣음", "같은 108문항 + OCR 누락 질문 20개로 답변 비교"],
         results=["본문 CER 26쪽 13.1% → 0.7%, 30쪽 6.9% → 0.7%", "108문항: 우리 96 / kordoc gfm 78 / 조합 95 (v2)", "그림 질문 kordoc 0/19 → 조합 14/19", "OCR 누락 질문 20개: 우리 3, kordoc 16, 조합 17"],
         conclusion="최종 방식 확정: 본문 kordoc + 표·그림 우리 + 구조분리 1024 + 벡터·리랭커 + gemma3n:e4b + 프롬프트 v4",
         images=[(OC + r"\p026_우리vs조합.png", "26쪽 우리 vs 조합"), (OC + r"\01_답변비교_v2.png", "답변 비교"), (OC + r"\02_OCR누락질문_비교.png", "OCR 누락 질문 비교")]),
    dict(date="2026-11-27", stage="검증", title="우리 OCR이 본문 줄을 놓치는 쪽 확인 (우리 vs kordoc)",
         process=["쪽마다 kordoc이 읽은 줄이 우리 결과에 있는지 글자 비교(60% 미만 = 놓침)"],
         results=["우리 OCR: 63쪽에서 197줄 놓침 (1,410줄 vs 1,566줄). 가장 심한 25쪽 8줄", "kordoc만 놓친 진짜 글줄은 0줄", "해상도·검출 크기를 바꿔도 개선 안 됨 (원인 미확인)"],
         conclusion="본문을 kordoc으로 쓰는 근거", images=[(OQ + r"\val_ours_p025.png", "25쪽 — 빨간 상자 = 우리 OCR이 놓친 줄")]),
    dict(date="2026-11-27", stage="검증", title="파싱 품질 자동점검 (정답 없이 쪽별 점검)",
         process=["8가지 점검: 읽지 못한 글줄, OCR 확신 낮음, 두 OCR 판독 다름, 이상 글자, 표 점검, 캡션 번호, 캡션 없는 그림, 쪽 번호", "먼저 우리 OCR의 알려진 누락으로 점검 자체를 시험", "최종 조합 결과에 적용하고 걸린 쪽을 원본과 대조"],
         results=["점검 신뢰도: 놓친 줄이 있는 63쪽 중 61쪽(97%)을 정답 없이 찾음, 잘못 건 쪽 2", "의심 쪽 106 → 31쪽, 그중 실제 오류 9쪽", "오류: 글자 오독 5쪽(H2O→H2이 등), 캡션 오독·누락 3쪽, 표 구조 1쪽(93쪽)",
                  "조합 코드 버그 발견: 그림 영역 글줄을 빼면서 캡션까지 지움(102쪽)"],
         conclusion="사람은 의심 쪽 + 무작위 5쪽만 보면 됨. 다음: 조합 코드 캡션 수정, 오픈소스(Kiwi, jiwer·TEDS) 추가 검토",
         images=[(OQ + r"\val_ours_p025.png", "점검 시험 — 25쪽"), (OQ + r"\sus_p102.png", "102쪽 — 캡션 사라짐"), (OQ + r"\sus_p093.png", "93쪽 — 표 점검에 걸림")]),
]
for i, e in enumerate(NEW):
    e.setdefault("status", "완료"); e["no"] = len(ex) + 1
    e["images"] = [{"path": p, "caption": c} for p, c in e["images"]]
    ex.append(e)
os.makedirs(r"C:\lyn\dify-lab\report", exist_ok=True)
json.dump(ex, open(r"C:\lyn\dify-lab\report\experiments.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
miss = [(e["no"], im["path"]) for e in ex for im in e["images"] if not os.path.exists(im["path"])]
print("entries", len(ex), "images", sum(len(e["images"]) for e in ex), "missing", miss)
