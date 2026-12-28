"""Stage page 단계19: 확인용 질문(사람 검토 35개) 한 번 채점 결과 vs 128문항. Usage: python -X utf8 scripts/build_holdout_report.py"""
import html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; D = r"C:\lyn\dify-lab\data\hansu"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; E = html.escape
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
X = json.load(open(f"{D}/holdout/result_F2.json", encoding="utf-8"))
FIX = {"H10": "단위 오답: m³를 물었는데 ft³ 값(10,008)을 m³라고 답함. 정답 283.4. 초안 정답 키가 두 값을 다 받게 잘못 써서 자동 채점은 맞음으로 나옴 → 틀림으로 정정"}
for x in X:
    if x["id"] in FIX: x["ok"] = False
WHY = {"H18": "검색이 54개 스터드볼트 쪽을 먼저 가져옴. '54개의 오-링'이라고 지어냄 (정답 2개, 12쪽은 3위로 들어갔음)", "H19": "'일부러 압력을 빼 주는'이 '안전감압계통'과 연결되지 않아 정답 쪽(55)을 못 찾음",
       "H20": "'물을 넣어 주는'이 '비상노심냉각계통'과 연결되지 않아 정답 쪽(54)을 못 찾음", "H30": "'출력'이 대상 빠짐 규칙의 항목어 목록에 없어 되묻지 않고 열출력 하나로 단정",
       "H31": "'설계온도'의 '설계'를 대상으로 봐서 되묻지 않고 계통 설계온도 하나로 단정", "H34": "'제어봉집합체는?'에 묻는 내용(몇 개)이 없는데 이어받기 규칙이 걸리지 않아 정의를 답함",
       "H37": "'그럼 1차측 운전압력은?'을 그대로 검색해 2차측 압력 쪽(10쪽)을 가져와 75를 답함 (정답 158.2)", "H10": FIX["H10"]}
TYPE = {"body": "본문", "table": "표", "paraphrase": "다른 표현", "short": "짧은 질문", "unanswerable": "답 없음", "ambiguous": "모호", "multiturn": "멀티턴"}
REF = {"body": "61/64 (본문)", "table": "23/25 (표)", "paraphrase": "없음 (유형 없음)", "short": "일부 섞여 있음", "unanswerable": "9/10", "ambiguous": "10/10 (규칙을 이 10개를 보고 만듦)", "multiturn": "24/25 (고칠 때 본 시나리오)"}
ok = sum(x["ok"] for x in X)
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
rows = [[TYPE[t], f"{sum(x['ok'] for x in X if x['type'] == t)}/{sum(x['type'] == t for x in X)}", REF[t]] for t in TYPE]
fails = [[x["id"], TYPE[x["type"]], E(x["question"]), E(x["answer"].replace("\n", " ")[:120]), E(WHY.get(x["id"], ""))] for x in X if not x["ok"]]
secs = [("m", "방법", "시험 방법", f"<p>기존 시험이 쓰지 않은 쪽에서 질문 37개를 만들고, 사용자 검토로 2개를 빼 35개로 확정했습니다(35/37 좋음). 엔진을 이 질문들로 고치지 않고 <b>한 번만</b> 채점했습니다. 설정은 128문항 121점과 같은 F2(되묻기·멀티턴 포함)입니다.</p>"),
        ("r", "1", "결과", f"<p><b>{ok}/35 ({100 * ok / 35:.0f}%)</b> — 128문항 121/128(95%)보다 낮습니다.</p>" + table(["유형", "확인용 35", "128문항(참고)"], rows)),
        ("f", "2", "틀린 문항과 원인", table(["번호", "유형", "질문", "답", "원인"], fails)),
        ("d", "3", "해석", "<p>① <b>본문·짧은 질문·답 없음은 처음 보는 질문에서도 잘 됩니다</b>(본문 12/12, 짧은 질문 4/4, 답 없음 4/4). ② <b>다른 표현(일상어)이 가장 약합니다</b>(2/5): 검색이 교재 용어로만 찾기 때문입니다. 128문항에는 이 유형이 없어 지금까지 드러나지 않았습니다. ③ <b>모호(2/4)와 멀티턴(2/4)은 128문항·시나리오 점수가 부풀려져 있었습니다</b>: 규칙을 그 질문들을 보고 만들었기 때문입니다(누수). ④ 128문항 121점은 '본문·표' 실력으로는 맞지만 전체 실력으로 보면 높게 나온 값입니다.</p><p>이 35개로 엔진을 고치면 이 세트도 '본 질문'이 되므로, 고친 뒤에는 새 확인용 질문으로 다시 재야 합니다.</p>")]
nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
kp = [("확인용 35", f"{ok}/35", f"{100 * ok / 35:.0f}%"), ("128문항(같은 설정)", "121/128", "95%"), ("가장 약한 유형", "다른 표현 2/5", "일상어 검색"), ("부풀려졌던 것", "모호·멀티턴", "각 2/4")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 4 — 확인용 시험</title><style>{CSS}</style></head><body>{SN.topbar("d4e")}<div class="wrap"><nav><div class="logo">확인용 시험</div>{nav}</nav>
<main id="top"><h1>Day 4 — 확인용 질문 시험 (처음 보는 질문)</h1><p class="subt">고칠 때 보지 않은 질문으로 한 번만 채점해, 128문항 점수가 실제 실력인지 확인했습니다.</p>{k}{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
open(f"{R}/단계19_확인용시험.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계19_확인용시험.html", VAULT)
json.dump({"ok": ok, "n": 35, "corrected": FIX}, open(f"{D}/holdout/summary_F2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", ok, "dify:", len(re.findall("dify", h, re.I)))
