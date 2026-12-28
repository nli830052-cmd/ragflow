"""From data/hansu/figures/_all_full.json: (1) figure-level chunks (jsonl), (2) numbering-gap check, (3) review viewer with figure crops."""
import html, json, os, re
import fitz
D = r"C:\lyn\dify-lab"
from book_cfg import PDF, BOOK, D as BD   # 책은 BOOK 환경변수 (scripts/book_cfg.py)
A = json.load(open(f"{BD}/figures/_all_full.json", encoding="utf-8"))
VW = "hansu" if BOOK == "b11" else BOOK   # 검토 뷰어 이름 (1권은 예전 이름)
doc = fitz.open(PDF)
os.makedirs(f"{D}/viewer/{VW}_fig", exist_ok=True)
chunks, cards, nums = [], [], {}
for n, figs in A.items():
    n = int(n)
    for f in figs:
        l, t, r, b = f["bbox_pt"]
        img = f"{D}/viewer/{VW}_fig/p{n}_{f['idx']}.png"
        if not os.path.exists(img): doc[n - 1].get_pixmap(dpi=70, clip=fitz.Rect(max(0, l - 5), t - 5, r + 5, min(842, b + 55))).save(img)
        seen, labs = set(), []
        for x in f["labels"]:
            x = re.sub(r"\s+", " ", x).strip()
            if len(x) >= 2 and x.lower() not in seen: seen.add(x.lower()); labs.append(x)
        cap = f["caption"]
        m = re.search(r"(\d+)\s*[-−–]\s*(\d+)", cap or "")
        if m: nums[(int(m.group(1)), int(m.group(2)))] = n
        text = (f"[문서 {n}쪽 그림] " + (cap or "(캡션 없음)") + (" | 그림 안 글자: " + ", ".join(labs[:40]) if labs else ""))
        chunks.append({"pdf_page": n, "figure_idx": f["idx"], "caption": cap, "labels": labs, "text": text})
        cards.append(f'<section><h3>p.{n} · 그림 {f["idx"] + 1} <span class="m">캡션 {"있음" if cap else "<b style=color:#c00>없음</b>"} · 그림 안 글자 {len(labs)}개</span></h3><div class="row"><div><img src="hansu_fig/p{n}_{f["idx"]}.png"></div>'
                     f'<div><div class="t">캡션</div><div class="cap">{html.escape(cap or "(읽지 못함)")}</div><div class="t">그림 안 글자(라벨)</div><div class="lab">{html.escape(" · ".join(labs[:60])) or "(없음)"}</div><div class="t">RAG에 넣을 묶음</div><pre>{html.escape(text)}</pre></div></div></section>')
with open(f"{BD}/figure_chunks.jsonl", "w", encoding="utf-8") as fo:
    for c in chunks: fo.write(json.dumps(c, ensure_ascii=False) + chr(10))
open(f"{D}/viewer/{VW}_figures.html", "w", encoding="utf-8").write(f'''<!doctype html><meta charset="utf-8"><title>그림 추출 결과</title>
<style>body{{font-family:system-ui,"Malgun Gothic",sans-serif;margin:0;padding:12px;background:#f5f6f8;color:#222}}section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:8px 12px;margin:10px 0}}.row{{display:flex;gap:12px;align-items:flex-start}}.row>div{{flex:1;min-width:0;font-size:13px}}img{{width:100%;border:1px solid #ccc}}.t{{font-weight:600;font-size:12px;color:#245;margin:6px 0 2px}}.cap{{font-size:15px;font-weight:600}}.lab{{color:#444}}pre{{white-space:pre-wrap;background:#fafafa;border:1px solid #e3e3e3;padding:6px;margin:0}}.m{{font-size:12px;color:#777;font-weight:400}}</style>
<h2>그림 추출 결과 ({len(chunks)}개 그림, {len(A)}쪽)</h2><p>그림 이미지 아래 캡션 구역까지 같이 잘라 보여 줍니다. 캡션이 맞는지, 잘리거나 번호가 틀린 곳이 없는지 봐 주세요. 문서 내용이 들어 있어 로컬에만 있습니다.</p>{"".join(cards)}''')
# numbering gap check: Korean-section figure numbers are sequential within a chapter
by = {}
for (a, b), p in nums.items(): by.setdefault(a, []).append((b, p))
for a, lst in sorted(by.items()):
    ks = sorted(x for x, _ in lst); gaps = [k for k in range(ks[0], ks[-1] + 1) if k not in ks]
    print(f"chapter {a}: read {ks[0]}..{ks[-1]} ({len(ks)} numbers), gaps {gaps}")
dup = [(k, [p for kk, p in nums.items() if False]) for k in []]
print("chunks", len(chunks), "no caption:", [(c["pdf_page"], c["figure_idx"]) for c in chunks if not c["caption"]])
print("pages order check (figure number vs page):", sorted(((p, k) for k, p in nums.items()))[:6], "...")
