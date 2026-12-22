"""쪽 종류 판별과 읽기 순서 복원 (OCR 글자 상자의 위치만 사용, 문서·형식 무관).
종류: blank(빈 쪽) / prose(문장) / table(표) / slide(슬라이드·짧은 글) / drawing(도면·그림, 흩어진 짧은 글자).
읽기 순서: 같은 높이의 상자를 한 줄로 묶고(행), 줄 안은 왼쪽에서 오른쪽, 표는 칸을 ' | '로 잇는다."""
import re, statistics

HAN = re.compile(r"[가-힣]"); DIG = re.compile(r"[0-9]")


def _box(b):
    xs = [p[0] for p in b]; ys = [p[1] for p in b]
    return min(xs), min(ys), max(xs), max(ys)


def rows_of(page):
    """상자들을 행으로 묶는다. 반환: [[(x0, y0, x1, y1, text), ...]] (위→아래, 행 안은 왼→오)"""
    items = [(*_box(b), t) for b, t in zip(page["boxes"], page["txts"]) if t.strip()]
    if not items: return []
    hs = sorted(i[3] - i[1] for i in items); med = hs[len(hs) // 2] or 1
    items.sort(key=lambda i: (i[1] + i[3]) / 2); rows = []
    for it in items:
        cy = (it[1] + it[3]) / 2
        if rows and abs(cy - rows[-1]["cy"]) <= 0.6 * med:
            rows[-1]["items"].append(it); rows[-1]["cy"] = sum((i[1] + i[3]) / 2 for i in rows[-1]["items"]) / len(rows[-1]["items"])
        else: rows.append({"cy": cy, "items": [it]})
    return [sorted(r["items"], key=lambda i: i[0]) for r in rows]


def features(page):
    rows = rows_of(page); txt = "".join(page["txts"]); n = len(page["txts"])
    if not rows: return {"boxes": 0, "chars": 0}
    cells = [len(r) for r in rows]; rowlen = [sum(len(i[4]) for i in r) for r in rows]
    W = page.get("w") or 1; H = page.get("h") or 1
    cover = sum((i[2] - i[0]) * (i[3] - i[1]) for r in rows for i in r) / (W * H)
    return {"boxes": n, "chars": len(txt), "rows": len(rows), "multi_row": sum(1 for c in cells if c >= 3) / len(rows), "avg_cells": sum(cells) / len(rows), "avg_rowlen": sum(rowlen) / len(rows),
            "han": len(HAN.findall(txt)) / max(1, len(txt)), "dig": len(DIG.findall(txt)) / max(1, len(txt)), "short": sum(1 for t in page["txts"] if len(t.strip()) <= 3) / n, "cover": cover}


def classify(page):
    f = features(page)
    if f["boxes"] < 3 or f["chars"] < 20: return "blank", f
    if f["rows"] >= 6 and f["multi_row"] >= 0.35: return "table", f
    if f["avg_rowlen"] >= 24 and f["avg_cells"] <= 2.0 and f["short"] < 0.3: return "prose", f
    if f["short"] >= 0.45 and f["dig"] >= 0.25 and f["avg_rowlen"] < 20: return "drawing", f
    return "slide", f


def reading_text(page, kind=None):
    """읽기 순서로 복원한 텍스트. 표: 행마다 칸을 ' | '로 잇는다. 그 외: 행마다 공백으로 잇는다."""
    kind = kind or classify(page)[0]; out = []
    for r in rows_of(page):
        out.append((" | " if kind in ("table", "drawing") and len(r) >= 2 else " ").join(i[4].strip() for i in r))
    return "\n".join(out)
