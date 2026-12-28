"""Review sheet for the golden question set: question | gold page image | evidence phrase. Local file (contains document content)."""
import base64, fitz, html, json, os
pdf = fitz.open("data/river.pdf")
qs = json.load(open("eval/golden_all.json", encoding="utf-8"))["questions"]
cards = []
for q in qs:
    img = base64.b64encode(pdf[q["gold_page"] - 1].get_pixmap(dpi=55).tobytes("png")).decode()
    new = q["id"].startswith("n")
    cards.append(f'''<section class="{'new' if new else 'old'}"><div class="meta"><b>{q["id"]}</b> · {html.escape(q["type"])} · 정답 {q["gold_page"]}쪽 {'· <span class=tag>신규</span>' if new else ''}</div>
<div class="q">{html.escape(q["q"])}</div><div class="ev">근거: {html.escape(q["evidence"][0])}</div>
<details><summary>정답 페이지 보기</summary><img src="data:image/png;base64,{img}"></details></section>''')
os.makedirs("viewer", exist_ok=True)
open("viewer/golden_review.html", "w", encoding="utf-8").write(f'''<!doctype html><meta charset="utf-8"><title>정답셋 검토</title>
<style>body{{font-family:system-ui,"Malgun Gothic",sans-serif;max-width:980px;margin:0 auto;padding:16px;background:#f5f6f8;color:#222}}
section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:10px 14px;margin:10px 0}}.meta{{color:#666;font-size:13px}}.q{{font-size:17px;margin:6px 0;font-weight:600}}
.ev{{font-size:13px;color:#555;word-break:break-all}}.tag{{background:#e6f0ff;color:#245;padding:1px 6px;border-radius:4px}}img{{max-width:100%;margin-top:8px}}summary{{cursor:pointer;color:#245;margin-top:6px}}</style>
<h2>정답셋 검토 ({len(qs)}문항)</h2><p>질문이 자연스러운지, 정답 페이지에 실제로 답이 있는지 확인해 주세요. 문제가 있는 문항 번호를 알려 주시면 수정/삭제합니다.</p>{"".join(cards)}''')
print("viewer/golden_review.html", os.path.getsize("viewer/golden_review.html") // 1024, "KB", len(qs), "questions")
