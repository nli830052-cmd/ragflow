"""단계36: 샘플 문서 2종(글로브밸브·원심펌프) 16문항 — 우리 RAG와 Dazzi 검색, 질문·답 세트. Usage: python -X utf8 scripts/build_pump_report.py"""
import html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; V = r"C:\lyn\RAGFlow\ragflow\data\scan_v"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = re.search(r"EXTRA = \"\"\"(.*?)\"\"\"", open(r"C:\lyn\dify-lab\scripts\build_autorag_report.py", encoding="utf-8").read(), re.S).group(1)
J = lambda p: json.load(open(p, encoding="utf-8")); e = html.escape
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
A0 = J(f"{V}/PUMP/results_before_gatefix.json"); A1 = J(f"{V}/PUMP/results.json"); B = J(f"{V}/PUMP_B/results.json"); C = J(f"{V}/PUMP_C/results.json")
# 직접 읽고 판정한 값(O 맞음, P 일부만, X 틀림). 자동 채점은 #9(B)를 틀림, #4(A 수정 전)를 맞음으로 잘못 매겼고 #11은 핵심어가 너무 엄격해 틀림으로 표시했음
MAN = {"A0": {i: "O" for i in range(1, 17)}, "A1": {i: "O" for i in range(1, 17)}, "B": {i: "O" for i in range(1, 17)}, "C": {i: "O" for i in range(1, 17)}}
for i in (4, 5, 9): MAN["A0"][i] = "X"
MAN["C"][12] = "P"
MK = {"O": "<b style='color:#1a7f37'>맞음</b>", "P": "<b style='color:#b7791f'>일부만</b>", "X": "<b style='color:#c62828'>틀림</b>"}
def cite_ok(r):
    m = re.search(r"문서\s*(\d{4})\s*쪽", r["answer"]); return bool(m) and int(m.group(1)) == r["page"]
def cnt(res, k): return sum(1 for i, r in enumerate(res, 1) if MAN[k][i] == "O")
n_cite = {k: sum(1 for r in x if cite_ok(r)) for k, x in (("A1", A1), ("B", B), ("C", C))}
NM = {"A0": "우리 전체(수정 전)", "A1": "우리 전체(수정 후)", "B": "우리 검색 + 원 답", "C": "Dazzi 검색 + 원 답"}
top1 = {"A1": sum(1 for r in A1 if r.get("rank") == 1), "B": sum(1 for r in B if r.get("rank") == 1), "C": sum(1 for r in C if r.get("rank") == 1)}; top4 = {k: sum(1 for r in x if r.get("rank")) for k, x in (("A1", A1), ("B", B), ("C", C))}
kp = [("직접 읽고 채점한 정답", f"{cnt(A1, 'A1')} / 16", "우리 전체(수정 후)"), ("Dazzi 검색 + 같은 답변 모델", f"{cnt(C, 'C')} / 16", "일부만 1개"), ("거절 원인", "교재 어휘 검사", "수정 전 3문항 거절"), ("쪽 근거가 맞는 답", f"{n_cite['A1']} vs {n_cite['C']}", "우리 vs Dazzi 조각")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
how = ("<p><b>목적</b> 사용자가 준 두 샘플 문서(<code>(절차-표준-018) Globe Valve 정비.pdf</code>, <code>(절차-표준-020) 범용 원심펌프 정비.pdf</code>, 각 9쪽)에 같은 질문 16개를 던져, 우리 RAG와 Dazzi의 <b>검색 결과로 만든 답</b>을 질문·답 세트로 비교합니다.</p>"
       "<p><b>방법</b> 검색 엔진만 바꾸고 나머지는 같게 맞췄습니다.</p><ul><li>질문 16개: 문서를 읽고 직접 작성(절차 수치·방법·순서·이유 유형, 두 문서의 공통 문구가 겹치는 질문 포함)</li>"
       "<li>같은 답변 모델 gemma3n, 같은 프롬프트, 상위 4개 조각만 전달</li><li>B: 우리 검색의 4조각 + 후처리 없는 원 답 / C: Dazzi 검색(<code>lite retrieve</code>)의 4조각 + 원 답</li>"
       "<li>모든 처리는 로컬에서 했고 문서와 질문이 밖으로 나가지 않았습니다. Dazzi 에이전트 모드(클라우드 모델)는 이번에 실행하지 않았습니다.</li></ul>")
summ = (k + table(["구성", "정답 쪽 상위 4", "1위", "직접 읽은 정답", "쪽 근거가 맞는 답"], [
    ["우리 전체(수정 전)", "16", "16", f"{cnt(A0, 'A0')} / 16", "-"], ["<b>우리 전체(수정 후)</b>", f"{top4['A1']}", f"{top1['A1']}", f"<b>{cnt(A1, 'A1')} / 16</b>", f"{n_cite['A1']} / 16"],
    ["B 우리 검색 + 원 답", f"{top4['B']}", f"{top1['B']}", f"{cnt(B, 'B')} / 16", f"{n_cite['B']} / 16"], ["C Dazzi 검색 + 원 답", f"{top4['C']}", f"{top1['C']}", f"{cnt(C, 'C')} / 16", f"{n_cite['C']} / 16"]]) +
    "<p><b>읽는 법</b> 두 문서는 각 9쪽에 합쳐 1,100자 안팎의 쪽 18개뿐이라 검색은 두 엔진 모두 거의 천장입니다. <b>정답률 차이로 우열을 말하기에는 규모가 작고</b>, 검색 순위에서 Dazzi가 1위 아닌 경우(14/16)도 상위 4개 안에는 모두 들어 있었습니다. 의미 있는 차이는 정답률이 아니라 아래 두 가지입니다.</p>"
    "<ul><li><b>쪽 근거:</b> 우리 조각에는 '[문서 N쪽]' 표시가 붙어 있어 답이 정확한 쪽을 인용합니다. Dazzi 조각은 글만 있고 쪽 번호가 글 안에 없어서, 같은 모델이 출처를 지어내거나 파일명·엉뚱한 글자(예: 힌디 문자가 섞인 문서명)로 적었습니다. 쪽 정보는 Dazzi 쪽에서는 별도 사이드카 파일에 있고, 이번 비교의 검색 결과에는 포함되지 않았습니다.</li>"
    "<li><b>완전성:</b> 성능시험 절차(#12)에서 Dazzi 조각은 문단이 끊겨 '작동 상태 확인' 단계가 빠진 답이 나왔습니다(일부만).</li></ul>")
# 질문·답 세트
rows = []
for i in range(16):
    q = A1[i]; gold = f"{q['doc']} {q['page'] % 1000}쪽<br><span style='color:#666'>핵심어: {e(', '.join(q['keys']))}</span>"
    cell = lambda r, k: f"{MK[MAN[k][r['id']]]}<br>{e(r['answer']).replace(chr(10), '<br>')}<br><span style='color:#888'>검색 순위: {r.get('rank') or '-'}위</span>"
    prev = f"<br><span style='color:#c62828'>(수정 전: {e(A0[i]['answer'][:20])})</span>" if MAN['A0'][q['id']] == "X" else ""
    rows.append([q["id"], e(q["question"]), gold, cell(A1[i], "A1") + prev, cell(B[i], "B"), cell(C[i], "C")])
qa = table(["#", "질문", "정답 위치", "우리 전체(수정 후)", "B 우리 검색+원 답", "C Dazzi 검색+원 답"], rows) + "<p style='color:#666'>채점은 제가 문서와 답을 직접 읽고 했습니다(자동 채점기는 #9 B를 틀림으로, 수정 전 #4를 맞음으로 잘못 판정해서 쓰지 않았습니다). 검색 순위는 정답 쪽이 상위 몇 번째인지입니다.</p>"
cause = ("<p>수정 전 우리 전체 파이프라인은 <b>3문항(#4, #5, #9)을 정답 쪽을 1위로 찾고도 '문서에서 찾을 수 없습니다'로 거절</b>했습니다. 검색·답변 모델 문제가 아니었습니다.</p>"
         "<ul><li><b>원인:</b> 답이 없는 질문을 막으려고 질문의 핵심 단어(액체침투탐상검사, 자력밀봉식, 소모품, 시간)가 문서에 나오는지 검사하는 단계가 있었는데, 이 검사가 <b>지금 질문받는 문서가 아니라 설정 파일에 고정된 교재의 어휘 목록</b>을 보고 있었습니다. 교재에 없는 단어는 어떤 새 문서에서든 검색 전에 거절됩니다.</li>"
         "<li><b>수정:</b> 검사가 질문받는 컬렉션의 실제 내용을 보게 했습니다(컬렉션이 바뀌면 목록을 새로 만듦). 또 '침투액 <b>시간</b>'처럼 문서에 '5분'으로만 적힌 경우를 위해 시간 단위 표기(분·초)를 동의어로 인정했습니다. 수정 후 3문항 모두 정확한 답과 쪽 인용이 나왔습니다.</li>"
         "<li><b>이전 시험에 미친 영향:</b> 이전 새 문서 질문 131개 중 13개가 이 검사에 걸렸고, 그중 10개는 정답 쪽을 찾았는데도 거절로 처리됐습니다. 아래 5절에 재측정 값을 적었습니다.</li></ul>")
IMP = "IMPACT_PLACEHOLDER"
lim = ("<ul><li>문서 2개, 질문 16개이고 문서가 짧아 검색이 쉬운 조건입니다. 우열 판단용이 아니라 <b>방식 차이와 결함을 찾는 용도</b>입니다.</li><li>Dazzi는 검색 기능만 비교했습니다. 질문 분해·grep·결정 모델 같은 에이전트 모드는 클라우드 모델이 필요해 실행하지 않았고, 로컬 모델(qwen3.5)로는 한 질문에서 답을 끝내지 못했습니다.</li>"
       "<li>질문 16개를 제가 만들어서 우리 쪽에 유리하게 편향됐을 수 있습니다(문서 용어 그대로 사용).</li><li>쪽 번호 인용 차이는 Dazzi의 결함이 아니라, 이번 비교에서 쪽 정보를 조각에 붙이지 않은 방식의 결과입니다.</li></ul>")
secs = [("a", "1", "목적·방법", how), ("b", "2", "결과 요약", summ), ("c", "3", "질문·답 세트(16문항)", qa), ("d", "4", "우리 파이프라인이 거절한 원인과 수정", cause), ("e", "5", "이전 새 문서 시험에 미친 영향", IMP), ("f", "6", "한계", lim)]
def build(imp):
    s = [(i, b, t, imp if body == IMP else body) for i, b, t, body in secs]
    nav = "".join(f"<a href='#{i}'><b>{b}</b> {t}</a>" for i, b, t, _ in s); body = "".join(sect(i, b, t, bd) for i, b, t, bd in s)
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 5 — 샘플 문서 질문·답 비교</title><style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d5l")}<div class="wrap"><nav><div class="logo">질문·답 비교</div>{nav}</nav>
<main id="top"><h1>Day 5 — 샘플 문서 2종, 질문·답 세트 비교</h1><p class="subt">글로브밸브·원심펌프 정비 절차서 16문항을 우리 RAG와 Dazzi 검색으로 같은 답변 모델에 넣어 비교했고, 그 과정에서 새 문서 질문을 막던 어휘 검사 결함을 찾아 고쳤습니다.</p>{body}</main></div></body></html>"""
if __name__ == "__main__":
    imp = open(sys.argv[1], encoding="utf-8").read() if len(sys.argv) > 1 else "<p>(재측정 중)</p>"
    out = f"{R}/단계36_샘플문서비교.html"; open(out, "w", encoding="utf-8").write(build(imp)); shutil.copy(out, VAULT)
    print("ok | dify:", len(re.findall("dify", build(imp), re.I)), "| 정답", {k: cnt(x, k) for k, x in (("A0", A0), ("A1", A1), ("B", B), ("C", C))}, "| 쪽근거", n_cite)
