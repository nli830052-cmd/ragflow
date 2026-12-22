"""Stage page 단계16: Day 4 멀티턴 (data/hansu/multiturn/result.json). Usage: python -X utf8 scripts/build_multiturn_report.py"""
import html, json, os, re, shutil, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; E = html.escape
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
res = json.load(open(r"C:\lyn\dify-lab\data\hansu\multiturn\result.json", encoding="utf-8"))
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
kinds = list(dict.fromkeys(x["kind"] for x in res)); ok = sum(x["ok"] for x in res)
last = [x["turns"][-1] for x in res]; llm = [t["sec"] for t in last if t["how"] == "LLM 재작성"]; rule = [t["sec"] for t in last if t["how"] in ("대상 이어받음", "되물음 답", "새 대상")]
rows = [[E(x["kind"]), " → ".join(E(t["asked"]) for t in x["turns"]), E(x["turns"][-1]["resolved"]) + (f"<br><small>{E(x['turns'][-1]['how'])}</small>" if x["turns"][-1]["how"] else ""), E(re.sub(r"!\[[^\]]*\]\([^)]*\)", "", x["turns"][-1]["answer"]))[:110], "✓" if x["ok"] else "✕"] for x in res]
secs = [("m", "방법", "구성", table(["경우", "예", "처리"], [["되물음에 대한 답", "직경은 얼마야? → (되물음) → 연료펠렛", "앞 질문 + 대상: '연료펠렛의 직경은 얼마야?' (규칙, 0초)"],
          ["대상 없이 속성만", "피복관 재질은 뭐야? → 두께는 몇 cm야?", "직전 질문의 대상을 붙임: '피복관의 두께는 몇 cm야?' (규칙)"],
          ["'그럼' + 새 대상과 항목", "→ 그럼 피복관 두께는?", "'그럼'만 떼고 그대로 (규칙)"], ["지시어·생략", "그럼 D2형은? / 그거 확산판 날개는?", "이 PC의 LLM이 앞 질문을 보고 한 문장으로 다시 씀 (예시 3개를 넣은 프롬프트)"]])
          + "<p>기록은 화면에만 두고 최근 3턴을 질문과 함께 보냅니다(서버 저장 없음, [새 대화]로 지움). 바뀐 질문으로 평소처럼 문서를 다시 검색하므로 예전 답은 근거로 쓰지 않습니다. 화면에 '이렇게 이해했습니다: …'로 바뀐 질문을 보여 줍니다. 랭체인 등 새 패키지는 쓰지 않았습니다. 코드: <code>rag_engine/followup.py</code></p>"),
        ("r", "1", "결과", table(["경우", "맞음"], [[E(k), f"{sum(x['ok'] for x in res if x['kind'] == k)}/{sum(x['kind'] == k for x in res)}"] for k in kinds] + [["<b>전체</b>", f"<b>{ok}/{len(res)}</b>"]])
          + f"<p>마지막 턴 응답 시간 중앙값: 규칙으로 바꾼 경우 {statistics.median(rule):.1f}초, LLM으로 다시 쓴 경우 {statistics.median(llm):.1f}초. 틀린 1개는 질문은 제대로 이어받았으나 답이 °F 값을 °C로 쓴 것으로, 단일 질문 77번과 같은 답변 모델의 실수입니다.</p>"
          + "<p>개선 과정: 처음 지시문만 준 LLM 재작성은 '그럼 D2형은?'을 '그거는 몇 개 장전돼?'로 망가뜨려 19/24였습니다. 예시를 넣은 프롬프트, 단위(°C) 처리, '그럼 + 새 대상' 규칙을 더해 24/25가 됐습니다. 단일 질문 128개에는 기록이 없으므로 영향이 없습니다.</p>"),
        ("d", "2", "시나리오별 결과", table(["경우", "대화", "바뀐 마지막 질문", "답", ""], rows)),
        ("l", "3", "한계", "<p>시나리오 25개는 제가 만든 것이고 규칙을 고칠 때 본 것입니다. 실제 대화에서 틀리게 바뀌면 화면의 '이렇게 이해했습니다' 줄로 바로 보이니, 그런 예를 모아 다시 시험합니다. LLM 재작성은 앞 질문 하나만 보며, 두 턴 이상 앞의 대상을 가리키는 말은 놓칠 수 있습니다.</p>")]
nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
kp = [("멀티턴 시나리오", f"{ok}/{len(res)}", "2~3턴 대화"), ("규칙 처리 시간", f"{statistics.median(rule):.1f}초", "중앙값"), ("LLM 재작성 시간", f"{statistics.median(llm):.1f}초", "중앙값"), ("기록", "최근 3턴", "화면에만 저장")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Day 4 — 멀티턴</title><style>{CSS}</style></head><body>{SN.topbar("d4b")}<div class="wrap"><nav><div class="logo">멀티턴</div>{nav}</nav>
<main id="top"><h1>Day 4 — 멀티턴</h1><p class="subt">'외경은?', '그럼 D2형은?' 같은 후속 질문을 앞 대화를 보고 혼자서도 뜻이 통하는 질문으로 바꿔 답합니다.</p>{k}{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
open(f"{R}/단계16_멀티턴.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계16_멀티턴.html", VAULT); print("dify:", len(re.findall("dify", h, re.I)), "ok", ok, len(res), statistics.median(rule), statistics.median(llm))
