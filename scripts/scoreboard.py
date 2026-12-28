"""점수판: 128문항 실행 결과를 한 표에 모은다. 모든 실행을 지금의 엄격 기준(qa_judge: 답 없음은 거절만, 모호는 되묻기·나열)으로 다시 채점해
같은 눈금으로 비교한다(LLM 호출 없음). 새 실행은 RUNS에 한 줄 더하고 다시 돌린다.
출력: data/hansu/scoreboard.csv, report/단계17_점수판.html
Usage: python -X utf8 scripts/scoreboard.py"""
import csv, datetime, html, json, os, re, shutil, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qa_judge as J, stage_nav as SN
D = r"C:\lyn\dify-lab\data\hansu"; R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; E = html.escape
RUNS = [  # (tag, 단계, 바꾼 것)  — 같은 128문항(questions·extra·gap·amb)
    ("H5v6fix_hyb_r2", "Day 1 ③", "기존 구성 (비교 기준)"),
    ("E1", "Day 1 ③", "자체 엔진, 기존 청크 그대로"),
    ("R1", "Day 1 ③", "자체 엔진, 표·용어 검수본 청크"),
    ("C2p", "Day 2 ②", "쪽 단위 청크"),
    ("C2t", "Day 2 ②", "청크 정비 후보 C2t"),
    ("C2c", "Day 2 ②", "청크 정비 후보 C2c"),
    ("C2o100", "Day 2 ②", "청크 정비 후보 C2o100"),
    ("C2o200", "Day 2 ②", "청크 정비 후보 C2o200"),
    ("C2pW", "Day 2 ③", "쪽 단위 청크 + 가중치 탐색 결과"),
    ("F1", "Day 2 ⑦", "기준 점수 (검증 반영, 다시 읽은 글자)"),
    ("J1on", "Day 3", "F1 + 판정 계층(Jev식) 켬"),
    ("F2", "Day 4", "F1 + 대상 빠진 질문 되묻기"),
    ("F2b", "Day 4", "F2와 같은 설정 반복 ②"),
    ("F2c", "Day 4", "F2와 같은 설정 반복 ③"),
]
TYPES = [("body", "본문"), ("table", "표"), ("figure", "그림"), ("unanswerable", "답 없음"), ("ambiguous", "모호")]


_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "answer_eval.py"), encoding="utf-8").read()
import ast
KEYS = ast.literal_eval(_src[_src.index("KEYS = ") + 7: _src.index("\nap = argparse")].strip())
for _f in ("questions", "questions_extra", "questions_gap", "questions_amb"):
    for _q in json.load(open(f"{D}/{_f}.json", encoding="utf-8")): KEYS.setdefault(_q["id"], _q.get("keys", []))


def strict(x):
    """today's rules for every run: refusal only / ask back or list / today's answer keys (body, table); figures keep the run's own image check"""
    if x["type"] == "unanswerable": return J.refusal_only(x["answer"])
    if x["type"] == "ambiguous": return J.ambiguous_kind(x["answer"]) != "단정"
    if x["type"] in ("body", "table"):
        s = re.sub(r"\s+", "", re.sub(r"!\[[^\]]*\]\([^)]*\)", "", x["answer"]))
        return bool(x["answer"]) and all(re.search(k, s) for k in KEYS.get(x["id"], []))
    return bool(x["ok"])


rows = []
for tag, stage, what in RUNS:
    f = f"{D}/qa_all_gemma3n_e4b_{tag}.json"
    if not os.path.exists(f): continue
    X = json.load(open(f, encoding="utf-8")); secs = sorted(x["sec"] for x in X if x.get("sec") is not None)
    rk = [x.get("retrieval_rank") for x in X if x["type"] in ("body", "table") and x.get("gold_page")]
    row = {"날짜": datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime("%Y-%m-%d"), "실행": tag, "단계": stage, "바꾼 것": what, "문항": len(X),
           "정답": sum(map(strict, X)), "모호 제외 정답": sum(strict(x) for x in X if x["type"] != "ambiguous")}
    for t, n in TYPES: row[n] = f"{sum(strict(x) for x in X if x['type'] == t)}/{sum(x['type'] == t for x in X)}"
    row["검색 상위4"] = f"{sum(1 for r in rk if r and r <= 4)}/{len(rk)}" if any(r is not None for r in rk) else "-"
    row["시간 중앙값(초)"] = round(statistics.median(secs), 1) if secs else ""
    row["90% 지점(초)"] = secs[int(len(secs) * .9)] if secs else ""
    rows.append(row)
cols = list(rows[0])
with open(f"{D}/scoreboard.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(rows)

rep = [r for r in rows if r["실행"] in ("F2", "F2b", "F2c")]
spread = ""
if len(rep) >= 2:
    v = [r["정답"] for r in rep]
    spread = (f"<p><b>같은 설정을 {len(rep)}번 돌린 흔들림:</b> 정답 {', '.join(map(str, v))} → 폭 {max(v) - min(v)}문항. "
              f"이보다 작은 차이는 설정을 바꾼 효과라고 보기 어렵습니다.</p>")
best = max(r["정답"] for r in rows)
body = "".join("<tr>" + "".join(f"<td>{'<b>' + E(str(r[c])) + '</b>' if c == '정답' and r[c] == best else E(str(r[c]))}</td>" for c in cols) + "</tr>" for r in rows)
bars = "".join(f"<div style='display:grid;grid-template-columns:150px 1fr 50px;gap:8px;align-items:center;margin:3px 0'><span>{E(r['실행'])}</span>"
               f"<span style='background:#e2e8f0;border-radius:4px'><span style='display:block;height:14px;border-radius:4px;background:{'#94a3b8' if r['실행'].startswith('H5') else '#2563eb'};width:{100 * r['정답'] / 128:.1f}%'></span></span><b>{r['정답']}</b></div>" for r in rows)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>점수판</title><style>{re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)}</style></head><body>{SN.topbar("d4c")}
<div class="wrap"><nav><div class="logo">점수판</div><a href="#m"><b>방법</b> 읽는 법</a><a href="#c"><b>1</b> 정답 추이</a><a href="#t"><b>2</b> 전체 표</a></nav><main id="top"><h1>점수판 — 128문항 실행 기록</h1>
<p class="subt">모든 실행을 지금의 엄격 기준으로 다시 채점한 값입니다. 파일: <code>data/hansu/scoreboard.csv</code></p>
<section id="m"><div class="sh"><span class="badge">방법</span><h2>읽는 법</h2></div><p>같은 128문항(본문 64·표 25·그림 19·답 없음 10·모호 10)입니다. 답 없음은 '문서에서 찾을 수 없습니다'만 답해야, 모호는 되묻거나 두 가지 이상 나열해야 정답입니다. 본문·표는 오늘의 정답 키로 다시 판정하고(예: 110번은 176.7°C도 정답), 그림은 각 실행의 그림 판정을 그대로 씁니다. 검색 상위4는 정답 쪽이 답변 모델에 준 4개 조각 안에 있었는지입니다(기존 구성은 기록 없음). 한 문항은 전체의 0.8%p, 답 없음·모호에서는 10%p입니다.</p>{spread}
<p>주의: 기준 점수(F1) 이후의 개선은 이 128문항을 보면서 고쳤으므로 실제보다 좋게 나올 수 있습니다. 확인용 질문 세트로 따로 잽니다.</p></section>
<section id="c"><div class="sh"><span class="badge">1</span><h2>정답 추이 (128문항)</h2></div>{bars}</section>
<section id="t"><div class="sh"><span class="badge">2</span><h2>전체 표</h2></div><div style="overflow-x:auto"><table class="t"><tr>{"".join(f"<th>{E(c)}</th>" for c in cols)}</tr>{body}</table></div></section></main></div></body></html>"""
open(f"{R}/단계17_점수판.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계17_점수판.html", VAULT)
for r in rows: print(r["실행"], r["정답"], r["모호 제외 정답"], r["검색 상위4"], r["시간 중앙값(초)"])
print("dify:", len(re.findall("dify", h, re.I)))
