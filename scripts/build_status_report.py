"""Stage page 단계27: 사내 공유용 진행 현황 — 지금까지 만든 것, 적용한 방법론과 전후 결과, 질문 유형별 시험, 남은 과제.
Usage: python -X utf8 scripts/build_status_report.py"""
import base64, collections, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; OUT = "단계27_진행현황.html"
SCR = r"C:\Users\user\AppData\Local\Temp\claude\964e26ec67e16a67\fb636b98-47c9-4f6f-bbc0-9cb544d18a18\scratchpad"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
CSS += """.bars{margin:10px 0 18px}.bar{display:flex;align-items:center;gap:10px;margin:5px 0;font-size:13px}.bar .bl{width:230px;color:#334155}
.bar .bt{flex:1;background:#eef2f7;border-radius:6px;height:20px}.bar .bf{height:20px;border-radius:6px;display:block}.bar .bv{width:130px;text-align:right;font-weight:700}
.kpis{display:flex;gap:12px;margin:12px 0;flex-wrap:wrap}.kpi{flex:1;min-width:170px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px}.kpi b{display:block;font-size:24px;color:#1e3a8a}.kpi span{font-size:13px;color:#64748b}
.kpi i{font-style:normal;font-size:12px;color:#15803d;font-weight:700}
.flow{display:flex;gap:6px;align-items:stretch;flex-wrap:wrap;margin:12px 0}.flow div{background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:8px 10px;font-size:13px;min-width:120px}.flow div b{display:block;color:#1e3a8a}.flow em{align-self:center;color:#94a3b8;font-style:normal}
.imgs{display:flex;gap:10px;flex-wrap:wrap}.imgs figure{margin:0;flex:1;min-width:280px}.imgs img{width:100%;border:1px solid #e2e8f0;border-radius:8px}.imgs figcaption{font-size:12px;color:#64748b;margin-top:4px}
.ok{color:#15803d;font-weight:700}.ng{color:#b91c1c;font-weight:700}.tag{display:inline-block;font-size:11px;border-radius:6px;padding:1px 7px;background:#e2e8f0;color:#334155}"""


def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
def kpi(v, label, delta=""): return f"<div class='kpi'><b>{v}</b><span>{label}</span>" + (f"<br><i>{delta}</i>" if delta else "") + "</div>"
def bars(rows, mx): return "<div class='bars'>" + "".join(f"<div class='bar'><span class='bl'>{a}</span><span class='bt'><span class='bf' style='width:{v / mx * 100:.1f}%;background:{c}'></span></span><span class='bv'>{t}</span></div>" for a, v, c, t in rows) + "</div>"
def img(name, cap):
    p = os.path.join(SCR, name)
    return f"<figure><img src='data:image/png;base64,{base64.b64encode(open(p, 'rb').read()).decode()}'><figcaption>{cap}</figcaption></figure>" if os.path.exists(p) else ""
def jl(p): return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


# --- numbers read from the data, not typed
lib = json.load(open(r"C:\lyn\dify-lab\data\library\library.json", encoding="utf-8"))
chunks = sum(1 for _ in open(r"C:\lyn\dify-lab\data\library\chunks.jsonl", encoding="utf-8"))
res = jl(r"C:\lyn\dify-lab\data\eval100\results.jsonl")
by = collections.defaultdict(lambda: [0, 0])
for r in res: by[r["type"]][0] += 1; by[r["type"]][1] += bool(r["ok"])
ok_all = sum(v[1] for v in by.values())
ORDER = ["본문", "표", "그림", "단위·표기", "본문+표", "본문+그림", "파일간", "표+표", "답없음", "모호"]
GUIDE = {"본문": "본문 문장에서 값·이유를 찾는가", "표": "표 칸(행·열)의 값을 정확히 읽는가", "그림": "그림을 찾아 보여 주는가", "단위·표기": "단위·소수점·표기를 그대로 지키는가",
         "본문+표": "본문과 표를 함께 써서 답하는가", "본문+그림": "설명과 그림을 함께 주는가", "파일간": "서로 다른 권의 근거를 묶는가", "표+표": "두 표의 값을 함께 답하는가",
         "답없음": "교재에 없는 것은 '찾을 수 없다'고 하는가", "모호": "대상이 불분명하면 되묻는가"}

secs = []
secs.append(("s1", "요약", "한눈에 보는 현황", f"""<div class="kpis">{kpi("6권 → 1개 교재", "한수원 신입계통기초 6개 PDF를 한 교재로 통합 검색", "총 1,130쪽")}{kpi(f"{chunks:,}개", "검색용 조각(본문·표·그림)")}{kpi("44개", "표 전수 대조(원본 스캔과 직접 비교)", "의심 표 자동 표시")}{kpi("100문항", "유형별 핵심 시험 문항", f"자동 판정 {ok_all}/100 (이전 83)")}</div>
<p>스캔본 교재를 <b>인터넷 없이 이 PC 안에서만</b> 검색·답변합니다. 질문하면 답과 함께 <b>원본 스캔 위에 노란 근거 표시</b>가 나오고, 대상이 불분명한 질문은 되묻고, 교재에 없는 내용은 "문서에서 찾을 수 없습니다"라고 답합니다.</p>
<div class="flow"><div><b>스캔 PDF 6개</b>OCR·표 구조화·그림 설명</div><em>→</em><div><b>검색용 조각</b>쪽 번호·표·그림 기록</div><em>→</em><div><b>벡터 검색 + 키워드 검색</b>뜻이 비슷한 조각 + 낱말이 같은 조각</div><em>→</em><div><b>재순위</b>질문과 가장 맞는 4조각</div><em>→</em><div><b>로컬 LLM 답변</b>[문서]에 있는 내용만</div><em>→</em><div><b>근거 표시</b>원본 스캔 위 노란 줄</div></div>"""))

secs.append(("s2", "방법", "이번 기간 적용한 방법과 결과", table(["적용한 방법", "한 일", "결과"], [
    ["6개 파일 통합", "6권을 한 교재로 묶고 쪽 번호를 권별로 구분, 쪽 표시를 '책 이름 + 쪽'으로", "6권 모두 한 곳에서 검색, 권을 넘나드는 질문 가능"],
    ["표 전수 대조", "표를 원본 스캔과 하나씩 비교, 의심 표는 자동 표시 후 사람이 확인·교정", "44개 표 확인 완료, 값이 틀린 표 교정 반영"],
    ["유형별 질문 시험", "본문·표·그림·조합·단위·파일간·답없음·모호 유형으로 질문을 만들어 시험", "유형별 약점을 질문 단위로 확인"],
    ["근거 표시(노란 줄) 보정", "표 칸·행 인식, 질문이 가리키는 행만 표시, 출처 쪽을 표 번호로 바로잡음, 두 쪽에 걸친 답은 쪽마다 표시", "답이 맞은 질문 중 근거 표시가 맞는 수 148 → 157 / 174"],
    ["되묻기·거절 보강", "'정지신호', '탱크 용량' 같은 여러 뜻의 말은 되묻기, '이 원전' 같은 지시어는 이름을 물음, 교재에 없는 말('건설비')은 거절", "엉뚱한 표를 가져와 답하던 경우 차단"],
    ["그림 동시 요청", "'설명? 그림도 보여줘'는 그림 문장을 따로 검색해 그림 조각을 합침", "설명과 그림이 함께 나옴"],
])))

secs.append(("s3", "결과", "근거 표시(노란 줄) 개선 전후", f"""<p>답이 맞은 질문만 대상으로, 노란 줄이 실제 답이 적힌 줄을 덮는지 세었습니다(LLM 없이 다시 계산).</p>
{bars([("예상질문 200 — 개선 전", 148, "#94a3b8", "148 / 174"), ("예상질문 200 — 개선 후", 157, "#2563eb", "157 / 174"), ("유형별 질문 — 개선 전", 105, "#94a3b8", "105 / 151"), ("유형별 질문 — 개선 후", 116, "#2563eb", "116 / 151")], 174)}
<div class="imgs">{img("Q110_p3118.png", "예: 비상발전기 설계기준 — 답이 적힌 두 줄만 칠함")}{img("Q070_p2082.png", "예: 증기발생기 취출수 용량 — 본문 줄 표시")}{img("Q020_p1003.png", "예: 화학 및 체적제어계통 기능 — 문장 줄 표시")}</div>
<p class="note">숫자는 글자 비교로 센 값이라 실제 화면 확인과 다를 수 있습니다. 직접 확인용 검토 페이지로 계속 점검 중입니다.</p>"""))

secs.append(("s4", "시험", "질문 유형별 시험 (핵심 100문항)", f"""<p>유형별 181문항을 비율을 유지해 <b>100문항</b>으로 줄였습니다. 아래 '자동 판정'은 정답 단어·근거 쪽이 맞는지 기계로 센 값이고, 하이라이트·되묻기 품질은 사람이 직접 확인합니다.</p>
{table(["유형", "문항", "무엇을 보나", "자동 판정"], [[t, by[t][0], GUIDE[t], f"{by[t][1]} / {by[t][0]}"] for t in ORDER if t in by])}
{bars([("자동 판정 통과", ok_all, "#16a34a", f"{ok_all} / 100")], 100)}"""))

secs.append(("s5", "Q&A", "질문 종류별 처리 방식", table(["질문 종류", "누가 처리하나", "동작"], [
    ["대상이 빠진 질문 ('직경은?', '탱크 용량은?')", "백엔드 규칙(품사 분석)", "LLM 없이 되묻기: 어떤 탱크인지, 예시와 함께"],
    ["여러 뜻의 말 ('정지신호 종류')", "백엔드 목록", "원자로·터빈 중 무엇인지 되묻기"],
    ["일상어 ('원자로 물이 새면')", "백엔드 사전 + 검색", "교재 용어로 바꿔 검색. 사전에 없으면 거절될 수 있음(보강 중)"],
    ["교재에 없는 말 ('건설비', '냉각탑')", "백엔드(교재 전체 낱말 대조)", "LLM 없이 '문서에서 찾을 수 없습니다'"],
    ["단어 뜻 ('중수로가 뭐야')", "검색 + LLM", "교재에 적힌 설명으로만 답하고 출처 표시. 교재 밖 지식은 쓰지 않음"],
    ["앞 대화를 이어 묻기 ('그럼 피복관은?')", "LLM(질문 다시 쓰기)", "앞 질문과 합쳐 한 문장으로 만든 뒤 검색"],
])))

secs.append(("s6", "과제", "남은 과제와 다음 일정", table(["과제", "상태", "내용"], [
    ["표에서 질문이 가리키는 칸만 칠하기", "진행", "같은 행의 다른 칸(예: 표준형 칸)이 함께 칠해지는 경우 정리"],
    ["'A와 B는?' 질문 분리 검색", "진행", "A·B를 각각 검색해 합침(적용 직후 → 100문항 재검증 필요)"],
    ["OCR이 읽지 못한 줄", "대기", "OCR을 다시 돌려야 하는 몇몇 쪽(예: 화학폐기물 배수탱크 용량)"],
    ["일상어 사전 확장", "대기", "'새다 → 누설' 같은 일상 표현을 교재 용어로 연결"],
    ["교재 밖 용어 정책", "결정 필요", "교재에 없는 용어는 지금처럼 거절할지, '교재 밖 일반 설명'으로 구분해 답할지"],
    ["200문항 전체 재시험", "대기", "수정 후 자동 판정과 하이라이트를 한 번에 다시 측정"],
])))

nav = "".join(f'<a href="#{i}">{t}</a>' for i, b, t, _ in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Day 5 — 진행 현황</title><style>{CSS}</style></head><body>{SN.topbar("d5c")}<div class="wrap"><nav><div class="logo">진행 현황</div>{nav}</nav>
<main><h1>스캔 교재 질의응답(RAG) 개발 진행 현황</h1><p class="note">사내 공유용 요약 · 전 과정이 이 PC 안에서만 동작(인터넷 연결 없음)</p>{''.join(sect(i, b, t, body) for i, b, t, body in secs)}</main></div></body></html>"""
open(f"{R}/{OUT}", "w", encoding="utf-8").write(h)
print("written", OUT, len(h))
