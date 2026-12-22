"""문서 접수: 폴더의 파일마다 형식을 판별하고, 중복·분할본을 찾아 manifest.json으로 남긴다.
형식 판별은 확장자가 아니라 파일 앞부분(매직 바이트)과 내용으로 한다. PDF는 쪽마다 글자 유무로 text/scan/mixed 구분.
Usage: python -X utf8 -m ingest.intake <폴더> <manifest.json>   (rag_engine 폴더에서)"""
import hashlib, json, os, re, sys, zipfile
import fitz

MAGIC = [(b"%PDF", "pdf"), (b"\xd0\xcf\x11\xe0", "ole"), (b"PK\x03\x04", "zip"), (b"\x89PNG", "image"), (b"\xff\xd8\xff", "image")]

def sniff(path):
    with open(path, "rb") as f: head = f.read(8)
    for m, k in MAGIC:
        if head.startswith(m):
            if k == "zip":
                try: names = zipfile.ZipFile(path).namelist()
                except Exception: return "zip"
                if any(n.startswith("word/") for n in names): return "docx"
                if any(n.startswith("xl/") for n in names): return "xlsx"
                if any(n.startswith("ppt/") for n in names): return "pptx"
                if any(n.startswith("Contents/") for n in names): return "hwpx"
                return "zip"
            if k == "ole": return "hwp" if path.lower().endswith(".hwp") else "ole"
            return k
    try: open(path, encoding="utf-8").read(2000); return "text"
    except Exception: return "unknown"

def sha(path, n=1 << 20):
    h = hashlib.sha1()
    with open(path, "rb") as f: h.update(f.read(n)); f.seek(max(0, os.path.getsize(path) - n)); h.update(f.read(n))
    return h.hexdigest()[:16] + f"-{os.path.getsize(path)}"

def probe_pdf(path):
    d = fitz.open(path); pg = len(d); step = max(1, pg // 16); idx = list(range(0, pg, step))
    tx = sum(1 for i in idx if len(d[i].get_text().strip()) > 50)
    kind = "text" if tx == len(idx) else ("scan" if tx == 0 else "mixed")
    return {"pages": pg, "pdf_kind": kind}

def probe_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True)
    return {"sheets": [[w.title, w.max_row, w.max_column] for w in wb]}

def find_splits(items):
    """분할본 탐지: 이름이 'X.pdf'이고 'X1.pdf'+'X2.pdf'의 쪽수 합이 같으면 X는 통짜(분할본과 중복)."""
    by = {i["name"]: i for i in items if i["format"] == "pdf"}
    for n, it in by.items():
        stem = n[:-4]
        parts = [p for k, p in by.items() if k != n and k.startswith(stem) and re.fullmatch(r"\d", k[len(stem):-4])]
        if len(parts) >= 2 and sum(p["pages"] for p in parts) == it["pages"]:
            it["dup_of"] = [p["name"] for p in parts]; it["note"] = "분할본의 합과 쪽수가 같음 → 통짜본, 색인 제외"
    return items

def run(folder, out):
    items = []
    for dp, _, fs in os.walk(folder):
        for fn in sorted(fs):
            p = os.path.join(dp, fn); fmt = sniff(p)
            it = {"name": fn, "path": os.path.relpath(p, folder), "format": fmt, "bytes": os.path.getsize(p), "sig": sha(p)}
            try:
                if fmt == "pdf": it.update(probe_pdf(p))
                elif fmt == "xlsx": it.update(probe_xlsx(p))
            except Exception as e: it["error"] = str(e)[:80]
            items.append(it)
    items = find_splits(items)
    seen = {}
    for it in items:
        if it["sig"] in seen: it["dup_of"] = [seen[it["sig"]]]; it["note"] = "내용 동일"
        else: seen[it["sig"]] = it["name"]
    for it in items:
        it["action"] = ("skip" if it.get("dup_of") else {"pdf": {"scan": "ocr→chunk", "text": "extract→chunk", "mixed": "page-wise ocr/extract"}.get(it.get("pdf_kind"), "?"), "xlsx": "sheet→chunk"}.get(it["format"], "unsupported"))
    json.dump(items, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return items

if __name__ == "__main__":
    its = run(sys.argv[1], sys.argv[2])
    from collections import Counter
    print(Counter((i["format"], i.get("pdf_kind", ""), i["action"]) for i in its))
    keep = [i for i in its if i["action"] != "skip"]
    print("처리 대상", len(keep), "개 / 제외", len(its) - len(keep), "개 / 처리 대상 PDF 쪽수", sum(i.get("pages", 0) for i in keep))
