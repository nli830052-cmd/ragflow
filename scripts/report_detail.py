"""Detailed per-step section (text + real images) for hansu_report.html. build_hansu_report.py imports detail_html()."""
import html, json, re, statistics

H = r"C:\lyn\dify-lab\data\hansu"
esc = html.escape


def md_table(path, rows=7):
    L = [l for l in open(path, encoding="utf-8").read().split("\n") if l.startswith("|") and not re.match(r"^\|[\s\-|]+\|$", l)][:rows]
    out = ['<table class="mx">']
    for i, l in enumerate(L):
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        tag = "th" if i == 0 else "td"
        out.append("<tr>" + "".join(f"<{tag}>{esc(c)}</{tag}>" for c in cells) + "</tr>")
    return "".join(out) + "</table>"


def bars(items, maxv, unit="", cls="b1"):
    out = ['<div class="bars">']
    for lab, v, txt in items:
        w = 0 if maxv == 0 else max(2, round(100 * v / maxv))
        out.append(f'<div class="br"><span class="bl">{esc(lab)}</span><span class="bt"><span class="bf {cls}" style="width:{w}%"></span></span><span class="bv">{esc(txt)}</span></div>')
    return "".join(out) + "</div>"


def fig(src, cap, w=330):
    return f'<figure><img src="hansu_overview/{src}" style="width:{w}px" alt="{esc(cap)}"><figcaption>{cap}</figcaption></figure>'


def step(num, title, why, did, result, body, limit):
    return (f'<div class="step"><div class="sh"><span class="sn">{num}</span>{title}</div>'
            f'<div class="sb"><p><b>왜 하나</b> {why}</p><p><b>무엇을 했나</b> {did}</p>{body}<p><b>결과</b> {result}</p><p class="lim"><b>한계·남은 문제</b> {limit}</p></div></div>')


def detail_html():
    cs = json.load(open(f"{H}/chunk_stats.json", encoding="utf-8"))
    fc = [json.loads(l) for l in open(f"{H}/figure_chunks.jsonl", encoding="utf-8")]
    f93 = next(c for c in fc if c["pdf_page"] == 93)
    qg = json.load(open(f"{H}/qa_graded.json", encoding="utf-8"))
    S = []
    # ---------- 0 diagnosis
    S.append(step("0", "문서 진단", "문서가 글자를 가진 PDF인지 사진만 담은 PDF인지에 따라 쓸 수 있는 도구가 전혀 달라지기 때문입니다.",
        "PDF를 열어 쪽수, 용량, 글자 레이어(PDF에 들어 있는 글자 데이터), 이미지 해상도를 쪽마다 확인했습니다(5쪽 간격 표본 22쪽).",
        "106쪽·120MB. 표본 22쪽 모두 <b>글자가 0자</b>인 순수 스캔(쪽마다 600dpi JPEG 사진 1장). Dify의 기본 문서 파서는 글자를 못 꺼내므로 사용할 수 없습니다. <b>OCR(사진 속 글자를 읽는 기술)이 모든 후속 단계의 출발점</b>이 됩니다.",
        '<div class="figs">' + fig("s0_scan_p26.png", "26쪽: 본문 위주의 스캔 쪽 (실제 PDF 렌더)", 300) + fig("s0_scan_p93.png", "93쪽: 표와 그림이 함께 있는 스캔 쪽 (실제 PDF 렌더)", 300) + "</div>",
        "표본은 22쪽이고 나머지 쪽의 글자 레이어는 직접 확인하지 않았습니다(OCR 때 106쪽 전체를 처리하면서 스캔임을 간접 확인)."))
    # ---------- 1 preprocessing
    S.append(step("1", "전처리: 원본 그대로 vs 이진화", "스캔본은 뒷면 글씨 비침, 음영 때문에 글자 읽기가 어려울 수 있어서 \"이미지를 깨끗하게 만들면 OCR이 좋아지는가\"를 확인했습니다.",
        "같은 쪽을 (1) 회색조 원본 (2) 배경 음영을 나눠 없애고 흑백으로 바꾼 이진화 두 가지로 OCR해, 직접 옮겨 적은 정답 텍스트와 비교했습니다(글자 오류율 CER, 낮을수록 좋음).",
        "<b>이진화가 오히려 나빴습니다.</b> 26쪽 본문 CER 원본 13.1% / 이진화 42.0%, 30쪽 원본 6.9% / 이진화 12.8%. 이진화 쪽은 글줄 통째로 빠지는 경우가 있었습니다(아래 비교). 그래서 <b>원본(회색조 200dpi)을 채택</b>했습니다. 처음에 \"2쪽은 육안으로 이진화가 낫다\"고 판단했던 것은 정답 비교 후 틀린 것으로 정정했습니다.",
        '<div class="figs">' + fig("s1_raw_crop.png", "원본 회색조 (26쪽 일부)", 440) + fig("s1_bin_crop.png", "이진화 후 (같은 부분, 실험에서 쓴 방식)", 440) + '</div>'
        '<table class="mx"><tr><th>정답(사람이 옮김)</th><th>원본 OCR</th><th>이진화 OCR</th></tr><tr><td>…핵연료재장전 작업 중 격납건물의 대기정화를 위하여 사용하고…</td><td>고 후 퍼지계통으로 구성된다대용적 퍼지계통은 핵연료재장전 작업 중 격납건물의 / 대기정화를 위하여 사용하고, …</td><td>(해당 줄이 인식 결과에서 빠짐: "…상실사" 다음 줄이 곧바로 "대기정화를 위하여…"로 이어짐)</td></tr></table>',
        "정답을 직접 만든 본문은 26쪽·30쪽 2쪽뿐이라 표본이 매우 작습니다(사용자 검수를 거친 정답). 표·그림 쪽(63, 70, 93쪽)은 글자 일치율이 다른 지표라 쪽마다 우열이 엇갈렸습니다."))
    # ---------- 2 OCR
    S.append(step("2", "OCR: RapidOCR로 106쪽 전체 읽기", "이 문서는 한글 본문과 영문 그림 라벨이 섞여 있어 한국어를 읽을 수 있고 PC 안에서 돌릴 수 있는 OCR이 필요했습니다.",
        "RapidOCR(PP-OCRv5 한국어 모델, CPU)로 29쪽 표본을 먼저 돌린 뒤 나머지 77쪽을 돌려 <b>106쪽 전체</b>를 확인했습니다. 글줄마다 위치(박스)와 글자를 얻습니다.",
        "쪽당 약 18초(CPU). 한글 본문 대부분 인식, 26쪽 17줄·93쪽 193줄이 감지됨. 아래 이미지의 빨간 박스가 인식된 글줄입니다. 다만 표·그림 속 글자까지 박스가 잡히므로 뒤 단계에서 따로 정리합니다.",
        '<div class="figs">' + fig("s2_ocr_p26.png", "26쪽 OCR 박스(빨강): 본문 17줄 감지", 300) + fig("s2_ocr_p93.png", "93쪽 OCR 박스(빨강): 표·그림 안 글자까지 193줄 감지", 300) + '</div>',
        "<b>줄 누락, 띄어쓰기 소실</b>(\"대기정화를위하여\"처럼 붙음), 숫자 앞 기호(/ - 등) 인식 약점이 남아 있습니다. 그림 속 글자는 위치 정보 없이는 뜻이 이어지지 않습니다."))
    # ---------- 3a table
    S.append(step("3-a", "표 처리: 표의 구조와 글자를 따로 얻어 합치기", "OCR만 하면 표가 글자 덩어리로 풀려 \"어느 칸의 값인지\" 알 수 없습니다. 표 조각이 있어야 \"C1형은 몇 개?\" 같은 질문에 답할 수 있습니다.",
        "(1) Docling의 레이아웃 인식으로 표 위치를 찾고(아래 초록 박스), (2) 표의 가로세로 선을 검출해 칸을 나누고(아래 격자), (3) 전체 쪽 OCR 글자를 칸 위치에 배정했습니다. 선이 없는 경계는 병합 칸으로 처리했습니다. (4) 칸 안에 글자는 없는데 짧은 가로 먹물 자국이 있으면 \"-\"(빈 값 표시)로 채웠습니다. (5) OCR이 놓친 글자(예: \"수 량\"처럼 글자 사이가 벌어진 \"량\")는 먹물이 남은 자리를 찾아 그 부분만 다시 읽어 채웠습니다. 표로 확인된 쪽은 12쪽입니다.",
        "93쪽 표 정답 70칸 중 정확히 맞은 칸: Docling 단독 <b>57.1%(40/70)</b> → 선 기반 칸 + 전체 OCR 배정 <b>84.3%(59/70)</b> → \"-\" 복원까지 적용 <b>100%(70/70)</b>. \"/\" 포함 칸은 0/12 → 12/12, \"-\" 칸은 0/13 → 2/13 → 13/13로 개선됐습니다. 99쪽은 원본과 대조해 복원한 \"-\" 6개가 모두 일치했습니다.",
        '<div class="figs">' + fig("s3_layout_p93.png", "Docling 레이아웃: 표(초록)와 그림(주황) 영역 탐지 (93쪽)", 300) + fig("s3_table_grid_p93.png", "표의 선·칸 검출 결과 (93쪽)", 330) + '</div>'
        '<div class="cmp"><div><b>Docling 단독 결과</b>(글자 깨짐·칸 어긋남)' + md_table(f"{H}/hybrid/p093_table.md", 30) + '</div><div><b>최종 결과</b>(칸 검출 + 전체 OCR 배정 + \"-\" 복원 + 놓친 글자 복원)' + md_table(f"{H}/hybrid3b/p093_table_lines3.md", 30) + '</div></div>',
        "정확도 측정은 <b>93쪽 한 표뿐</b>이고, 정답 표는 Claude가 옮겨 적은 것이라 사용자 검수 전입니다. <b>머리글은 5/7</b>입니다(남은 오류: \"형태\"가 \"형a 태\", \"Gd₂O₃\"가 \"Gd203\"). 처음에는 \"수량\"의 \"량\"이 빠져 있었는데 놓친 글자 복원으로 되살렸습니다(\"수량\"은 두 칸에 걸친 병합 머리글이라 표에는 두 칸에 모두 \"수 량\"으로 적힙니다). 병합 칸이 많은 표(83, 84, 97쪽)에는 오류·빈 칸이 남았습니다. 개선된 표는 합본과 새 지식베이스(C7)에 반영했습니다. 아래 4~5단계 검색 비교와 6단계 일부 시험은 개선 전 표로 한 결과이고, 개선된 표로 다시 돌린 답변 평가는 6단계의 \"표 개선 후 재평가\"에 따로 적었습니다."))
    # ---------- 3b figure
    cap_n = sum(1 for c in fc if c["caption"])
    S.append(step("3-b", "그림 처리: 그림 1개 = 검색 조각 1개 (캡션 + 그림 안 글자 + 이미지 링크)", "그림은 글자로 바꿀 수 없어서, 질문에 \"그림 보여줘\"가 오면 <b>그림 파일 자체를 답변에 붙여</b> 보여 줘야 합니다. 이를 위해 그림마다 찾을 수 있는 글(캡션, 그림 안 영문 라벨)을 붙인 조각을 만듭니다.",
        "Docling으로 그림 영역을 찾고, 그림 아래 캡션(\"[그림 2-36] …\")과 그림 안 글자를 읽어, 그림 이미지(PNG)와 함께 한 조각으로 묶었습니다. 이미지는 PC 안의 작은 웹서버(127.0.0.1:8099)로 보여 줍니다.",
        f"그림 {len(fc)}개(48쪽), 캡션 읽힘 {cap_n}/{len(fc)}({cap_n * 100 // len(fc)}%), 그림 안 글자 {sum(len(c['labels']) for c in fc)}줄. Dify 챗 화면에서 그림이 실제로 표시되는 것을 사용자가 확인했습니다.",
        '<div class="figs">' + fig("s3_figure_p93.png", "93쪽 그림 영역을 잘라낸 이미지(챗 답변에 붙는 사진)", 300) + '</div>'
        f'<div class="code"><b>이 그림의 검색 조각(실제 내용)</b><br>캡션: {esc(f93["caption"] or "")}<br>그림 안 글자(일부): {esc(", ".join(f93["labels"][:14]))} …<br>이미지 링크: {esc(f93["image_md"])}</div>',
        "캡션이 잘리거나 번호가 틀린 곳(46, 47, 63, 64, 88쪽), 캡션을 놓친 곳(75, 98, 102쪽)이 있습니다. 그림 <b>내용을 설명</b>하는 비전 모델은 쓰지 않아서, 캡션이 없으면 그림 안 영문 라벨에만 의존합니다."))
    # ---------- merged
    S.append(step("합본", "본문 + 표 + 그림을 쪽 순서대로 한 문서로", "RAG의 지식베이스에는 한 덩어리의 글을 넣어야 합니다. 본문 OCR, 구조화한 표, 그림 조각이 각각 따로 있으므로 한 문서로 합칩니다.",
        "쪽마다 [문서 N쪽] 머리표를 붙이고, 표·그림 영역과 겹치는 본문 OCR 줄은 빼서 같은 내용이 두 번 들어가지 않게 한 뒤, 표(Markdown)와 그림 조각을 위치에 맞게 끼워 넣었습니다.",
        "106쪽, 약 130KB(표 12개, 그림 52개). 아래 <b>5. 합본이란</b> 절에서 93쪽 합본의 실제 내용을 볼 수 있습니다.",
        "",
        "본문 띄어쓰기 소실, 잡음 줄(\"[이]\" 등) 일부, 병합 칸 표 오류가 그대로 들어갑니다. OCR이 모든 후속 결과의 상한입니다."))
    # ---------- question set
    S.append(step("질문", "질문 세트: 같은 질문으로 모든 방식을 비교", "방식마다 질문이 다르면 비교가 안 됩니다. 같은 질문 묶음으로 청킹, 검색, 답변을 모두 평가합니다.",
        "합본을 보고 질문 108개를 만들었습니다: 본문 44, 표 25, 그림 19(사진 출력 필요), 답 없음 10, 대상 불명확 10. 문체도 구어체·짧은 질문·영어·이유/절차형으로 섞었습니다. 정답 근거 문구는 합본에 실제로 있는지 확인했습니다.",
        "실제 질문과 챗봇 답변은 <a href='hansu_qa.html'>질문·답변 모음</a>에서 볼 수 있습니다.", "",
        "질문과 정답 키를 제가 만들었고, 사용자 검수는 아직 받지 않았습니다. 108개로는 1~2문항 차이를 우열 근거로 삼기 어렵습니다."))
    # ---------- 4 chunking
    order = [("합본 512", "C1_합본_512"), ("합본 1024", "C2_합본_1024"), ("구조분리 1024", "C3_구조분리_1024"), ("합본 부모-자식", "C4_합본_부모자식")]
    hit = {"합본 512": (35, 41), "합본 1024": (38, 41), "합본 부모-자식": (37, 41), "구조분리 1024": (41, 41)}
    hard = {"합본 512": 12, "합본 1024": 14, "합본 부모-자식": 12, "구조분리 1024": 16}
    chart = '<div class="cols"><div><b>조각 수</b>' + bars([(n, cs[k]["n"], f'{cs[k]["n"]}개') for n, k in order], 220) + '</div>' \
            '<div><b>검색 성공(상위 5개 안에 정답)</b> 전체 41문항' + bars([(n, hit[n][0], f"{hit[n][0]}/41") for n, _ in order], 41, cls="b2") + '</div>' \
            '<div><b>어려운 질문 16개만</b>' + bars([(n, hard[n], f"{hard[n]}/16") for n, _ in order], 16, cls="b3") + '</div></div>'
    S.append(step("4", "청킹: 문서를 어떤 조각으로 자를까", "검색은 \"조각\" 단위로 이루어집니다. 조각이 너무 크면 엉뚱한 내용이 섞이고, 너무 작으면 문맥이 끊깁니다. 표·그림 조각이 본문과 섞이는 문제도 있습니다.",
        "같은 합본을 4가지로 잘라 Dify 지식베이스를 만들고 같은 질문으로 비교: 합본 512자 / 합본 1024자 / <b>구조분리 1024자</b>(표·그림을 별도 문단으로 떼어 놓음) / 부모-자식(작은 조각으로 찾고 큰 조각을 넘김). 겹침(오버랩)은 10%로 설정(상세는 6-0절).",
        "<b>구조분리 1024가 가장 좋았습니다</b>(41문항 전부 검색 성공, 어려운 질문 16/16, 그림 4/4). 합본 512는 그림 질문 4개 중 1개만 찾았습니다.",
        chart,
        "질문이 쉬운 기본 25문항에서는 방식 간 차이가 작았고, 어려운 16문항에서 차이가 났습니다. 조각 내용을 하나하나 확인한 것은 아니라 \"표·그림이 본문과 섞여서\"라는 원인은 추정입니다."))
    # ---------- 5 retrieval
    S.append(step("5", "검색: 벡터 검색만 vs 리랭커 추가", "벡터 검색은 비슷한 조각을 넓게 가져오고, 리랭커(재정렬 모델)는 가져온 조각을 질문과의 관련도로 다시 줄 세워 1순위를 정교하게 만듭니다.",
        "같은 지식베이스에서 (a) 벡터 검색만 (b) 벡터 검색 + bge-reranker-v2-m3를 비교했습니다. 임베딩은 bge-m3(GPU). 상위 5개 조각에 정답이 있는지와 1순위 정확도(hit@1)를 봤습니다.",
        "리랭커를 붙이면 <b>1순위 정확도가 올랐습니다</b>(어려운 16문항 hit@1: 검색만 6~12개 → 리랭커 9~14개). 단 못 찾던 것을 새로 찾지는 못했습니다(hit@5는 같음). 답이 없는 질문은 리랭커 점수가 0.0~0.02로 떨어져 구분할 수 있었으나 1개는 0.54로 구분하지 못했습니다.",
        bars([("구조분리·검색만", 12, "12/16"), ("구조분리·+리랭커", 14, "14/16"), ("합본1024·검색만", 8, "8/16"), ("합본1024·+리랭커", 11, "11/16"), ("합본512·검색만", 6, "6/16"), ("합본512·+리랭커", 10, "10/16")], 16, cls="b3") + '<div class="small">어려운 질문 16개의 <b>1순위</b> 정확도(hit@1)</div>',
        "리랭커는 모델을 하나 더 쓰므로 GPU 메모리와 시간이 듭니다. 이 평가는 검색 단계만이고 답변 문장은 다음 단계에서 봅니다."))
    # ---------- 6 answer
    c = lambda t: (sum(1 for x in qg if x["type"] == t and x["grade"]["value"]["v"] == "ok"), sum(1 for x in qg if x["type"] == t))
    cl = lambda t: sum(1 for x in qg if x["type"] == t and x["grade"]["value"]["v"] == "ok" and not x["grade"]["errors"])
    ans = '<div class="cols"><div><b>LLM 비교(46문항, 같은 조건)</b>' + bars([("gemma3n:e4b", 43, "43/46 · 3초"), ("qwen3:4b", 36, "36/46 · 14초 · 빈 응답 10")], 46, cls="b2") + '</div>' \
          '<div><b>현재 구성 108문항: 값/판정 통과 → 지적사항 없음</b>' + bars([(f"{n}", cl(t), f"{c(t)[0]}/{c(t)[1]} → {cl(t)}/{c(t)[1]}") for t, n in (("body", "본문"), ("table", "표"), ("figure", "그림"), ("unanswerable", "답 없음"), ("ambiguous", "대상 불명확"))], 44, cls="b1") + '<div class="small">막대 길이 = 지적사항까지 없는 답</div></div></div>'
    S.append(step("6", "답변: 검색한 조각을 LLM에게 주고 답 만들기", "검색이 맞아도 답을 만드는 LLM이 잘못 읽거나 지어내면 소용없습니다. 마지막으로 사용자가 보는 답의 품질을 봅니다.",
        "Dify 챗 앱(구조분리 합본 + 리랭커)에서 로컬 LLM이 답하게 했습니다. gemma3n:e4b와 qwen3:4b를 비교하고, 프롬프트(\"그림을 요청한 경우에만 이미지 줄\", \"표는 행·열에서 값 찾기\")와 가져올 조각 수(top_k 3·4·5)를 바꿔 봤습니다. 표 행을 문장으로 푸는 방식도 시험했습니다. 채점은 값·대상·단위·출처 쪽·근거·그림·거절·형식 8요소로 나눠서 합니다.",
        "<b>gemma3n:e4b가 적합</b>(43/46 vs 36/46, 4배 이상 빠름; qwen3는 그림 질문 대부분이 빈 응답). 프롬프트 개선으로 불필요한 그림 첨부 11건→1~2건. top_k 3·4·5는 총점이 같음(오답 유형만 다름). <b>표 개선 후 재평가(108문항)</b>: 표 그대로 95 → 표 문장화 94 → 개선된 표(\"-\"·놓친 글자 복원) 96으로 거의 같음(1~2문항 차이는 우열 근거가 못 됨). <b>값이 맞은 답이라도 대상·출처 지적이 붙는 경우가 많음</b>(본문 44개 중 값 40개 통과, 지적 없음 11개).",
        ans,
        "남은 문제: 출처 쪽을 안 적거나 틀림(37건), 답에 대상이 빠짐(예: 연료봉 길이를 묻는 질문에 \"연료봉\" 없이 숫자만), 환각 1건, 엉뚱한 그림 선택. 프롬프트로 개선되지 않았고, 표 문장화도 총점 개선이 없었습니다. 자동 채점은 규칙 기반이라 틀릴 수 있어 사람 채점이 필요합니다."))
    return ('<h2 id="detail">0-1. 단계별 상세 (실제 결과 이미지 포함)</h2>'
            '<div class="note">아래는 <b>실제 데이터</b>로 만든 그림·표입니다(이미지는 같은 쪽을 예로 사용: 본문은 26쪽, 표·그림은 93쪽). 각 단계마다 <b>왜 하나 → 무엇을 했나 → 결과 → 한계</b> 순서로 적었습니다.</div>'
            + "".join(S))


CSS = """.step{background:#fff;border:1px solid #d5d9e2;border-radius:8px;margin:14px 0}.sh{background:#1f3864;color:#fff;padding:7px 12px;font-weight:bold;border-radius:8px 8px 0 0}.sn{display:inline-block;min-width:34px;background:#fff;color:#1f3864;border-radius:12px;text-align:center;margin-right:8px;padding:0 6px}
.sb{padding:6px 14px 10px}.sb p{margin:6px 0;font-size:14px;line-height:1.6}.lim{color:#7a4b00;background:#fff4e0;padding:5px 8px;border-radius:5px}
.figs{display:flex;flex-wrap:wrap;gap:14px;margin:8px 0}figure{margin:0}figure img{border:1px solid #bbb;display:block}figcaption{font-size:12px;color:#555;margin-top:3px;max-width:440px}
.cmp{display:flex;flex-wrap:wrap;gap:16px}.cmp>div{flex:1;min-width:360px;font-size:12px;overflow:auto}.code{background:#f6f8fb;border:1px solid #cfd6e4;padding:6px 10px;font-size:12px;margin:6px 0;word-break:break-all}
.cols{display:flex;flex-wrap:wrap;gap:24px}.cols>div{flex:1;min-width:300px;font-size:13px}.bars{margin:6px 0}.br{display:flex;align-items:center;margin:3px 0;font-size:12px}.bl{width:130px}.bt{flex:1;background:#e6e9f0;height:14px;border-radius:7px;overflow:hidden;margin:0 6px}.bf{display:block;height:100%}.bv{width:150px}
.b1{background:#4a7fd0}.b2{background:#4aa66a}.b3{background:#d08a30}"""


def improve_html():
    D = H
    runs = [("표 그대로(C3) + 프롬프트 v2", "qa_all_gemma3n_e4b.json", None), ("표 문장화(C5) + v2", "qa_graded.json", None), ("개선된 표(C7) + v2", "qa_graded_C7.json", None),
            ("개선된 표(C7) + <b>v4</b>", "qa_graded_C7v4.json", None), ("개선된 표 + <b>조각마다 쪽 표시(C8)</b> + <b>v4</b>", "qa_graded_C8v4.json", None)]
    rows = []
    for name, fn, _ in runs:
        if fn == "qa_all_gemma3n_e4b.json":
            continue     # that run predates element-wise grading; shown in section 6-2
        g = json.load(open(f"{D}/{fn}", encoding="utf-8"))
        v = sum(1 for x in g if x["grade"]["value"]["v"] == "ok"); bt = [x for x in g if x["type"] in ("body", "table")]
        clean = sum(1 for x in bt if x["grade"]["value"]["v"] == "ok" and not x["grade"]["errors"])
        cnt = lambda k: sum(1 for x in bt if x["grade"][k]["v"] == "bad")
        fig = sum(1 for x in bt if x["grade"]["figure"]["v"] == "bad")
        rows.append((name, f"{v}/{len(g)}", f"{clean}/{len(bt)}", cnt("subject"), cnt("source"), fig, sum(1 for x in g if x["grade"]["format"]["v"] == "bad")))
    t = table_html(["구성 (gemma3n:e4b, 구조분리 합본, 리랭커, 상위 4개)", "값/판정 통과 (108)", "지적사항 없는 본문·표 답 (69)", "대상 누락", "출처 쪽 문제", "불필요 그림", "형식 오류"], rows)
    hy = []
    for kb, lab in (("C7", "개선된 표(C7)"), ("C8", "쪽 표시(C8)")):
        r = json.load(open(f"{D}/hybrid_eval_{kb}.json", encoding="utf-8"))["results"]
        for m, rr in r.items():
            h = lambda k: sum(1 for x in rr if x["rank"] and x["rank"] <= k)
            hy.append((lab, m, f"{h(1)}/{len(rr)}", f"{h(5)}/{len(rr)}"))
    t2 = table_html(["지식베이스", "검색 방식", "hit@1", "hit@5"], hy)
    cand = table_html(["후보 기술", "해결하려는 문제", "상태"], [
        ("조각마다 맥락(쪽·표 이름) 붙이기", "출처 쪽 표기, 대상 누락", "<b>시험함</b>: C8(쪽 표시)로 출처 문제 18→15건 (프롬프트 효과가 더 큼)"),
        ("하이브리드 검색(키워드+벡터)", "숫자·전문용어 검색", "<b>시험함</b>: 벡터+리랭커와 거의 같음(hit@5 84→85/88)"),
        ("처리 결과 캐시(쪽 내용 해시 기준)", "2·3권 처리 시간", "<b>구현함(OCR만)</b>: 7-4 참조. 표·그림·합본은 미적용"),
        ("표를 구조화해 직접 조회", "표 값 질문", "미시험"),
        ("문서 비전 파서(VLM 기반 등)", "표·그림 파싱을 규칙에 의존", "미시험 · 한국어 스캔본 성능 확인 필요"),
        ("GraphRAG", "여러 내용을 잇는 관계 질문", "미시험 · 현재 질문 세트에 해당 질문 거의 없음"),
        ("그림 직접 검색(ColPali 등)", "그림 자체를 보고 찾는 질문", "보류 · 8GB GPU 여유 부족")])
    return ('<h2 id="improve2">7. 개선 시험: 표 파싱, 쪽 표시, 프롬프트, 하이브리드 검색</h2>'
            '<div class="note"><b>정정</b>: 이전에 "프롬프트 v3는 효과가 없었다"고 정리했던 시험은 <b>v3 프롬프트가 실제로 적용되지 않은 채 돌린 것이라 무효</b>입니다(30개 중 26개 답이 글자까지 동일). 아래 v4 시험은 프롬프트 적용을 코드와 로그로 확인하고 돌렸습니다. 같은 설정으로 돌려도 답이 일부 달라지는 것이 확인되어, 1~2문항 차이는 우열 근거로 쓰지 않습니다.</div>'
            '<h3>7-1. 답변 평가: 구성을 바꿔 가며 비교 (같은 질문 108개)</h3>' + t +
            '<div class="note"><b>해석</b>: 값 정확도는 구성마다 94~97로 거의 같습니다. <b>큰 차이는 지적사항</b>입니다. 프롬프트 v4(첫 줄에 대상을 넣은 완전한 문장, 마지막 줄에 \"출처: 표/그림 이름, 문서 N쪽\")를 적용하자 지적사항 없는 본문·표 답이 16개에서 48~52개로 늘었고 대상 누락은 6건에서 1건으로, 불필요한 그림은 5건에서 0~1건으로 줄었습니다. 조각마다 쪽 표시를 붙인 C8은 출처 문제를 18건에서 15건으로 조금 더 줄였습니다(프롬프트 효과가 훨씬 큼). <b>남은 문제</b>: 출처 쪽 문제 15건(정답 근거가 다른 쪽에 있는 것으로 판정되지만 사람 확인이 필요), 환각 2건(문서에 없는 값을 지어냄, 예: 펌프 정격 용량 질문에 유량 값), 그림 오선택·누락 4건, 값 오답(예: 전강도 제어봉 집합체 73개, 교재 85쪽에는 65개).</div>'
            '<h3>7-2. 검색만 측정: 하이브리드(키워드+벡터) 검색</h3>' + t2 +
            '<div class="note small">질문 88개(본문 44·표 25·그림 19), 정답 근거 문구가 상위 조각에 있으면 적중. 키워드만 쓰면 크게 떨어지고, 하이브리드는 벡터+리랭커와 거의 같습니다(+1문항 이내). 이 문서와 질문 세트에서는 하이브리드의 이점이 확인되지 않았습니다.</div>'
            '<h3>7-3. 앞으로 적용해 볼 후보 기술</h3>' + cand + CACHE_HTML + DB_PLAN_HTML)


def table_html(head, rows):
    return ('<table><thead><tr>' + "".join(f"<th>{esc(h) if '<' not in h else h}</th>" for h in head) + '</tr></thead><tbody>' +
            "".join("<tr>" + "".join(f"<td>{c if isinstance(c, str) and '<' in c else esc(str(c))}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>")


CACHE_HTML = ('<h3 id="cache">7-4. 처리 결과 캐시 (SQLite DB)</h3>'
  '<div class="note"><b>왜 만들었나</b>: 스캔 문서는 OCR이 가장 오래 걸립니다(2·3권은 합쳐 444쪽). 같은 쪽을 다시 처리하지 않으려고, 처리 결과를 DB에 저장해 두고 같은 쪽이 오면 꺼내 씁니다. 파일 이름이나 파일 전체가 아니라 <b>쪽의 화면 내용(72dpi 회색 픽셀)의 해시</b>를 키로 쓰기 때문에, 표지만 가린 사본처럼 파일은 달라도 같은 쪽은 재처리하지 않습니다.</div>'
  '<table><thead><tr><th>테이블</th><th>내용</th></tr></thead><tbody>'
  '<tr><td>documents</td><td>파일마다 한 줄: 파일 해시, 이름, 경로, 쪽수, 용량, 등록 시각</td></tr>'
  '<tr><td>doc_pages</td><td>파일의 쪽마다 쪽 내용 해시</td></tr>'
  '<tr><td>page_cache</td><td>(쪽 내용 해시, 단계, 방법 버전) → 결과 JSON, 걸린 시간. OCR 결과는 글줄의 위치·글자·인식 점수</td></tr></tbody></table>'
  '<table><thead><tr><th>시험</th><th>결과</th></tr></thead><tbody>'
  '<tr><td>1권 106쪽 OCR을 캐시에 저장</td><td>7.3분(쪽당 평균 약 4초), 106/106쪽 저장</td></tr>'
  '<tr><td>같은 PDF 다시 실행</td><td><b>캐시 적중 106/106쪽</b>, 2.3초(OCR 없음)</td></tr>'
  '<tr><td>표지 관리번호를 가린 사본 실행</td><td><b>캐시 적중 105/106쪽</b>, 바뀐 1쪽(표지)만 새로 OCR, 8.4초</td></tr></tbody></table>'
  '<div class="note small">아래 첫 3장은 <b>실제 DB 파일(pipeline.sqlite)을 읽기 전용 웹 뷰어로 열어 브라우저에서 캡처한 화면 중 표 부분만 잘라낸 것</b>입니다(뷰어는 DB 내용을 보여 주려고 직접 만든 간단한 프로그램이라 DB 전용 프로그램의 화면과는 모양이 다릅니다). 뒤의 2장은 DB에서 읽은 값을 표로 다시 그린 비교 이미지와 실제 실행 기록입니다.</div>'
  '<div class="figs">' + fig("db_tbl_documents.png", "화면 캡처 ① documents 테이블: 원본과 가린 사본이 각각 등록됨 (스키마와 행)", 1000) + '</div>'
  '<div class="figs">' + fig("db_tbl_doc_pages.png", "화면 캡처 ② doc_pages 테이블: 쪽마다 내용 해시 (전체 212행 = 2파일 x 106쪽 중 앞 14행)", 330) + '</div>'
  '<div class="figs">' + fig("db_tbl_page_cache.png", "화면 캡처 ③ page_cache 테이블: 쪽 해시 + 단계(ocr) + 방법 버전 → OCR 결과 JSON (전체 107행 중 앞 14행)", 980) + '</div>'
  '<div class="figs">' + fig("db_doc_pages.png", "(다시 그린 표) 원본과 가린 사본의 쪽 내용 해시 비교: 표지 1쪽만 다름", 600) + fig("db_cache_hit_log.png", "(실제 실행 기록) 캐시 적중 확인", 620) + '</div>'
  '<div class="note small"><b>한계</b>: 캐시를 쓰는 단계는 현재 <b>OCR뿐</b>입니다. 표·그림 처리(Docling 필요)와 합본 만들기는 아직 적용하지 않았습니다. 방법을 바꾸면 \"방법 버전\" 문자열을 바꿔야 다시 처리됩니다. 문서 목록과 평가 결과를 DB로 옮기는 것은 하지 않았고 Excel을 그대로 씁니다. 파일은 data/cache/pipeline.sqlite(약 0.6MB)입니다.</div>')


DB_PLAN_HTML = ('<h3 id="dbplan">7-5. 데이터 저장(DB)을 어떻게 할 것인가</h3>'
  '<div class="note">데이터마다 성격이 달라서 한 곳에 몰아 저장하지 않고 용도별로 나눕니다. 아래 "권장"은 이 실험에서 확인한 사실(OCR이 가장 오래 걸림, 문서가 늘어남)을 바탕으로 한 <b>제안</b>이고, 상태 열에 실제로 구현한 것과 아닌 것을 구분해 적었습니다.</div>'
  '<table><thead><tr><th>데이터</th><th>지금</th><th>권장</th><th>이유</th><th>상태</th></tr></thead><tbody>'
  '<tr><td>원본 PDF, 쪽 이미지, 그림 PNG</td><td>폴더</td><td>폴더 유지(문서가 많아지면 객체 저장소). 파일·쪽 내용 해시로 식별</td><td>용량이 크고 수정하지 않는 파일이라 DB에 넣을 이유가 적음</td><td>해시 식별은 <b>구현함</b></td></tr>'
  '<tr><td>OCR·표·그림 처리 결과</td><td>쪽별 txt/json 파일</td><td><b>쪽 내용 해시 기준 캐시 DB</b>(SQLite)에 단계·방법 버전별로 저장</td><td>OCR이 오래 걸려 같은 쪽을 다시 처리하지 않게 하려고. 표지만 다른 사본도 재사용</td><td>OCR만 <b>구현함</b>, 표·그림·합본은 미구현</td></tr>'
  '<tr><td>문서 목록, 처리 상태</td><td>Excel(RAG_문서목록.xlsx)</td><td>문서가 늘면 같은 DB의 documents 테이블로 통합, Excel은 보기용</td><td>필터·집계·자동 갱신이 쉬움. 지금 문서 수에서는 Excel로 충분</td><td>documents 테이블만 구현. 상태 열 통합은 미구현</td></tr>'
  '<tr><td>평가 결과(질문·답변·채점)</td><td>JSON 파일 + Excel + HTML</td><td>질문·답변·채점을 DB 테이블로 저장(실행 구성별 비교)</td><td>실행마다 달라지는 답을 구성별로 쌓아 비교하기 쉬움</td><td>미구현</td></tr>'
  '<tr><td>조각과 벡터(검색용)</td><td>Dify 안의 Weaviate</td><td>그대로. 문서가 수만 쪽 이상으로 커질 때 재검토</td><td>지금 규모(수백 쪽)에서 문제 없음</td><td>변경 없음</td></tr>'
  '<tr><td>표의 숫자 값</td><td>합본 글 속 Markdown 표</td><td>구조화한 표 데이터로 따로 저장하고 직접 조회하는 방안 검토</td><td>표 질문 오답의 주 원인이 정답 표 조각이 모델에 안 넘어가는 것이었기 때문(제 판단, 시험하지 않음)</td><td>미구현·미시험</td></tr>'
  '<tr><td>여러 사용자 동시 사용 시</td><td>-</td><td>SQLite에서 PostgreSQL로 이전(Dify도 이미 PostgreSQL 사용)</td><td>SQLite는 동시 쓰기에 약함</td><td>미구현(필요해질 때)</td></tr></tbody></table>'
  '<div class="note small">요약: 지금 <b>실제로 만든 것은 OCR 결과 캐시(SQLite) 하나</b>이고, 나머지는 제안 단계입니다. 우선순위는 표·그림 처리까지 캐시를 넓히는 것 → 평가 결과 DB화 → 문서 목록 통합 순으로 보고 있습니다.</div>')
