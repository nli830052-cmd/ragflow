"""Figures for the open-source check write-up (HTML snippets captured with headless Chrome)."""
import html, json, os, subprocess
OUT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-27 오픈소스 점검"; D = r"C:\lyn\dify-lab\data\hansu"
TMP = r"C:\Users\user\AppData\Local\Temp\claude\964e26ec67e16a67\fb636b98-47c9-4f6f-bbc0-9cb544d18a18\scratchpad"
CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"; esc = html.escape
CSS = """body{font-family:'Malgun Gothic';margin:18px;background:#fff;color:#111;font-size:18px}h1{font-size:25px;color:#1f3864;margin:0 0 12px}
table{border-collapse:collapse}th{background:#1f3864;color:#fff;padding:8px 12px}td{border:1px solid #bbb;padding:7px 12px}.n{text-align:right}
.good{background:#d9f2e1}.bad{background:#ffd6d6}.mid{background:#fff3c9}.note{color:#555;font-size:15px;margin-top:8px}
.flow{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.b{border:2px solid #1f3864;border-radius:10px;padding:10px 14px;background:#e8eefc;min-width:150px}
.b small{display:block;color:#555;font-size:14px}.ar{font-size:28px;color:#1f3864}.oss{background:#fff3c9;border-color:#e0a000}"""


def shot(name, body, w, h):
    p = os.path.join(TMP, name + ".html"); open(p, "w", encoding="utf-8").write(f"<meta charset=utf-8><style>{CSS}</style>{body}")
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={w},{h}", f"--screenshot={os.path.join(OUT, name + '.png')}", "file:///" + p.replace("\\", "/")], capture_output=True)


o = json.load(open(f"{D}/oss_check.json", encoding="utf-8"))
# 00 overview of where each open-source tool sits
shot("00_오픈소스_적용위치", """<h1>오픈소스 3종을 어디에 붙였나</h1><div class="flow">
<div class="b">스캔 PDF<small>106쪽</small></div><span class="ar">→</span><div class="b">조합 파싱<small>본문 kordoc + 표·그림 우리</small></div><span class="ar">→</span>
<div class="b">자체 점검 8종<small>두 OCR 비교 등</small></div><span class="ar">→</span><div class="b">지식베이스</div></div>
<div class="flow" style="margin-top:18px"><div class="b oss">jiwer<small>정답 쪽 글자 오류율(CER)<br>→ 우리가 직접 계산한 숫자가 맞는지 검산</small></div>
<div class="b oss">TEDS<small>정답 표와 표 구조·글자 비교<br>→ 표 품질을 표준 지표 하나로</small></div>
<div class="b oss">Kiwi (한국어 형태소 분석기)<small>사전에 없는 단어 찾기<br>→ 두 OCR이 똑같이 틀린 글자 찾기</small></div></div>
<p class="note">셋 다 Apache-2.0 라이선스, 처음 설치(pip)만 인터넷 사용, 실행은 네트워크 차단 상태에서 확인. 설치 크기 약 221MB(Kiwi 모델 105MB 포함), 별도 가상환경 .venv-eval</p>""", 1250, 430)

# 01 jiwer vs own CER
rows = "".join(f'<tr><td>{r["page"]}쪽</td><td>{r["method"]}</td><td class="n">{r["jiwer_cer"]*100:.2f}%</td><td class="n">{r["own_cer"]*100:.2f}%</td><td class="good">같음</td></tr>' for r in o["cer"])
shot("01_jiwer_CER_검산", f"<h1>jiwer로 글자 오류율(CER) 검산 — 정답 2쪽</h1><table><tr><th>쪽</th><th>방식</th><th>jiwer CER</th><th>직접 계산 CER</th><th>비교</th></tr>{rows}</table>"
     "<p class='note'>두 쪽 모두 소수점 넷째 자리까지 같음 → 지금까지 보고한 CER 숫자(13.1% → 0.7% 등)는 표준 도구로도 같은 값.</p>", 1000, 470)

# 05 TEDS
T = o["teds"]; mx = 1.0
bars = "".join(f'<tr><td>{esc(r["method"])}</td><td><div style="background:#2b6cd9;height:22px;width:{r["teds"]*420:.0f}px;display:inline-block"></div> <b>{r["teds"]:.3f}</b></td>'
               f'<td><div style="background:#8a5cc8;height:22px;width:{r["teds_struct"]*420:.0f}px;display:inline-block"></div> <b>{r["teds_struct"]:.3f}</b></td></tr>' for r in T)
shot("05_TEDS_93쪽표", f"<h1>TEDS — 93쪽 표를 정답 표와 비교 (1.0 = 완전히 같음)</h1><table><tr><th>방식</th><th>TEDS (구조+글자)</th><th>TEDS (구조만)</th></tr>{bars}</table>"
     "<p class='note'>정답 표는 원본을 보고 병합 칸(rowspan/colspan)까지 HTML로 직접 작성. 구조만 보면 병합 칸을 유지하는 kordoc HTML이 가장 높고(0.882),<br>"
     "글자까지 보면 '-' 칸을 복원한 우리 방식이 가장 높음(0.823). Markdown 표는 병합 칸을 표현할 수 없어 구조 점수 상한이 있음.<br>"
     "※ 처음 계산에서 kordoc gfm이 0.304로 나왔으나, 같은 쪽 그림 속 격자를 표로 함께 읽은 제 입력 처리 오류였음 → 첫 번째 표만 쓰도록 고친 뒤 0.733.</p>", 1250, 470)

# 06 Kiwi three methods
kv = o["kiwi_val"]
shot("06_Kiwi_방법3가지", f"""<h1>Kiwi를 세 가지 방법으로 써 봄 — 무엇이 쓸모 있었나</h1><table>
<tr><th>방법</th><th>어떻게</th><th>결과</th><th>판정</th></tr>
<tr><td>① 사전에 없는 단어</td><td>Kiwi가 모르는 단어(OOV)를 모두 의심</td><td>우리 OCR 오류 {kv["err_runs"]}곳 중 {kv["caught"]}곳만 잡음({kv["recall"]*100:.0f}%),<br>걸린 {kv["flags"]}곳 중 진짜 오류 {kv["flags_on_errors"]}곳({kv["precision"]*100:.0f}%)</td><td class="bad">못 씀<br>전문용어가 대부분 사전에 없음</td></tr>
<tr><td>② Kiwi 오타 교정</td><td>Kiwi가 '오타'로 보고 고치려는 단어</td><td>23종 56곳. 진짜 오류: 혜드·해드·혜더·벨브<br>잘못 고침: 체적→최적, 환형→환영, 재→제 등<br>'범프'는 못 잡음</td><td class="mid">후보 목록으로만<br>자동 교정은 위험</td></tr>
<tr><td>③ 비슷한 사전 단어 (직접 고안)</td><td>사전에 없는 단어인데 <b>한 글자만 바꾸면</b><br>사전에 있고 문서에도 나오는 단어가 됨</td><td>37종. 진짜 OCR 오류: <b>범프(→펌프, 40곳)</b>, 평프,<br>팅스텐, 등글, 삼입<br>원본 표기 그대로: 크름, 지논, 잠귀 / 전문용어: 과압, 파단, 응력</td><td class="good">쓸모 있음<br>두 OCR이 같이 틀린 '범프'를 찾음</td></tr></table>
<p class="note">①의 검증: 우리 OCR 결과를 kordoc 결과(CER 약 1%)와 비교해 다른 곳을 '오류'로 보고, Kiwi가 그 오류를 짚는지 106쪽 전체로 셈.<br>②·③의 판정은 원본 스캔과 한 줄씩 대조해서 정함(그림 02·03·04).</p>""", 1300, 600)

# 07 what was fixed
fx = json.load(open(f"{D}/ocr_fix_applied.json", encoding="utf-8"))
ev = json.load(open(f"{D}/fix_dict_eval.json", encoding="utf-8"))
r = lambda k: (sum(1 for x in ev[k] if x["rank"] == 1), sum(1 for x in ev[k] if x["rank"]))
fr = "".join(f'<tr><td>{a}</td><td>{b}</td><td class="n">{fx.get(a, 0)}</td></tr>' for a, b in json.load(open(f"{D}/ocr_fix_dict.json", encoding="utf-8")).items() if not a.startswith("_"))
shot("07_교정사전_적용결과", f"""<h1>고친 것 — 원본 확인된 오독 9개를 교정 사전으로 적용</h1><div style="display:flex;gap:30px;align-items:flex-start">
<table><tr><th>최종 결과(틀림)</th><th>원본</th><th>고친 곳</th></tr>{fr}<tr><td colspan=2><b>합계</b></td><td class="n"><b>{sum(fx.values())}</b></td></tr></table>
<div><table><tr><th>검색 (해당 질문 10개)</th><th>교정 전</th><th>교정 후</th></tr>
<tr><td>벡터+리랭커 1위 / 4위 안</td><td>{r("교정 전(H4)|벡터+리랭커")[0]} / {r("교정 전(H4)|벡터+리랭커")[1]}</td><td>{r("교정 후(H5)|벡터+리랭커")[0]} / {r("교정 후(H5)|벡터+리랭커")[1]}</td></tr>
<tr><td>키워드 검색 1위 / 4위 안</td><td>{r("교정 전(H4)|키워드")[0]} / {r("교정 전(H4)|키워드")[1]}</td><td>{r("교정 후(H5)|키워드")[0]} / {r("교정 후(H5)|키워드")[1]}</td></tr>
<tr><td>기존 질문 41개 (4위 안)</td><td>{ev["교정 전(H4)|기존질문"]["hit4"]}</td><td>{ev["교정 후(H5)|기존질문"]["hit4"]}</td></tr></table>
<p class="note">벡터 검색은 '범프'와 '펌프'를 원래 비슷하게 봐서 변화 없음.<br>키워드 검색은 4위 안 2 → 4로 늘었지만 1위는 2 → 0으로 줄어 효과가 엇갈림.<br>검색보다는 <b>답변과 출처에 나가는 글자가 원본과 같아진 것</b>이 주된 효과.<br>자동점검 의심 쪽 27 → 26 (106쪽 '삼입' 해소)</p></div></div>""", 1300, 640)
print(sorted(os.listdir(OUT)))
