"""HTML viewer for parse_qc.json: validation (our-OCR-only check vs reference) + suspect pages of the final hybrid output + random sample.
Output: <vault>/2026-11-27 파싱 품질 자동점검/파싱품질점검.html (+ img/)"""
import html, json, os, random, sqlite3, sys
import fitz
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))

OUT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-27 파싱 품질 자동점검"; IMG = os.path.join(OUT, "img"); os.makedirs(IMG, exist_ok=True)
D = r"C:\lyn\dify-lab\data\hansu"
doc = fitz.open(r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf")
P = json.load(open(f"{D}/parse_qc.json", encoding="utf-8"))["pages"]
esc = html.escape; DPI = 110; S = DPI / 72

db = sqlite3.connect(r"C:\lyn\dify-lab\data\cache\pipeline.sqlite")
ours = {pg: json.loads(r)["lines"] for pg, r in db.execute("select p.page, c.result from page_cache c join doc_pages p on p.page_hash=c.page_hash "
                                                          "where p.doc_id=1 and c.version='rapidocr-ppocrv5-ko-mobile|gray|dpi200|v1'")}


def page_img(n, name, boxes_green=(), boxes_red=(), crop=None):
    pix = doc[n - 1].get_pixmap(dpi=DPI); im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    dr = ImageDraw.Draw(im, "RGBA")
    for x0, y0, x1, y1 in boxes_green: dr.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], outline=(30, 150, 70, 255), width=1)
    for x0, y0, x1, y1 in boxes_red: dr.rectangle([x0 * S - 3, y0 * S - 3, x1 * S + 3, y1 * S + 3], outline=(220, 30, 30, 255), fill=(255, 0, 0, 40), width=3)
    if crop: im = im.crop([int(c * S) for c in crop])
    im.save(os.path.join(IMG, name)); return f"img/{name}"


def ours_boxes(n):
    return [(min(x for x, _ in L["box"]), min(y for _, y in L["box"]), max(x for x, _ in L["box"]), max(y for _, y in L["box"])) for L in ours.get(n, [])]


# ---------- validation numbers ----------
def stats(th):
    pos = [p for p in P if p["ref_ours_missed"] >= th]; flag = [p for p in P if p["ours"]["uncovered"]]
    tp = [p for p in pos if p["ours"]["uncovered"]]
    return len(pos), len(flag), len(tp), len(tp) / len(pos), sum(1 for p in flag if p["ref_ours_missed"] >= th) / len(flag)


v1, v3 = stats(1), stats(3)
val_rows = "".join(f'<tr><td>{n}쪽</td><td class="num">{p["ref_ours_missed"]}</td><td class="num">{len(p["ours"]["uncovered"])}</td><td>{"✅" if p["ours"]["uncovered"] else "❌ 못 잡음"}</td></tr>'
                   for n, p in sorted(((p["page"], p) for p in P if p["ref_ours_missed"] or p["ours"]["uncovered"]), key=lambda x: -x[1]["ref_ours_missed"])[:15])
miss_nf = [(p["page"], p["ref_ours_missed"]) for p in P if p["ref_ours_missed"] and not p["ours"]["uncovered"]]
fp = [(p["page"], len(p["ours"]["uncovered"])) for p in P if p["ours"]["uncovered"] and not p["ref_ours_missed"]]
val_imgs = ""
for n in (25, 23):
    src = page_img(n, f"val_ours_p{n:03d}.png", ours_boxes(n), P[n - 1]["ours"]["uncovered"])
    val_imgs += f'<figure><a href="{src}" target="_blank"><img src="{src}"></a><figcaption>{n}쪽 — 초록 = 우리 OCR이 읽은 줄, <b style="color:#c00">빨강 = 글자는 있는데 읽은 줄이 없는 곳</b> ({len(P[n-1]["ours"]["uncovered"])}곳)</figcaption></figure>'
srcH = page_img(25, "val_hyb_p025.png", [tuple(x) for x in []], P[24]["hyb"]["uncovered"])

# ---------- suspects in final hybrid ----------
LAB = {"uncovered": ("읽지 못한 글줄", "스캔에 글자가 있는데 OCR 줄 상자가 없는 곳"), "lowconf": ("OCR 확신 낮음", "본문 줄의 OCR 신뢰도 0.80 미만"),
       "disagree": ("두 OCR 판독 다름", "kordoc과 우리 OCR이 같은 줄을 다르게 읽음(60~90% 일치) — 둘 중 하나는 틀림"),
       "odd": ("이상 글자", "한글 단어 사이에 영문 소문자 하나가 끼는 등"), "table": ("표 점검", "머리글 반복·칸 수 불일치·빈 칸·이상 글자·합계 불일치"),
       "caption": ("캡션 번호", "그림·표 번호가 건너뛰거나 같은 번호가 두 번 나옴"), "nocap": ("캡션 없는 그림", "그림 조각에 [그림 N-M] 캡션이 붙지 않음"),
       "pageno": ("쪽 번호", "인쇄된 쪽 번호가 순서대로 이어지지 않음")}
sus = [p for p in P if any(p["hyb"].get(k) for k in LAB)]
sum_rows = "".join(f'<tr><td><b>{a}</b><div class="small">{b}</div></td><td class="num">{sum(1 for p in P if p["hyb"].get(k))}</td>'
                   f'<td>{", ".join("<a href=#s%d>%d</a>" % (p["page"], p["page"]) for p in P if p["hyb"].get(k)) or "-"}</td></tr>' for k, (a, b) in LAB.items())
JUDGE = {9: "실제 오류: 'H2O'를 'H2이'로 읽음 (우리 OCR은 맞게 읽음)", 10: "실제 오류: 숫자 0을 영문 O로 읽음('O°C')", 12: "실제 오류: 'MWth'를 'MIWth'로 읽음",
         46: "원본 인쇄 오류: 원본에 [그림 1-4]로 인쇄됨(2장 그림이므로 2-4가 맞음). 파싱 오류 아님 — 처음에 OCR 오독으로 판정했다가 원본 확인 후 정정", 47: "46쪽 원본 번호 오타 때문(위 참고)",
         75: "실제 문제: 그림 캡션([그림2-21], [그림2-22])이 그림 안 글자로 섞여 캡션이 붙지 않음 → 76쪽 '2-21~22 없음'의 원인",
         76: "75쪽 캡션 누락 때문(위 참고)", 102: "실제 문제: kordoc은 캡션 '[그림2-41]부분강 제어봉 집합체 구조'를 읽었는데(신뢰도 0.96), 조합할 때 그림 영역 글줄을 빼면서 캡션까지 사라짐 → 조합 코드 수정 필요. 103쪽 '2-41 없음'의 원인", 103: "102쪽 캡션 누락 때문(위 참고)",
         80: "실제 오류: '펠렛'을 '펠켓'으로 읽음", 106: "실제 오류: '삽입'을 '삼입'으로 읽음",
         93: "실제 문제: 머리글 '형태'에 'a'가 끼고 '수 량'이 두 칸(병합 칸). 합계 불일치는 둘째 칸이 묶음 소계(44)라서 생긴 것 — 표 구조 문제로 사람이 확인 필요",
         97: "병합 칸이 많은 복잡한 표 — 사람 확인 필요", 35: "목차 쪽(점선·쪽 번호) — 오류 아님", 1: "표지 그림 — 오류 아님", 3: "앞부분 그림 — 확인 불필요", 4: "앞부분 그림 — 확인 불필요"}
cards = []
for p in sus:
    n = p["page"]; items = "".join(f'<li><b>{LAB[k][0]}</b>: {esc(" / ".join(map(str, v))[:300])}</li>' for k, v in p["hyb"].items() if v and k in LAB)
    j = JUDGE.get(n, "")
    cards.append(f'<div class="card" id="s{n}"><div class="ct">{n}쪽</div><ul>{items}</ul>' + (f'<div class="judge">사람 판정: {esc(j)}</div>' if j else "") + "</div>")
real = [n for n, j in JUDGE.items() if j.startswith("실제") and any(P[n - 1]["hyb"].get(k) for k in LAB)]

shots = ""
for n, crop, cap in [(46, None, "46쪽 — 원본 자체에 [그림 1-4]로 인쇄돼 있음(2-4가 맞음). 번호 점검이 원본 오타를 찾은 경우"), (102, None, "102쪽 — 수정 전에는 [그림 2-41] 캡션이 사라졌던 쪽. 캡션 수정 후 해결"), (93, None, "93쪽 — 표 점검에 걸림(머리글 '형a 태', 병합 칸)")]:
    src = page_img(n, f"sus_p{n:03d}.png")
    shots += f'<figure><a href="{src}" target="_blank"><img src="{src}"></a><figcaption>{cap}</figcaption></figure>'

# ---------- random sample of unflagged pages ----------
random.seed(7); clean = [p["page"] for p in P if p not in sus and p["page"] > 8]
sample = sorted(random.sample(clean, 5))
samp = ""
for n in sample:
    src = page_img(n, f"sample_p{n:03d}.png"); body = open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read().split("\n", 1)[1]
    samp += (f'<div class="pair"><a href="{src}" target="_blank"><img src="{src}"></a><div class="txt"><b>{n}쪽 파싱 결과</b>'
             f'<pre>{esc(body[:2500])}</pre><label><input type="checkbox"> 원본과 맞음</label></div></div>')

CSS = """:root{--fs:17px}body{font-family:'Malgun Gothic',sans-serif;margin:0;background:#eef1f6;color:#111;font-size:var(--fs);line-height:1.6}
header{position:sticky;top:0;z-index:9;background:#1f3864;color:#fff;padding:8px 16px}header h1{margin:0;font-size:22px}header a{color:#ffe;margin-right:14px;font-size:15px}
.ctl{font-size:14px}.wrap{max-width:1500px;margin:auto;padding:10px 16px}h2{color:#1f3864;border-bottom:3px solid #1f3864;padding-bottom:4px;margin-top:30px}
.note{background:#fff8e1;border:1px solid #f0d98c;padding:10px 14px;margin:10px 0}.big{font-size:calc(var(--fs) + 6px);font-weight:bold;color:#1f3864}
table{border-collapse:collapse;background:#fff}th{background:#1f3864;color:#fff;padding:6px 10px}td{border:1px solid #ccc;padding:5px 10px;vertical-align:top}td.num{text-align:right}
.small{font-size:13px;color:#555}.kpi{display:flex;gap:12px;flex-wrap:wrap}.kpi div{background:#fff;border:1px solid #bbb;border-radius:8px;padding:10px 18px;min-width:190px}
.kpi b{display:block;font-size:30px;color:#1f3864}figure{display:inline-block;margin:8px;vertical-align:top;background:#fff;border:1px solid #bbb;padding:6px;max-width:640px}figure img{width:100%}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:10px}.card{background:#fff;border:1px solid #bbb;border-left:6px solid #e0a000;padding:6px 12px}
.ct{font-weight:bold;font-size:calc(var(--fs) + 2px)}.card ul{margin:4px 0;padding-left:20px}.judge{background:#eaf7ee;padding:3px 8px;border-radius:4px}
.pair{display:flex;gap:12px;background:#fff;border:1px solid #bbb;margin:10px 0;padding:8px}.pair img{width:520px}.txt{flex:1;min-width:0}pre{white-space:pre-wrap;font-family:inherit;font-size:calc(var(--fs) - 2px)}
.flow{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.flow div{background:#fff;border:2px solid #1f3864;border-radius:8px;padding:8px 12px}.flow span{font-size:24px;color:#1f3864}"""
page = f"""<!doctype html><html lang="ko"><meta charset="utf-8"><title>파싱 품질 자동점검</title><style>{CSS}</style><body>
<header><h1>파싱 품질 자동점검 — 원자력계통기초 I (스캔 106쪽)</h1><a href="#how">방법</a><a href="#val">검증</a><a href="#sus">의심 쪽</a><a href="#sample">무작위 확인</a>
<span class="ctl">글자 크기 <button onclick="fs(-2)">작게</button><button onclick="fs(2)">크게</button></span></header><div class="wrap">
<div class="note"><span class="big">한 줄 결론</span><br>정답 없이도 쪽마다 자동 점검을 돌려 <b>사람이 볼 쪽을 106쪽 → {len(sus)}쪽으로 줄였고</b>, 그중 <b>{len(real)}쪽에서 실제 오류</b>(글자 오독, 그림 캡션 누락, 표 구조 문제)를 찾았습니다.
이 점검 방법은 '우리 OCR이 줄을 빠뜨린 쪽'을 <b>정답 없이 {v1[3]*100:.0f}%</b> 찾아냈습니다(아래 검증).</div>

<h2 id="how">1. 어떻게 점검하나 — 정답 없이 쪽마다 신호를 계산</h2>
<div class="flow"><div>스캔 쪽 이미지</div><span>→</span><div>OCR 결과(줄 상자·신뢰도)<br>파싱 결과(본문·표·그림)</div><span>→</span><div>8가지 자동 점검</div><span>→</span><div>의심 쪽 목록</div><span>→</span><div>사람은 의심 쪽 + 무작위 몇 쪽만 확인</div></div>
<table style="margin-top:10px"><tr><th>점검</th><th>걸린 쪽 수</th><th>쪽</th></tr>{sum_rows}</table>
<p class="small">모두 이미 가진 데이터로 계산합니다(새 설치 없음, 인터넷 없음). 106쪽 처리에 약 1분.</p>

<h2 id="val">2. 이 점검을 믿을 수 있나 — 이미 아는 문제로 시험</h2>
<div class="note">우리 OCR은 본문 줄을 놓치는 문제가 있었습니다(kordoc과 비교해 찾음). <b>kordoc 없이</b> '스캔에 글자가 있는데 OCR 줄 상자가 없는 곳'만 찾는 점검으로 같은 쪽들을 찾아내는지 봤습니다.</div>
<div class="kpi"><div>놓친 줄이 있는 쪽<b>{v1[0]}쪽</b></div><div>점검이 찾은 쪽<b>{v1[2]}쪽 ({v1[3]*100:.0f}%)</b></div><div>점검이 걸었는데 문제 없던 쪽<b>{len(fp)}쪽</b></div><div>3줄 이상 놓친 쪽 찾은 비율<b>{v3[3]*100:.0f}%</b></div></div>
<p>못 찾은 쪽: {", ".join(f"{a}쪽({b}줄)" for a, b in miss_nf) or "없음"} · 잘못 건 쪽: {", ".join(f"{a}쪽" for a, _ in fp) or "없음"}</p>
{val_imgs}
<p>같은 점검을 최종 결과(본문 kordoc)에 돌리면 <b>읽지 못한 글줄이 106쪽 모두 0곳</b>입니다. 본문을 kordoc으로 바꾼 이유가 이 점검으로도 확인됩니다.</p>
<table><tr><th>쪽</th><th>기준: 우리가 놓친 줄</th><th>점검: 빨간 상자 수</th><th>찾았나</th></tr>{val_rows}</table>

<h2 id="sus">3. 최종 결과(조합 방식)에서 걸린 쪽 — {len(sus)}쪽</h2>
<div class="note"><b>11-27 갱신</b> 조합 코드의 캡션 수정 후 다시 점검한 결과입니다. 수정 전 의심 31쪽 → 27쪽(75·76·102·103쪽 해소). 수정 전 결과와 수정 내용은 '캡션 수정' 기록을 보세요.</div><div class="note">아래 '사람 판정'은 제가 원본과 대조해 적은 것입니다. 번호가 건너뛴 쪽(47·76·103)은 앞쪽의 오독·캡션 누락이 원인이라, 점검끼리 서로 뒷받침합니다.</div>
{shots}
<div class="cards">{''.join(cards)}</div>

<h2 id="sample">4. 무작위 확인 — 점검에 안 걸린 쪽 5개</h2>
<div class="note">점검이 놓치는 오류가 있는지 보려고, 걸리지 않은 쪽 중 5쪽을 무작위로 골랐습니다. 원본과 파싱 결과를 나란히 보고 체크하세요.
여기서 오류가 자주 나오면 점검 규칙을 늘려야 합니다.</div>{samp}
<h2>5. 한계</h2><ul><li>두 OCR이 <b>똑같이 틀린</b> 글자는 '판독 다름'에 걸리지 않습니다.</li><li>표는 구조 규칙만 봅니다. 숫자 하나가 틀린 것은 합계 점검이 있는 표에서만 잡힙니다.</li>
<li>그림 안 글자는 점검하지 않습니다.</li><li>다음 단계: 2·3권에 같은 점검을 돌리고, 걸린 쪽만 사람이 확인.</li></ul>
</div><script>function fs(d){{const r=document.documentElement;let v=parseInt(getComputedStyle(r).getPropertyValue('--fs'))+d;r.style.setProperty('--fs',Math.max(12,Math.min(28,v))+'px')}}</script></body></html>"""
open(os.path.join(OUT, "파싱품질점검.html"), "w", encoding="utf-8").write(page)
print("suspects", len(sus), "real", real, "sample", sample, "val", v1, v3, "miss", miss_nf, "fp", fp)
