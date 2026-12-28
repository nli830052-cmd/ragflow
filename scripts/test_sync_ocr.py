"""스캔 PDF(이미지로만 된 쪽)가 동기화에서 OCR을 거쳐 검색되는지 시험. 시험 PDF는 두 매뉴얼의 쪽을 이미지로 구워 만든다. 본문은 출력하지 않는다."""
import os, shutil, sys, time
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine\ingest")
import fitz
import sync as SY
W = sys.argv[1]; D = os.path.join(W, "docs"); shutil.rmtree(W, ignore_errors=True); os.makedirs(D)
src = fitz.open(r"C:\lyn\dazzi-app\pump2_docs\(절차-표준-018) Globe Valve 정비.pdf"); out = fitz.open()
for pg in (5, 8, 9):                                          # 텍스트 쪽 3개를 이미지 쪽으로: 글자층 없음
    pix = src[pg - 1].get_pixmap(dpi=150); page = out.new_page(width=src[pg - 1].rect.width, height=src[pg - 1].rect.height); page.insert_image(page.rect, pixmap=pix)
mixed = fitz.open(); mixed.insert_pdf(src, from_page=0, to_page=1); mixed.insert_pdf(out)         # 글자 쪽 2 + 스캔 쪽 3
mixed.save(os.path.join(D, "혼합문서.pdf"))
ok = []
def check(n, c, i=""): ok.append(c); print(("PASS " if c else "FAIL ") + n, i, flush=True)
lib = SY.Library(D, "lib_test_ocr", os.path.join(W, "state"))
if lib.E.qc.collection_exists("lib_test_ocr"): lib.E.qc.delete_collection("lib_test_ocr")
m0 = __import__("mirror").build(os.path.join(D, "혼합문서.pdf")); check("1 파싱 직후 스캔 쪽 3개가 OCR 대기로 표시", m0["ocr_pending"] == [3, 4, 5], m0["ocr_pending"])
t = time.time(); r = lib.sync(); e = list(lib.mf["files"].values())[0]
check("2 동기화가 OCR까지 끝냄", e["status"] == "indexed" and not e["ocr_pending"] and not e.get("ocr_error"), {"sec": round(time.time() - t, 1), "units": e["units"], "chunks": e["chunks"], "err": e.get("ocr_error")})
res = lib.E.search("그랜드패킹이 3개일 때 이음부는 몇 도로 배열해?")["chunks"]; top = [(c["page"] % 1000, "120" in c["content"]) for c in res[:2]]
check("3 OCR 글자로 검색됨(스캔 쪽 4, 정답 120°)", res and "120" in res[0]["content"], top)
res = lib.E.search("밸브 분해 전에 마킹은 왜 해?")["chunks"]; check("4 OCR 글자로 검색됨(스캔 쪽 3)", res and res[0]["page"] % 1000 == 3, [(c["page"] % 1000) for c in res[:2]])
print("RESULT", sum(ok), "/", len(ok))
