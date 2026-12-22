"""Stats + side-by-side viewer for the Hansu OCR step: scan image | binarized OCR | raw OCR.
Usage: python -X utf8 scripts/build_hansu_viewer.py   -> viewer/hansu_ocr.html, viewer/hansu_img/pNNN.jpg, data/hansu/ocr_stats.json"""
import html, json, os, re, statistics
import fitz

PDF = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"
D = r"C:\lyn\dify-lab"
pages = [int(x) for x in open(f"{D}/data/hansu/pages30.txt").read().split()[0].split(",")]
os.makedirs(f"{D}/viewer/hansu_img", exist_ok=True)
doc = fitz.open(PDF)
OK = re.compile(r"[가-힣A-Za-z0-9\s.,()\[\]\-·:;/%+=~'\"<>ㆍ]")


def load(kind, n):
    return open(f"{D}/data/hansu/ocr30_{kind}/p{n:03d}.txt", encoding="utf-8").read()


def clean_ratio(t):  # share of characters that look like normal Korean/English text (low = garbled)
    return sum(1 for c in t if OK.match(c)) / max(1, len(t))


stats, cards = {}, []
for n in pages:
    img = f"{D}/viewer/hansu_img/p{n:03d}.jpg"
    if not os.path.exists(img): doc[n - 1].get_pixmap(dpi=80).save(img)
    b, r = load("bin", n), load("raw", n)
    tb = json.load(open(f"{D}/data/hansu/ocr30_bin/_timing.json"))[str(n)]["sec"]
    tr = json.load(open(f"{D}/data/hansu/ocr30_raw/_timing.json"))[str(n)]["sec"]
    stats[n] = {"bin_chars": len(b), "raw_chars": len(r), "bin_lines": b.count("\n") + 1, "raw_lines": r.count("\n") + 1,
                "bin_clean": round(clean_ratio(b), 3), "raw_clean": round(clean_ratio(r), 3), "bin_s": tb, "raw_s": tr}
    s = stats[n]
    cards.append(f'<section id="p{n}"><h3>p.{n} <span class="m">이진화 {s["bin_chars"]}자·{s["bin_s"]}초·정상문자 {s["bin_clean"]:.0%} / 원본 {s["raw_chars"]}자·{s["raw_s"]}초·정상문자 {s["raw_clean"]:.0%}</span></h3>'
                 f'<div class="row"><div><img loading="lazy" src="hansu_img/p{n:03d}.jpg"></div>'
                 f'<div><div class="t">이진화 방식</div><pre>{html.escape(b)}</pre></div><div><div class="t">원본 방식</div><pre>{html.escape(r)}</pre></div></div></section>')
json.dump(stats, open(f"{D}/data/hansu/ocr_stats.json", "w"), indent=1)

nav = " ".join(f'<a href="#p{n}">{n}</a>' for n in pages)
open(f"{D}/viewer/hansu_ocr.html", "w", encoding="utf-8").write(f'''<!doctype html><meta charset="utf-8"><title>스캔 PDF OCR 비교</title>
<style>body{{font-family:system-ui,"Malgun Gothic",sans-serif;margin:0;padding:12px;background:#f5f6f8;color:#222}}nav{{position:sticky;top:0;background:#fff;border:1px solid #ddd;padding:6px 10px;margin-bottom:10px;font-size:13px}}nav a{{margin-right:6px}}
section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:8px 12px;margin:12px 0}}h3{{margin:2px 0 8px}}.m{{font-size:12px;color:#777;font-weight:400}}.row{{display:flex;gap:10px;align-items:flex-start}}.row>div{{flex:1;min-width:0}}
img{{width:100%;border:1px solid #ccc}}pre{{white-space:pre-wrap;font-size:13px;line-height:1.5;margin:0;background:#fafafa;border:1px solid #e3e3e3;padding:6px}}.t{{font-weight:600;font-size:12px;color:#245;margin-bottom:4px}}</style>
<h2>스캔 PDF OCR 결과 ({len(pages)}쪽) — 스캔 이미지 | 이진화 방식 | 원본 방식</h2>
<p>RapidOCR(PP-OCRv5 한국어), 200dpi. "정상문자"는 한글·영문·숫자·기본 부호의 비율로, 깨진 글자가 많으면 낮아지는 대략적 지표일 뿐 정확도(CER)가 아닙니다. 문서 내용이 들어 있어 로컬에만 있습니다.</p><nav>{nav}</nav>{"".join(cards)}''')

for k in ("bin", "raw"):
    print(k, "time/page mean", round(statistics.mean(v[f"{k}_s"] for v in stats.values()), 1),
          "chars mean", round(statistics.mean(v[f"{k}_chars"] for v in stats.values())),
          "clean mean", round(statistics.mean(v[f"{k}_clean"] for v in stats.values()), 4))
dif = sorted(stats.items(), key=lambda kv: -abs(kv[1]["bin_chars"] - kv[1]["raw_chars"]))[:6]
print("largest char diffs:", [(n, v["bin_chars"], v["raw_chars"]) for n, v in dif])
print("pages bin cleaner:", sum(v["bin_clean"] > v["raw_clean"] for v in stats.values()), "raw cleaner:", sum(v["bin_clean"] < v["raw_clean"] for v in stats.values()))
