"""Stage page 단계13: LTR 시험 (data/hansu/ltr/result.json). Usage: python -X utf8 scripts/build_ltr_report.py"""
import html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
res = json.load(open(r"C:\lyn\dify-lab\data\hansu\ltr\result.json", encoding="utf-8")); E = html.escape
names = [k for k in res if not k.startswith("_")]
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def bar(label, items, top):
    out = f"<div style='margin:12px 0'><b>{label}</b>"
    for name, v, c in items: out += f"<div style='display:grid;grid-template-columns:280px 1fr 60px;gap:8px;align-items:center;margin:3px 0'><span>{E(name)}</span><span style='background:#e2e8f0;border-radius:4px'><span style='display:block;height:14px;border-radius:4px;background:{c};width:{100 * v / top:.1f}%'></span></span><b>{v:.3f}</b></div>"
    return out + "</div>"
col = lambda n: "#2563eb" if n.startswith("기준") else "#7c3aed" if n.startswith("A") else "#f59e0b"
base = res[names[0]]
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
rows = [[E(n)] + [f"{res[n][s]['hit@4']:.3f} / {res[n][s]['MRR']:.3f} / {res[n][s]['nDCG@10']:.3f}" for s in ("human", "gen")] for n in names]
agree = [[f"리랭커 ≥ {t}", res[f'_agree_{t}']['precision'], res[f'_agree_{t}']['recall'], res[f'_agree_{t}']['tp'], res[f'_agree_{t}']['fp'], res[f'_agree_{t}']['fn']] for t in (0.2, 0.5, 0.8)]
secs = [("m", "방법", "시험 방법", "<p>질문 233개(사람이 만든 정답 108 + 생성 질문 125)마다 검색 후보 최대 80개의 점수·순위·조각 종류·숫자/약어 일치 수를 저장하고, XGBoost 순위 모델을 <b>질문 단위 5-겹 교차검증</b>으로 학습·평가했습니다(학습에 쓴 질문은 평가에서 제외). 모든 질문의 정답 조각이 후보 80개 안에 있었습니다. 평가는 항상 사람 정답(생성 질문은 원본 조각) 기준이며, 현재 엔진(합산 상위 20 → 리랭커)을 기준선으로 비교했습니다. 표의 값은 <b>상위 4개 안에 정답 / 첫 정답 순위의 역수(MRR) / nDCG@10</b>입니다.</p>"),
        ("r", "1", "결과", table(["방식", "사람 질문 108", "생성 질문 125"], rows) + "".join(bar(f"{lab} 상위 4개 안에 정답", [(n, res[n][s]["hit@4"], col(n)) for n in names], 1) for s, lab in (("human", "사람 질문"), ("gen", "생성 질문")))),
        ("a", "2", "자동 판정이 사람 정답과 얼마나 맞나", table(["자동 판정 기준", "정밀도", "재현율", "맞춤", "잘못 정답으로 표시", "정답을 놓침"], agree) + "<p>자동 판정(리랭커 점수 기준)은 정답 조각의 76~90%를 찾지만, 정답이 아닌 조각을 정답으로 표시한 것이 정답의 2~7배입니다. 같은 쪽·같은 주제의 다른 조각을 정답으로 보기 때문입니다. 이 가운데 일부는 실제로 관련 있는 조각일 수 있어 사람이 하나씩 확인한 값은 아닙니다.</p>"),
        ("d", "3", "판단", "<p>① 현재 엔진은 이미 상위 4개 안에 정답이 든 비율이 사람 질문 96%·생성 질문 94%로 높아 <b>학습으로 올릴 여지가 작고</b>, 어느 방식도 기준선을 의미 있게 넘지 못했습니다(생성 질문에서 사람 정답 학습이 hit@4 +0.8%p, MRR +3%p, 사람 질문에서는 낮음). 질문 수 233개로 차이는 잡음 범위입니다.<br>② 자동 판정으로 학습한 순위 모델은 사람 정답으로 학습한 것보다 낮았습니다(사람 질문 hit@4 0.917~0.926 vs 0.935, 리랭커 점수를 뺀 같은 조건). <b>지금 자동 판정은 사람 정답을 대신하지 못합니다.</b><br>③ 권장: 순위 모델(LTR)은 <b>도입하지 않고</b> 현재 엔진을 유지합니다. 정답 조각이 한 질문에 하나뿐이어서 생기는 한계와, 질문이 기획서의 약 300개보다 적은 점은 결과 해석에 반영해야 합니다.<br>④ 이번 시험은 gemma 참/거짓 판정(C)은 포함하지 않았습니다. 사전 시험에서 정답 쪽 조각을 거의 버리지 않았지만(108개 중 1개) 정답이 아닌 조각을 많이 유지해(247개 중 183개) 자동 정답표로는 B보다 나을 근거가 없습니다.</p>")]
nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
kp = [("기준선 (사람 질문 hit@4)", f"{base['human']['hit@4']:.3f}", "현재 엔진"), ("사람 정답 학습", f"{res[names[1]]['human']['hit@4']:.3f}", "전체 특징"), ("자동 판정 학습", f"{res[names[4]]['human']['hit@4']:.3f}", "리랭커≥0.5"), ("판단", "LTR 미도입", "현재 엔진 유지")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Day 3 — LTR 시험</title><style>{CSS}</style></head><body>{SN.topbar("d3c")}<div class="wrap"><nav><div class="logo">LTR 시험</div>{nav}</nav>
<main id="top"><h1>Day 3 — LTR 시험</h1><p class="subt">사람 정답으로 학습한 순위 모델과 자동 판정으로 학습한 순위 모델을 현재 엔진과 비교했습니다.</p>{k}{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
open(f"{R}/단계13_LTR시험.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계13_LTR시험.html", VAULT)
print("dify outside images:", len(re.findall("dify", h, re.I)))
