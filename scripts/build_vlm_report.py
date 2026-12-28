"""단계35: 오려낸 표·그림을 로컬 모델이 이미지로 읽어 색인하는 시험 보고서. Usage: python -X utf8 scripts/build_vlm_report.py (본문 미포함)"""
import collections, json, math, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; D = r"C:\lyn\RAGFlow\ragflow\data\scan_v"; DD = r"C:\lyn\RAGFlow\ragflow\data"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = re.search(r"EXTRA = \"\"\"(.*?)\"\"\"", open(r"C:\lyn\dify-lab\scripts\build_autorag_report.py", encoding="utf-8").read(), re.S).group(1)
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
J = lambda p: json.load(open(p, encoding="utf-8")); L = lambda v: J(f"{D}/{v}/results.json"); T = J(f"{D}/B0/types.json")
kind = lambda x: T.get(f"{x['doc']}:{x['page']%1000:03d}", "?"); cor = lambda x: x["judge"] == "correct"; ret = lambda x: bool(x.get("rank"))
S = {"B0": L("B0") + L("H_B0"), "R1": L("R1") + L("H_R1"), "R2": L("R2") + L("H_R2")}; NM = {"B0": "현재 방식", "R1": "영역 분리", "R2": "영역 분리 + 이미지 읽기"}; KN = {"prose": "문장", "slide": "슬라이드·짧은 글", "table": "표"}
V = [J(f"{DD}/scan_vlm/{f}") for f in os.listdir(f"{DD}/scan_vlm")]; vs = {lb: [v["sec"] for v in V if v["label"] == lb] for lb in ("table", "figure")}
def paired(a, b, fn):
    up = sum(1 for x, y in zip(S[a], S[b]) if fn(y) and not fn(x)); dn = sum(1 for x, y in zip(S[a], S[b]) if fn(x) and not fn(y)); n = up + dn
    return up, dn, (min(1, 2 * sum(math.comb(n, k) for k in range(0, min(up, dn) + 1)) / 2 ** n) if n else 1)
rows = [[KN[k], sum(1 for x in S["B0"] if kind(x) == k)] + [f"{sum(1 for x in S[v] if kind(x) == k and ret(x))} / {sum(1 for x in S[v] if kind(x) == k and cor(x))}" for v in S] for k in KN]
rows.append(["전체", len(S["B0"])] + [f"{sum(map(ret, S[v]))} / {sum(map(cor, S[v]))}" for v in S])
u1, d1, p1 = paired("B0", "R2", cor); u2, d2, p2 = paired("R1", "R2", cor); u3, d3, p3 = paired("R1", "R2", ret)
l1 = [len(json.loads(l)["content"]) for l in open(f"{D}/R1/chunks.jsonl", encoding="utf-8")]; l2 = [len(json.loads(l)["content"]) for l in open(f"{D}/R2/chunks.jsonl", encoding="utf-8")]
kp = [("정답: 영역 분리 → +이미지 읽기", f"{sum(map(cor, S['R1']))} → {sum(map(cor, S['R2']))}", "131문항, 나빠짐"), ("표 질문 정답", f"{rows[2][3].split('/')[1].strip()} → {rows[2][4].split('/')[1].strip()}", "영역 분리 → +이미지 읽기"), ("이미지 읽기 소요", f"{sum(v['sec'] for v in V)/60:.0f}분", f"{len(V)}개 영역 (표 평균 {sum(vs['table'])/len(vs['table']):.0f}초, 그림 {sum(vs['figure'])/len(vs['figure']):.0f}초)"), ("채택 여부", "채택 안 함", "효과 없고 오히려 나빠짐")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
how = ("<p><b>목적</b> 단계34에서 표·그림 영역을 이미지로 오려냈지만 안의 글자는 여전히 OCR 글자로만 색인했습니다. 오려낸 이미지를 로컬 모델이 직접 읽어 표 구조를 글로 옮기면 표 질문이 더 나아지는지 봅니다.</p>"
       "<p><b>알게 된 것</b> 처음 쓰려던 답변 모델(gemma3n:e4b)은 이 Ollama 버전에서 이미지 입력을 지원하지 않아 <b>400 오류(멀티모달 미지원)</b>가 났습니다. 설치된 모델 중 이미지 입력이 되는 <b>qwen3.5:9b</b>(약 6.6GB)를 쓰고, 새로 내려받은 파일은 없습니다.</p>"
       "<p><b>방법</b></p><ol><li>영역 이미지 181개(표 24, 그림 157)를 1024픽셀 이하로 줄여 모델에 입력</li><li>표는 마크다운 표로, 그림은 설명과 보이는 글자로 옮기게 지시(추론 과정 끄기)</li><li>읽은 글을 해당 영역 조각 뒤에 붙임(기존 조각 108개), 글자가 없던 영역 73개는 새 조각으로 추가 → 총 303개</li><li>단계34와 같은 질문 131개로 비교</li></ol>"
       "<p>이미지는 로컬 Ollama로만 처리했고 외부 전송은 없습니다. 읽은 글 본문은 보고서에 싣지 않았습니다.</p>")
res = (k + table(["정답 쪽 종류", "문항"] + [f"{NM[v]} (검색 / 정답)" for v in S], rows) +
       f"<p><b>읽는 법</b> 이미지 읽기를 더하자 영역 분리 대비 정답이 {sum(map(cor, S['R1']))}에서 {sum(map(cor, S['R2']))}로 줄었습니다(좋아진 문항 {u2}개, 나빠진 문항 {d2}개, p≈{p2:.2f}). 검색도 {sum(map(ret, S['R1']))}에서 {sum(map(ret, S['R2']))}로 줄었습니다(좋아진 {u3}, 나빠진 {d3}, p≈{p3:.2f}). "
       "통계적으로 확정된 나빠짐은 아니지만 <b>좋아진 쪽의 증거는 전혀 없고</b>, 표 질문에서 영역 분리로 얻은 이득(9→15)이 10으로 되돌아갔습니다. 읽은 글이 붙지 않은 쪽의 질문 40개는 정답이 거의 변하지 않았습니다(28 → 29 → 28). 변화는 읽은 글이 붙은 쪽에서만 나타납니다.</p>"
       f"<p>조각 평균 글자 수는 {sum(l1)//len(l1)}자에서 {sum(l2)//len(l2)}자로, 가장 긴 조각은 {max(l2):,}자로 늘었습니다.</p>")
why = ("<p>원인은 이번에 가르지 않았습니다. 아래는 <b>가설</b>이고 각각 별도로 확인해야 합니다.</p><ul>"
       "<li>9B 모델이 1024픽셀로 줄인 이미지에서 작은 글자·숫자를 잘못 읽거나 지어냈을 수 있습니다(읽은 글의 정확도를 따로 채점하지 않았습니다).</li>"
       "<li>조각이 길어지면서(평균 551→720자) 검색 점수가 흐려졌을 수 있습니다.</li>"
       "<li>새로 추가된 조각 73개가 다른 질문의 상위 4개 자리를 차지했을 수 있습니다. 문장 쪽 정답이 20→15로 줄어든 것이 이 가설과 맞습니다.</li></ul>")
lim = ("<ul><li>읽은 글이 실제로 정확한지 사람이 확인하지 않았습니다. 정확도를 모르면 '읽기가 나쁘다'와 '읽은 글을 합치는 방식이 나쁘다'를 구분할 수 없습니다.</li><li>모델 하나(qwen3.5:9b), 해상도 하나(1024px), 지시문 하나만 시험했습니다. 다른 설정에서 달라질 수 있습니다.</li>"
       "<li>질문과 채점은 로컬 모델 자동이고, 표 질문 정답 근거도 OCR이라 표 쪽 채점의 신뢰도가 낮습니다.</li></ul>")
nxt = ("<ol><li>이미지 읽기 결과를 <b>기존 조각에 붙이지 않고 별도 검색 항목</b>으로 두거나, 표 영역에만 쓰는 변형을 시험합니다.</li><li>읽은 글의 정확도를 사람이 표본 확인해, 읽기 자체의 품질부터 확정합니다.</li>"
       "<li>영역 분리(단계34)의 판별 규칙 확인이 먼저입니다. 그림 영역 157개의 과다 판별이 풀리지 않으면 이 위에 얹는 처리의 효과를 가르기 어렵습니다.</li><li>당분간 채택 후보는 영역 분리(단계34)까지이고, 이미지 읽기는 보류합니다.</li></ol>")
secs = [("a", "1", "목적·방법·알게 된 것", how), ("b", "2", "결과", res), ("c", "3", "왜 나빠졌나(가설)", why), ("d", "4", "한계", lim), ("e", "5", "다음 단계", nxt)]
nav = "".join(f"<a href='#{i}'><b>{nm}</b> {t}</a>" for i, nm, t, _ in secs); body = "".join(sect(i, nm, t, b) for i, nm, t, b in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 5 — 이미지 직접 읽기</title><style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d5k")}<div class="wrap"><nav><div class="logo">이미지 읽기</div>{nav}</nav>
<main id="top"><h1>Day 5 — 오려낸 표·그림을 모델이 직접 읽게 하면</h1><p class="subt">오려낸 영역 이미지를 로컬 모델이 읽어 글로 옮겨 색인했습니다. 결과는 기대와 반대로 나빠졌습니다. 문서 내용은 싣지 않았습니다.</p>{body}</main></div></body></html>"""
open(f"{R}/단계35_이미지읽기.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계35_이미지읽기.html", VAULT); print("ok | dify:", len(re.findall("dify", h, re.I)), rows[3], u2, d2, round(p2, 2))
