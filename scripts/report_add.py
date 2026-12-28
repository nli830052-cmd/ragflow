"""Add one finished test to the automatic report and rebuild it (HTML).
usage:
  python -X utf8 report_add.py --stage 검증 --title "..." --process "..." --process "..." \
      --result "..." --result "..." --conclusion "..." [--status 완료|정정|진행] [--img "path::caption" ...] [--date YYYY-MM-DD]"""
import argparse, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import build_auto_report as B

ap = argparse.ArgumentParser()
ap.add_argument("--stage", required=True); ap.add_argument("--title", required=True)
ap.add_argument("--why", action="append", default=[]); ap.add_argument("--change", action="append", default=[]); ap.add_argument("--limit", action="append", default=[])
ap.add_argument("--process", action="append", default=[]); ap.add_argument("--result", action="append", default=[])
ap.add_argument("--conclusion", default=""); ap.add_argument("--status", default="완료")
ap.add_argument("--qa", action="append", default=[], help="label::graded_json  (adds the per-question answer table)"); ap.add_argument("--img", action="append", default=[]); ap.add_argument("--date", default=datetime.date.today().isoformat())
a = ap.parse_args()
ex = json.load(open(B.REG, encoding="utf-8"))
imgs = []
for s in a.img:
    p, _, c = s.partition("::")
    if not os.path.exists(p): sys.exit(f"image not found: {p}")
    imgs.append({"path": p, "caption": c})
ex.append({"no": max(e["no"] for e in ex) + 1, "date": a.date, "stage": a.stage, "title": a.title, "why": a.why, "process": a.process, "changes": a.change, "limits": a.limit,
           "results": a.result, "conclusion": a.conclusion, "status": a.status, "images": imgs, "qa": {x.split("::", 1)[0]: x.split("::", 1)[1] for x in a.qa}})
json.dump(ex, open(B.REG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("added #", ex[-1]["no"])
B.build()
