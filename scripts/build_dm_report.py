"""단계30: 판정 모델(Laya·Kev) 적용 전후 비교, 50문항. Usage: python -X utf8 scripts/build_dm_report.py"""
import html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN, qa_judge as J
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; HD = r"C:\lyn\dify-lab\data\hansu"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = re.search(r"EXTRA = \"\"\"(.*?)\"\"\"", open(r"C:\lyn\dify-lab\scripts\build_autorag_report.py", encoding="utf-8").read(), re.S).group(1)
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
def bars(items, mx): return "".join(f"<div class='bar'><span class='n'>{n}</span><span class='b {c}' style='width:{int(300*v/mx)}px'></span><span class='v'>{v}{u}</span></div>" for n, v, c, u in items)
def load(tag): return {x["id"]: x for x in json.load(open(f"{HD}/qa_all_gemma3n_e4b_{tag}.json", encoding="utf-8"))}
IDS = json.load(open(r"C:\lyn\dify-lab\data\manual\ids50.json"))
C = {"D0": load("D0"), "D1": {**load("D1"), **(load("D1b") if os.path.exists(f"{HD}/qa_all_gemma3n_e4b_D1b.json") else {})}, "D2": load("D2"), "D3": load("D3"), **{t: load(t) for t in ("D2c", "D3c") if os.path.exists(f"{HD}/qa_all_gemma3n_e4b_{t}.json")}}
NAME = {"D0": "판정 없음", "D1": "gemma3n 판정(현재)", "D2": "Laya 판정", "D3": "Kev 판정", "D2c": "Laya 판정(기준 보정)", "D3c": "Kev 판정(기준 보정)"}; COL = {"D0": "", "D1": "", "D2": "g", "D3": "g", "D2c": "g", "D3c": "g"}
TYPES = [("body", "본문"), ("table", "표"), ("figure", "그림"), ("unanswerable", "답 없음"), ("ambiguous", "모호")]
ANS = ("body", "table", "figure")
def rows(c): return [C[c][i] for i in IDS if i in C[c]]
def ok(c, f=lambda r: True): x = [r for r in rows(c) if f(r)]; return sum(1 for r in x if r["ok"]), len(x)
def overref(c): x = [r for r in rows(c) if r["type"] in ANS]; return sum(1 for r in x if J.refusal_only(r["answer"])), len(x)
def sec(c): x = [r["sec"] for r in rows(c)]; return sum(x) / len(x) if x else 0
cond = [c for c in C if len(rows(c)) == len(IDS)]
N = len(IDS)

kp = []
for c in cond:
    a, n = ok(c); kp.append((NAME[c], f"{a}/{n}", f"정답 · 평균 {sec(c):.0f}초/문항"))
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"

what = ("<p><b>무엇을 붙였나</b> 우리 엔진에는 이미 '판정 계층'이 있었습니다. 검색된 조각마다 질문의 답이 되는 근거인지(J1), 남은 근거만으로 답할 수 있는지(J2), 만든 답의 문장이 근거에 있는 내용인지(J3)를 gemma3n이 JSON으로 판정합니다. "
        "여기서 판정만 Jev 방식의 판정 모델(예/아니오 확률을 숫자로 돌려주는 모델)로 바꿨습니다. 기준 확률은 세 판정 모두 0.5로 같습니다.</p>"
        + table(["조건", "판정하는 쪽", "특징"], [["판정 없음", "—", "검색 → 답변만"], ["gemma3n 판정(현재)", "답변 모델과 같은 gemma3n이 JSON으로", "느리고 같은 모델이 자기 답을 채점"], ["Laya 판정", "Laya 다국어 모델(644MB, GitHub 36.4K)", "한 번에 숫자 출력, 판정당 약 0.1초"], ["Kev 판정", "Kev-0.8B(Qwen 기반, GitHub 10.8K)", "작은 LLM이 예/아니오 확률을 읽음"], ["(기준 보정)", "같은 모델, 모델별 기준 확률을 개발용 40문항으로 맞춤", "시험 50문항에는 손대지 않음"]]) +
        "<p>목록의 3위 Laya-MLX는 Apple Silicon 전용이라 이 PC(Windows)에서 못 돌려 제외했고, AnyJev는 이번에 시험하지 못했습니다.</p>")

bt = table(["유형", "문항"] + [NAME[c] for c in cond], [[nm, sum(1 for i in IDS if C["D0"][i]["type"] == t)] + [f"{ok(c, lambda r, t=t: r['type'] == t)[0]}" for c in cond] for t, nm in TYPES] + [["합계", N] + [str(ok(c)[0]) for c in cond]])
orr = table(["지표", ] + [NAME[c] for c in cond], [["답이 있는 질문을 '문서에 없다'며 거절한 수(낮을수록 좋음)"] + [f"{overref(c)[0]}/{overref(c)[1]}" for c in cond], ["답 없는 질문을 제대로 거절"] + [f"{ok(c, lambda r: r['type']=='unanswerable')[0]}/10" for c in cond], ["모호한 질문을 되묻거나 구분"] + [f"{ok(c, lambda r: r['type']=='ambiguous')[0]}/6" for c in cond], ["문항당 평균 시간(판정 포함)"] + [f"{sec(c):.0f}초" for c in cond]])
chart = bars([(NAME[c], ok(c)[0], COL[c], f"/{N}") for c in cond], N)

def show(a, n=140): a = html.escape((a or "").replace("\n", " ")); return a[:n] + ("…" if len(a) > n else "")
ch = []
for c in cond:
    if c == "D0": continue
    for i in IDS:
        b, a = C["D0"][i], C[c][i]
        if b["ok"] != a["ok"]: ch.append((c, i, b, a))
imp = [x for x in ch if x[3]["ok"]]; wor = [x for x in ch if not x[3]["ok"]]
def case(x): c, i, b, a = x; return [NAME[c], f"{i}번 {dict(TYPES)[b['type']]}", html.escape(b["question"][:60]), show(b["answer"]), show(a["answer"])]
cases = (f"<p>판정 없음 대비 정답이 <b>늘어난 경우 {len(imp)}건</b>, <b>줄어든 경우 {len(wor)}건</b>입니다.</p>" +
         "<h3>좋아진 경우</h3>" + (table(["조건", "문항", "질문", "판정 없음 답", "판정 후 답"], [case(x) for x in imp[:12]]) if imp else "<p>없음</p>") +
         "<h3>나빠진 경우</h3>" + (table(["조건", "문항", "질문", "판정 없음 답", "판정 후 답"], [case(x) for x in wor[:12]]) if wor else "<p>없음</p>"))


def calt():
    rows_ = []
    for b, nm in (("laya", "Laya"), ("kev", "Kev-0.8B")):
        f = rf"C:\lyn\dify-lab\data\manual\calib_{b}.json"
        if not os.path.exists(f): continue
        c = json.load(open(f, encoding="utf-8"))
        rows_.append([nm, f"{c['j1_pos_median']:.3f} / {c['j1_neg_median']:.3f}", f"{c['j1_acc_at_0.5']*100:.0f}% / {c['j2_acc_at_0.5']*100:.0f}% / {c['j3_acc_at_0.5']*100:.0f}%", f"{c['t1']} / {c['t2']} / {c['t3']}", f"{c['j2_acc']*100:.0f}% / {c['j3_acc']*100:.0f}%"])
    return ("<p>기준 확률을 시험 50문항 밖의 개발용 문항 40개로 맞췄습니다(J1은 정답 쪽 조각을 95% 남기는 기준, J2·J3는 정확도가 가장 높은 기준). 아래는 그 보정 결과입니다.</p>" +
            table(["모델", "J1 점수 중앙값 (정답 조각 / 엉뚱한 조각)", "기준 0.5일 때 정확도 (J1 / J2 / J3)", "맞춘 기준 (J1 / J2 / J3)", "맞춘 뒤 정확도 (J2 / J3)"], rows_) +
            "<p>정답 조각과 엉뚱한 조각의 점수가 비슷하면 기준을 어떻게 잡아도 구별되지 않습니다. 정확도 50%는 동전 던지기와 같은 수준입니다.</p>")
secs = [("a", "1", "무엇을 바꿨나", what), ("b", "2", "결과 요약", "<div class='box'><b>결론</b> 이 50문항에서는 판정 모델을 붙여도 정답이 늘지 않았습니다. 판정 없음 47개가 가장 높았고, 기준을 맞춘 Kev가 43개, Laya가 36개였습니다. 현재 방식(gemma3n 판정)은 46개로 비슷했지만 문항당 51초로 14배 느렸습니다. 판정 모델은 답이 있는 질문을 '문서에 없다'고 잘못 거절하게 만드는 경우가 많았고(Kev 기준 보정 4건, Laya 기준 보정 9건), 답 없는 질문의 거절은 8개에서 9~10개로 소폭 나아졌습니다. 즉 거절은 더 엄격해지고 정답은 줄어드는 교환입니다. 현재 엔진이 이미 47/50이라 판정으로 더 얻을 여지가 작았다는 점도 영향이 있습니다.</div>"+f"<p>같은 50문항(본문 20·표 8·그림 6·답 없음 10·모호 6)을 같은 색인으로 돌렸습니다. 정답 수:</p>{chart}" + bt + orr),
        ("c", "3", "기준 확률 보정 결과", calt()), ("e", "4", "판정 모델이 바꾼 답", cases),
        ("d", "5", "한계와 다음 단계", "<ul><li>50문항이고 문항 구성을 제가 골랐습니다(답 없음·모호 유형을 많이 넣음). 차이가 작으면 우연일 수 있습니다.</li><li>기준 확률을 0.5로 고정했고 조정하지 않았습니다. 유형별로 맞추면 결과가 달라질 수 있습니다.</li>"
         "<li>Laya·Kev는 영어 위주로 학습된 모델이라 한국어 판정이 약할 수 있습니다. Kev는 0.8B 크기만 시험했고 4B·9B는 시험하지 않았습니다.</li><li>gemma3n 판정은 128문항 중 앞부분과 추가 11문항을 합쳤고, 판정 없음(D0)과 같은 색인·같은 엔진에서 돌렸습니다.</li>"
         "<li>다음: 기준 확률 조정, Kev 4B, 한국어 판정 예시를 모아 판정만 따로 평가.</li></ul>")]
nav = "".join(f"<a href='#{i}'><b>{nm}</b> {t}</a>" for i, nm, t, _ in secs)
body = "".join(sect(i, nm, t, b) for i, nm, t, b in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 5 — 판정 모델 비교</title><style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d5f")}<div class="wrap"><nav><div class="logo">판정 모델 비교</div>{nav}</nav>
<main id="top"><h1>Day 5 — 판정 모델(Laya·Kev)을 붙이면 답이 어떻게 달라지나</h1><p class="subt">Jev를 못 쓰는 환경에서, 오픈소스 판정 모델 별 개수 상위 2개(Laya 36.4K, Kev 10.8K)를 우리 RAG의 판정 계층에 끼워 같은 예상질문 50개로 비교했습니다.</p>{k}{body}</main></div></body></html>"""
open(f"{R}/단계30_판정모델비교.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계30_판정모델비교.html", VAULT)
print("conds", cond, "| improved", len(imp), "worse", len(wor), "| pages", SN.refresh_all(), "| dify:", len(re.findall("dify", h, re.I)))
