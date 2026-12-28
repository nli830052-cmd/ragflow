"""Answer re-evaluation after the caption fix + OCR fix dictionary: H1 (before, rerun today) vs H5 (after), same 128 questions,
gemma3n:e4b, prompt v4, vector+reranker top 4. Grades both with grade_answers.py, then compares per type, per element, per question.
Also re-checks the answers that mention pump/head words. Output data/hansu/qa_compare_1127.json + figures in the vault folder."""
import collections, html, json, os, re, subprocess, sys
D = r"C:\lyn\dify-lab\data\hansu"; S = r"C:\lyn\dify-lab\scripts"
OUT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-27 답변 재평가"; os.makedirs(OUT, exist_ok=True)
TMP = r"C:\Users\user\AppData\Local\Temp\claude\964e26ec67e16a67\fb636b98-47c9-4f6f-bbc0-9cb544d18a18\scratchpad"
CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"; esc = html.escape
RUNS = {"수정 전 (H1)": "qa_all_gemma3n_e4b_H1v4_re1127.json", "수정 후 (H5)": "qa_all_gemma3n_e4b_H5v4.json"}
G = {}
for k, f in RUNS.items():
    g = f.replace("qa_all_", "qa_graded_")
    subprocess.run([sys.executable, "-X", "utf8", f"{S}/grade_answers.py", "--in", f"{D}/{f}", "--out", f"{D}/{g}"], check=True, capture_output=True)
    G[k] = {r["id"]: r for r in json.load(open(f"{D}/{g}", encoding="utf-8"))}
A, B = G["수정 전 (H1)"], G["수정 후 (H5)"]
ids = [i for i in A if i in B]
TYPES = [("body", "본문"), ("table", "표"), ("figure", "그림"), ("unanswerable", "답 없음"), ("ambiguous", "대상 불명확"), ("gap", "OCR 누락 문장")]
def typ(r): return "gap" if r["set"] == "gap" else r["type"]
def val(r): return r["grade"]["value"]["v"] == "ok"
def clean(r): return val(r) and not r["grade"].get("errors")
summary = []
for t, lab in TYPES:
    xs = [i for i in ids if typ(A[i]) == t]
    summary.append({"type": lab, "n": len(xs), "before": sum(val(A[i]) for i in xs), "after": sum(val(B[i]) for i in xs),
                    "before_clean": sum(clean(A[i]) for i in xs), "after_clean": sum(clean(B[i]) for i in xs)})
tot = {"type": "전체", "n": len(ids), "before": sum(val(A[i]) for i in ids), "after": sum(val(B[i]) for i in ids),
       "before_clean": sum(clean(A[i]) for i in ids), "after_clean": sum(clean(B[i]) for i in ids)}
EL = [("source", "출처 쪽"), ("subject", "대상"), ("unit", "단위"), ("grounding", "근거"), ("figure", "그림"), ("refusal", "거절"), ("format", "형식")]
elem = [{"el": lab, "before_bad": sum(1 for i in ids if A[i]["grade"][e]["v"] == "bad"), "after_bad": sum(1 for i in ids if B[i]["grade"][e]["v"] == "bad")} for e, lab in EL]
changed = [{"id": i, "type": typ(A[i]), "q": A[i]["question"], "before": val(A[i]), "after": val(B[i]), "a_before": A[i]["answer"][:220], "a_after": B[i]["answer"][:220]}
           for i in ids if val(A[i]) != val(B[i])]
WORDS = re.compile(r"범프|평프|혜드|해드|혜더|벨브|팅스텐|등글|삼입")
typo = {"before": sum(1 for i in ids if WORDS.search(A[i]["answer"])), "after": sum(1 for i in ids if WORDS.search(B[i]["answer"])),
        "examples_before": [A[i]["answer"][:160] for i in ids if WORDS.search(A[i]["answer"])][:4]}
cap_q = [i for i in ids if typ(A[i]) == "figure"]
res = {"summary": summary, "total": tot, "elements": elem, "changed": changed, "typo_in_answers": typo,
       "sec_before": round(sum(A[i]["sec"] for i in ids) / len(ids), 1), "sec_after": round(sum(B[i]["sec"] for i in ids) / len(ids), 1)}
json.dump(res, open(f"{D}/qa_compare_1127.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "changed"}, ensure_ascii=False, indent=0)[:2500])
for c in changed: print(c["id"], c["type"], c["before"], "->", c["after"], c["q"][:40])

# ---------- figures ----------
CSS = """body{font-family:'Malgun Gothic';margin:18px;background:#fff;color:#111;font-size:18px}h1{font-size:25px;color:#1f3864;margin:0 0 12px}
table{border-collapse:collapse}th{background:#1f3864;color:#fff;padding:8px 12px}td{border:1px solid #bbb;padding:7px 12px;vertical-align:top}.n{text-align:right}
.up{background:#d9f2e1}.dn{background:#ffd6d6}.note{color:#555;font-size:15px;margin-top:8px}.bar{display:inline-block;height:20px;vertical-align:middle}"""
def shot(name, body, w, h):
    p = os.path.join(TMP, name + ".html"); open(p, "w", encoding="utf-8").write(f"<meta charset=utf-8><style>{CSS}</style>{body}")
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={w},{h}", f"--screenshot={os.path.join(OUT, name + '.png')}", "file:///" + p.replace("\\", "/")], capture_output=True)
def cls(a, b): return "up" if b > a else ("dn" if b < a else "")
rows = "".join(f'<tr><td>{s["type"]} ({s["n"]})</td><td class="n">{s["before"]}</td><td class="n {cls(s["before"], s["after"])}">{s["after"]}</td>'
               f'<td class="n">{s["before_clean"]}</td><td class="n {cls(s["before_clean"], s["after_clean"])}">{s["after_clean"]}</td></tr>' for s in summary + [tot])
shot("01_답변점수_전후", f"""<h1>답변 재평가 — 수정 전(H1) vs 수정 후(H5), 같은 날 연달아 실행</h1>
<table><tr><th>질문 종류 (개수)</th><th>값 정답<br>수정 전</th><th>값 정답<br>수정 후</th><th>지적 없는 답<br>수정 전</th><th>지적 없는 답<br>수정 후</th></tr>{rows}</table>
<p class="note">gemma3n:e4b · 프롬프트 v4 · 벡터+리랭커 상위 4개. '값 정답' = 핵심어·그림 링크·거절 문구가 맞음. '지적 없는 답' = 값도 맞고 출처·대상·단위 등 지적이 하나도 없음.<br>
같은 설정으로 다시 돌려도 1~3문항은 달라지는 변동이 있음(이전 시험에서 확인).</p>""", 1100, 560)
er = "".join(f'<tr><td>{e["el"]}</td><td class="n">{e["before_bad"]}</td><td class="n {cls(e["after_bad"], e["before_bad"])}">{e["after_bad"]}</td></tr>' for e in elem)
shot("02_요소별_지적", f"""<h1>요소별 지적 건수 (적을수록 좋음)</h1><table><tr><th>요소</th><th>수정 전</th><th>수정 후</th></tr>{er}
<tr><td>답변에 오독 글자(범프·혜드 등)</td><td class="n">{typo["before"]}</td><td class="n {cls(typo["after"], typo["before"])}">{typo["after"]}</td></tr></table>
<p class="note">평균 응답 시간: 수정 전 {res["sec_before"]}초 · 수정 후 {res["sec_after"]}초</p>""", 800, 520)
ch = "".join(f'<tr><td>#{c["id"]}</td><td>{esc(c["q"][:40])}</td><td class="{"up" if c["after"] else "dn"}">{"틀림 → 맞음" if c["after"] else "맞음 → 틀림"}</td>'
             f'<td style="font-size:14px">{esc(c["a_before"][:110])}</td><td style="font-size:14px">{esc(c["a_after"][:110])}</td></tr>' for c in changed)
shot("03_바뀐문항", f"<h1>정답 여부가 바뀐 문항 {len(changed)}개</h1><table><tr><th>번호</th><th>질문</th><th>변화</th><th>수정 전 답</th><th>수정 후 답</th></tr>{ch}</table>", 1500, 140 + 78 * max(1, len(changed)))
print(sorted(os.listdir(OUT)))
