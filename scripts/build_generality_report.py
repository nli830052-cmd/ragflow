"""단계29: 우리 RAG vs Dazzi(AutoRAG) 범용성 비교. Usage: python -X utf8 scripts/build_generality_report.py"""
import os, re, shutil, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = re.search(r"EXTRA = \"\"\"(.*?)\"\"\"", open(r"C:\lyn\dify-lab\scripts\build_autorag_report.py", encoding="utf-8").read(), re.S).group(1)
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
def bars(items, mx): return "".join(f"<div class='bar'><span class='n'>{n}</span><span class='b {c}' style='width:{int(300*v/mx)}px'></span><span class='v'>{v}{u}</span></div>" for n, v, c, u in items)
T = lambda k, s: f"<span class='tag {k}'>{s}</span>"
D = r"C:\lyn\dify-lab\data\autorag"
A = json.load(open(f"{D}/ar_sample_big.json", encoding="utf-8")); O = json.load(open(f"{D}/our_sample_big.json", encoding="utf-8")); A0 = json.load(open(f"{D}/ar_sample_lite1.json", encoding="utf-8"))
n = len(A)
def st(Rs, f=lambda r: True):
    x = [r for r in Rs if f(r)]; return len(x), sum(1 for r in x if r.get("rank_doc") == 1), sum(1 for r in x if r.get("rank_doc")), sum(1 for r in x if r.get("rank_kw"))
grp = {"문장(규정·회의록·교육자료)": lambda r: r["type"] == "문장", "표·식별자(점검대장·부품·로그)": lambda r: r["type"] in ("표", "표/식별자", "식별자"), "버전·중복(계약서 초안/수정본)": lambda r: r["type"] in ("버전", "중복"), "스캔(OCR 필요)": lambda r: r["type"].startswith("스캔")}
ar, ou = st(A), st(O); ar0 = st(A0)

diff = table(["비교 항목", "우리가 만드는 RAG", "Dazzi (AutoRAG)", "시험에서 확인한 사실"], [
    ["목표", "어떤 문서가 들어와도 처리하는 범용 RAG (교재로 시작)", "개인 PC의 문서·메일·메신저를 제자리에서 검색하는 범용 에이전트", "목표는 같음. 차이는 <b>어디까지 이미 구현되어 있는가</b>"],
    ["문서 형식 읽기", "스캔 PDF를 쪽 단위로 OCR해 청크화(교재에서 검증). docx·xlsx·pptx·md·csv·txt는 이번 시험용 변환기로 임시 처리 — <b>제품화 필요</b>", "HWP·PDF·DOCX·XLSX·PPTX·EML·텍스트 내장 파서(kordoc, 시트는 행 단위)", "Dazzi는 설치 직후 8개 형식을 바로 읽음(72개 문서 모두 색인)"],
    ["스캔 문서", "OCR 기본 적용(RapidOCR PP-OCRv5)", "OCR이 <b>기본 꺼짐</b> — 켜야 읽음", f"OCR 끈 상태: 스캔 문항 {st(A0, grp['스캔(OCR 필요)'])[2]}/{st(A0, grp['스캔(OCR 필요)'])[0]} 검색 / 켠 상태: {st(A, grp['스캔(OCR 필요)'])[2]}/{st(A, grp['스캔(OCR 필요)'])[0]}"],
    ["검색 방식", "의미(밀집 벡터) + 한국어 형태소 BM25 + 리랭커", "BM25 + SPLADE(+밀집) + grep, 리랭커는 선택", "이번 Dazzi 측정은 검색만(lite retrieve): 24문항 모두 MinSync 혼합 검색(밀집+한국어 SPLADE+BM25)이 표시됨. 리랭커·에이전트는 없었음"],
    ["답변·근거", "쪽 단위 인용·근거 하이라이트, 되묻기·거절 규칙", "근거 번호·2단계 검증·결정 모델(Jev)", "이번 시험은 검색 단계만 비교(답변 단계 미비교)"],
    ["중복·버전", "없음", "dupey: 동일본·유사본·변경점", "계약서 초안/수정본은 두 시스템 모두 둘 다 후보에 올림"],
    ["설치·자원", "Qdrant·임베딩·리랭커 서버 구성", "npm 패키지 하나 + 첫 색인 때 검색 엔진·모델 자동 내려받기(작업 폴더 약 387MB)", "첫 색인 약 6분(모델 내려받기 포함), 72개 문서 재색인 약 4분"],
    ["응답 속도", f"질문당 약 {sum(r['sec'] for r in O)/n:.1f}초(상주 서비스)", f"질문당 약 {sum(r['sec'] for r in A)/n:.0f}초(명령 호출마다 모델 로딩)", "속도 비교는 실행 방식 차이이며 상주 서비스로 띄우면 달라질 수 있음"],
    ["오프라인", "전체 로컬", "검색은 로컬, 결정 모델·호스팅 LLM은 기본 클라우드", "이번 시험은 전부 로컬에서 수행(외부 전송 없음)"]])

method = (f"<p><b>방법</b> 제가 만든 가상 문서 72개를 두 시스템에 같은 조건으로 넣었습니다. 형식은 docx·xlsx·pptx·pdf(텍스트)·pdf(스캔)·md·csv·txt 8종이고, 원본 9개에 <b>이름·번호·수치만 다른 방해 문서 63개</b>(규정 12, 점검대장 8, 교육자료 6, 계약서 10, 스캔 6, 회의록 8, 부품목록 5, 로그 8)를 섞어 비슷한 문서 속에서 찾는 변별력을 보았습니다. "
          f"질문 {n}개는 문장·표·식별자(문서번호·장비코드·오류코드)·버전·스캔을 포함하며, 각 질문의 정답 문서가 상위 5개 결과에 들어오는지, 정답 문구가 들어 있는 조각이 나오는지를 측정했습니다(검색 단계만, 답변 생성 없음).</p>"
          + bars([("정답 문서 1위 — 우리", ou[1], "g", f"/{n}"), ("정답 문서 1위 — Dazzi", ar[1], "", f"/{n}"), ("정답 문서 상위5 — 우리", ou[2], "g", f"/{n}"), ("정답 문서 상위5 — Dazzi", ar[2], "", f"/{n}"), ("정답 문구 포함 — 우리", ou[3], "g", f"/{n}"), ("정답 문구 포함 — Dazzi", ar[3], "", f"/{n}")], n))
byt = table(["문서·질문 유형", "문항", "우리 1위/상위5", "Dazzi 1위/상위5"], [[k, st(O, f)[0], f"{st(O, f)[1]} / {st(O, f)[2]}", f"{st(A, f)[1]} / {st(A, f)[2]}"] for k, f in grp.items()])
res = (method + "<p><b>결과</b> 형식별로 보면 다음과 같습니다.</p>" + byt +
       "<p>방해 문서를 섞지 않은 9개 문서 조건에서는 Dazzi도 스캔 제외 21문항을 모두 상위 5위 안에 찾았습니다(OCR 끈 기본 상태에서는 스캔 3문항을 전혀 찾지 못함). 방해 문서가 63개 섞이자 Dazzi는 3문항(문서번호 HR-2026-014를 묻는 식별자 질문, 불량 장비를 묻는 점검대장 표 질문, 계약서 지체상금률 질문)에서 정답 문서를 상위 5위 밖으로 놓쳤고, 같은 종류의 문서가 많은 안전교육 자료·계약서에서는 1위가 밀렸습니다. 우리 엔진은 5위 안에서 모두 찾았지만 1위는 스캔·중복 질문에서 밀렸습니다.</p>")
cav = ("<ul><li><b>비교 조건이 같지 않습니다.</b> Dazzi는 이번에 <code>lite retrieve</code>(검색만)로 측정했습니다. 검색은 MinSync 혼합 검색(밀집 임베딩 + 한국어 SPLADE + BM25)이었고, 리랭커와 에이전트(질문 분해·grep·결정 모델)는 쓰지 않았습니다. 우리 엔진은 밀집·키워드·리랭커를 모두 사용했습니다. (정정: 이전 판의 '의미 검색을 쓰지 않았다'는 문구는 근거가 없어 고쳤습니다. 별도 임베딩 서버는 켜지 않았지만 MinSync가 자체적으로 임베딩을 처리하는 설정이었습니다.) 따라서 이 숫자는 '검색 방식의 우열'이 아니라 '이번 구성에서의 결과'입니다.</li>"
       "<li>Dazzi의 에이전트 모드(grep, 질문 분해, 결정 모델)와 답변 단계는 측정하지 않았습니다.</li><li>문서는 제가 만든 가상 자료이고 규모가 작습니다(72개, 24문항). 방향을 보는 용도이며 수치 일반화는 어렵습니다.</li>"
       "<li>우리 쪽 형식별 변환기는 이번 시험을 위해 임시로 만든 것입니다. 실제로 쓰려면 형식별 파서를 제품에 넣어야 합니다.</li><li>한글(HWP)·표가 복잡한 PDF·여러 쪽 문서는 이번 시험에 없습니다.</li></ul>")
nxt = ("<ul><li>Dazzi 에이전트 모드(질문 분해·grep·결정 모델)와 리랭커를 켠 구성으로 같은 24문항을 다시 측정해 조건을 맞춥니다. 에이전트는 클라우드 모델이 필요해 문서 반출 허용 자료로만 시험할 수 있습니다.</li><li>우리 RAG에 <b>형식별 파서(docx·xlsx·pptx·hwp 등)</b>를 정식으로 넣는 방안을 검토합니다(Dazzi의 kordoc 파서 방식 참고).</li>"
       "<li>스캔 문서·표·정확 문자열 질문을 늘린 세트로 범용성 평가를 확장합니다.</li><li>Dazzi 에이전트 모드를 로컬 LLM으로 돌려 답변까지 비교합니다.</li></ul>")
secs = [("a", "1", "무엇이 다른가 — 우리 RAG vs Dazzi", diff), ("b", "2", "시험 방법과 결과 — 여러 형식의 문서", res), ("c", "3", "비교 조건과 한계", cav), ("d", "4", "다음 단계", nxt)]
nav = "".join(f"<a href='#{i}'><b>{nm}</b> {t}</a>" for i, nm, t, _ in secs)
kp = [("정답 문서 1위", f"{ou[1]} vs {ar[1]}", f"우리 vs Dazzi, /{n}"), ("정답 문서 상위5", f"{ou[2]} vs {ar[2]}", f"우리 vs Dazzi, /{n}"), ("Dazzi 스캔(OCR 끔)", f"{st(A0, grp['스캔(OCR 필요)'])[2]}/{st(A0, grp['스캔(OCR 필요)'])[0]}", "기본 설정에서는 못 읽음"), ("읽은 형식", "8종", "72개 문서 모두 색인")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
body = "".join(sect(i, nm, t, b) for i, nm, t, b in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 5 — 우리 RAG vs Dazzi</title><style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d5e")}<div class="wrap"><nav><div class="logo">우리RAG vs Dazzi</div>{nav}</nav>
<main id="top"><h1>Day 5 — 우리 RAG vs Dazzi: 어떤 문서든 처리하는가</h1><p class="subt">우리가 만드는 RAG도 목표는 '어떤 문서가 들어와도 처리'입니다. Dazzi(AutoRAG)와 무엇이 다른지, 여러 형식의 문서로 같은 질문을 던져 비교했습니다. 모두 로컬 PC에서 수행했습니다.</p>{k}{body}</main></div></body></html>"""
open(f"{R}/단계29_범용성비교.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계29_범용성비교.html", VAULT)
print("pages updated", SN.refresh_all(), "| dify:", len(re.findall("dify", h, re.I)))
