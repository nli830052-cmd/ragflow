"""단계33: 쪽 내용 종류 판별과 종류별 처리 시험 보고서. Usage: python -X utf8 scripts/build_pagetype_report.py (문서 본문은 싣지 않음)"""
import json, math, os, re, shutil, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; D = r"C:\lyn\RAGFlow\ragflow\data\scan_v"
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
J = lambda p: json.load(open(p, encoding="utf-8"))
T = J(f"{D}/B0/types.json"); K = J(f"{D}/B0/kinds.json"); RES = {v: J(f"{D}/{v}/results.json") for v in ("B0", "B1", "B2", "H_B0", "H_B3")}
kind = lambda x: T.get(f"{x['doc']}:{x['page']%1000:03d}", "?")
KN = {"prose": "문장", "slide": "슬라이드·짧은 글", "table": "표", "drawing": "도면·그림", "blank": "빈 쪽"}
DN = {"전기": "협력사 교육(전기)", "기계": "협력사 교육(기계)", "배관": "협력사 교육(배관)", "학술": "학술대회 발표", "제어": "기술교류회(제어기기)", "배치": "발전소 배치 지침", "스캔문서": "SCAN_ 파일", "계통": "원자력계통설비 교재", "도면": "도면(설계 시 준비)"}
cnt = collections.defaultdict(dict)
for key, v in K.items(): d, t = key.split("|"); cnt[d][t] = v
tot = collections.Counter(); [tot.update(v) for v in cnt.values()]
dist = table(["문서"] + [KN[t] for t in ("prose", "slide", "table", "drawing", "blank")], [[DN[d]] + [cnt[d].get(t, 0) for t in ("prose", "slide", "table", "drawing", "blank")] for d in DN] + [["합계"] + [tot[t] for t in ("prose", "slide", "table", "drawing", "blank")]])
def bytype(rs, fn): return {k: (sum(1 for x in rs if kind(x) == k and fn(x)), sum(1 for x in rs if kind(x) == k)) for k in ("prose", "slide", "table")}
cor = lambda x: x["judge"] == "correct"; ret = lambda x: bool(x.get("rank"))
rows1 = []
for k in ("prose", "slide", "table"):
    rows1.append([KN[k], bytype(RES["B0"], cor)[k][1]] + [f"{bytype(RES[v], cor)[k][0]}" for v in ("B0", "B1", "B2")])
allr = RES["B0"] + RES["H_B0"]; rows3 = []
for k in ("prose", "slide", "table"):
    xs = [x for x in allr if kind(x) == k]; rt = [x for x in xs if ret(x)]
    rows3.append([KN[k], len(xs), f"{len(xs)-len(rt)} ({100*(len(xs)-len(rt))/len(xs):.0f}%)", sum(1 for x in rt if cor(x)), sum(1 for x in rt if x["refused"]), sum(1 for x in rt if x["judge"] == "wrong" and not x["refused"]), f"{sum(1 for x in xs if cor(x))}/{len(xs)} ({100*sum(1 for x in xs if cor(x))/len(xs):.0f}%)"])
def paired(a, b, fn):
    up = sum(1 for x, y in zip(RES[a], RES[b]) if fn(y) and not fn(x)); dn = sum(1 for x, y in zip(RES[a], RES[b]) if fn(x) and not fn(y)); n = up + dn
    p = min(1, 2 * sum(math.comb(n, k) for k in range(0, min(up, dn) + 1)) / 2 ** n) if n else 1; return up, dn, p
s = lambda v, fn: sum(1 for x in RES[v] if fn(x))
h0 = bytype(RES["H_B0"], cor); h3 = bytype(RES["H_B3"], cor)
# 확인용 쪽 목록 (사람이 직접 열어 분류가 맞는지 보는 용도: 종류별 서로 다른 문서에서 3쪽)
FN = {d["key"]: d["file"] for d in DOCS}
chk = []
for k in ("table", "slide", "prose"):
    if k == "table":
        for d in ("학술", "스캔문서"):
            ps = [int(x.split(":")[1]) for x, v in sorted(T.items()) if x.startswith(d + ":") and v == k][:4]
            chk.append([KN[k] + " (의심 문서)", DN[d], FN[d], "PDF " + ", ".join(map(str, ps)) + "쪽"])
    seen = set()
    for key in sorted(T):
        d, p = key.split(":")
        if T[key] == k and d not in seen and d not in ("학술", "스캔문서") and len(seen) < 3: seen.add(d); chk.append([KN[k], DN[d], FN[d], f"PDF {int(p)}쪽"])
goal = ("<p><b>배경</b> 단계31에서 처음 보는 스캔 문서의 정답률이 교재보다 26%p 낮았고, 문서마다 편차가 컸습니다. 문서를 통째로 하나의 유형으로 다루지 말고 <b>쪽마다 내용 종류를 판별해 처리를 달리하는</b> 단계가 빠져 있다고 보고 만들었습니다. 문서 이름이나 형식이 아니라 글자 위치만 쓰므로 어떤 문서에도 적용됩니다.</p>"
        "<p><b>판별 방법</b> OCR이 돌려주는 글자 상자의 위치로 같은 높이의 상자를 한 줄(행)로 묶은 뒤, 행당 칸 수·행 글자 수·짧은 줄 비율·한글/숫자 비율을 계산해 규칙으로 나눕니다.</p>"
        + table(["종류", "규칙(요약)"], [["빈 쪽", "상자 3개 미만 또는 글자 20자 미만"], ["표", "6행 이상이고 칸이 3개 이상인 행이 35% 이상"], ["문장", "행당 24자 이상, 평균 칸 2개 이하, 짧은 줄 30% 미만"], ["도면·그림", "짧은 줄 45% 이상, 숫자 25% 이상, 행당 글자 20자 미만"], ["슬라이드·짧은 글", "위에 해당하지 않는 나머지"]]))
dis = (f"<p>대표 9개 문서 164쪽을 판별했습니다. <b>빈 쪽 10개는 앞서 글자가 없어 제외한 10쪽과 일치</b>합니다.</p>" + dist +
       "<p>SCAN_ 파일은 20쪽이 모두 표로, 학술대회 발표는 18쪽 중 17쪽이 표로 분류됐습니다. 이 분류가 실제 쪽 모양과 맞는지는 문서를 열어 보지 않고는 확인할 수 없어 <b>아직 검증하지 않았습니다</b>(아래 '한계'에 확인용 쪽 목록).</p>")
var = ("<p>같은 96문항으로 세 가지 처리를 비교했습니다(글자 위치로 읽기 순서를 복원하는 처리의 효과를 보는 것).</p>" + table(["변형", "처리"], [["B0 현재 방식", "OCR이 돌려준 순서 그대로"], ["B1 읽기 순서 복원", "같은 높이의 글자를 한 줄로 잇고, 표는 칸을 ' | '로 구분"], ["B2 B1 + 주제 한 줄", "표·슬라이드·도면 쪽에만 모델이 만든 주제 한 줄을 앞에 붙임"]]) +
       "<p>전체 결과(96문항):</p>" + table(["변형", "검색(상위 4개 안)", "1위", "의미 정답", "부분 정답"], [[v, s(v, ret), s(v, lambda x: x.get('rank') == 1), s(v, cor), s(v, lambda x: x['judge'] == 'partial')] for v in ("B0", "B1", "B2")]) +
       "<p>정답 쪽 종류별 의미 정답 수:</p>" + table(["정답 쪽 종류", "문항", "B0 현재", "B1 순서 복원", "B2 +주제 한 줄"], rows1))
u1, d1, p1 = paired("B0", "B1", cor); u2, d2, p2 = paired("B0", "B2", cor)
hold = ("<p>위 결과는 같은 질문으로 방식을 고른 것이라 과대평가될 수 있어서, <b>쓰지 않은 쪽에서 새 질문 35개</b>를 만들어 '표만 복원하고 나머지는 그대로'인 B3를 현재 방식과 비교했습니다.</p>" +
        table(["정답 쪽 종류", "문항", "B0 현재", "B3 표만 복원"], [[KN[k], h0[k][1], h0[k][0], h3[k][0]] for k in ("prose", "slide", "table")] + [["전체", len(RES["H_B0"]), sum(1 for x in RES["H_B0"] if cor(x)), sum(1 for x in RES["H_B3"] if cor(x))]]) +
        f"<p><b>해석</b> 첫 질문 세트에서 표의 정답이 6→11로 늘었지만 새 질문에서는 3→3으로 <b>재현되지 않았습니다.</b> 전체로도 B0→B1은 좋아진 문항 {u1}·나빠진 문항 {d1}(부호검정 p≈{p1:.2f}), B0→B2는 {u2}·{d2}(p≈{p2:.2f})로 차이가 우연과 구분되지 않습니다. "
        "<b>읽기 순서 복원은 효과가 확인되지 않았고, 주제 한 줄도 마찬가지입니다.</b> 그래서 이 두 처리는 채택하지 않습니다.</p>")
core = ("<p>두 질문 세트(총 %d문항)를 합쳐 정답 쪽 종류별로 어디서 실패하는지 나눴습니다.</p>" % len(allr) +
        table(["정답 쪽 종류", "문항", "정답 쪽을 못 찾음", "찾고 정답", "찾고 '없다' 거절", "찾고 오답", "전체 정답"], rows3) +
        "<p><b>핵심</b> 문장 쪽은 이미 정답 84%로 교재 수준이고, 슬라이드도 대부분 찾습니다(못 찾음 6/54). <b>표 쪽이 진짜 약점</b>입니다. 표 질문의 42%는 정답 쪽 자체를 못 찾고, 찾은 30개 중에서도 19개(63%)는 읽은 표를 잘못 해석하거나 '없다'며 거절합니다. "
        "표 질문 52개 중 37개는 SCAN_ 파일과 학술대회 발표에서 나왔고 이 두 문서의 정답은 각각 2/20, 1/17입니다. 글자 위치만으로 행을 잇는 정도로는 표의 구조(어느 칸이 어느 제목에 속하는지)가 복원되지 않는다는 뜻입니다.</p>")
lim = ("<ul><li><b>쪽 종류 판별이 맞는지 사람이 확인하지 않았습니다.</b> 문서를 직접 열어 보지 않았고, 글자 위치 지표로만 나눴습니다. 학술대회 발표가 표 17/18쪽으로 나온 것은 실제 표가 아니라 칸이 여러 개로 나뉜 슬라이드일 가능성도 있습니다. 아래 쪽들을 열어 확인해 주세요.</li>"
       "<li>질문과 채점이 모두 로컬 gemma3n 자동입니다. 특히 표 질문은 정답 근거(표 글자 자체)도 같은 OCR이라, OCR이 틀리면 채점도 같이 틀어질 수 있습니다.</li><li>새 질문은 35개뿐이라(표 18) 작은 차이를 가를 수 없습니다.</li>"
       "<li>같은 질문으로 방식을 고르고 같은 질문으로 점수를 매기는 문제를 막으려고 새 질문 세트를 만들었지만, 쓰지 않은 쪽이 한정적이라 더 크게 나누지는 못했습니다.</li></ul>" +
       "<p><b>확인용 쪽 목록</b> (표는 의심되는 두 문서를 먼저 넣었고, 나머지는 종류별 서로 다른 문서에서 고른 쪽입니다. 쪽 번호는 PDF 쪽 번호입니다)</p>" + table(["판별 결과", "문서(약칭)", "실제 파일명", "쪽"], chk))
nxt = ("<ol><li><b>쪽 종류 판별 검증</b>: 위 확인용 쪽을 사람이 보고 분류가 맞는지 확인합니다. 틀리면 규칙을 고칩니다.</li>"
       "<li><b>표 전용 처리 시험</b>: 표로 판별된 쪽만 쪽 이미지를 로컬 모델(gemma3n 이미지 입력)이 직접 읽어 표 구조를 글로 옮기는 방식을 비교합니다. 외부로 나가지 않는 로컬 실행이고, 표 쪽에만 쓰므로 시간 부담은 제한적입니다.</li>"
       "<li>표를 행 단위 조각으로 나누고 제목 행을 붙여 검색하는 방식도 같은 질문으로 비교합니다.</li>"
       "<li>시험 문항을 늘리고 사람이 확인한 정답 표본을 만듭니다(자동 채점의 한계 보정).</li></ol>")
secs = [("z", "0", "시험에 쓴 문서", doctable()), ("a", "1", "배경과 판별 방법", goal), ("b", "2", "판별 결과", dis), ("c", "3", "처리별 비교", var), ("d", "4", "새 질문으로 재검증", hold), ("e", "5", "무엇이 약한가: 표", core), ("f", "6", "한계와 확인용 쪽", lim), ("g", "7", "다음 단계", nxt)]
kp = [("판별한 쪽", f"{sum(tot.values())}쪽", "문장 %d · 슬라이드 %d · 표 %d · 도면 %d · 빈 쪽 %d" % (tot['prose'], tot['slide'], tot['table'], tot['drawing'], tot['blank'])),
      ("정답률: 문장 쪽", f"{rows3[0][6].split(' ')[1].strip('()')}", "교재 수준"), ("정답률: 슬라이드 쪽", f"{rows3[1][6].split(' ')[1].strip('()')}", "대부분 찾음"), ("정답률: 표 쪽", f"{rows3[2][6].split(' ')[1].strip('()')}", "가장 약함, 이번 처리로 개선 확인 못 함")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
nav = "".join(f"<a href='#{i}'><b>{nm}</b> {t}</a>" for i, nm, t, _ in secs); body = "".join(sect(i, nm, t, b) for i, nm, t, b in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 5 — 쪽 종류 판별</title><style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d5i")}<div class="wrap"><nav><div class="logo">쪽 종류 판별</div>{nav}</nav>
<main id="top"><h1>Day 5 — 쪽 내용 종류를 나눠 보니: 약한 곳은 표</h1><p class="subt">문서 전체가 아니라 쪽마다 문장·슬라이드·표·도면을 판별하고, 처리를 달리하면 나아지는지 시험했습니다. 문서 내용은 싣지 않고 수치만 정리했습니다.</p>{k}{body}</main></div></body></html>"""
open(f"{R}/단계33_쪽종류판별.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계33_쪽종류판별.html", VAULT)
print("ok | dify:", len(re.findall("dify", h, re.I)), "|", rows3)
