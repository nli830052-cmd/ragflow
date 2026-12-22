"""단계31: 처음 보는 스캔 문서 모음으로 본 범용 처리 시험 보고서. Usage: python -X utf8 scripts/build_scan_report.py
문서 본문은 싣지 않는다(숫자·표만)."""
import json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; DD = r"C:\lyn\RAGFlow\ragflow\data"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = re.search(r"EXTRA = \"\"\"(.*?)\"\"\"", open(r"C:\lyn\dify-lab\scripts\build_autorag_report.py", encoding="utf-8").read(), re.S).group(1)
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
def bars(items, mx): return "".join(f"<div class='bar'><span class='n'>{n}</span><span class='b {c}' style='width:{int(300*v/mx)}px'></span><span class='v'>{v}{u}</span></div>" for n, v, c, u in items)

DOCS = json.load(open(r"C:\lyn\RAGFlow\ragflow\data\scan_docs.json", encoding="utf-8"))
def doctable():
    return ("<p>보고서에서는 문서를 짧은 이름(약칭)으로 부릅니다. 아래가 약칭과 실제 파일의 대응입니다. 파일은 모두 <b>이미지 스캔 PDF</b>이고, 문서마다 앞부분 20쪽(6~25쪽)만 사용했습니다(도면 파일은 4쪽 전체).</p>"
            + table(["약칭", "실제 파일명", "전체 쪽수", "용량", "사용한 쪽"], [[d["key"], d["file"], d["pages"], f"{d['mb']}MB", "1~4쪽(전체)" if d["pages"] == 4 else "6~25쪽"] for d in DOCS])
            + "<p>원본은 <code>C:/Users/user/Documents/Scan</code>에 있고, 시험은 그 복사본 <code>data/scan_in</code>에서 했습니다.</p>")
S = json.load(open(f"{DD}/scan_eval/results.json", encoding="utf-8")); C = json.load(open(f"{DD}/scan_ctrl/results.json", encoding="utf-8"))
Q = json.load(open(f"{DD}/scan_eval/ocr_quality.json", encoding="utf-8")); M = json.load(open(f"{DD}/scan_manifest.json", encoding="utf-8"))
def st(r): n = len(r); return {"n": n, "ret": sum(1 for x in r if x.get("rank")), "r1": sum(1 for x in r if x.get("rank") == 1), "cor": sum(1 for x in r if x["judge"] == "correct"), "par": sum(1 for x in r if x["judge"] == "partial"),
                              "key": sum(1 for x in r if x.get("ok")), "ref": sum(1 for x in r if x.get("rank") and x.get("refused")), "sec": sum(x["sec"] for x in r[1:]) / (len(r) - 1)}
s, c = st(S), st(C); pc = lambda a, n: f"{100*a/n:.0f}%"
pdfs = [i for i in M if i["format"] == "pdf"]; xl = [i for i in M if i["format"] == "xlsx"]; skip = [i for i in M if i["action"] == "skip"]
GB = sum(i["bytes"] for i in M) / 1e9
kp = [("검색 (정답 쪽이 상위 4개 안)", f"{s['ret']}/{s['n']}", f"새 스캔 문서 {pc(s['ret'], s['n'])} · 대조군(교재) {pc(c['ret'], c['n'])}"),
      ("의미 기준 정답", f"{s['cor']}/{s['n']}", f"새 스캔 문서 {pc(s['cor'], s['n'])} · 대조군(교재) {pc(c['cor'], c['n'])}"),
      ("찾고도 '없다'며 거절", f"{s['ref']}건", f"대조군(교재) {c['ref']}건"), ("질문당 평균 시간", f"{s['sec']:.1f}초", f"대조군 {c['sec']:.1f}초 (모델 로딩 첫 1건 제외)")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{x}</div></div>" for a, b, x in kp) + "</div>"

goal = ("<p><b>목표</b> 어떤 문서가 들어와도 그 형식을 파악해 바로 그 문서로 답하는 RAG. 이번 시험은 그 목표가 실제로 되는지, 안 되면 어디서 막히는지를 보는 것입니다.</p>"
        "<p><b>핵심 질문</b> 지금 엔진은 한수원 교재에 맞춰 다듬어져 있습니다. 처음 보는 문서를 <b>손대지 않고</b> 넣어도 같은 수준으로 답하는가?</p>"
        + table(["단계", "한 일", "결과"], [
            ["1. 접수", "스캔 폴더를 작업 폴더로 복사하고 파일마다 형식·스캔 여부 판별, 중복 탐지", f"{len(M)}개 · {GB:.0f}GB"],
            ["2. 대표 문서 선정", "문서 종류별 1개씩 9개, 문서당 앞부분 20쪽(도면은 4쪽)", "164쪽"],
            ["3. OCR", "RapidOCR(PP-OCRv5 한국어), 네트워크 차단 상태에서 실행", "약 73분 (CPU)"],
            ["4. 청크·색인", "쪽 단위 청크, 한수원 교재용 설정 그대로(튜닝 없음)", f"청크 154개 · 색인 15초"],
            ["5. 질문 자동 생성", "청크마다 로컬 gemma3n이 질문과 정답 핵심어 생성", "50문항"],
            ["6. 시험", "검색 순위, 답변 생성, 핵심어 일치 + 의미 기준 2차 채점", "아래 결과"],
            ["7. 대조군", "같은 방법으로 이미 색인한 한수원 교재에 질문 40개 생성·시험", "자동 질문·채점의 난이도를 분리"]]))

intake = ("<p>폴더에는 파일 %d개(%.0fGB)가 있었고, 접수 모듈이 형식을 판별했습니다.</p>" % (len(M), GB) + table(["구분", "개수", "처리"], [
    ["PDF · 스캔(글자 없음)", len([i for i in pdfs if i['pdf_kind'] == 'scan']), "OCR 필요"], ["PDF · 텍스트", len([i for i in pdfs if i['pdf_kind'] == 'text']), "바로 추출"],
    ["엑셀(도면 FBS 추출 여러 버전)", len(xl), "시트 단위로 처리 · 이번 시험에서는 제외"], ["통짜본(분할본의 쪽수 합과 같음)", len(skip), "중복이라 제외"]]) +
    f"<p>PDF는 <b>전부 이미지 스캔</b>이었습니다(글자가 들어 있는 쪽 0). 분할본 6개 묶음 + 통짜본 구조라 처리 대상 PDF는 {sum(i.get('pages', 0) for i in M if i['action'] != 'skip')}쪽입니다. 확장자가 아니라 파일 앞부분과 쪽 내용으로 판별했습니다.</p>")

ocr = ("<p>OCR이 가장 오래 걸리는 단계입니다. 측정한 값입니다.</p>" + table(["측정 조건", "결과"], [
    ["문서 1개 4쪽, 순차(앞서 한 속도 시험)", "쪽당 약 12초 (모델 로딩 제외)"], ["9개 문서 동시 실행(CPU 스레드 경쟁)", "9분에 27쪽 → 쪽당 약 21초(실제 경과 기준)로 오히려 느려져 중단"],
    ["3개 문서 동시 실행으로 재개", "137쪽에 63분 → 쪽당 약 28초(실제 경과 기준)"], ["전체 164쪽", "약 73분. GPU 사용률 4%, CPU 전용 OCR"]]) +
    "<p><b>의미</b> 지금 방식으로는 20쪽 문서를 넣고 쓰기까지 수 분~10분입니다. '바로 쓴다'는 목표에서 가장 큰 병목은 검색 품질이 아니라 OCR 속도입니다. 병렬화는 CPU 전용에서는 이득이 없었고, GPU 사용이 과제입니다. "
    "한 가지 주의: 문서마다 글자 양이 달라 위 수치끼리 정확히 비교할 수는 없습니다.</p>")

res = (k + "<p>같은 방식(자동 질문, 같은 채점)으로 비교했습니다.</p>" + bars([("검색 — 새 스캔 문서", s["ret"] * 100 // s["n"], "g", "%"), ("검색 — 한수원 교재(대조군)", c["ret"] * 100 // c["n"], "", "%"),
        ("의미 정답 — 새 스캔 문서", s["cor"] * 100 // s["n"], "g", "%"), ("의미 정답 — 한수원 교재(대조군)", c["cor"] * 100 // c["n"], "", "%")], 100) +
       table(["지표", f"새 스캔 문서 ({s['n']}문항)", f"한수원 교재 대조군 ({c['n']}문항)"], [
           ["정답 쪽이 상위 4개 안", f"{s['ret']} ({pc(s['ret'], s['n'])})", f"{c['ret']} ({pc(c['ret'], c['n'])})"], ["정답 쪽이 1위", f"{s['r1']} ({pc(s['r1'], s['n'])})", f"{c['r1']} ({pc(c['r1'], c['n'])})"],
           ["의미 기준 정답 / 부분 정답", f"{s['cor']} / {s['par']}", f"{c['cor']} / {c['par']}"], ["핵심어 일치(엄격)", f"{s['key']} ({pc(s['key'], s['n'])})", f"{c['key']} ({pc(c['key'], c['n'])})"],
           ["찾고도 '찾을 수 없다'며 거절", s["ref"], c["ref"]]]) +
       "<p><b>해석</b> 자동 질문 방식 자체가 까다로워서 한수원 교재도 정답이 68%입니다(앞서 사람이 다듬은 128문항 기준 92%와 다름). 그래서 새 문서의 42%를 그대로 읽으면 안 되고, <b>같은 잣대의 대조군보다 26%p 낮다</b>가 올바른 읽기입니다. "
       "검색은 14%p, 답변까지 가면 26%p가 벌어집니다. 즉 검색에서 일부, 답을 만드는 단계에서 더 많이 잃고 있습니다. 새 문서에서만 나온 '찾고도 거절' 6건은 거절 규칙이 교재 문체에 맞춰져 있을 가능성을 보여 줍니다.</p>")

dn = {"전기": "협력사 교육(전기)", "기계": "협력사 교육(기계)", "배관": "협력사 교육(배관)", "학술": "학술대회 발표", "제어": "기술교류회(제어기기)", "배치": "발전소 배치 지침", "스캔문서": "SCAN_ 파일", "계통": "원자력계통설비 교재", "도면": "도면(설계 시 준비)"}
rows = []
for kx in ["전기", "기계", "배관", "학술", "제어", "배치", "스캔문서", "계통", "도면"]:
    xs = [x for x in S if x["doc"] == kx]; q = Q[kx]
    rows.append([dn[kx], len(xs), f"{sum(1 for x in xs if x.get('rank'))}/{len(xs)}", f"{sum(1 for x in xs if x['judge']=='correct')}/{len(xs)}", f"{q['hangul%']}%", q["avg_len"], f"{q['short%']}%"])
per = ("<p>문서마다 차이가 큽니다. OCR 결과의 글자 구성을 같이 보면 원인 단서가 보입니다(내용은 싣지 않고 수치만).</p>" +
       table(["문서", "문항", "검색", "의미 정답", "한글 비율", "줄 평균 글자", "3자 이하 짧은 줄"], rows) +
       "<p><b>관찰</b> 한글 비율이 3%이고 줄 평균 6자, 짧은 줄 59%인 SCAN_ 파일은 정답 0/6입니다. 숫자·영문·표가 중심인 문서로 보이며, 문장 단위 텍스트를 가정한 쪽 단위 청크가 맞지 않는 유형으로 추정합니다. "
       "학술대회 자료(검색 3/6, 정답 1/6)도 짧은 줄이 48%로 슬라이드형 레이아웃입니다. 반대로 교재와 문체가 가까운 협력사 교육(배관·전기)은 정답 5/6, 4/5로 교재 수준에 가깝습니다. "
       "<b>결론: 문서 유형별 편차가 크고, 쪽의 내용 종류(문장·표·슬라이드·도면)에 따라 처리를 달리하는 단계가 빠져 있습니다.</b></p>")

cause = table(["구분", "건수", "근거", "추정되는 원인"], [
    ["정답 쪽이 상위 4개에 없음", f"{s['n']-s['ret']}건 (대조군 {c['n']-c['ret']}건)", "SCAN_·학술·계통 문서에 집중", "표·슬라이드 문서의 OCR 텍스트가 질문과 안 맞음, 교육자료 5종이 비슷한 구성이라 다른 문서 쪽이 앞섬"],
    ["찾았지만 '찾을 수 없다'며 거절", f"{s['ref']}건 (대조군 {c['ref']}건)", "새 문서에서만 발생", "교재 문체에 맞춘 거절 규칙·프롬프트가 슬라이드·표 텍스트에 과하게 작동"],
    ["찾고 답했지만 의미가 틀림", f"{sum(1 for x in S if x.get('rank') and x['judge']=='wrong' and not x.get('refused'))}건", "OCR 글자 오류와 표 구조 손실", "OCR이 표·다단을 줄 단위로만 읽어 행·열 관계가 사라짐"]]) + "<p>위 원인은 수치로 확인한 부분(건수, 문서별 분포)과 추정한 부분(원인 열)을 구분해 적었습니다. 추정은 다음 단계에서 하나씩 검증해야 합니다.</p>"

sec = ("<ul><li><b>문서 본문은 외부로 나가지 않았습니다.</b> 복사·형식 판별·OCR·색인·질문 생성·답변·채점이 모두 이 PC에서 돌았고, OCR과 시험 단계는 네트워크 차단 장치(비-로컬 연결 차단)를 씌워 실행했습니다.</li>"
       "<li>작업 도구(Claude Code)에는 <b>파일 이름·쪽수·건수·시간 같은 숫자만</b> 보고되도록 했고 OCR 본문, 질문, 답변 본문은 화면에 찍지 않고 파일로만 저장했습니다.</li>"
       "<li>한계: 파일 이름과 엑셀 시트 이름은 작업 중 도구에 노출됐습니다. 문서 내용은 노출되지 않았습니다.</li>"
       "<li>질문 생성과 채점에 쓴 gemma3n은 같은 PC의 로컬 모델입니다. 복사본은 작업 폴더 <code>data/scan_in</code>에 있고 git에는 올라가지 않게 제외했습니다.</li></ul>")

lim = ("<ul><li><b>채점이 자동입니다.</b> 질문도, 2차 채점도 로컬 8B급 모델이 했습니다. 같은 잣대의 대조군과 비교해 상대 차이로 읽었지만 절대 점수는 참고용입니다. 사람이 표본 확인하는 과정이 필요합니다.</li>"
       "<li>문서당 앞부분 20쪽만 사용했습니다. 문서가 많아질 때 방해 문서 때문에 정확도가 어떻게 변하는지는 이번에 보지 못했습니다.</li>"
       "<li>엑셀 11개와 통짜본은 시험하지 않았습니다. 텍스트 PDF·워드·HWP도 없어서 '형식 판별' 중 스캔 PDF 경로만 검증됐습니다.</li>"
       "<li>자동 생성 질문은 한 쪽 내용으로 답하는 단일 쪽 질문이라 여러 쪽에 걸친 질문, 표 읽기 질문은 충분히 반영되지 않았습니다.</li></ul>")
nxt = ("<ol><li><b>OCR 속도</b>: GPU 실행(onnxruntime-gpu)이나 해상도·전처리 조정을 같은 쪽으로 비교해 쪽당 시간을 먼저 줄입니다. 가장 큰 병목입니다.</li>"
       "<li><b>쪽 내용 종류 판별</b>: 문장·표·슬라이드·도면을 구분하고 종류별로 청크·검색을 다르게 합니다(문서가 아닌 쪽 단위 판별이라 어떤 문서에도 적용).</li>"
       "<li><b>거절 규칙 점검</b>: 새 문서에서 늘어난 '찾고도 거절' 6건의 근거 판정 기준을 점검합니다.</li>"
       "<li><b>시험 방법 개선</b>: 사람이 확인한 질문 표본, 표·여러 쪽 질문 추가, 문서 수를 늘린 확대 시험.</li>"
       "<li>텍스트 PDF·워드·엑셀·HWP 경로를 같은 방식으로 시험해 '어떤 형식이 와도'를 형식별로 검증합니다.</li></ol>")
secs = [("z", "0", "시험에 쓴 문서", doctable()), ("a", "1", "목표와 시험 방법", goal), ("b", "2", "접수: 들어온 문서 파악", intake), ("c", "3", "OCR: 가장 큰 병목", ocr), ("d", "4", "결과: 처음 보는 문서 vs 교재", res),
        ("e", "5", "문서별 차이", per), ("f", "6", "무엇이 막고 있나", cause), ("g", "7", "문서 외부 전송 여부", sec), ("h", "8", "한계", lim), ("i", "9", "다음 단계", nxt)]
nav = "".join(f"<a href='#{i}'><b>{nm}</b> {t}</a>" for i, nm, t, _ in secs); body = "".join(sect(i, nm, t, b) for i, nm, t, b in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 5 — 처음 보는 문서 처리 시험</title><style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d5g")}<div class="wrap"><nav><div class="logo">처음 보는 문서</div>{nav}</nav>
<main id="top"><h1>Day 5 — 처음 보는 스캔 문서를 손대지 않고 넣으면</h1><p class="subt">회사 스캔 자료 42개를 받아 형식을 판별하고, 대표 9종을 OCR해 한수원 교재용 설정 그대로 시험했습니다. 문서 내용은 싣지 않았고 수치만 정리했습니다.</p>{body}</main></div></body></html>"""
open(f"{R}/단계31_처음보는문서.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계31_처음보는문서.html", VAULT)
print("done | dify:", len(re.findall("dify", h, re.I)), "| scan", s, "| ctrl", c)
