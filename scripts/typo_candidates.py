"""OCR 오독 후보 (1권 1부 때와 같은 방식): Kiwi 오타 교정이 고치려는 낱말을 모아 많이 나온 순으로 보인다 (예: 범프 -> 펌프).
이미 교재 오탈자 사전(모든 파일 공용)에 있는 것은 뺀다. 사람(또는 Claude)이 원본 스캔과 대조해 OCR 오독만 그 파일의 ocr_fix_dict.json에 넣는다.
원본 자체의 표기(패쇄, 경납용기 …)는 넣지 않는다. PC 안에서만 실행.
Usage: BOOK=b21 python -X utf8 scripts/typo_candidates.py"""
import collections, glob, json, re
from kiwipiepy import Kiwi
from book_cfg import D

FIX = {}
for p in [r"C:\lyn\dify-lab\data\hansu\ocr_fix_dict.json"] + glob.glob(r"C:\lyn\dify-lab\data\books\*\ocr_fix_dict.json"):
    FIX.update({k: v for k, v in json.load(open(p, encoding="utf-8")).items() if not k.startswith("_")})
kiwi = Kiwi(); skip = ("[문서", "|", "!", "[표 구조화]")
res, where = collections.Counter(), collections.defaultdict(set)
for n in range(1, len(glob.glob(f"{D}/hybrid_kordoc/p*.txt")) + 1):
    for L in open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read().split("\n")[1:]:
        if not L.strip() or L.startswith(skip): continue
        for t in kiwi.tokenize(L, typos="basic_with_continual_and_lengthening"):
            if t.typo_cost > 0 and re.search(r"[가-힣]", t.form):
                raw = L[t.start:t.start + t.len]
                if raw != t.form and re.search(r"[가-힣]", raw) and not any(k in raw for k in FIX): res[(raw, t.form)] += 1; where[(raw, t.form)].add(n)
print("후보", len(res), "건, 모두", sum(res.values()), "번")
for (r, f), c in res.most_common(50): print(f"{c:3d}  {r} -> {f}   쪽 {sorted(where[(r, f)])[:6]}")
