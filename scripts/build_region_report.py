"""단계34: 쪽 안 영역 분리(그림·표·문장) 시험 보고서. Usage: python -X utf8 scripts/build_region_report.py (문서 본문은 싣지 않음)"""
import collections, json, math, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; D = r"C:\lyn\RAGFlow\ragflow\data\scan_v"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = re.search(r"EXTRA = \"\"\"(.*?)\"\"\"", open(r"C:\lyn\dify-lab\scripts\build_autorag_report.py", encoding="utf-8").read(), re.S).group(1)
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
J = lambda p: json.load(open(p, encoding="utf-8")); DOCS = J(r"C:\lyn\RAGFlow\ragflow\data\scan_docs.json")
T = J(f"{D}/B0/types.json"); RG = J(f"{D}/R1/regions.json"); L = lambda v: J(f"{D}/{v}/results.json")
kind = lambda x: T.get(f"{x['doc']}:{x['page']%1000:03d}", "?"); cor = lambda x: x["judge"] == "correct"; ret = lambda x: bool(x.get("rank"))
A = L("B0") + L("H_B0"); B = L("R1") + L("H_R1"); KN = {"prose": "문장", "slide": "슬라이드·짧은 글", "table": "표"}
doctbl = table(["약칭", "실제 파일명", "전체 쪽수", "사용한 쪽"], [[d["key"], d["file"], d["pages"], "1~4쪽(전체)" if d["pages"] == 4 else "6~25쪽"] for d in DOCS])
cnt = collections.defaultdict(collections.Counter)
for key, regs in RG.items():
    for r in regs: cnt[key.split(":")[0]][r["label"]] += 1
distrows = [[d["key"], d["file"][:34] + ("…" if len(d["file"]) > 34 else ""), cnt[d["key"]]["figure"], cnt[d["key"]]["table"], cnt[d["key"]]["text"]] for d in DOCS]
tot = collections.Counter(); [tot.update(c) for c in cnt.values()]
def pair(fn):
    up = sum(1 for a, b in zip(A, B) if fn(b) and not fn(a)); dn = sum(1 for a, b in zip(A, B) if fn(a) and not fn(b)); n = up + dn
    return up, dn, (min(1, 2 * sum(math.comb(n, k) for k in range(0, min(up, dn) + 1)) / 2 ** n) if n else 1)
up, dn, p = pair(cor); H0, H1 = L("H_B0"), L("H_R1")
rows = [[KN[k], sum(1 for x in A if kind(x) == k), sum(1 for x in A if kind(x) == k and ret(x)), sum(1 for x, y in zip(A, B) if kind(x) == k and ret(y)), sum(1 for x in A if kind(x) == k and cor(x)), sum(1 for x, y in zip(A, B) if kind(x) == k and cor(y))] for k in KN]
rows.append(["전체", len(A), sum(map(ret, A)), sum(map(ret, B)), sum(map(cor, A)), sum(map(cor, B))])
kp = [("표 쪽 정답", f"{rows[2][4]} → {rows[2][5]}", f"{rows[2][1]}문항, 영역 분리 전 → 후"), ("전체 정답", f"{rows[3][4]} → {rows[3][5]}", f"{len(A)}문항, 우연과 구분 안 됨(p≈{p:.2f})"), ("새 질문 35개 정답", f"{sum(map(cor, H0))} → {sum(map(cor, H1))}", "방식을 정한 뒤 처음 쓴 질문"), ("판별된 그림 영역", f"{tot['figure']}개", "164쪽 — 과다 판별 의심")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
why = ("<p><b>사용자 확인</b> 쪽 종류 판별이 맞는지 직접 열어 확인한 결과입니다.</p>" + table(["파일", "쪽", "제 판별", "실제"], [
    ["PowerPlant_GeneralArrangement_Guidance.pdf", "11", "표", "표로 표현은 되어 있지만 그림이라, 그림으로 오려야 함"], ["제5기_원자력계통설비(연구직)_1주차1.pdf", "25", "문장", "위 슬라이드는 문장, 아래는 그림"]]) +
       "<p>두 건 모두 <b>쪽 하나에 종류 하나</b>를 붙이는 방식이 맞지 않는다는 뜻입니다. 한 쪽 안에 문장과 그림이 섞여 있고, 표가 사실은 그림일 수 있어 <b>쪽 안의 영역마다 판별</b>해야 합니다. 나머지 확인용 쪽은 확인받지 못했습니다.</p>"
       "<p><b>시험에 쓴 문서</b></p>" + doctbl)
how = ("<p>쪽 이미지에서 글자 상자로 설명되지 않는 잉크(선·도형·사진)가 몰린 곳을 영역으로 잡고, 영역마다 세 가지로 나눕니다.</p>" + table(["영역 종류", "기준", "처리"], [
    ["그림", "영역 안 잉크 중 글자로 설명 안 되는 비율 0.6 이상", "이미지로 오려 저장, 안의 글자는 '그림 영역' 조각으로 색인"], ["표", "그림이 아니면서 글자 상자 80개 이상", "이미지로 오려 저장, 글자는 칸 구분해 '표 영역' 조각으로 색인"], ["문장", "나머지", "영역 밖 글자와 함께 문장 조각으로 색인"]]) +
       "<p>확인된 두 쪽에서는 의도대로 나왔습니다: PowerPlant 11쪽은 글자 상자 354개 중 330개가 든 표 영역 1개, 원자력계통설비 25쪽은 위쪽 문장 영역과 아래쪽 그림 영역(글자 상자 각 33개, 21개). "
       "처음에는 '도형 잉크가 많으면 그림'으로 단순하게 잡아 위쪽 문장 슬라이드까지 그림으로 잡혔습니다. 표로 오려야 할 쪽은 오히려 도형 잉크가 적었기 때문에(0.09), 그림·표·문장 세 가지로 나누는 규칙으로 바꿨습니다.</p>")
dist = ("<p>164쪽에 적용한 결과입니다. <b>이 규칙은 확인된 두 쪽에 맞춘 것이라 다른 쪽에서 맞는지는 검증되지 않았습니다.</b></p>" + table(["약칭", "파일(앞부분)", "그림 영역", "표 영역", "문장 영역"], distrows + [["합계", "", tot["figure"], tot["table"], tot["text"]]]) +
        "<p>그림 영역이 157개로, 협력사 교육(전기)은 20쪽에서 32개입니다. 슬라이드의 테두리·장식까지 그림으로 잡은 <b>과다 판별 가능성이 큽니다</b>. 영역을 열어 보지 않아 확정하지 못했습니다.</p>")
res = (k + "<p>같은 질문(96개 + 새 질문 35개 = 131개)으로 현재 방식(쪽 하나를 한 조각)과 영역 분리 방식을 비교했습니다. 숫자는 '정답 쪽이 상위 4개 안'(검색)과 의미 기준 정답입니다.</p>" +
       table(["정답 쪽 종류", "문항", "검색: 현재", "검색: 영역 분리", "정답: 현재", "정답: 영역 분리"], rows) +
       f"<p><b>읽는 법</b> 표 질문에서 정답이 9에서 15로 늘었습니다(목표로 한 종류). 반면 문장·슬라이드는 1~2개 줄었습니다. 전체로는 정답이 좋아진 문항 {up}개, 나빠진 문항 {dn}개(부호검정 p≈{p:.2f})라 <b>우연과 구분되지 않습니다.</b> "
       "표 쪽 개선이 방향상 일관되지만 확정 증거는 아닙니다. 새 질문 35개만 보면 정답이 14에서 18로 늘었고, 이 질문들은 영역 규칙을 정할 때 쓰지 않았습니다.</p>")
lim = ("<ul><li><b>규칙이 확인된 두 쪽에 맞춰져 있습니다.</b> 그림 영역 157개가 실제로 그림인지 확인하지 않았습니다.</li><li>그림으로 오린 영역은 지금은 글자(OCR)로만 색인합니다. 그림 안의 표 숫자를 묻는 질문에 이미지를 직접 읽는 단계는 아직 없습니다.</li>"
       "<li>질문과 채점은 로컬 gemma3n 자동입니다. 표 쪽 정답 근거도 같은 OCR이라 OCR이 틀리면 채점도 같이 틀어질 수 있습니다.</li><li>영역이 나뉘면서 조각 수가 154개에서 230개로 늘어, 같은 쪽의 조각이 상위 4개를 나눠 차지할 수 있습니다.</li></ul>")
nxt = ("<ol><li><b>영역 판별 검증</b>: 영역 몇 개를 오려낸 이미지로 직접 확인해 그림·표·문장 판별이 맞는지, 과다 판별은 얼마나 되는지 봅니다.</li>"
       "<li><b>그림·표 영역을 이미지로 직접 읽기</b>: 로컬 모델(gemma3n 이미지 입력)이 오려낸 영역을 읽어 표 구조를 글로 옮기는 방식을 비교합니다. 외부로 나가지 않는 로컬 실행입니다.</li>"
       "<li>그림 질문에는 오려낸 이미지를 답과 함께 보여 주는 기존 '그림 안내'를 연결합니다.</li></ol>")
secs = [("a", "1", "무엇을 확인받았나", why), ("b", "2", "영역 분리 방법", how), ("c", "3", "164쪽 적용 분포", dist), ("d", "4", "시험 결과", res), ("e", "5", "한계", lim), ("f", "6", "다음 단계", nxt)]
nav = "".join(f"<a href='#{i}'><b>{nm}</b> {t}</a>" for i, nm, t, _ in secs); body = "".join(sect(i, nm, t, b) for i, nm, t, b in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 5 — 쪽 안 영역 분리</title><style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d5j")}<div class="wrap"><nav><div class="logo">영역 분리</div>{nav}</nav>
<main id="top"><h1>Day 5 — 쪽 안에서 그림·표·문장을 나눠 보니</h1><p class="subt">확인받은 두 쪽(표가 사실은 그림, 문장과 그림이 한 쪽에 섞임)을 계기로 쪽 단위 판별을 영역 단위로 바꿔 시험했습니다. 문서 내용은 싣지 않고 수치만 정리했습니다.</p>{body.replace('</section>', '</section>', 1) if False else ''}{k}{body}</main></div></body></html>"""
open(f"{R}/단계34_영역분리.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계34_영역분리.html", VAULT); print("ok | dify:", len(re.findall("dify", h, re.I)), rows[2], rows[3], up, dn, round(p, 2))
