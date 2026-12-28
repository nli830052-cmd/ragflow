"""증분 인덱싱 시나리오 시험(시험용 폴더·컬렉션). 본문은 출력하지 않는다. Usage: .venv-eval/Scripts/python -X utf8 scripts/test_sync.py <작업폴더>"""
import os, shutil, sys, json
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine\ingest")
import sync as SY
W = sys.argv[1]; D = os.path.join(W, "docs"); shutil.rmtree(W, ignore_errors=True); os.makedirs(D)
SRC = r"C:\lyn\dazzi-app\pump2_docs"
for f in os.listdir(SRC): shutil.copy(os.path.join(SRC, f), D)
import docx, openpyxl
from pptx import Presentation
d = docx.Document(); d.add_heading("1.0 점검", 1); d.add_paragraph("베어링 온도 기준은 80도 이하이다."); d.save(os.path.join(D, "점검서.docx"))
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "대장"; ws.append(["번호", "장비", "상태"]); [ws.append([i, f"펌프{i}", "불량" if i == 33 else "정상"]) for i in range(1, 95)]; wb.save(os.path.join(D, "대장.xlsx"))
p = Presentation(); s = p.slides.add_slide(p.slide_layouts[1]); s.shapes.title.text = "냉각수 계통"; s.placeholders[1].text = "순환수 펌프 2대 운전"; p.save(os.path.join(D, "교육.pptx"))
open(os.path.join(D, "메모.txt"), "w", encoding="utf-8").write("# 메모\n밸브 누설 확인")
lib = SY.Library(D, "lib_test", os.path.join(W, "state")); lib.E.qc.delete_collection("lib_test") if lib.E.qc.collection_exists("lib_test") else None
def top(q, k=2): return [(c["page"], round(c["rerank"], 2)) for c in lib.E.search(q)["chunks"][:k]]
ok = []
def check(name, cond, info=""): ok.append(cond); print(("PASS " if cond else "FAIL ") + name, info, flush=True)
r = lib.sync(); check("1 첫 동기화: 6개 추가", r["added"] == 6 and r["failed"] == 0, r)
r = lib.sync(); check("2 재실행: 전부 변화 없음, 재처리 0", r["unchanged"] == 6 and r["added"] + r["changed"] == 0, r)
t = top("그랜드패킹이 3개일 때 이음부는 몇 도로 배열해?"); check("3 검색(PDF) 정답 쪽 1위", t[0][0] % 1000 == 8, t)
t = top("베어링 온도 기준은?"); check("4 검색(DOCX)", t and t[0][0] // 1000 > 0, t)
d = docx.Document(os.path.join(D, "점검서.docx")); d.add_paragraph("진동 기준은 4.5mm/s 이하이다."); d.save(os.path.join(D, "점검서.docx"))
r = lib.sync(); check("5 DOCX 수정: 1개만 changed", r["changed"] == 1 and r["unchanged"] == 5, r)
t = top("진동 기준은 얼마야?"); check("6 수정 내용이 검색됨", t and any(c["content"] for c in lib.E.search("진동 기준은 얼마야?")["chunks"][:2] if "4.5" in c["content"]), t)
n_before = lib.E.qc.count("lib_test").count
shutil.copy(os.path.join(D, "(절차-표준-018) Globe Valve 정비.pdf"), os.path.join(D, "복사본.pdf"))
r = lib.sync(); check("7 같은 내용 복사본: duplicate, 조각 수 불변", r["duplicate"] == 1 and lib.E.qc.count("lib_test").count == n_before, r)
os.remove(os.path.join(D, "(절차-표준-018) Globe Valve 정비.pdf"))
r = lib.sync(); t = top("그랜드패킹이 3개일 때 이음부는 몇 도로 배열해?"); check("8 원본 삭제, 복사본이 대신 검색됨", r["removed"] == 1 and t and t[0][0] // 1000 == 1, (r, t))
os.remove(os.path.join(D, "복사본.pdf")); n0 = lib.E.qc.count("lib_test").count
r = lib.sync(); check("9 마지막 사본 삭제: 조각 제거", r["removed"] == 1 and lib.E.qc.count("lib_test").count < n0, (r, lib.E.qc.count("lib_test").count))
open(os.path.join(D, "손상.pdf"), "wb").write(b"%PDF-1.4 not a real pdf" + os.urandom(200))
r = lib.sync(); check("10 손상 파일: failed로 기록, 나머지 정상", r["failed"] == 1 and lib.status()["files"].get("indexed", 0) >= 5, (r, list(lib.status()["failed"].values())[:1]))
lib2 = SY.Library(D, "lib_test", os.path.join(W, "state")); r = lib2.sync(); check("11 프로세스 재시작 후에도 상태 유지(재처리 0)", r["added"] + r["changed"] == 0, r)
nos = sorted({e["doc_no"] for e in lib2.mf["files"].values() if e.get("doc_no")}); check("12 문서 번호 유일·유지", len(nos) == len(set(nos)) and nos[0] == 1, nos)
print("RESULT", sum(ok), "/", len(ok))
