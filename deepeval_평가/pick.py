"""Pick 20 questions (fixed seed) and print the gold-page text around each evidence phrase."""
import json, random, re

D = r"C:\lyn\dify-lab\data"
load = lambda p: json.load(open(D + "\\" + p, encoding="utf-8"))
basic = [q for q in load(r"hansu\questions.json") + load(r"hansu\questions_extra.json") if q.get("type") == "body" and q.get("page")]
hold = [q for q in load(r"hansu\holdout\questions_holdout_v2.json") if q.get("page")]
rng = random.Random(20)
picked = [dict(q, group="tuned") for q in rng.sample(basic, 10)] + [dict(q, group="holdout") for q in rng.sample(hold, 10)]
json.dump(picked, open("picked.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

chunks = [json.loads(l) for l in open(D + r"\library\chunks.jsonl", encoding="utf-8")]
page_of = lambda c: c.get("page") or int((re.search(r"\[문서 (\d+)쪽\]", c["content"]) or [0, 0])[1])
norm = lambda s: re.sub(r"\s+", "", s)
for i, q in enumerate(picked, 1):
    text = "\n".join(c["content"] for c in chunks if page_of(c) == q["page"])
    flat = norm(text)
    pos = [k for k, ch in enumerate(text) if not ch.isspace()]
    at = flat.find(norm(q["evidence"])[:25])
    seg = text[pos[max(at - 150, 0)]: pos[min(at + 250, len(pos) - 1)]] if at >= 0 else text[:600]
    print(f"\n### {i} [{q['group']} {q['id']} p{q['page']}] {q['question']}\nevidence={q['evidence']} found={at >= 0}\n{seg}")
