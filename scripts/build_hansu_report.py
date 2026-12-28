"""One-page HTML report of the scanned-PDF experiment: viewer/hansu_report.html
Reads: RAG_스캔문서_실험기록.xlsx (단계별 계획, 개선이력), data/hansu/figure_eval_*.json, figure_chunks.jsonl, ocr/gt/table scores."""
import glob, html, json, os, re, statistics, sys
sys.path.insert(0, r'C:\lyn\dify-lab\scripts')
import report_detail, dify_diagram
from openpyxl import load_workbook

D = r"C:\lyn\dify-lab"; H = f"{D}/data/hansu"
esc = html.escape
wb = load_workbook(f"{D}/RAG_스캔문서_실험기록.xlsx", data_only=True)


def sheet_rows(name):
    ws = wb[name]; rows = [[("" if c is None else str(c)) for c in r] for r in ws.iter_rows(values_only=True)]
    return rows[0], [r for r in rows[1:] if any(x.strip() for x in r)]


def table(head, rows, cls=""):
    return f'<table class="{cls}"><thead><tr>' + "".join(f"<th>{esc(h)}</th>" for h in head) + "</tr></thead><tbody>" + \
           "".join("<tr>" + "".join(f"<td>{esc(str(c)).replace('&lt;b&gt;','<b>').replace('&lt;/b&gt;','</b>')}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>"


# ---------- figure evaluation
chunks = {json.loads(l)["image_url"]: json.loads(l) for l in open(f"{H}/figure_chunks.jsonl", encoding="utf-8")}
norm = lambda s: re.sub(r"[^가-힣A-Za-z0-9]", "", s or "")
title = {u: norm(re.sub(r"^[^가-힣A-Za-z]*(그림|표)?\s*\d*\s*[-−–]?\s*\d*\s*[\]〕)]?", "", c["caption"] or "")) for u, c in chunks.items()}


def same_title(a, b):
    ta, tb = title.get(a, ""), title.get(b, "")
    return a != b and len(ta) >= 5 and len(tb) >= 5 and (ta in tb or tb in ta)


models, evals = [], {}
for f in sorted(glob.glob(f"{H}/figure_eval_*.json")):
    r = json.load(open(f, encoding="utf-8")); m = r[0]["model"]; models.append(m); evals[m] = r
order = [m for m in ("gemma3n:e4b", "phi4-mini", "qwen3:4b") if m in evals]
summ = {}
for m in order:
    r = evals[m]; fig = [x for x in r if x["type"] == "figure"]; par = [x for x in r if x["type"] == "figure_paraphrase"]; neg = [x for x in r if x["type"] == "negative"]
    lenient = lambda x: x["hit"] or any(same_title(x["expect"], u) for u in x["images"])
    summ[m] = {"n": len(r), "fig_n": len(fig), "fig_hit": sum(x["hit"] for x in fig), "fig_len": sum(lenient(x) for x in fig),
               "fig_extra": sum(1 for x in fig if x["extra"]), "par_n": len(par), "par_hit": sum(x["hit"] for x in par), "neg_n": len(neg),
               "neg_img": sum(1 for x in neg if x["images"]), "neg_ref": sum(x["refusal"] for x in neg), "err": sum(1 for x in r if x["answer"].startswith("[ERROR]") or not (x.get("final", x["answer"]) or "").strip()),
               "sec": round(statistics.mean(x["sec"] for x in r), 1)}


def step456_section():
    R = json.load(open(f"{H}/chunk_exp_results.json", encoding="utf-8"))
    names = {"C1_합본_512": "합본 512", "C2_합본_1024": "합본 1024", "C3_구조분리_1024": "구조분리 1024", "C4_합본_부모자식": "합본 부모-자식(1024/256)"}
    rows = []
    for k, v in R.items():
        c, mode = k.split("|")
        def hit(st, n):
            pos = [x for x in v if x["type"] != "unanswerable" and x["set"] == st]
            return sum(1 for x in pos if x["rank"] and x["rank"] <= n), len(pos)
        a1, an = hit("basic", 1); h1, hn = hit("hard", 1); a5, _ = hit("basic", 5); h5, _ = hit("hard", 5)
        rows.append((names.get(c, c), "검색만" if mode == "semantic" else "검색+rerank", f"{a1}/{an}", f"{a5}/{an}", f"{h1}/{hn}", f"{h5}/{hn}"))
    t1 = table(["청킹 방식", "검색 방식", "기본 25문항 hit@1", "기본 hit@5", "어려운 16문항 hit@1", "어려운 hit@5"], rows, "num")
    runs = [("gemma3n:e4b", "v1", 3, "answer_eval_gemma3n_e4b"), ("qwen3:4b", "v1", 3, "answer_eval_qwen3_4b"), ("gemma3n:e4b", "v2", 3, "answer_eval_gemma3n_e4b_v2"),
            ("gemma3n:e4b", "v2", 4, "answer_eval_gemma3n_e4b_v2_k4"), ("gemma3n:e4b", "v2", 5, "answer_eval_gemma3n_e4b_v2_k5"), ("qwen3:4b", "v2", 4, "answer_eval_qwen3_4b_v2_k4")]
    rows2 = []
    for m, pv, k, fn in runs:
        if not os.path.exists(f"{H}/{fn}.json"): continue
        r = json.load(open(f"{H}/{fn}.json", encoding="utf-8"))
        if len(r) < 46: continue   # run not finished
        cnt = lambda t: f"{sum(y['ok'] for y in r if y['type'] == t)}/{sum(1 for y in r if y['type'] == t)}"
        extra = sum(1 for y in r if y["type"] in ("body", "table") and y["images"])
        rows2.append((m, pv, k, cnt("body"), cnt("table"), cnt("figure"), cnt("unanswerable"), f"{sum(y['ok'] for y in r)}/{len(r)}", extra, sum(1 for y in r if y["empty"]), f"{statistics.mean(y['sec'] for y in r):.1f}"))
    t2 = table(["LLM", "프롬프트", "top_k", "본문", "표", "그림", "답 없음", "합계", "불필요 그림(본문·표 32개 중)", "빈 응답", "평균(초)"], rows2, "num")
    cs = json.load(open(f"{H}/chunk_stats.json", encoding="utf-8"))
    vrows = [
        ("합본 512", "합본(표·그림이 본문 흐름 안에 그대로)", "512", "10% (≈51자)", "빈 줄(쪽 경계) 기준으로 나눈 뒤 512 넘으면 더 쪼갬", cs["C1_합본_512"]),
        ("합본 1024", "합본(위와 같음)", "1024", "10% (≈102자)", "빈 줄 기준 → 1024 넘으면 더 쪼갬", cs["C2_합본_1024"]),
        ("구조분리 1024", "합본에서 표 블록·그림 블록을 따로 떼어 별도 문단(빈 줄)으로 만든 것", "1024", "10% (≈102자)", "빈 줄 기준 → 표 1개·그림 1개는 항상 따로 시작", cs["C3_구조분리_1024"]),
        ("합본 부모-자식", "합본(합본 512·1024와 같음)", "부모 1024 / 자식 256", "설정 안 함", "부모(큰 조각)는 1024, 검색은 자식(작은 조각, 줄 단위)로 하고 답변에는 부모를 넘김", cs["C4_합본_부모자식"]),
    ]
    rows3 = []
    for nm, src, size, ov, rule, st in vrows:
        extra = f" (자식 {st['child_n']}개, 평균 {st['child_avg']}자·최대 {st['child_max']}자)" if st["child_n"] else ""
        rows3.append((nm, src, size, ov, rule, f"{st['n']}개", f"평균 {st['avg']}자 · 최대 {st['max']}자{extra}"))
    t0 = table(["이름", "넣은 문서", "한 조각 최대 크기(Dify '최대 청크 길이')", "겹침(오버랩)", "자르는 규칙", "만들어진 조각 수", "실제 조각 크기"], rows3)
    return t0, t1, t2

# ---------- sections
DIFY_USE = {"1": "사용 안 함", "2": "사용 안 함", "3": "사용 안 함", "4": "사용 안 함", "5": "<b>첫 사용</b> (처리는 Dify 밖. 만든 그림 조각 52개를 Dify에 넣고 챗 화면에서 그림 출력만 확인)",
            "6": "사용 안 함", "7": "사용 안 함", "8": "<b>사용</b> (지식베이스 4~5개 구축)", "9": "<b>사용</b> (검색 테스트)", "10": "<b>사용</b> (챗 앱)", "11": "-", "12": "-"}

timeline = [
    ("1", "0. 문서 진단", "PDF를 열어 글자 레이어, 해상도, 이미지 비율 확인", "106쪽·120MB, 글자 0자인 순수 스캔 → 기본 파서로 추출 불가", "완료"),
    ("2", "1. 전처리", "원본 / 이진화 비교(정답 5쪽과 대조)", "이진화가 오히려 나빠서 원본 채택", "완료"),
    ("3", "2. OCR", "RapidOCR로 29쪽 표본 → 나머지 77쪽 (총 106쪽)", "쪽당 약 18초, 한글 본문 대부분 인식. 줄 누락·띄어쓰기 소실은 남음", "완료"),
    ("4", "3-a. 표", "Docling으로 표 구조·위치 + 선 검출 + 직접 OCR 글자 결합", "표 12개 구조화(p93 칸 일치 84%). 병합 셀 오류 일부 남음", "완료"),
    ("5", "3-b. 그림", "그림 영역 탐지 → 캡션·그림 안 글자 추출 → 그림 단위 묶음 + 이미지 링크", "그림 52개, 캡션 87%. Dify 채팅에서 사진 출력 확인", "완료"),
    ("6", "합본 만들기", "본문+표+그림을 쪽 단위 하나의 문서로 합침 (아래 합본 절 참조)", "106쪽 합본 완료(약 130KB)", "완료"),
    ("7", "질문 세트", "본문·표·그림·답 없음 질문 46개와 정답 근거 작성", "근거 문구를 합본에서 확인", "완료"),
    ("8", "4. 청킹 비교", "합본 512 / 1024 / 부모-자식 / 구조분리 1024를 Dify 지식베이스로 구축", "구조분리 1024가 가장 좋음(검색 41/41)", "완료"),
    ("9", "5. 검색 비교", "검색만 vs 검색+rerank", "rerank가 1순위 정확도를 올림", "완료"),
    ("10", "6. 답변 생성", "gemma3n / qwen3로 답변, 프롬프트·top_k 조정", "gemma3n 43/46, 불필요 그림 첨부 11→1~2건", "1차 완료"),
    ("11", "7. 그림 자체 검색(Visual RAG)", "ColPali 등 그림을 직접 검색", "8GB GPU 여유 부족으로 보류", "보류"),
    ("12", "이후", "병합 셀 표, 캡션 누락, 환각 억제, 같은 방법으로 2·3권 처리", "아직 하지 않음", "예정"),
]

plan_h, plan_r = sheet_rows("단계별 계획")
imp_h, imp_r = sheet_rows("개선이력")
imp_r = [r for r in imp_r if r[0].strip().isdigit()]
models_tbl = [
    ("답변 생성 LLM", "gemma3n:e4b (Ollama)", "Dify 시험용 채팅 앱의 기본 LLM. 그림 출력 시험과 6단계 답변 평가에 사용", "그림 출력 시험, 6단계 답변"),
    ("답변 생성 LLM(비교)", "phi4-mini, qwen3:4b (Ollama)", "이번 비교 시험에서만 번갈아 연결. qwen3는 thinking 모델이라 응답이 느리거나 비는 경우가 있을 수 있음", "그림 출력 시험(비교)"),
    ("임베딩", "BAAI/bge-m3 (TEI, GPU)", "문서·질문을 벡터로 변환", "검색"),
    ("리랭커", "BAAI/bge-reranker-v2-m3 (TEI, GPU)", "검색 후보 재정렬", "검색"),
    ("OCR", "RapidOCR PP-OCRv5 한국어 (ONNX, CPU)", "글자 인식. LLM이 아님", "본문·표·그림 글자"),
    ("레이아웃/표 탐지", "Docling (layout heron, TableFormer)", "그림·표 영역과 표 구조 탐지. 표 글자 인식은 쓰지 않고 구조·좌표만 사용", "표·그림 판정"),
    ("Docling 내부 OCR", "EasyOCR 한국어(korean_g2)", "Docling 단독 표 시험에서만 사용", "표(비교)"),
    ("비전 모델(그림 이해)", "사용하지 않음", "그림 내용 설명은 만들지 않음. 캡션과 그림 안 글자만 사용", "-"),
]
key_results = [
    ("문서 진단", "106쪽·120MB 순수 스캔(글자 레이어 0자). Dify 기본 파서로는 추출 불가", "OCR이 첫 관문"),
    ("전처리", "이진화는 정답 5쪽 비교에서 오히려 악화(본문 CER 27.4% 대 원본 10.0%)", "미채택. 처음 2쪽 육안 판단은 정정"),
    ("OCR", "RapidOCR 원본 200dpi 쪽당 약 18초(CPU). 한글 본문 대부분 인식, 줄 누락·띄어쓰기 소실", "채택"),
    ("표 판정", "Docling 레이아웃으로 확인된 표 12쪽 모두 탐지, 오판정 3쪽(목차). 선 기반은 오판정 5쪽", "Docling 레이아웃 기본"),
    ("표 구조+글자", "p93 표 70칸 정확 일치: Docling 단독 57% → 결합B 84% → \"-\" 복원 후 100%(70/70, 머리글은 2/7). 복잡한 표는 선 기반 칸 검출로 빈 칸 감소(p97 56→24%). 표 12개 중 97·99쪽에서 \"-\" 13칸 추가 복원", "결합B + 선 기반 칸 검출 + \"-\" 복원"),
    ("그림", "그림 52개(48쪽)에서 캡션 87% 읽힘, 그림 안 글자 1,047줄, 그림 단위 묶음 52개", "그림 이미지 파일 + 이미지 링크 포함"),
    ("그림 출력", "Dify 채팅 화면에서 그림 표시 확인(사용자). 아래 시험으로 범위 확대", "아래 참조"),
    ("합본", "106쪽 본문 OCR + 표 구조화(12개) + 그림 조각(52개)을 쪽 단위로 합친 문서(약 130KB). 표·그림 영역과 겹치는 본문 줄은 제거", "채택"),
    ("4 청킹", "질문 41개 검색 hit@5: 합본512 35 / 합본1024 38 / 부모-자식 37 / 구조분리1024 41. 어려운 16문항은 구조분리 16/16", "구조분리 1024(표·그림을 별도 문단)"),
    ("5 검색", "rerank는 순위(hit@1)를 올림(어려운 16문항 6~12 → 9~14). 못 찾던 것을 찾아 주지는 못함", "vector + rerank"),
    ("6 답변", "gemma3n:e4b 43/46, 프롬프트 개선으로 불필요 그림 11→1~2건. top_k 3·4·5는 총점 43/46 동점(오답 유형만 다름)", "프롬프트 v2 + top_k 4"),
]
gt = json.load(open(f"{H}/gt_scores.json", encoding="utf-8"))


def eval_section():
    if not order: return "<p>그림 출력 시험 결과 파일이 아직 없습니다.</p>"
    head = ["LLM", "질문 수", "그림 질문 정답(엄격)", "그림 질문 정답(같은 제목 그림 허용)", "엉뚱한 그림도 붙은 그림 질문", "바꿔 말한 질문 정답", "그림 필요 없는 질문", "그 중 그림이 붙음(나쁨)", "그 중 '찾을 수 없다' 거절", "최종 답변이 빈 응답/오류", "평균 응답(초)"]
    rows = []
    for m in order:
        s = summ[m]
        rows.append([m, s["n"], f'{s["fig_hit"]}/{s["fig_n"]} ({s["fig_hit"]/max(1,s["fig_n"]):.0%})', f'{s["fig_len"]}/{s["fig_n"]} ({s["fig_len"]/max(1,s["fig_n"]):.0%})', f'{s["fig_extra"]}/{s["fig_n"]}',
                     f'{s["par_hit"]}/{s["par_n"]}', s["neg_n"], f'{s["neg_img"]}/{s["neg_n"]}', f'{s["neg_ref"]}/{s["neg_n"]}', f'{s["err"]}/{s["n"]}', s["sec"]])
    out = table(head, rows, "num")
    base = evals[order[0]]
    # per-question matrix
    mh = "".join(f"<th>{esc(m)}</th>" for m in order)
    body = []
    for i, q in enumerate(base):
        cells = ""
        for m in order:
            r = evals[m][i] if i < len(evals[m]) else None
            if r is None: cells += '<td class="na">-</td>'; continue
            if q["type"] == "negative":
                bad = bool(r["images"]); cells += f'<td class="{"bad" if bad else "ok"}" title="{esc(r["answer"][:300])}">{"그림 붙음" if bad else ("거절" if r["refusal"] else "그림 없음")}</td>'
            else:
                st = "ok" if r["hit"] else ("mid" if any(same_title(q["expect"], u) for u in r["images"]) else "bad")
                lab = "정답" if r["hit"] else ("같은 제목 그림" if st == "mid" else ("엉뚱한 그림" if r["images"] else "그림 없음"))
                cells += f'<td class="{st}" title="{esc(r["answer"][:300])}">{lab}{" +추가" if r["extra"] and r["hit"] else ""}</td>'
        th = f'<img class="th" src="../data/hansu/figure_img/{os.path.basename(q["expect"] or "")}">' if q["expect"] else ""
        body.append(f'<tr><td>{i+1}</td><td>{esc(q["type"])}</td><td>{esc(q["q"])}</td><td>{th}</td>{cells}</tr>')
    out += f'<h3>질문별 결과 (칸에 마우스를 올리면 답변 앞부분이 보입니다)</h3><table class="mx"><thead><tr><th>#</th><th>유형</th><th>질문</th><th>정답 그림</th>{mh}</tr></thead><tbody>{"".join(body)}</tbody></table>'
    return out


css = report_detail.CSS + dify_diagram.CSS + """body{font-family:system-ui,'Malgun Gothic',sans-serif;margin:0;background:#f5f6f8;color:#222;line-height:1.55}.w{max-width:1250px;margin:0 auto;padding:16px}
h1{margin:0 0 4px}h2{margin:30px 0 8px;border-bottom:2px solid #1f3864;padding-bottom:4px;color:#1f3864}h3{margin:18px 0 6px}
table{border-collapse:collapse;width:100%;background:#fff;font-size:13px;margin:6px 0}th{background:#1f3864;color:#fff;padding:5px 7px;text-align:left}td{border:1px solid #ddd;padding:4px 7px;vertical-align:top}
.note{background:#fff8e1;border:1px solid #f0d98c;padding:8px 12px;border-radius:6px;font-size:13px;margin:8px 0}.ok{background:#d9f2d9}.mid{background:#fff3c4}.bad{background:#fbd0d0}.na{color:#aaa}
.th{height:46px;border:1px solid #ccc}.mx td{font-size:12px}.num td{text-align:center}.small{font-size:12px;color:#666}nav a{margin-right:12px}"""
t456z, t456a, t456b = step456_section()
html_doc = f"""<!doctype html><meta charset="utf-8"><title>스캔 PDF RAG 실험 정리</title><style>{css}</style><div class="w">
<h1>스캔 PDF RAG 실험 정리</h1><div class="small">대상: 한수원_신입계통기초1(표준형)1.pdf · 원자력계통기초 I · 106쪽 · 순수 스캔 · 로컬 환경(문서는 외부로 나가지 않음) · 상세 기록은 엑셀 RAG_스캔문서_실험기록.xlsx</div>
<nav><a href="#timeline">진행 순서</a><a href="#detail">단계별 상세(이미지)</a><a href="#models">사용한 모델</a><a href="#steps">단계별 결과</a><a href="#improve">개선 이력</a><a href="#figeval">그림 출력 시험</a><a href="#merged">합본</a><a href="#step456">청킹·검색·답변</a><a href="#improve2">개선 시험</a><a href="#limits">한계</a><a href="hansu_qa.html"><b>질문·답변 모음</b></a><a href="#links">화면 모음</a><a href="#dify">Dify 설명</a><a href="#oss">오픈소스</a></nav>
<div class="note"><b>이 보고서는 무엇인가</b><br>스캔만 되어 있는 회사 PDF(원자력계통기초 I, 106쪽)를 <b>로컬 RAG(문서를 찾아 질문에 답하는 시스템)에 넣기 위해</b>, 단계마다 방법을 바꿔 가며 비교한 <b>실험 결과 보고서</b>입니다. 각 단계에서 무엇을 했고, 왜 비교했고, 결과가 어땠고, 무엇을 고쳤는지를 담았습니다. 문서는 이 PC 밖으로 나가지 않았습니다. 상세 기록은 엑셀 RAG_스캔문서_실험기록.xlsx에 있습니다.</div>
<h2 id="timeline">0. 지금까지 진행한 순서</h2>{table(["순서","단계","한 일","결과","상태","Dify 사용"], [tuple(r) + (DIFY_USE.get(r[0], ""),) for r in timeline])}
<p class="small">회색 "예정/보류"는 아직 하지 않은 것입니다. 단계 번호는 실험 기획표의 번호입니다.</p>
{report_detail.detail_html()}
<h2 id="models">1. 사용한 모델·도구</h2>{table(["역할","모델/도구","설명","쓰인 곳"], models_tbl)}
<div class="note"><b>LLM은 답변을 만들 때만</b> 씁니다. OCR, 표·그림 탐지, 임베딩, 리랭커는 LLM이 아닙니다. 표·그림을 읽는 데 LLM이나 비전 모델은 쓰지 않았습니다.</div>
<h2 id="steps">2. 단계별 핵심 결과</h2>{table(["단계","핵심 결과","판정"], key_results)}
<p class="small">OCR 정확도(정답 5쪽, 직접 옮겨 적은 정답이며 사용자 검수 후): 본문 CER 원본 {(gt['26']['raw']['CER']+gt['30']['raw']['CER'])/2:.1%} / 이진화 {(gt['26']['bin']['CER']+gt['30']['bin']['CER'])/2:.1%} (p26, p30 2쪽 평균, 표본 매우 작음).</p>
<h2 id="improve">3. 개선 이력 (문제 → 원인 → 방법 → 결과)</h2>{table(imp_h, imp_r)}
<h2 id="figeval">4. 그림 출력 시험 (Dify 채팅 앱 · 그림 묶음 52개 지식베이스)</h2>
<div class="note">질문 56개: 캡션 제목으로 만든 그림 질문 44개 + 바꿔 말한 질문 4개 + 그림이 필요 없는 질문 8개. <b>그림 질문은 캡션 제목을 그대로 쓰므로 검색에 유리한 조건</b>입니다. 같은 제목의 그림이 2개 이상인 경우(증기발생기, 원자로냉각재펌프 등)는 '엄격' 정답에서 틀린 것으로 세고 '같은 제목 그림 허용'에서는 맞는 것으로 셉니다. 이 지식베이스는 그림 묶음뿐이라 본문 질문에는 답할 수 없습니다.</div>
{eval_section()}
<div class="note"><b>모델 비교 해석</b><br>
· <b>gemma3n:e4b</b>: 그림 질문을 모두 맞히고 빠릅니다(평균 약 2초). 다만 <b>그림이 필요 없는 질문에서 "찾을 수 없다"고 하면서 그림을 붙이는 경우</b>가 있고, 문서에 없는 내용을 그럴듯하게 답한 경우도 있습니다('이 문서의 저자는 누구야?'에 구체적 기관 이름을 답함, 근거 쪽 확인 안 함).<br>
· <b>qwen3:4b</b>: 최종 답을 내놓은 경우에는 정확합니다. 그러나 <b>생각 과정(&lt;think&gt;, 영어)이 길어서 토큰 한도 안에 답을 못 쓰는 경우가 절반 가까이</b> 있고, 응답이 약 10배 느립니다(평균 약 24초). 그림이 필요 없는 질문에서는 거절을 더 잘 지켰습니다. Dify 앱에서는 이 모델의 num_predict 상한이 2,048이라 더 늘릴 수 없었습니다(이전 하천 실험은 3,500 사용).<br>
· 이 시험은 <b>질문이 캡션 제목을 그대로 쓰는 쉬운 조건</b>이고 지식베이스도 그림 묶음뿐입니다. 본문·표가 섞인 전체 지식베이스에서의 비교는 아직 하지 않았습니다.</div>
<h2 id="merged">5. 합본이란 (본문+표+그림을 한 문서로 합친 것)</h2>
<div class="note">스캔 PDF는 글자를 따로 읽어야 합니다. 본문 글자(OCR), 표(구조화한 표), 그림(캡션·그림 안 글자·이미지 링크)을 따로 만든 뒤, <b>쪽 순서대로 하나의 텍스트 문서</b>로 합친 것이 합본입니다. RAG 지식베이스에는 이 합본을 넣습니다.</div>
<ul><li>쪽마다 <code>[문서 N쪽]</code> 머리표를 붙여 출처 쪽을 알 수 있게 했습니다.</li>
<li>표와 그림 영역 안에 걸친 본문 OCR 줄은 <b>빼서</b> 같은 내용이 두 번 들어가지 않게 했습니다.</li>
<li>표는 <code>[표 구조화]</code> 아래 Markdown 표로, 그림은 <code>[문서 N쪽 그림] 캡션 | 그림 안 글자 …</code>와 <code>![그림](http://127.0.0.1:8099/….png)</code> 이미지 링크로 들어갑니다.</li>
<li>청킹 비교의 <b>구조분리</b> 버전은 표와 그림 블록을 별도 문단(빈 줄로 구분)으로 떼어 놓은 합본입니다.</li>
<li>규모: 106쪽, 약 130KB, 표 12개·그림 52개. 파일: data/hansu/merged_all.txt, 쪽별 data/hansu/merged/pNNN.txt, 구조분리 data/hansu/merged_struct.txt</li>
<li>알려진 한계: 본문 띄어쓰기 소실, 잡음 줄("[이]" 등) 일부, 병합 셀 표 오류</li></ul>
<h3>예: 93쪽 합본 일부</h3><pre style="background:#fff;border:1px solid #ccc;padding:8px;font-size:12px;overflow:auto">{esc(open(f"{H}/merged/p093.txt", encoding="utf-8").read()[:900])}</pre>
<h2 id="step456">6. 청킹·검색·답변 평가 (질문 46개 · 구조분리 합본)</h2>
<div class="note">질문 46개: 본문 17 · 표 15 · 그림 9(사진 출력 필요) · 답 없음 5. 기본 25 + 어려운 16(말 바꿔 묻기, 표 칸, 설명형 그림 요청) + 답 없음 5. 정답 근거 문구는 합본에서 띄어쓰기를 무시하고 확인했습니다. 검색은 Dify 검색 테스트(상위 5개)로 측정했고 LLM은 쓰지 않았습니다.</div>
<h3>6-0. 청킹 방식이 무엇인가 (합본 512 / 합본 1024 / 구조분리 1024 / 부모-자식)</h3>
<div class="note"><b>청킹(chunking)</b>은 긴 문서(합본, 약 13만 자)를 검색하기 좋은 <b>작은 조각</b>으로 자르는 일입니다. 질문이 들어오면 이 조각들 중에서 비슷한 것을 찾아 LLM에게 넘깁니다. 이름 뒤의 숫자는 <b>한 조각의 최대 길이</b>입니다(Dify 설정값 "최대 청크 길이"). 이번 측정에서 실제 조각의 최대 길이가 511자·1021자로 나왔으므로 이 설정은 <b>글자 수 기준</b>으로 적용된 것으로 보입니다(Dify 내부 계산 방식을 직접 확인한 것은 아니고 측정값으로 추정). 즉 "합본 512"는 합본을 <b>한 조각 최대 512자</b>로 자른 것, "합본 1024"는 최대 1024자로 자른 것입니다.<br>
<b>겹침(오버랩)</b>은 앞 조각의 끝부분을 다음 조각 앞에 일부 중복해서 붙여, 경계에서 문장이 잘려도 내용이 이어지게 하는 설정입니다. 이번에는 <b>10%</b>로 두었습니다(512는 약 51자, 1024는 약 102자). 다만 실제로는 <b>빈 줄(문단·쪽 경계)에서 먼저 자르는 방식</b>이라, 한 문단이 최대 길이를 넘어 억지로 쪼개진 경우에만 겹침이 생깁니다. 합본 512에서 확인해 보니 이웃한 조각 199쌍 중 43쌍에서만 겹침이 있었고 평균 약 44자였습니다. 나머지는 쪽 경계에서 깔끔하게 나뉘어 겹침이 없습니다.<br>
<b>구조분리</b>는 크기가 아니라 <b>입력 문서를 다르게 만든 것</b>입니다. 합본에서는 표·그림이 본문 사이에 끼어 있어 한 조각에 본문과 섞이는데, 구조분리는 표 1개·그림 1개를 각각 별도 문단으로 떼어 놓아, 표나 그림이 항상 자기 조각의 맨 앞에서 시작하도록 했습니다. 그래서 조각 수가 합본 1024(109개)보다 많은 170개입니다.<br>
<b>부모-자식</b>은 검색은 작은 조각(자식, 평균 34자)으로 하고, 찾으면 그 자식이 속한 큰 조각(부모, 최대 1024자)을 통째로 LLM에게 넘기는 방식입니다.</div>
{t456z}
<h3>6-1. 청킹 × 검색 방식 (검색만 측정)</h3>
<div class="note"><b>표의 hit@N이란?</b> 질문을 하면 검색이 조각을 관련도 순으로 줄 세웁니다. <b>정답이 든 조각이 상위 N개 안에 있으면 "맞춤(hit)"</b>입니다. <b>hit@1</b>은 1등 조각에 정답이 있었다는 뜻(가장 엄격), <b>hit@5</b>는 상위 5개 안에 있었다는 뜻(가장 느슨)입니다. 숫자는 "맞춘 질문 수 / 전체 질문 수"입니다(예: 22/25는 25문항 중 22문항). hit@5가 높으면 정답 조각을 어쨌든 찾았다는 뜻이고, hit@1이 높으면 맨 위에 올렸다는 뜻입니다. 리랭커는 순위를 정교하게 만들어 hit@1을 올립니다. 실제 답변에는 상위 3~4개를 LLM에게 넘기므로 hit@3~4가 답변에 더 가깝습니다. 이 점수는 정답 근거 문구가 상위 조각에 글자로 들어 있는지만 보며, LLM이 제대로 답했는지는 6-2(답변 평가)에서 봅니다.<br>
<b>기본 25문항</b>은 문서 문구와 가까운 쉬운 질문(본문 12·표 8·그림 5), <b>어려운 16문항</b>은 말 바꿔 묻기·표 안의 특정 칸 묻기·설명형 그림 요청입니다.</div>{t456a}
<div class="note"><b>해석</b>: 기본 질문은 방식 간 차이가 작았지만 어려운 질문에서 <b>표·그림을 별도 문단으로 분리한 구조분리 1024</b>가 16/16으로 앞섰습니다(그림 4/4). rerank는 1순위 정확도를 올립니다.</div>
<h3>6-2. 답변 생성 (LLM · 프롬프트 · 상위 조각 수 top_k)</h3>{t456b}
<div class="note"><b>해석</b>: 프롬프트 v2(그림을 직접 요청한 경우에만 이미지 줄, 표는 행·열에서 값 찾기)로 gemma3n의 불필요한 그림 첨부가 크게 줄었습니다. 표 오답은 정답 표 조각이 상위 3개에 못 들어와서였고 top_k를 4~5로 늘리면 해결되지만 환각·그림 오선택이 1~2건 생겨 총점은 43/46으로 같습니다. LLM은 gemma3n:e4b와 qwen3:4b만 비교했습니다(phi4-mini는 이번 단계에서 제외). 질문이 46개라 1~2문항 차이는 우열의 근거로 삼기 어렵습니다. 채점은 정답 핵심어가 최종 답변(qwen3는 &lt;/think&gt; 이후)에 있는지로 하므로 같은 뜻의 다른 표현은 오답으로 셉니다.</div>
{report_detail.improve_html()}
<h2 id="limits">8. 한계와 남은 일</h2><ul>
<li>OCR 정확도(CER)는 정답을 만든 본문 2쪽뿐이고, 표 칸 정확도는 p93 한 표뿐입니다. 나머지는 빈 칸 비율 등 간접 지표입니다.</li>
<li>OCR 106쪽 전체와 합본은 완료했고, 4~6단계는 질문 46개로 1차 평가했습니다. 질문 수가 적어 모델·설정 간 1~2문항 차이는 우열의 근거가 되기 어렵습니다. 남은 오답: 환각(문서에 없는 값을 표에서 지어냄), 엉뚱한 그림 선택, 병합 셀 표 오류(p83·84·97), 캡션 잘림·누락.</li>
<li>그림 출력은 검색된 그림 묶음에 이미지가 있으면 같이 보여 주는 방식입니다. 질문과 무관한 그림이 붙을 수 있습니다(위 표 '그림 필요 없는 질문').</li>
<li>이미지 서버(127.0.0.1:8099)가 켜져 있어야 그림이 보입니다. Docling과 임베딩 서버를 동시에 켜면 메모리 부족으로 임베딩이 죽습니다.</li>
<li>그림 내용을 설명하는 비전 모델은 사용하지 않았습니다.</li></ul>
<h2 id="links">9. 화면 모음</h2><ul>
<li><a href="hansu_qa.html"><b>질문·답변 모음(실제 질문 98개와 챗봇 답변, 그림 포함)</b></a></li>
<li><a href="hansu_ocr.html">OCR 비교(스캔|이진화|원본)</a> · <a href="hansu_gt_review.html">정답 검수</a> · <a href="hansu_table_check.html">표 판정</a> · <a href="hansu_tables_all.html">표 12쪽 결과</a> · <a href="hansu_picture_check.html">그림 판정</a> · <a href="hansu_figures.html">그림 추출 결과</a> · <a href="hansu_step3.html">3단계 비교</a></li></ul>
<h2 id="dify">10. Dify와 지식베이스 (간단 설명)</h2>
<div class="note"><b>Dify</b>는 RAG(문서를 찾아 질문에 답하는 시스템)를 쉽게 만들어 주는 오픈소스 도구입니다. 이 실험에서는 <b>검색과 답변</b> 부분만 썼고, 스캔 PDF를 읽는 부분(OCR, 표·그림 처리)은 Dify 밖의 별도 프로그램이 했습니다. 이 PC의 Docker에서 실행했고 모델도 모두 PC 안에서 돌렸습니다.</div>
<div class="note"><b>지식베이스란</b>: 문서를 작은 조각으로 나눠 모아 두고, 질문과 <b>뜻이 비슷한 조각을 찾아 주는 저장소</b>입니다. 조각마다 뜻을 숫자 배열(벡터)로 바꿔 저장해 두는 <b>벡터 DB 방식</b>이고, 개념 사이의 관계를 선으로 이어 저장하는 <b>그래프 DB와는 다릅니다</b>. 그래서 "A와 B가 어떤 관계인가"처럼 여러 문서를 이어서 추론하는 질문보다는, 문서 안에서 해당 내용을 <b>찾아 주는</b> 질문에 맞습니다.</div>
<div class="dg"><h4>질문에 답하는 과정</h4><div class="row"><div class="bx x"><b>질문</b>예: 연료봉 전체 길이는?</div><div class="ar">▶</div><div class="bx g"><b>검색</b>지식베이스에서 뜻이 비슷한 조각을 찾고 관련도 순으로 다시 정렬</div><div class="ar">▶</div><div class="bx o"><b>답 만들기</b>찾은 조각을 LLM에게 주고 답 생성</div><div class="ar">▶</div><div class="bx"><b>답변</b>글 + (요청 시) 그림</div></div>
<div class="cap">지식베이스는 위 과정의 "검색" 단계가 쓰는 저장소입니다. 실험에서 바꿔 본 것은 조각을 자르는 방식, 가져올 조각 수, LLM, 프롬프트입니다.</div></div>
<h3>Dify가 꼭 필요한가?</h3>
<div class="note"><b>꼭 필요하지는 않습니다.</b> 청킹, 검색, LLM 호출은 직접 만들거나 다른 RAG 도구로도 할 수 있습니다. 이번에 쓴 이유는 (1) 실험 조건이 "가능하면 Dify 기본 기능"이었고, (2) 문서 업로드부터 챗 화면까지 이미 갖춰져 있어 방식만 바꿔 같은 질문으로 비교하기 쉬웠으며, (3) 로컬 모델(Ollama, TEI)을 PC 안에서 연결할 수 있었기 때문입니다. 아쉬웠던 점은 답변 후처리(그림 링크 점검)를 끼울 수 없고 일부 설정에 한도가 있었다는 것입니다. 핵심은 앞쪽의 OCR, 표·그림 처리, 합본이며 이 결과는 Dify 없이도 쓸 수 있습니다.</div>
<h2 id="oss">11. 이 실험에 쓴 오픈소스</h2>
<div class="note">모두 이 PC 안에서 실행했고 문서는 외부로 보내지 않았습니다. 라이선스 표기는 일반적으로 알려진 내용이며 <b>사내에서 정식으로 쓰기 전에 각 저장소에서 직접 확인</b>해야 합니다. 링크는 주소만 적었고 이 보고서를 만들면서 접속해 확인하지는 않았습니다.</div>
<table><thead><tr><th>역할</th><th>이름</th><th>링크</th><th>메모</th></tr></thead><tbody>
<tr><td>OCR(글자 인식)</td><td>RapidOCR (PP-OCRv5 한국어 모델, ONNX)</td><td><a href="https://github.com/RapidAI/RapidOCR">github.com/RapidAI/RapidOCR</a></td><td>모델은 PaddleOCR 계열. Apache-2.0으로 알려짐</td></tr>
<tr><td>OCR 모델 원천</td><td>PaddleOCR</td><td><a href="https://github.com/PaddlePaddle/PaddleOCR">github.com/PaddlePaddle/PaddleOCR</a></td><td>PP-OCRv5 모델 계열</td></tr>
<tr><td>OCR 실행 엔진</td><td>ONNX Runtime</td><td><a href="https://github.com/microsoft/onnxruntime">github.com/microsoft/onnxruntime</a></td><td>RapidOCR이 CPU에서 모델을 돌리는 데 사용</td></tr>
<tr><td>문서 레이아웃·표 구조</td><td>Docling</td><td><a href="https://github.com/docling-project/docling">github.com/docling-project/docling</a></td><td>그림·표 위치 탐지, 표 구조(TableFormer). MIT로 알려짐</td></tr>
<tr><td>Docling 서버</td><td>docling-serve</td><td><a href="https://github.com/docling-project/docling-serve">github.com/docling-project/docling-serve</a></td><td>컨테이너로 실행(쪽 단위 호출)</td></tr>
<tr><td>OCR(비교용)</td><td>EasyOCR</td><td><a href="https://github.com/JaidedAI/EasyOCR">github.com/JaidedAI/EasyOCR</a></td><td>Docling 내부 OCR로 표 비교 시험에만 사용</td></tr>
<tr><td>PDF 렌더·편집</td><td>PyMuPDF</td><td><a href="https://github.com/pymupdf/PyMuPDF">github.com/pymupdf/PyMuPDF</a></td><td>쪽을 이미지로 변환, 표지 관리번호 가리기. <b>AGPL-3.0 또는 상용 라이선스(이중 라이선스)로 알려져 있어 사내 배포·서비스화 전에 라이선스 검토 필요</b></td></tr>
<tr><td>이미지 처리</td><td>OpenCV, NumPy, Pillow</td><td><a href="https://github.com/opencv/opencv">github.com/opencv/opencv</a> · <a href="https://github.com/numpy/numpy">github.com/numpy/numpy</a> · <a href="https://github.com/python-pillow/Pillow">github.com/python-pillow/Pillow</a></td><td>이진화, 표 선 검출, 그림 자르기</td></tr>
<tr><td>RAG 플랫폼</td><td>Dify</td><td><a href="https://github.com/langgenius/dify">github.com/langgenius/dify</a></td><td>지식베이스, 청킹, 검색, 챗 앱. 자체 오픈소스 라이선스 조건이 있어 확인 필요</td></tr>
<tr><td>벡터 저장소</td><td>Weaviate</td><td><a href="https://github.com/weaviate/weaviate">github.com/weaviate/weaviate</a></td><td>Dify 컨테이너 구성에 포함된 벡터 DB</td></tr>
<tr><td>임베딩·리랭커 서버</td><td>Text Embeddings Inference (TEI)</td><td><a href="https://github.com/huggingface/text-embeddings-inference">github.com/huggingface/text-embeddings-inference</a></td><td>GPU 컨테이너로 두 모델 서빙</td></tr>
<tr><td>임베딩 모델</td><td>BAAI bge-m3</td><td><a href="https://huggingface.co/BAAI/bge-m3">huggingface.co/BAAI/bge-m3</a></td><td>문서·질문을 벡터로 변환</td></tr>
<tr><td>리랭커 모델</td><td>BAAI bge-reranker-v2-m3</td><td><a href="https://huggingface.co/BAAI/bge-reranker-v2-m3">huggingface.co/BAAI/bge-reranker-v2-m3</a></td><td>검색 결과 재정렬</td></tr>
<tr><td>LLM 실행</td><td>Ollama</td><td><a href="https://github.com/ollama/ollama">github.com/ollama/ollama</a></td><td>로컬에서 LLM 실행. MIT로 알려짐</td></tr>
<tr><td>LLM (답변 생성)</td><td>gemma3n:e4b</td><td><a href="https://ollama.com/library/gemma3n">ollama.com/library/gemma3n</a></td><td>최종 채택. 모델 사용 조건은 Google의 Gemma 약관을 따름</td></tr>
<tr><td>LLM (비교)</td><td>qwen3:4b</td><td><a href="https://ollama.com/library/qwen3">ollama.com/library/qwen3</a></td><td>비교 대상. Apache-2.0으로 알려짐</td></tr>
<tr><td>LLM (초기 시험)</td><td>phi4-mini</td><td><a href="https://ollama.com/library/phi4-mini">ollama.com/library/phi4-mini</a></td><td>그림 출력 시험에서만 사용, 이후 비교에서 제외</td></tr>
<tr><td>엑셀 기록</td><td>openpyxl</td><td><a href="https://pypi.org/project/openpyxl/">pypi.org/project/openpyxl</a></td><td>실험 기록·문서 목록 작성</td></tr>
</tbody></table>
<div class="small">그 밖에 Python 표준 라이브러리의 http.server를 그림 이미지 제공용 임시 웹서버로 사용했습니다.</div>
<div class="small">문서 내용이 들어 있어 이 PC에서만 열립니다.</div></div>"""
open(f"{D}/viewer/hansu_report.html", "w", encoding="utf-8").write(html_doc)
print("models evaluated:", order); print(json.dumps(summ, ensure_ascii=False, indent=1))
