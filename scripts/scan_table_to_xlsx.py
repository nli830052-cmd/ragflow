"""스캔 PDF 표에서 분야·FBS·설계역무 세 열만 읽어 엑셀로 저장한다(로컬 RapidOCR PP-OCRv5 한국어 + OpenCV, 시스템 python).
Usage: python -X utf8 scripts/scan_table_to_xlsx.py <pdf> <out.xlsx> [debug_dir]
쪽마다: 분홍 X 표시 제거 → 기울기 보정 → 표 선 검출(세로선=열, 가로선=행) → 칸 단위로 글자 배치.
열 판정: 첫 칸=분야, 둘째 칸=FBS, 앞쪽 다섯 칸 중 가장 넓은 칸=설계역무(PBS 같은 좁은 칸은 건너뜀)."""
import sys, os, re, fitz, numpy as np, cv2
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font
PDF, OUT = sys.argv[1], sys.argv[2]; DBG = sys.argv[3] if len(sys.argv) > 3 else None
PROBE = os.environ.get("PROBE") == "1"                                           # 쪽마다 위쪽 3행만 읽어 어느 쪽인지 알아본다
ONLY = {int(x) for x in os.environ.get("PAGES", "").split(",") if x}               # 지정한 쪽만 처리(PDF 쪽 번호)
PROBE = os.environ.get("PROBE") == "1"                                           # 쪽마다 위쪽 3행만 읽어 어느 쪽인지 알아본다
ONLY = {int(x) for x in os.environ.get("PAGES", "").split(",") if x}               # 지정한 쪽만 처리(PDF 쪽 번호)
if DBG: os.makedirs(DBG, exist_ok=True)
eng = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE, "Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5})
doc = fitz.open(PDF); DPI = 300

def load(i):
    pm = doc[i].get_pixmap(dpi=DPI); im = np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.w, pm.n)[:, :, :3].copy()
    r, g, b = [im[:, :, k].astype(int) for k in range(3)]
    pink = (r > 190) & (r - g > 45) & (b - g > 10); im[pink] = 255                         # 분홍 X 표시 지움
    return im

def _tilt(g, ker, minlen, lim):
    bw = (g < 180).astype(np.uint8) * 255
    ln = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (ker, 1)))
    ls = cv2.HoughLinesP(ln, 1, np.pi / 1800, ker, minLineLength=minlen, maxLineGap=30); ang = []
    if ls is not None:
        for x1, y1, x2, y2 in np.array(ls).reshape(-1, 4):
            a = np.degrees(np.arctan2(y2 - y1, x2 - x1))
            if abs(a) < lim: ang.append(a)
    return float(np.median(ang)) if ang else 0.0

def deskew(im):
    tot = 0.0
    for ker, minlen, lim in ((50, 150, 20), (150, 300, 5)):                     # 크게 기운 쪽은 짧은 선으로 먼저 대략 맞추고 다시 정밀하게
        g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY); a = _tilt(g, ker, minlen, lim); h, w = im.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1.0)
        im = cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255)); tot += a
    return im, tot

def runs(prof, thr, gap):                                                           # 연속 구간의 중심 위치들
    idx = np.where(prof > thr)[0]; out = []
    if len(idx) == 0: return out
    s = p = idx[0]
    for v in idx[1:]:
        if v - p > gap: out.append((s + p) / 2); s = v
        p = v
    out.append((s + p) / 2); return out

rows_out = []; stats = []; TITLES = {}
for i in range(len(doc)):
    if ONLY and (i + 1) not in ONLY: continue
    im, ang = deskew(load(i)); g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY); H, W = g.shape
    bw = (g < 180).astype(np.uint8) * 255
    ys, xs = np.where(bw[int(H * 0.2):int(H * 0.8)] > 0); y0 = int(H * 0.2) + int(np.percentile(ys, 0.5)); y1 = int(H * 0.2) + int(np.percentile(ys, 99.7))
    x0 = int(np.percentile(xs, 0.3)); x1 = int(np.percentile(xs, 99.7)); tb = bw[y0:y1, x0:x1]; th, tw = tb.shape
    vl = cv2.morphologyEx(tb, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 60)))
    hl = cv2.morphologyEx(tb, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (60, 1)))
    vx = [x + x0 for x in runs((vl > 0).sum(axis=0), th * 0.25, 6)]; hy = [y + y0 for y in runs((hl[:, :int(tw * 0.5)] > 0).sum(axis=1), tw * 0.12, 4)]
    if os.environ.get("TITLES"):                                              # 표 위의 문서 제목만 읽는다(붙임 제목)
        txt = ""
        if len(hy) and hy[0] > 80:
            r_ = eng(im[max(int(hy[0]) - 280, 0):int(hy[0]) - 3, max(x0 - 40, 0):x1 + 40])
            if r_.txts: txt = " ".join(r_.txts)
        TITLES.setdefault("t", {})[i + 1] = txt; print("쪽", i + 1, "제목:", txt[:70], flush=True); continue
    if len(vx) < 3 or len(hy) < 3:
        print("쪽", i + 1, "표 선을 찾지 못함 — 건너뜀", flush=True); stats.append((i + 1, "실패")); continue
    cols = vx[:6]; widths = [cols[k + 1] - cols[k] for k in range(len(cols) - 1)]
    desc_k = int(np.argmax(widths[:5])) if widths else 2
    if desc_k == 1 and len(cols) > 2:                                          # 분야·FBS 사이 세로선을 놓친 쪽(물결·기울어진 스캔): 첫 칸을 분야 58% / FBS 42%로 나눔
        cols.insert(1, cols[0] + 0.58 * (cols[1] - cols[0])); desc_k = 2
    res = eng(im[y0:(int(hy[min(4, len(hy) - 1)]) + 5 if PROBE else y1), x0:int(cols[min(desc_k + 1, len(cols) - 1)] - x0 + x0) + 6][:, :]) if len(cols) > desc_k + 1 else None
    items = []
    if res is not None and res.boxes is not None:
        for b, t, s in zip(res.boxes, res.txts, res.scores):
            bx = np.array(b); items.append((bx[:, 0].mean() + x0, bx[:, 1].mean() + y0, t, float(s)))
    def cell(rk, ck):
        ya, yb = hy[rk], hy[rk + 1]; xa, xb = cols[ck], cols[ck + 1]
        got = sorted([it for it in items if ya - 4 <= it[1] < yb + 8 and xa <= it[0] < xb], key=lambda t: (t[1], t[0]))
        return " ".join(t[2] for t in got).strip(), (min([t[3] for t in got]) if got else 0.0)
    n = 0
    for rk in range(min(len(hy) - 1, 4) if PROBE else len(hy) - 1):
        if hy[rk + 1] - hy[rk] < 25: continue
        a, ca = cell(rk, 0); f, cf = cell(rk, 1); d, cd = cell(rk, desc_k); pb = cell(rk, 2)[0] if desc_k >= 3 else None      # PBS 칸이 있는 표만
        if desc_k >= 3 and not re.fullmatch(r"\d{3}", re.sub(r"\s", "", pb or "")):        # PBS 칸이 비었거나 숫자가 아니면 그 칸만 크게 키워 다시 읽는다(돌린 글자도 시도)
            ya_, yb_ = int(hy[rk]) + 3, int(hy[rk + 1]) - 3; xa_, xb_ = int(cols[2]) + 5, int(cols[3]) - 5
            if yb_ - ya_ > 12 and xb_ - xa_ > 12:
                cr = cv2.copyMakeBorder(cv2.resize(im[ya_:yb_, xa_:xb_], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC), 30, 30, 30, 30, cv2.BORDER_CONSTANT, value=(255, 255, 255))
                cands = []
                for img_ in (cr, cv2.rotate(cr, cv2.ROTATE_180)):
                    try:
                        rr_ = eng(img_, use_cls=False)
                        if rr_.txts: cands.append("".join(rr_.txts))
                    except Exception: pass
                good = [c_ for c_ in cands if re.fullmatch(r"\d{3}", re.sub(r"\s", "", c_))]
                pb = good[0] if good else (cands[0] if cands and not (pb or "").strip() else pb)
        if re.search(r"분야|FBS|설계", a + f + d) or not (f or d): continue          # 머리글·빈 줄은 뺌
        rows_out.append((i + 1, a, f, d, min(ca if a else 1, cf if f else 1, cd if d else 1), pb)); n += 1
    stats.append((i + 1, round(ang, 2), len(cols), desc_k, len(hy) - 1, n)); print("쪽", i + 1, "기울기", round(ang, 2), "세로선", len(cols), "설계역무 칸", desc_k, "행 후보", len(hy) - 1, "읽은 행", n, flush=True)
    if DBG:
        dbg = im.copy()
        for x in cols: cv2.line(dbg, (int(x), y0), (int(x), y1), (255, 0, 0), 3)
        for y in hy: cv2.line(dbg, (x0, int(y)), (int(cols[min(desc_k + 1, len(cols) - 1)]), int(y)), (0, 160, 0), 2)
        cv2.imwrite(f"{DBG}/p{i + 1:02d}.jpg", cv2.cvtColor(dbg[y0 - 20:y1 + 20, x0 - 20:int(cols[min(desc_k + 1, len(cols) - 1)]) + 400], cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 70])

if PROBE:
    import json; json.dump([(r[0], r[1], r[2], r[3]) for r in rows_out], open("data/scan_x/probe_new.json", "w", encoding="utf-8"), ensure_ascii=False); sys.exit(0)
if PROBE:
    import json; json.dump([(r[0], r[1], r[2], r[3]) for r in rows_out], open("data/scan_x/probe_new.json", "w", encoding="utf-8"), ensure_ascii=False); sys.exit(0)
if os.environ.get("TITLES"):
    import json; json.dump(TITLES.get("t", {}), open(os.environ["TITLES"], "w", encoding="utf-8"), ensure_ascii=False); sys.exit(0)
def fix_zero(d):                                  # 높이 표기 EL100'-0" 바로잡기: 숫자 자리에 읽힌 S·D·O·I를 숫자로, 끝의 -D/-O/-0°는 -0"로
    def lvl(m):
        t = m.group(2).translate(str.maketrans("SsDOoIl", "5500011"))
        if len(t) == 4 and t.startswith("11"): t = t[1:]                       # I156 → 1156 → 156 처럼 앞에 낀 I
        return m.group(1) + t
    d = re.sub(r"\b(EL\.?\s?)([0-9SsIlDOo]{2,5})(?=['’])", lvl, d)
    d = re.sub(r"(?<=['’])-([DOo0])[°”\"]?", '-0"', d)
    return d.replace("’", "'").replace("”", '"').replace("{", "(").replace("}", ")")          # 원본에는 소괄호만 있음
def fix_field(v):
    return (v or "").replace("×", "x").replace("Ⅹ", "X").strip()
prev = ""; final = []
for pg, a, f, d, conf, pb in rows_out:
    a = fix_field(a).upper(); f = re.sub(r"\s", "", fix_field(f)).replace("O", "0") if re.fullmatch(r"[A-Za-z]?\s?[\dOo]{3,4}", re.sub(r"\s", "", fix_field(f))) else fix_field(f)
    notes = []
    if not re.fullmatch(r"[A-Z]", a): notes.append("분야"); a = prev if prev and not a else a
    if a: prev = a
    if not re.fullmatch(r"[A-Z]?\d{3,4}[A-Z]?", f): notes.append("FBS")
    if conf < 0.7 and d: notes.append("설계역무")
    d = fix_zero(d)
    if pb is not None:
        pb = re.sub(r"\s", "", fix_field(pb)).replace("O", "0").replace("o", "0")
        if not re.fullmatch(r"\d{3}", pb): notes.append("PBS")
    final.append((pg, a, f, d, ",".join(dict.fromkeys(notes)), pb))
if os.environ.get("DUMP"):
    import json; json.dump(final, open(os.environ["DUMP"], "w", encoding="utf-8"), ensure_ascii=False); print("덤프 저장", os.environ["DUMP"], len(final), "행"); sys.exit(0)
from openpyxl.styles import Alignment, Border, Side
wb = Workbook(); ws = wb.active; ws.title = "도면 FBS별 소요MH"
Y = PatternFill("solid", fgColor="FFF200"); G = PatternFill("solid", fgColor="D9D9D9"); thin = Side(style="thin", color="000000"); BD = Border(left=thin, right=thin, top=thin, bottom=thin)
ws.merge_cells("A1:C1"); ws["A1"] = "도면 FBS 별 결과물 소요MH Table"; ws["A1"].font = Font(bold=True, size=13); ws["A1"].alignment = Alignment(horizontal="center", vertical="center"); ws.row_dimensions[1].height = 26
for j, h in enumerate(["분야", "FBS", "설계역무"], 1):
    c = ws.cell(2, j, h); c.font = Font(bold=True); c.fill = G; c.border = BD; c.alignment = Alignment(horizontal="center", vertical="center")
chk = wb.create_sheet("점검 필요 목록"); chk.append(["쪽", "표 시트 행", "분야", "FBS", "설계역무", "점검 사유"])
for c in chk[1]: c.font = Font(bold=True); c.fill = G
GREEN = Side(style="thick", color="00B050")
for n, (pg, a, f, d, notes) in enumerate(final):
    ws.append([a, f, d]); rw = ws.max_row; bad = set(notes.split(",")) if notes else set()
    last = n + 1 == len(final) or final[n + 1][0] != pg                           # 이 행이 원본 쪽의 마지막 행
    if last:
        for j in (1, 2, 3): ws.cell(rw, j).border = Border(left=thin, right=thin, top=thin, bottom=GREEN)
        ws.cell(rw, 4, f"← 원본 {pg}쪽 끝").font = Font(color="00B050", bold=True)
    for j, key in enumerate(["분야", "FBS", "설계역무"], 1):
        c = ws.cell(rw, j); c.border = ws.cell(rw, j).border if (last and j <= 3) else BD; c.alignment = Alignment(horizontal="left" if j == 3 else "center", vertical="center", wrap_text=(j == 3))
        if key in bad: c.fill = Y
    if bad: chk.append([pg, rw, a, f, d, ", ".join(sorted(bad)) + " 확인"])
for col, w in zip("ABC", (8, 10, 72)): ws.column_dimensions[col].width = w
for col, w in zip("ABCDEF", (6, 10, 8, 10, 60, 22)): chk.column_dimensions[col].width = w
ws.freeze_panes = "A3"; chk.freeze_panes = "A2"; wb.save(OUT); print("저장", OUT, "행", len(final), "점검 필요 행", sum(1 for r in final if r[4]))
