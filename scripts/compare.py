import csv, glob, json
rows = [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob("eval/results/*_summary.json"))]
cols = ["time", "name", "method", "MRR", "Recall@1", "Recall@3", "Recall@5", "Recall@10", "Precision@5", "latency_ms_mean"]
with open("eval/results/_comparison.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(cols + ["meta"])
    for r in rows: w.writerow([r.get(c, "") for c in cols] + [json.dumps(r["meta"], ensure_ascii=False)])
print("\t".join(cols))
for r in rows: print("\t".join(str(r.get(c, "")) for c in cols))
