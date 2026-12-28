"""Stage page Day 2 ⑦ 기준 점수: the 'Jev 없음' version re-run on all 128 questions. Output report/단계10_기준점수.html (+ vault copy).
Usage: python -X utf8 scripts/build_baseline_report.py"""
import html, json, os, re, shutil, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
import qa_judge as J
ROOT = r"C:\lyn\dify-lab"; R = ROOT + r"\report"; D = ROOT + r"\data\hansu"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
E = html.escape
load = lambda t: json.load(open(f"{D}/qa_graded_gemma3n_e4b_{t}.json", encoding="utf-8"))
def strict(x):
    if x["type"] == "unanswerable": return J.refusal_only(x["answer"])
    if x["type"] == "ambiguous": return J.ambiguous_kind(x["answer"]) != "단정"
    return bool(x["ok"])
runs = [("기존 구성", load("H5v6fix_hyb_r2"), "#94a3b8"), ("Day 2 설정 (오늘 수정 전 답)", load("C2pW"), "#f59e0b"), ("이번 기준 (새로 실행)", load("F1"), "#2563eb")]
new = runs[-1][1]
TYPES = [("body", "본문"), ("table", "표"), ("figure", "그림"), ("unanswerable", "답 없음"), ("ambiguous", "모호")]
def cnt(run, t=None): s = [x for x in run if t is None or x["type"] == t]; return sum(map(strict, s)), len(s)
def bars(label, t):
    out = f"<div style='margin:14px 0'><b>{label}</b>"
    for name, run, color in runs:
        a, n = cnt(run, t)
        out += (f"<div style='display:grid;grid-template-columns:220px 1fr 70px;gap:8px;align-items:center;margin:3px 0'><span>{name}</span>"
                f"<span style='background:#e2e8f0;border-radius:4px'><span style='display:block;height:14px;border-radius:4px;background:{color};width:{100 * a / n:.1f}%'></span></span><b>{a} / {n}</b></div>")
    return out + "</div>"
noamb = [x for x in new if x["type"] != "ambiguous"]
sec = [x["sec"] for x in new]; over = [x for x in new if x["sec"] > 20]
rr = [x for x in new if x["retrieval_rank"] != "na"]; r4 = sum(bool(x["retrieval_rank"]) for x in rr)
ev = json.load(open(D + r"\engine\evidence_eval.json", encoding="utf-8"))
first = sum(r["cited"][:1] == [r["gold"]] for r in ev); inc = sum(r["gold"] in r["cited"] for r in ev); hit = sum(r["hit"] for r in ev)
WHY = {26: ("답 틀림", "답이 없는 질문에 다른 설명을 답함"), 63: ("답 틀림", "전강도 65개를 73개로 답함. 정답 쪽이 상위 4개에 없었음"), 77: ("답 틀림", "°F 값 564.5를 °C로 답함 (정답 296°C)"),
       78: ("답 틀림", "표의 다른 값을 답함. 문장도 표를 그대로 늘어놓음"), 86: ("답 틀림", "그림이 있는데 '찾을 수 없습니다' (검증 11번, Day 4)"), 67: ("확인 필요", "정해 둔 이유(전열기 노출 방지)가 아닌 다른 이유를 답함"),
       72: ("채점 한계", "영어 질문에 영어로 'steam generators'라고 답함. 채점 말이 한글이라 오답 처리"), 84: ("채점 한계", "46쪽의 같은 제목 그림(원자로냉각재펌프)을 보여 줌. 정답 기준은 18쪽 그림")}
wrong = [x for x in new if not strict(x) and x["type"] != "ambiguous"]
rows = "".join(f"<tr><td>{x['id']}</td><td>{E(x['question'])}</td><td>{WHY.get(x['id'], ('', ''))[0]}</td><td>{WHY.get(x['id'], ('', ''))[1]}</td></tr>" for x in wrong)
kp = "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in [
    ("애매한 질문 제외", f"{cnt(noamb)[0]} / {len(noamb)}", "답을 잘 찾아오는가"), ("전체", f"{cnt(new)[0]} / {len(new)}", "애매한 질문 10개 포함 (되묻기 없음)"),
    ("검색: 정답 조각이 상위 4개에", f"{r4} / {len(rr)}", "기존 구성 99 / 108"), ("응답 시간 중앙값", f"{statistics.median(sec):.1f}초", f"20초 초과 {len(over)}문항")])
def sect(i, badge, title, body): return f'<section id="{i}"><div class="sh"><span class="badge">{badge}</span><h2>{title}</h2></div>{body}</section>'
S = [sect("m", "방법", "측정 방법", "<p>현재 설정(쪽 단위 청크, 후보 20, 키워드 0.6, 프롬프트 v6, 오늘의 답 후처리) 그대로 128문항을 <b>새로 한 번</b> 실행했습니다. 질문 처리 프로그램의 외부 연결을 막은 상태이며 모델 서버는 모두 이 PC에 있습니다. "
     "채점은 2026-12-04의 새 기준(답 없음은 거절 문장만, 모호는 되묻기·나열만 정답)이고, 비교하는 앞의 두 구성도 저장된 답을 같은 기준으로 다시 채점했습니다. 한 번 실행한 값이며 같은 설정에서도 LLM의 문장은 실행마다 조금 달라질 수 있습니다.</p>"),
     sect("c", "1", "구성별 비교", bars("애매한 질문까지 전체", None) + "".join(bars(l, t) for t, l in TYPES)),
     sect("s", "2", "근거 쪽 표시 (본문·표 89문항)", f"<table class='t'><tr><th>맨 앞 근거 쪽이 정답 쪽</th><th>근거 쪽에 정답 쪽 포함</th><th>칠한 줄에 정답 문구 포함</th></tr><tr><td>{first} / {len(ev)}</td><td>{inc} / {len(ev)}</td><td>{hit} / {len(ev)}</td></tr></table><p class='subt'>새 실행의 답에 현재 근거 선택 방식을 적용한 값입니다.</p>"),
     sect("t", "3", "응답 시간과 오프라인", f"<p>중앙값 <b>{statistics.median(sec):.1f}초</b>. 20초를 넘은 것은 {len(over)}문항: " + ", ".join(f"{x['id']}번 {x['sec']}초" for x in over) + " (실행의 첫 질문). 실행 중 오류 0건, 차단된 외부 연결 시도 기록 0건.</p>"),
     sect("w", "4", f"오답 (애매한 질문 제외 {len(wrong)}개)", "<table class='t'><tr><th>번호</th><th>질문</th><th>구분</th><th>내용</th></tr>" + rows + "</table><p>애매한 질문 10개는 모두 하나를 골라 단정했습니다. 되묻기는 Day 4 항목입니다.</p>")]
title = "Day 2 ⑦ 기준 점수 — Jev 없는 버전 확정"
nav = "".join(f"<a href='#{i}'><b>{b}</b> {t}</a>" for i, b, t in [("m", "방법", "측정 방법"), ("c", "1", "구성별 비교"), ("s", "2", "근거 쪽 표시"), ("t", "3", "응답 시간"), ("w", "4", "오답")])
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title><style>{CSS}</style></head><body>{SN.topbar("d2f")}<div class="wrap"><nav><div class="logo">{E(title)}</div>{nav}</nav>
<main id="top"><h1>{E(title)}</h1><p class="subt">이 점수가 Day 3(Jev 있는 버전)의 비교 기준입니다.</p><div class="kgrid">{kp}</div>{"".join(S)}</main></div></body></html>"""
OUT = "단계10_기준점수.html"
open(f"{R}/{OUT}", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/{OUT}", VAULT)
print("saved", OUT, "dify:", h.lower().count("dify"), "| strict", [cnt(r)[0] for _, r, _ in runs], "| evidence", first, inc, hit, len(ev))
