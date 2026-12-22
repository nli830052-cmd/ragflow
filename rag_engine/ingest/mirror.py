"""Parsed Mirror: any supported document -> one standard JSON (units with text, tables, section, source position).

A unit is the smallest citable piece: a PDF page, a PPTX slide, an XLSX sheet slice, or a DOCX/HWP/text section.
Scanned pages (no text layer) are kept as units with `ocr_pending: true`; the OCR step fills `text` later.

mirror = {schema, doc_id, file, sha256, bytes, format, parser, units: [{unit, kind, section, text, tables, ocr_pending, source}]}
to_chunks(mirror, doc_no) -> rows in the engine's chunk format ('[문서 N쪽]\\n<key>\\n<text>', N = doc_no * 1000 + unit)

Usage: python -X utf8 rag_engine/ingest/mirror.py <file> [out_dir]   (prints counts only)
"""
import hashlib, json, os, re, subprocess, sys

SCHEMA = 1
MAX_SECTION = 1800        # characters per section unit for formats without pages
SHEET_ROWS = 40           # rows per XLSX unit
KORDOC = r"C:\lyn\kordoc-test\node_modules\kordoc\dist\cli.js"
EXT = {".pdf": "pdf", ".docx": "docx", ".xlsx": "xlsx", ".pptx": "pptx", ".hwp": "hwp", ".hwpx": "hwp", ".txt": "text", ".md": "text", ".csv": "text"}


def sha256(path, n=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(n)
            if not b: break
            h.update(b)
    return h.hexdigest()


def kind_of(path):
    """by content first (zip members), then by extension: a renamed file must not be parsed by the wrong parser"""
    ext = os.path.splitext(path)[1].lower()
    with open(path, "rb") as f: head = f.read(8)
    if head[:5] == b"%PDF-": return "pdf"
    if head[:4] == b"PK\x03\x04":
        import zipfile
        try: names = zipfile.ZipFile(path).namelist()
        except Exception: return EXT.get(ext)
        if any(n.startswith("word/") for n in names): return "docx"
        if any(n.startswith("xl/") for n in names): return "xlsx"
        if any(n.startswith("ppt/") for n in names): return "pptx"
        if any(n.startswith("Contents/") for n in names): return "hwp"      # HWPX
    if head[:8] == bytes.fromhex("D0CF11E0A1B11AE1"): return "hwp" if ext == ".hwp" else EXT.get(ext)
    return EXT.get(ext)


def _unit(n, kind, text, section="", tables=None, ocr_pending=False, **source):
    return {"unit": n, "kind": kind, "section": section, "text": text.strip(), "tables": tables or [], "ocr_pending": ocr_pending, "source": {"unit": n, **source}}


def _split_sections(blocks, max_chars=MAX_SECTION):
    """blocks = [(heading_or_None, text)] -> units of at most max_chars, a new heading starts a new unit when the current one is not tiny"""
    units, cur, sec = [], [], ""
    def flush():
        nonlocal cur
        if cur: units.append((sec, "\n".join(cur)))
        cur = []
    for head, text in blocks:
        if head and sum(len(x) for x in cur) > 200: flush()
        if head: sec = head
        if sum(len(x) for x in cur) + len(text) > max_chars: flush()
        cur.append(text)
    flush()
    return units


def parse_pdf(path):
    import fitz
    doc = fitz.open(path); out = []
    for i, p in enumerate(doc, 1):
        t = p.get_text().strip(); has_img = bool(p.get_images())
        scan = len(t) < 30 and has_img
        out.append(_unit(i, "scan" if scan else "page", t if not scan else "", ocr_pending=scan, page=i, images=len(p.get_images())))
    return "pdf-text", out


def parse_docx(path):
    import docx
    d = docx.Document(path); blocks = []; tables = []
    for para in d.paragraphs:
        t = para.text.strip()
        if not t: continue
        heading = t if para.style is not None and para.style.name.lower().startswith(("heading", "제목")) else None
        blocks.append((heading, t))
    for ti, tb in enumerate(d.tables, 1):
        rows = [[c.text.strip() for c in r.cells] for r in tb.rows]
        tables.append({"id": f"t{ti}", "rows": rows}); blocks.append((None, "\n".join(" | ".join(r) for r in rows)))
    return "docx", [_unit(i, "section", text, sec, tables if i == 1 else []) for i, (sec, text) in enumerate(_split_sections(blocks), 1)]


def parse_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True); out = []; n = 0
    for ws in wb.worksheets:
        rows = [[("" if c is None else str(c)) for c in r] for r in ws.iter_rows(values_only=True)]
        rows = [r for r in rows if any(x.strip() for x in r)]
        head = rows[0] if rows else []
        for s in range(0, max(len(rows), 1), SHEET_ROWS):
            part = rows[s:s + SHEET_ROWS]
            if not part: continue
            n += 1; body = part if s == 0 else [head] + part                     # every slice repeats the header row
            out.append(_unit(n, "sheet", "\n".join(" | ".join(x for x in r) for r in body), ws.title, [{"id": f"{ws.title}_{s}", "rows": body}], sheet=ws.title, row_from=s + 1))
    return "xlsx", out


def parse_pptx(path):
    from pptx import Presentation
    prs = Presentation(path); out = []
    for i, sl in enumerate(prs.slides, 1):
        title = sl.shapes.title.text.strip() if sl.shapes.title is not None and sl.shapes.title.has_text_frame else ""
        parts, tables = [], []
        for sh in sl.shapes:
            if sh.has_text_frame and sh.text_frame.text.strip(): parts.append(sh.text_frame.text.strip())
            if getattr(sh, "has_table", False) and sh.has_table:
                rows = [[c.text.strip() for c in r.cells] for r in sh.table.rows]; tables.append({"id": f"s{i}t{len(tables) + 1}", "rows": rows}); parts.append("\n".join(" | ".join(r) for r in rows))
        notes = sl.notes_slide.notes_text_frame.text.strip() if sl.has_notes_slide and sl.notes_slide.notes_text_frame is not None else ""
        if notes: parts.append("[노트] " + notes)
        out.append(_unit(i, "slide", "\n".join(parts), title, tables, slide=i))
    return "pptx", out


def parse_hwp(path):
    """kordoc (node) converts HWP/HWPX to markdown; the markdown is split into section units. Needs node and the installed kordoc package."""
    env = dict(os.environ, KORDOC_OFFLINE="1")
    p = subprocess.run(["node", KORDOC, path, "--format", "markdown", "--no-images"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=300)
    md = p.stdout
    if not md.strip(): raise RuntimeError("kordoc returned no text: " + (p.stderr or "")[-200:])
    blocks = []
    for line in md.split("\n"):
        m = re.match(r"^#{1,6}\s+(.*)", line)
        blocks.append((m.group(1).strip() if m else None, line))
    return "kordoc", [_unit(i, "section", text, sec) for i, (sec, text) in enumerate(_split_sections(blocks), 1)]


def parse_text(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp949", "utf-16"):
        try: txt = raw.decode(enc); break
        except Exception: continue
    else: txt = raw.decode("utf-8", errors="replace")
    blocks = [((l.strip("# ").strip() if l.startswith("#") else None), l) for l in txt.split("\n")]
    return "text", [_unit(i, "section", text, sec) for i, (sec, text) in enumerate(_split_sections(blocks), 1)]


PARSERS = {"pdf": parse_pdf, "docx": parse_docx, "xlsx": parse_xlsx, "pptx": parse_pptx, "hwp": parse_hwp, "text": parse_text}


def build(path):
    """parse one file into a mirror dict; raises ValueError for unsupported formats, never returns a half-filled mirror"""
    fmt = kind_of(path)
    if fmt not in PARSERS: raise ValueError(f"unsupported format: {os.path.basename(path)}")
    digest = sha256(path); parser, units = PARSERS[fmt](path)
    return {"schema": SCHEMA, "doc_id": digest[:16], "file": os.path.basename(path), "sha256": digest, "bytes": os.path.getsize(path), "format": fmt, "parser": parser,
            "units": units, "ocr_pending": [u["unit"] for u in units if u["ocr_pending"]]}


def to_chunks(mirror, doc_no, key=None):
    """rows in the engine's chunk format. Units without text (pending OCR, empty slides) are skipped, not indexed as empty strings."""
    key = key or os.path.splitext(mirror["file"])[0]; rows = []
    for u in mirror["units"]:
        if len(u["text"]) < 5: continue
        n = doc_no * 1000 + u["unit"]
        head = f"[문서 {n}쪽]\n{key}" + (f"\n{u['section']}" if u["section"] and u["section"] not in u["text"][:80] else "")
        rows.append({"id": f"{mirror['doc_id']}_u{u['unit']:03d}", "doc": key, "doc_id": mirror["doc_id"], "page": n, "kind": u["kind"], "content": head + "\n" + u["text"]})
    return rows


def save(mirror, out_dir):
    os.makedirs(out_dir, exist_ok=True); p = os.path.join(out_dir, mirror["doc_id"] + ".json")
    with open(p, "w", encoding="utf-8") as f: json.dump(mirror, f, ensure_ascii=False)
    return p


if __name__ == "__main__":
    m = build(sys.argv[1])
    if len(sys.argv) > 2: save(m, sys.argv[2])
    ch = to_chunks(m, 1)
    print(m["format"], m["parser"], "단위", len(m["units"]), "청크", len(ch), "OCR대기", len(m["ocr_pending"]), "표", sum(len(u["tables"]) for u in m["units"]), "글자", sum(len(u["text"]) for u in m["units"]))
