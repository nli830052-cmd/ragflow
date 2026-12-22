"""의심 표 자동 표시: 자동으로 읽은 표(hybrid3b/pNNN_table_lines3.md) 중 사람이 원본과 대조해야 할 표와 그 이유를 고른다.
규칙은 1권 2부 표 19개를 사람이 고친 결과(table_overrides)에서 나온 실수 유형이다.
  제목 반복   : 표 제목이 한 행의 모든 칸에 반복 ('| 재순환 동작신호(RAS) | 재순환 동작신호(RAS) | …')
  칸 중복     : 한 행에서 이웃 칸이 같은 글자 ('| 수량 | 수량 | (/) |') — 칸 나누기 실패
  뭉친 행     : 한 칸에 수치가 4개 이상 (99쪽: 6개 항목이 한 줄로 뭉침)
  깨진 글자   : 표에 나올 수 없는 기호 ('ac}$', '∠', 'Λ', '\\')
  단위 깨짐   : 'cmH20'(0과 O), '3, 850'(숫자 사이 띄어쓰기), '×1031'(지수 10³), 'ft 2'
  글자 띄움   : '설 정 치', '규 격' 같은 한 글자씩 띄운 머리글 (가벼움)
  칸 수 다름  : 행마다 칸 수가 다름
사람이 이미 검수한 표(table_overrides/pNNN.md)는 '검수됨'으로 표시한다.
Usage: BOOK=b21 python -X utf8 scripts/table_suspects.py   -> <책>/table_suspects.json, 화면 출력"""
import json, os, re, sys
from book_cfg import D

HEAVY = {"제목 반복": 3, "칸 중복": 3, "뭉친 행": 3, "깨진 글자": 2, "단위 깨짐": 2, "칸 수 다름": 2, "글자 띄움": 1, "단위 표기": 1}
NUM = re.compile(r"\d[\d,.]*")


def rows(md):
    return [[c.strip() for c in l.strip().strip("|").split("|")] for l in md.split("\n") if l.startswith("|") and not re.match(r"^\|[\s\-:|]+\|$", l.strip())]


def dup_cells(r):
    """neighbouring cells with the same text that are not a merged cell of the original.
    A merged cell repeats to the end of the row ('| 회전익 뿌리형태 | 모두 Dove Tail 형태 | …(7번)'), and equal numbers are real values ('110 | 110');
    a label copied into the next cell ('| 수량 | 수량 | (/) |') or a repeat in the middle of a row ('| 2/4 수동정지 | 2/4 수동정지 | N/A |') is a split error."""
    runs, i = [], 0
    while i < len(r):
        j = i
        while j + 1 < len(r) and r[j + 1] == r[i]: j += 1
        runs.append((i, j)); i = j + 1
    bad = [(a, b) for a, b in runs if b > a and r[a] and not re.fullmatch(r"[\d.,/()\s%±~-]+", r[a])]
    if not bad: return False
    if any(a == 0 for a, b in bad): return True
    tail = [(a, b) for a, b in runs if a >= bad[0][0]]               # from the first repeat to the row end everything is merged blocks
    return not all(b > a for a, b in tail)


def check(md):
    R = rows(md); why = {}
    def add(k, ex):
        why.setdefault(k, [])
        if len(why[k]) < 2: why[k].append(ex[:60])
    for r in R:
        cells = [c for c in r if c]
        if len(r) >= 3 and len(cells) == len(r) and len(set(cells)) == 1: add("제목 반복", r[0])
        elif dup_cells(r): add("칸 중복", " | ".join(r))
        for c in r:
            if len(NUM.findall(c)) >= 6 or (len(NUM.findall(c)) >= 4 and len(re.findall(r"\(", c)) >= 3): add("뭉친 행", c)
            if re.search(r"[{}$\\∠Λ⊥¬]|[a-z]{1,2}\}|^[^\w(<\[]*$(?<!^)", c) or re.search(r"(?<![A-Za-z])zi$", c): add("깨진 글자", c)
            if re.search(r"H20\b|\d,\s+\d{3}|×\s?10\d{2,}|\bft\s2\b|\d\s?[l1]/min", c): add("단위 깨짐", c)
            if re.fullmatch(r"(?:[가-힣]\s){1,4}[가-힣]", c): add("글자 띄움", c)
            if re.search(r"(?:cm|m|ft|in)[23](?![\d])|\bI[bB]s?\b|\d\s?1bs?\b", c): add("단위 표기", c)
    n = {len(r) for r in R}
    if len(n) > 1: add("칸 수 다름", str(sorted(n)))
    return why, len(R)


def main():
    src = f"{D}/hybrid3b"; out = []
    if not os.path.isdir(src): print("표 없음:", src); return
    for f in sorted(os.listdir(src)):
        m = re.match(r"p(\d{3})_table_lines3\.md$", f)
        if not m: continue
        n = int(m.group(1)); why, nr = check(open(f"{src}/{f}", encoding="utf-8").read())
        score = sum(HEAVY[k] for k in why)
        out.append({"page": n, "rows": nr, "score": score, "level": "확인 필요" if score >= 2 else ("가벼움" if score else "정상"),
                    "why": why, "reviewed": os.path.exists(f"{D}/table_overrides/p{n:03d}.md")})
    json.dump(out, open(f"{D}/table_suspects.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    need = [x for x in out if x["level"] == "확인 필요"]
    print(f"표 {len(out)}개 중 확인 필요 {len(need)}, 가벼움 {sum(x['level'] == '가벼움' for x in out)}, 정상 {sum(x['level'] == '정상' for x in out)}")
    for x in sorted(out, key=lambda x: -x["score"]):
        print(f"  p{x['page']:03d} {x['level']:5s} {x['score']} {'[검수됨]' if x['reviewed'] else ''} " + "; ".join(f"{k}: {v[0]}" for k, v in x["why"].items()))


if __name__ == "__main__":
    main()
