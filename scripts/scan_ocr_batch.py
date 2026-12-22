"""스캔 폴더 대표 문서 OCR (로컬 전용, 본문은 파일로만 저장). 문서별 프로세스를 병렬로 띄운다.
Usage: python -X utf8 scripts/scan_ocr_batch.py"""
import json, os, subprocess, sys, time
SRC = r"C:\lyn\RAGFlow\ragflow\data\scan_in"; OUT = r"C:\lyn\RAGFlow\ragflow\data\scan_ocr"
DOCS = [("전기", "2026년_협력사맞춤형기술교육_전기.pdf", 6, 25), ("기계", "2026년_협력사맞춤형기술교육_기계.pdf", 6, 25),
        ("배관", "2020년_협력사업체맞춤형기술교육_배관분야.pdf", 6, 25), ("학술", "KPVP_2026년도연차학술대회1.pdf", 6, 25),
        ("제어", "2026년설계엔지니어링역량강화기술교류회_제어기기설치설계_일반.pdf", 6, 25), ("배치", "PowerPlant_GeneralArrangement_Guidance.pdf", 6, 25),
        ("스캔문서", [f for f in os.listdir(SRC) if f.startswith("SCAN_")][0], 6, 25), ("계통", "제5기_원자력계통설비(연구직)_1주차1.pdf", 6, 25),
        ("도면", "EQUIPMENT_REMOVAL_DRAWING설계시사전준비.pdf", 1, 4)]
env = dict(os.environ, OMP_NUM_THREADS="8", PYTHONUTF8="1"); t0 = time.time(); ps = []; W = int(os.environ.get("OCR_WORKERS", "3"))
def launch(key, fn, a, b):
    od = os.path.join(OUT, key); os.makedirs(od, exist_ok=True)
    todo = [n for n in range(a, b + 1) if not os.path.exists(os.path.join(od, f"p{n:03d}.txt"))]
    if not todo: return None
    return subprocess.Popen([sys.executable, "-X", "utf8", r"C:\lyn\dify-lab\scripts\offline_guard.py", r"C:\lyn\dify-lab\scripts\ocr_rapid.py", os.path.join(SRC, fn), od,
                "--pages", ",".join(map(str, todo)), "--dpi", "200", "--prep", "bin"], env=env, stdout=subprocess.DEVNULL, stderr=open(od + ".log", "a"))
queue = list(DOCS); run = []
while queue or run:
    run = [(k, p) for k, p in run if p.poll() is None]
    while queue and len(run) < W:
        k, fn, a, b = queue.pop(0); p = launch(k, fn, a, b)
        if p: run.append((k, p))
    time.sleep(5)
json.dump({"docs": [{"key": k, "file": f, "pages": [a, b]} for k, f, a, b in DOCS], "wall_sec": time.time() - t0}, open(os.path.join(OUT, "_batch.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("ALL DONE", f"{time.time()-t0:.0f}s")
