"""Dashboard section: kordoc only vs our method (final). Methodology timeline with before/after metrics, KPI cards,
side-by-side page renders (original | kordoc .md | our .md), per-question answers. Written as a report section fragment
-> report/sections/10_kordoc_vs_ours.html (build_auto_report.py includes every fragment in report/sections/ as its own menu)."""
import base64, html, io, json, os, re, subprocess, sys
import fitz, markdown
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import build_auto_report as B
esc = html.escape
V = r"C:\lyn\2026_RAG\2026_RAG"; D = r"C:\lyn\dify-lab\data\hansu"; SEC = r"C:\lyn\dify-lab\report\sections"; os.makedirs(SEC, exist_ok=True)
TMP = r"C:\Users\user\AppData\Local\Temp\claude\964e26ec67e16a67\fb636b98-47c9-4f6f-bbc0-9cb544d18a18\scratchpad"
CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
KF = f"{V}/한수원_원자력계통기초Ⅰ(표준형)1.md"; OF = f"{V}/원자력계통기초I_파싱결과.md"
K = open(KF, encoding="utf-8").read(); O = open(OF, encoding="utf-8").read()
doc = fitz.open(r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf")


def b64(path_or_img, maxw=1100):
    im = Image.open(path_or_img) if isinstance(path_or_img, str) else path_or_img
    im = im.convert("RGB")
    if im.width > maxw: im = im.resize((maxw, int(im.height * maxw / im.width)))
    b = io.BytesIO(); im.save(b, "JPEG", quality=80); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


# ---------- page slices ----------
kp = {}; prev = 0
for m in re.finditer(r"<!-- 원본 PDF (\d+)쪽 끝 -->", K): kp[int(m.group(1))] = K[prev:m.start()]; prev = m.end()
op = {}; ms = list(re.finditer(r"<sub>— 문서 (\d+)쪽 —</sub>", O))
for a, b in zip(ms, ms[1:] + [None]): op[int(a.group(1))] = O[a.end(): b.start() if b else len(O)]
op = {n: t.replace("](img/", f"](file:///{V.replace(chr(92), '/')}/img/") for n, t in op.items()}


def render(n, note):
    """original scan | kordoc .md rendered | ours .md rendered -> one PNG"""
    scan = doc[n - 1].get_pixmap(dpi=80); sp = os.path.join(TMP, f"scan{n}.png"); scan.save(sp)
    css = ("body{font-family:'Malgun Gothic';margin:0;font-size:14px;background:#fff}.g{display:grid;grid-template-columns:420px 1fr 1fr;gap:10px;padding:10px}"
           ".c{border:1px solid #bbb;padding:6px 10px;overflow:hidden}.h{color:#fff;font-weight:bold;padding:6px 10px;margin:-6px -10px 6px}"
           ".k .h{background:#d9822b}.o .h{background:#2b6cd9}.s .h{background:#555}h1,h2,h3,h4,h5,h6{margin:6px 0;border-left:5px solid #c00;padding-left:6px;background:#ffecec}"
           "table{border-collapse:collapse;font-size:12px}td,th{border:1px solid #999;padding:2px 5px}img{max-width:100%}blockquote{color:#666;font-size:12px;margin:2px 0}"
           ".n{background:#fff8e1;padding:6px 10px;margin:10px;border:1px solid #f0d98c;font-size:15px}")
    k_html = markdown.markdown(kp.get(n, ""), extensions=["tables"]); o_html = markdown.markdown(op.get(n, ""), extensions=["tables"])
    page = (f"<meta charset=utf-8><style>{css}</style><div class=n><b>{n}쪽</b> — {esc(note)} <span style='color:#888'>(빨간 띠 = Markdown 제목 #)</span></div>"
            f"<div class=g><div class='c s'><div class=h>원본 스캔</div><img src='file:///{sp.replace(chr(92), '/')}'></div>"
            f"<div class='c k'><div class=h>kordoc만 (한수원_원자력계통기초Ⅰ(표준형)1.md)</div>{k_html}</div>"
            f"<div class='c o'><div class=h>우리 방식 (원자력계통기초I_파싱결과.md)</div>{o_html}</div></div>")
    hp = os.path.join(TMP, f"cmp{n}.html"); open(hp, "w", encoding="utf-8").write(page)
    out = os.path.join(TMP, f"cmp{n}.png")
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--window-size=1500,1300", f"--screenshot={out}", "file:///" + hp.replace("\\", "/")], capture_output=True)
    return out


PAGES = [(48, "본문·제목: kordoc은 제목 표시가 없고 '범프'(원본 펌프) 오독. 우리는 (2) 임펠러 / (3) 확산판 제목 + 교정된 글자"),
         (93, "표·그림: kordoc은 '-' 칸이 비고 그림 속 글자가 표처럼 흩어짐. 우리는 '-' 복원 + 그림을 캡션·이미지로 묶음"),
         (70, "그림: kordoc은 그림 라벨을 제목(#)으로 잘못 표시. 우리는 그림 조각 + 이미지"),
         (17, "제목: kordoc '원자로냉각재프'·제목 없음. 우리는 '라. 원자로냉각재펌프' H4 제목")]
shots = [(n, note, render(n, note)) for n, note in PAGES]

# ---------- metrics ----------
def cnt(t, w): return t.count(w)
MIS = ["범프", "평프", "혜드", "해드", "혜더", "벨브", "팅스텐", "등글", "삼입", "냉각재프"]
k_mis = sum(cnt(K, w) for w in MIS); o_mis = sum(cnt(O, w) for w in MIS)
G = lambda f: [r for r in json.load(open(f"{D}/{f}", encoding="utf-8")) if r["set"] != "gap"]
ok = lambda r: r["grade"]["value"]["v"] == "ok"
KQ, OQ = G("qa_graded_gemma3n_e4b_K1v2.json"), G("qa_graded_gemma3n_e4b_H1v2.json")
def by(rows, t): return sum(ok(r) for r in rows if r["type"] == t), sum(1 for r in rows if r["type"] == t)
LQ = G("qa_graded_gemma3n_e4b_H5v6fix.json")
KPI = [("108문항 정답 (같은 프롬프트 v2)", sum(map(ok, KQ)), sum(map(ok, OQ)), "/108", "#55"),
       ("108문항 정답 — 현재 최선 (답변 수정 포함)", sum(map(ok, KQ)), sum(map(ok, LQ)), "/108", "#62 (kordoc은 v2 기준)"),
       ("그림 질문 정답", by(KQ, "figure")[0], by(OQ, "figure")[0], "/19", "#55"),
       ("표 질문 정답", by(KQ, "table")[0], by(OQ, "table")[0], "/25", "#55"),
       ("본문 글자 오류율 CER (26쪽)", 1.3, 0.7, "%", "#50, #59 (낮을수록 좋음)"),
       ("93쪽 표 TEDS (구조+글자)", 0.772, 0.823, "", "#59"),
       ("진짜 제목 (Markdown #)", 5, 132, "개", "#52, #61 — kordoc은 64개 표시 중 5개만 진짜"),
       ("그림 이미지 연결", 0, 52, "개", "#22, #61"),
       ("원본과 다른 오독 (10종)", k_mis, o_mis, "곳", "#59 (낮을수록 좋음)")]
lower_better = {"본문 글자 오류율 CER (26쪽)", "원본과 다른 오독 (10종)"}
cards = ""
for name, a, b, unit, ref in KPI:
    better = (b < a) if name in lower_better else (b > a)
    cards += (f"<div class='kc'><div class='kn'>{esc(name)}</div><div class='kv'><span class='kb'>{a}{unit}</span><span class='ka'>→</span>"
              f"<span class='ko {'up' if better else 'dn'}'>{b}{unit}</span></div><div class='kr'>근거 {esc(ref)}</div></div>")

STEPS = [("기준", "kordoc만 돌림", "PP-OCRv5로 쪽을 통째 OCR → Markdown. 표는 HTML, 그림은 글자만", "108문항 63 · 그림 0/19 · 표 14/25", "#50"),
         ("1", "표를 Markdown(gfm)으로", "kordoc --table-format gfm", "표 질문 14 → 24/25 (그림 0/19 그대로)", "#51"),
         ("2", "조합: 본문 kordoc + 표·그림 우리 방식", "Docling으로 표·그림 영역 → 선 검출 격자 + RapidOCR 칸 글자 + '-' 복원, 그림은 잘라 캡션·그림 안 글자·이미지로 묶음", "108문항 95 · 그림 14/19 · CER 0.7%", "#55"),
         ("3", "그림 캡션을 kordoc 캡션으로", "그림 영역 안·아래의 [그림 N-M] 줄 사용", "그림 이름 질문 검색 8 → 10/11", "#58"),
         ("4", "오독 교정 사전 (Kiwi로 후보 → 원본 확인)", "두 OCR이 같이 틀린 단어를 '한 글자 차이 사전 단어'로 찾음", f"오독 {k_mis} → {o_mis}곳 (범프→펌프 40곳 등)", "#59"),
         ("5", "제목 구조 H1~H6", "제N장·제N절·1.·가.·(1)·(가) 번호 체계 + 오탐 거르기", "제목 132개, 조각마다 장>절>항 위치 경로", "#61"),
         ("6", "자동 품질점검", "8가지 점검으로 의심 쪽만 사람이 확인", "확인할 쪽 106 → 26", "#57"),
         ("7", "틀린 답변 고치기 1차", "하이브리드 검색 + 프롬프트 v6(거절·단위) + 그림 뒤처리 코드 + 약어 확장", "128문항 105 → 115 · 그림 10 → 17/19", "#62")]
steps = "".join(f"<tr><td class='sn'>{s}</td><td><b>{esc(t)}</b><div class='sm'>{esc(m)}</div></td><td class='se'>{esc(e)}</td><td>{esc(r)}</td></tr>" for s, t, m, e, r in STEPS)

rows = [("본문 OCR", "PP-OCRv5 (kordoc 내장)", "kordoc OCR 글줄 + 오독 교정 사전 10종"), ("제목", "글자 크기 추정 → 64개 표시 중 5개만 진짜(그림 라벨이 제목으로)", "원본 번호 체계로 H1~H6 132개"),
        ("표", "HTML(병합 칸 유지) · '-' 칸 일부 빈칸", "Docling 영역 + 선 검출 격자 + RapidOCR 칸 글자 + '-' 복원 → Markdown 표"),
        ("그림", "그림 속 글자를 본문·표처럼 흩어 출력, 이미지 없음", "그림 영역을 잘라 이미지 저장 + 캡션 + 그림 안 글자를 한 조각으로"),
        ("쪽 표시", "쪽 끝 주석", "쪽 표시 + 조각마다 [문서 N쪽] [위치: 장>절>항]"), ("검증", "없음", "자동 품질점검 8종 + jiwer·TEDS·Kiwi"), ("오프라인", "첫 실행 때 모델 다운로드 후 오프라인", "전 구성요소 오프라인 확인(전체 한 번에 실행은 남음)")]
mtab = "".join(f"<tr><td><b>{esc(a)}</b></td><td>{esc(b)}</td><td>{esc(c)}</td></tr>" for a, b, c in rows)

qa = B.qa_table({"qa": {"kordoc만 (K1, v2)": f"{D}/qa_graded_gemma3n_e4b_K1v2.json", "우리 방식 (H1, v2)": f"{D}/qa_graded_gemma3n_e4b_H1v2.json"}})
figs = "".join(f"<figure><img src='{b64(p, 1450)}' onclick='zoom(this)'><figcaption>{n}쪽 — {esc(note)}</figcaption></figure>" for n, note, p in shots)
CSS = """<style>.kc{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;min-width:220px;flex:1}.kn{font-size:14px;color:var(--sub)}
.kv{font-size:28px;font-weight:bold;margin:4px 0}.kb{color:#999}.ka{margin:0 8px;color:#999}.ko.up{color:#1b7a3d}.ko.dn{color:#c00}.kr{font-size:12px;color:var(--sub)}
.kgrid{display:flex;flex-wrap:wrap;gap:10px}.steptbl td{vertical-align:top}.sn{font-weight:bold;font-size:20px;color:var(--navy);text-align:center}.sm{font-size:13px;color:var(--sub)}.se{color:#1b7a3d;font-weight:bold}
.cmpfig figure{margin:10px 0;max-width:none}.cmpfig figure img{max-height:none;width:100%}</style>"""
sec = f"""{CSS}<h2 id="vs">kordoc만 vs 우리 방식 — 최종 비교</h2>
<div class="box"><b>비교 대상</b> 같은 스캔 PDF(원자력계통기초 I, 106쪽)를
<span style="color:#d9822b;font-weight:bold">kordoc만 돌린 결과</span>(<code>한수원_원자력계통기초Ⅰ(표준형)1.md</code>)와
<span style="color:#2b6cd9;font-weight:bold">우리 방식</span>(<code>원자력계통기초I_파싱결과.md</code>)으로 비교합니다. 답변 점수는 같은 질문·같은 LLM(gemma3n:e4b)·같은 프롬프트(v2)로 잰 값입니다.</div>
<h3>한눈에 보기 (kordoc만 → 우리 방식)</h3><div class="kgrid">{cards}</div>
<p class="small">초록 = 좋아짐, 빨강 = 나빠짐. 답변 점수는 같은 설정으로 다시 돌려도 1~3문항 흔들리므로 그 이하 차이는 같다고 봅니다.</p>
<h3>어떤 방법론을 더해서 무엇이 달라졌나 (순서대로)</h3><table class="steptbl"><tr><th>단계</th><th>적용한 방법</th><th>달라진 결과</th><th>근거</th></tr>{steps}</table>
<h3>두 방식의 처리 방법</h3><table><tr><th>항목</th><th style="background:#d9822b">kordoc만</th><th style="background:#2b6cd9">우리 방식</th></tr>{mtab}</table>
<h3>같은 쪽 비교 (원본 | kordoc .md | 우리 .md 를 화면에 띄운 모습)</h3><div class="cmpfig">{figs}</div>
<h3>질문별 답변 비교</h3><div class="box" style="padding:0">{qa}</div>"""
open(f"{SEC}/10_kordoc_vs_ours.html", "w", encoding="utf-8").write(sec)
print("section saved", len(sec) // 1024, "KB", "misreads", k_mis, o_mis)
