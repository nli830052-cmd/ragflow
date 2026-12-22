"""Stage page 단계28: AutoRAG(Dazzi) 비교 — 발표(PPT)·오픈소스 분석 + 우리 엔진에 붙여 본 시험 5가지. Usage: python -X utf8 scripts/build_autorag_report.py"""
import os, re, shutil, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
from autorag_deep_sections import SECS as DEEP
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = """.bar{display:flex;align-items:center;gap:8px;margin:4px 0;font-size:13px}.bar .n{width:170px;color:#334155}.bar .b{height:14px;border-radius:4px;background:#94a3b8}.bar .b.g{background:#22c55e}.bar .b.r{background:#ef4444}.bar .b.y{background:#f59e0b}.bar .v{color:#0f172a;font-weight:600}
.tag{display:inline-block;border-radius:6px;padding:1px 8px;font-size:12px;font-weight:700;color:#fff}.tag.ok{background:#16a34a}.tag.no{background:#dc2626}.tag.hold{background:#64748b}.tag.part{background:#d97706}"""
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
def bars(items, mx):
    return "".join(f"<div class='bar'><span class='n'>{n}</span><span class='b {c}' style='width:{int(300*v/mx)}px'></span><span class='v'>{v}{u}</span></div>" for n, v, c, u in items)
T = lambda k, s: f"<span class='tag {k}'>{s}</span>"

what = ("<p><b>Dazzi</b>는 AutoRAG 엔진을 뒤에 둔 공식 데스크톱 앱(Mac·Windows)입니다. 내 PC의 폴더·메일·메신저·노트를 <b>옮기지 않고 제자리에서</b> 한 번에 검색하고, 답마다 근거 문장을 연결해 보여 줍니다. 공개된 것은 엔진(TypeScript, Apache-2.0)이고 앱 화면 소스는 저장소에 없습니다. "
        "저장소 이름은 같지만 예전 AutoRAG(RAG 파이프라인 자동 최적화 도구)는 <code>legacy/</code>로 옮겨졌고, 지금은 '개인 사서 에이전트'입니다.</p>"
        + table(["발표 슬라이드", "소스에서 확인한 방법", "우리 엔진과 비교"], [
            ["질문 하나가 지나가는 8단계", "라우팅 → 질문 분해(최대 5개) → 소스 선택 → 병렬 검색·병합 → 읽기 → 빠른 답 후 검증 → 인용 정리 → 메모리", "되묻기·거절 규칙은 있고 분해·검증 계층은 기본 꺼짐"],
            ["옮기지 않고 제자리에서", "원본은 그대로, 파싱본(마크다운)과 쪽 위치 파일만 따로 저장", "쪽 단위 청크를 Qdrant에 저장(원본 PDF 그대로)"],
            ["승부는 임베딩보다 파싱", "HWP·PDF·DOCX는 kordoc, 엑셀은 행마다 한 줄 문장, 스캔은 PP-OCRv5", "같은 OCR 계열(PP-OCRv5) 사용"],
            ["동일본과 버전", "dupey: 완전 동일(SHA-256)·비슷한 버전(Latest/Similar) 묶기", "교재 1권이라 해당 없음(사내 문서로 넓힐 때 후보)"],
            ["한국어는 SPLADE가 이긴다", "KURE-Sparse-nano 학습형 희소 검색(R@5 0.825 vs BM25 0.732)", "BM25+Kiwi 사용 — <b>비교 시험은 모델 설치 승인 대기</b>"],
            ["grep은 파싱본 위에", "파싱 미러에 ripgrep → 원본 쪽·줄 역매핑. 정확 문자열은 희소 검색이 약해서 보완", "<b>없음 → 시험 ①</b>"],
            ["빨리 답하고 꼼꼼히 고친다", "증거 원장에 발급된 ID만 인용, 주장 단위 검증 후 틀린 문장만 수정", "<b>시험 ④·⑤</b>"],
            ["결정 모델 Jev", "'예/아니오 확률·선택·등급' 타입 질문에 답하는 판단 전용 모델, 기준값은 코드가 쥠", "클라우드 모델이라 도입 대신 방식만 <b>시험 ⑤</b>"]]))

summary = table(["시험", "무엇을 붙였나", "결과", "판정"], [
    ["① grep(정확 문자열) 채널", "질문의 영문 약어·숫자 단위를 쪽 텍스트에서 그대로 찾아 후보 풀에 합침(재순위 전)", "정답쪽 상위 4쪽 포함 <b>92 → 93</b> / 나빠진 질문 0", T("part", "보조 채널로 채택 후보")],
    ["② SPLADE 희소 검색", "BM25 자리에 학습형 희소 검색(299MB 모델)", "모델 설치가 필요해 <b>승인 전이라 시험하지 않음</b>", T("hold", "승인 대기")],
    ["③ 표 행 한 줄 문장화", "표문장을 <code>[표 제목 · 쪽] 열: 값 | 열: 값</code> 형식으로 다시 색인", "표 질문 42개 1위 정답 <b>37 → 33</b>, 4쪽 안 40 → 39", T("no", "채택 안 함")],
    ["④ 인용 원장 검증", "답이 인용한 쪽이 실제 검색된 쪽에 있는지 확인", "답한 92건 중 검색 밖 쪽 인용 <b>0건</b> (이미 충족)", T("ok", "추가 효과 없음")],
    ["⑤ 타입 질문 판정(로컬 gemma3n)", "'근거로 답할 수 있나', '답이 근거에 뒷받침되나'를 확률로 질문", "답 가능 판별 AUC 0.84 / <b>오답 탐지 AUC 0.45</b>(우연 수준)", T("no", "오답 탐지엔 부적합")]])

t1 = ("<p><b>방법</b> 평가 100문항 중 정답쪽이 있는 94문항으로 측정했습니다(검색 단계만, LLM 없음). 질문에서 영문 약어·숫자+단위·따옴표 말을 뽑아 1,064쪽 텍스트에서 공백 무시로 그대로 찾고, 드문 말일수록 가중해 상위 5쪽을 후보 풀(융합 상위 30)에 합친 뒤 같은 재순위기로 다시 정렬했습니다.</p>"
      + bars([("현재 상위 4쪽에 정답", 92, "", "/94"), ("grep 합친 뒤 상위 4쪽에 정답", 93, "g", "/94"), ("현재 1위가 정답", 78, "", "/94"), ("합친 뒤 1위가 정답", 78, "g", "/94")], 94)
      + "<p><b>결과</b> 좋아진 질문 1개(<b>Q040</b> HPSI 펌프 투입 시간 — 질문의 영문 약어를 쪽 텍스트에서 그대로 찾아 후보에 올림), 나빠진 질문 0개, 순위가 내려간 질문 0개.</p>"
      "<p><b>grep 단독 성능</b> 정확한 말이 들어 있는 질문 30개 중 1위 정답 2개, 상위 3위 안 12개, 상위 10위 안 18개 → 단독 검색으로는 약하고 <b>보조 채널로 합칠 때만</b> 의미가 있습니다. Q041(Part Strength Group)은 grep 3위로 찾았지만 합친 뒤 재순위에서 4쪽 밖으로 밀렸습니다.</p>"
      "<p><b>이 시험의 한계</b> 현재 검색이 이미 92/94라서 개선 여지가 2건뿐입니다. 효과를 입증하려면 정확 문자열 위주의 어려운 질문 세트가 따로 필요합니다.</p>")
t2 = ("<p>KURE-Sparse-nano(Apache-2.0, 299MB)를 받아야 하고, 설치 전 승인 원칙에 따라 <b>시험하지 않았습니다.</b> 승인되면 BM25 자리에 넣어 같은 94문항으로 비교합니다. 참고: 발표의 0.825는 '파일(또는 동일 복사본)이 상위 k에 들었는가'를 작성자 PC 문서 594질문으로 잰 값이라 우리 교재(쪽 단위·OCR 포함)와 조건이 다릅니다. 또한 검색 단계 정답률이 이미 높아(92/94) 큰 개선은 기대하기 어렵습니다.</p>")
t3 = ("<p><b>방법</b> 표문장 78개 중 원본 표와 짝이 맞는 50개를 AutoRAG 방식(행마다 한 줄, 표 제목·쪽 앞에 붙이고 <code>열: 값</code>을 <code>|</code>로 연결)으로 다시 만들어 별도 컬렉션(<code>hansu_AR_tbl</code>)에 색인하고, 표 관련 질문 42개(표·본문+표·표+표·단위·표기)로 현재 컬렉션과 비교했습니다.</p>"
      + bars([("현재 1위 정답", 37, "", "/42"), ("새 형식 1위 정답", 33, "r", "/42"), ("현재 4쪽 안 정답", 40, "", "/42"), ("새 형식 4쪽 안 정답", 39, "r", "/42")], 42)
      + "<p><b>결과</b> 나빠진 질문 Q072·Q075·Q081·Q084, 좋아진 질문 없음. 현재 표문장은 '변수 설계압력의 단위 psia, 설계치 2,500'처럼 자연어에 가까운 문장이라, 기호(<code>|</code>·<code>:</code>)로 이은 형식보다 임베딩과 맞는 것으로 보입니다(원인 확인은 하지 않음). <b>채택하지 않고</b> 현재 형식을 유지합니다. 단, 78개 중 28개는 짝을 못 찾아 변환하지 못한 부분 시험입니다.</p>")
t4 = ("<p><b>방법</b> 저장된 100문항 답변에서 답이 인용한 쪽(출처 표기)을 검색된 상위 쪽·정답쪽과 대조했습니다.</p>"
      + bars([("답한 질문", 92, "", ""), ("인용이 있는 답", 92, "", ""), ("검색 밖 쪽을 인용", 0, "g", ""), ("인용 쪽이 모두 정답쪽", 79, "", "/92")], 92)
      + "<p><b>결과</b> 인용 규칙(검색되지 않은 쪽 인용은 폐기)에 걸릴 답이 0건입니다. 우리 엔진은 이미 검색된 청크로만 출처를 붙이기 때문입니다. 정답쪽과 다른 쪽을 함께 인용한 13건 중 10건은 정답으로 판정된 답입니다(이웃 쪽·같은 내용 쪽). <b>도입해도 지금은 바뀌는 것이 없고</b>, 이후 LLM이 직접 출처를 쓰는 구조로 바꿀 때 필요한 안전장치입니다.</p>")
t5 = ("<p><b>방법</b> AutoRAG의 판단 방식(예/아니오 확률을 묻고 기준값은 코드가 정함)을 로컬 gemma3n:e4b로 재현했습니다. ⓐ 답하기 전 '이 근거만으로 질문에 답할 수 있나', ⓑ 답한 뒤 '답이 근거에 뒷받침되나'를 100문항에 물었습니다(소요 약 2분).</p>"
      + bars([("ⓐ 답 가능 vs 답없음·모호 AUC", 0.84, "g", ""), ("ⓑ 맞은 답 vs 틀린 답 AUC", 0.45, "r", "")], 1.0)
      + "<p><b>결과</b> ⓐ 답없음 3개는 0.0으로 모두 걸렀지만 모호 3개는 0.7, 답이 있는 질문 17개도 0.5 미만으로 잘못 걸렀습니다(표본: 답 불가 6개뿐). ⓑ 틀린 답 14개 중 의심으로 걸린 것이 0개 — 점수가 거의 0 아니면 1로 갈려(1.0이 84/92) 기준값으로 오답을 가를 수 없었습니다. <b>로컬 소형 모델의 확률은 보정되지 않아</b> AutoRAG 문서가 sLLM 대체에 붙인 경고와 같은 결과입니다. 오답 탐지에는 쓰지 않고, 답 가능 여부를 기존 규칙(점수·질문어 검사)과 함께 보조로 볼 때만 후보입니다.</p>")

fit = table(["구분", "항목", "판단"], [
    ["적용 후보", "grep 보조 채널(정확 문자열)", "검색은 안전(나빠진 질문 0). 정확 문자열 어려운 질문 세트로 효과 확인 후 반영"],
    ["적용 후보", "표 행 문장화 규칙(표 제목·단위·병합 머리글)", "형식 자체는 현재가 더 좋았음 → 현재 유지, 병합 머리글 처리 규칙만 참고"],
    ["승인 후 시험", "SPLADE 희소 검색", "모델 299MB 설치 필요. 검색 단계가 이미 높아 개선 폭은 작을 가능성"],
    ["중기", "증분 파싱·중복/버전 묶기·HWP 파서(kordoc)", "교재 외 사내 문서로 넓힐 때"],
    ["보류(정책)", "Dazzi 앱·호스팅 모델·중계 서버·Jev 클라우드", "질문·발췌가 외부로 나감 → 오프라인 원칙과 충돌"],
    ["확인 필요", "라이선스", "엔진 Apache-2.0. 임베딩 모델 EmbeddingGemma는 Gemma 약관, 선택 기능 nogon은 AGPL"]])
lim = ("<ul><li>Dazzi 앱 본체의 내부 동작은 소스가 공개되지 않아 확인하지 못했습니다.</li><li>저장소 문서의 정확도 수치는 작성자 PC 기준이며 우리 데이터로 재현하지 않았습니다.</li>"
       "<li>평가 100문항은 검색 단계가 이미 92/94라 ①②의 효과를 입증하기엔 여유가 작습니다.</li><li>③은 표문장의 일부(50/78)만 바꾼 시험입니다. ⑤는 답 불가 질문이 6개뿐입니다.</li>"
       "<li>저장소 문서끼리 어긋나는 부분이 있습니다(Jev를 끌 수 있는지). 실제 동작은 코드로 확인이 필요합니다.</li></ul>")

secs = [("a", "1", "AutoRAG·Dazzi 란 — 발표와 소스 대조", what), ("s", "2", "시험 5가지 한눈에", summary),
        ("t1", "①", "grep(정확 문자열) 채널 합치기", t1), ("t2", "②", "SPLADE 희소 검색", t2), ("t3", "③", "표 행 한 줄 문장화", t3),
        ("t4", "④", "인용 원장 검증", t4), ("t5", "⑤", "타입 질문 판정(로컬 모델)", t5), ("f", "3", "우리 회사 적용 검토", fit), ("l", "4", "한계", lim)]
secs = secs[:1] + DEEP + secs[1:]
nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
kp = [("grep 합친 뒤 4쪽 안 정답", "92 → 93", "/94, 나빠진 0"), ("표 행 한 줄 형식", "37 → 33", "표 질문 1위 정답/42"), ("인용 검증 폐기", "0건", "92건 중"), ("로컬 판정 오답 탐지 AUC", "0.45", "우연 수준")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 5 — AutoRAG 비교</title><style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d5d")}<div class="wrap"><nav><div class="logo">AutoRAG 비교</div>{nav}</nav>
<main id="top"><h1>Day 5 — AutoRAG(Dazzi) 비교</h1><p class="subt">발표 자료와 오픈소스 소스를 분석하고, 가져올 만한 방법 5가지를 우리 엔진(100문항 평가)에 붙여 봤습니다. 모두 로컬 PC에서, 엔진 설정은 바꾸지 않고 측정했습니다.</p>{k}{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
open(f"{R}/단계28_AutoRAG비교.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계28_AutoRAG비교.html", VAULT)
print("pages updated", SN.refresh_all(), "| dify:", len(re.findall("dify", h, re.I)))
