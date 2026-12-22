"""Stage pages Day 3: 'Jev 있는 버전' (단계11) and 'Jev 비교' (단계12). Inputs: graded runs F1 (없음) / J1on (있음), engine/rescore_j3.json.
Usage: python -X utf8 scripts/build_jev_report.py"""
import base64, html, json, os, re, shutil, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
ROOT = r"C:\lyn\dify-lab"; R = ROOT + r"\report"; D = ROOT + r"\data\hansu"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
E = html.escape
load = lambda t: {x["id"]: x for x in json.load(open(f"{D}/qa_graded_gemma3n_e4b_{t}.json", encoding="utf-8"))}
A, B = load("F1"), load("J1on"); J3 = json.load(open(D + r"\engine\rescore_j3.json", encoding="utf-8"))
REF = re.compile(r"찾을\s*수\s*없")
def stats(X):
    L = list(X.values()); s = sorted(x["sec"] for x in L)
    return {"ok": sum(bool(x["ok"]) for x in L), "noamb": sum(bool(x["ok"]) for x in L if x["type"] != "ambiguous"), "n": len(L),
            "type": {t: (sum(bool(x["ok"]) for x in L if x["type"] == t), sum(x["type"] == t for x in L)) for t in ("body", "table", "figure", "unanswerable", "ambiguous")},
            "rfail": sum(not x["ok"] for x in L if x["type"] == "unanswerable"), "false": sum(bool(REF.search(x["answer"])) for x in L if x["type"] in ("body", "table", "figure")),
            "ung": sum(x["grade"]["grounding"]["v"] == "bad" for x in L), "med": statistics.median(s), "p90": s[int(len(s) * .9)], "max": s[-1], "in20": sum(v <= 20 for v in s)}
a, b = stats(A), stats(B); jl = [x["jev"] for x in B.values()]
better = [i for i in A if B[i]["ok"] and not A[i]["ok"]]; worse = [i for i in A if A[i]["ok"] and not B[i]["ok"]]
s3 = [y for j in jl for y in j.get("j3", [])]; ins = [i for i, x in B.items() if not x["jev"]["j2"][-1]["sufficient"]]
Q = {}
for f in ["questions", "questions_extra", "questions_gap", "questions_amb"]:
    for q in json.load(open(f"{D}/{f}.json", encoding="utf-8")): Q[q["id"]] = q
gk = gd = nk = nd = 0
for i, x in B.items():
    q = Q[i]
    if q["type"] in ("body", "table") and q.get("page"):
        for y in x["jev"]["j1"][:4]:
            g = y["page"] == q["page"]; gk += g and y["keep"]; gd += g and not y["keep"]; nk += (not g) and y["keep"]; nd += (not g) and not y["keep"]
fail = sum(y["why"] == "판정 없음" for j in jl for y in j["j1"])
sec = {k: statistics.median(j["sec"].get(k, 0) for j in jl) for k in ("j1", "j2", "j3")}
def sect(i, badge, title, body): return f'<section id="{i}"><div class="sh"><span class="badge">{badge}</span><h2>{title}</h2></div>{body}</section>'
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def kpis(items): return "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{x}</div><div class='kv'><div class='kv2'>{y}</div></div><div class='ks'>{z}</div></div>" for x, y, z in items) + "</div>"
def bar(label, va, vb, top, unit=""):
    out = f"<div style='margin:12px 0'><b>{label}</b>"
    for name, v, c in (("Jev 없음", va, "#2563eb"), ("Jev 있음", vb, "#7c3aed")):
        out += (f"<div style='display:grid;grid-template-columns:100px 1fr 90px;gap:8px;align-items:center;margin:3px 0'><span>{name}</span>"
                f"<span style='background:#e2e8f0;border-radius:4px'><span style='display:block;height:14px;border-radius:4px;background:{c};width:{100 * v / top:.1f}%'></span></span><b>{v}{unit}</b></div>")
    return out + "</div>"
def page(key, out, title, sub, kp, secs):
    nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
    h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title><style>{CSS}</style></head><body>{SN.topbar(key)}<div class="wrap"><nav><div class="logo">{E(title)}</div>{nav}</nav>
<main id="top"><h1>{E(title)}</h1><p class="subt">{sub}</p>{kpis(kp)}{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
    open(f"{R}/{out}", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/{out}", VAULT); print(out, "dify outside images:", len(re.findall("dify", re.sub(r"data:image/[^'\"]+", "", h), re.I)))
img = base64.b64encode(open(D + r"\engine\jev_ui.png", "rb").read()).decode()
page("d3a", "단계11_Jev버전.html", "Day 3 — Jev 있는 버전", "Jev(외부 서비스) 대신 이 PC의 gemma3n이 판정 역할을 합니다. 외부 연결은 없습니다.",
     [("판정 단계", "3단계", "근거 적합성 · 충분성 · 뒷받침"), ("화면", "[판정 켜기]", "기본은 꺼짐"), ("판정에 걸린 시간(중앙값)", f"{sec['j1']:.1f} + {sec['j2']:.1f} + {sec['j3']:.1f}초", "J1 + J2 + J3")],
     [("f", "1", "흐름", table(["단계", "묻는 것", "결과에 따른 동작"], [["J1 근거 적합성", "조각마다: 질문의 대상이 맞고 답이 적혀 있나. 근거를 옮겨 적게 해 프로그램이 확인", "아니면 답변 입력에서 뺌"],
        ["J2 근거 충분성", "남은 조각만으로 답할 수 있나", "부족하면 다음 4개 후보를 더 판정, 그래도 부족하면 '찾을 수 없습니다'"], ["J3 답변 뒷받침", "답의 문장마다 조각에 있는 내용인가", "아닌 문장은 답에서 빼고 화면에 표시. 그림 요청은 판정하지 않음"]])
        + "<p>판정은 정해진 JSON 형식으로만 받습니다. 두 번 실패하면 '판정 없음'으로 두고 답은 계속 냅니다. 코드: <code>rag_engine/judge.py</code></p>"),
      ("u", "2", "화면", f"<p>답 아래의 '판정' 줄을 펼치면 조각별·문장별 결과가 보입니다.</p><img src='data:image/png;base64,{img}' style='width:100%;border:1px solid #cbd5e1'>")])
changed = [[i, E(A[i]["question"]), "나아짐" if i in better else "나빠짐", {78: "표에서 맞는 값을 답함 (관계없는 조각 2개를 뺌)", 84: "같은 대상의 두 그림 중 정답 기준 그림(18쪽)을 고름", 93: "같은 대상(가압기)의 다른 그림(51쪽)을 고름"}.get(i, "")] for i in better + worse]
page("d3b", "단계12_Jev비교.html", "Day 3 — Jev 있음 vs 없음", "128문항을 같은 설정으로 한 번씩 실행. 검색·답변 모델·프롬프트는 같고 판정 계층만 켜고 껐습니다.",
     [("정답 (128)", f"{a['ok']} → {b['ok']}", "없음 → 있음"), ("거절 실패 / 잘못된 거절", f"{a['rfail']}/{a['false']} → {b['rfail']}/{b['false']}", "변화 없음" if (a['rfail'], a['false']) == (b['rfail'], b['false']) else ""),
      ("응답 시간 중앙값", f"{a['med']:.1f} → {b['med']:.1f}초", f"약 {b['med'] / a['med']:.1f}배"), ("20초 이내", f"{a['in20']} → {b['in20']}", f"기준: 128문항의 90% 이상")],
     [("m", "방법", "비교 방법", "<p>같은 128문항, 같은 색인·검색 설정·답변 모델(gemma3n:e4b)·프롬프트 v6. 외부 연결 차단. 채점은 엄격 기준. 한 번씩 실행한 값이며, 같은 설정에서도 LLM의 답이 달라져 1~2문항은 오르내릴 수 있습니다(앞선 실행에서 78번이 판정 없이도 바뀜).</p>"),
      ("c", "1", "점수", bar("전체 128", a["ok"], b["ok"], 128) + "".join(bar(f"{n} {a['type'][t][1]}", a["type"][t][0], b["type"][t][0], a["type"][t][1]) for t, n in (("body", "본문"), ("table", "표"), ("figure", "그림"), ("unanswerable", "답 없음"), ("ambiguous", "모호"))) + table(["번호", "질문", "변화", "내용"], changed)),
      ("t", "2", "시간", bar("중앙값", round(a["med"], 1), round(b["med"], 1), b["max"], "초") + bar("90% 지점", round(a["p90"], 1), round(b["p90"], 1), b["max"], "초") + bar("가장 느린 것 (첫 질문)", a["max"], b["max"], b["max"], "초")),
      ("j", "3", "판정이 실제로 한 일", table(["판정", "결과"], [["J1 근거 적합성", f"본문·표: 정답 쪽 조각 {gk}개 유지 / {gd}개 버림, 그 밖의 조각 {nk}개 유지 / {nd}개 제거 (정답 쪽 번호로 센 값). 판정 형식 실패로 '판정 없음' {fail}개 조각"],
         ["J2 근거 충분성", f"끝까지 '부족' {len(ins)}문항({', '.join(map(str, ins))}번, 모두 답 없는 질문)"], ["J3 답변 뒷받침", f"문장 {len(s3)}개를 판정, '뒷받침 안 됨' {sum(not y['supported'] for y in s3)}개"],
         ["J3 (사전 시험 방식으로 다시)", f"저장된 답에 적용: 정답 {sum(bool(r['before']) for r in J3)} → {sum(bool(r['ok']) for r in J3)}, 바뀐 답 {sum(r['changed'] for r in J3)}개"]])
         + "<p>전강도 제어봉(63번, 73개), 입구 온도 단위(77번), 정격 용량(26번) 오답은 판정을 켜도 남았습니다. 답을 쓴 모델과 판정하는 모델이 같습니다.</p>"),
      ("d", "4", "판단", f"<p>기획서 8.5 기준 '차이가 잡음 범위 안'에 해당합니다: 정답 {a['ok']} → {b['ok']}, 거절 실패·잘못된 거절 변화 없음, 응답은 약 {b['med'] / a['med']:.1f}배. <b>권장: Jev 없음을 기본으로 유지</b>하고 판정은 화면에서 필요할 때 켜는 기능으로 남깁니다. 진짜 Jev나 더 큰 판정 모델의 효과는 이 결과로 알 수 없습니다.</p>")])
