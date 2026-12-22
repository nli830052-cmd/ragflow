"""Bootstrap confidence intervals + paired comparison on per-question detail CSVs.
Usage: python -X utf8 scripts/compare_ci.py <suffix> [baseline_name]
Matches eval/results/*<suffix>_detail.csv (latest per name). Reports MRR, R@1, R@5 with 95% bootstrap CI and paired win/loss vs baseline."""
import csv, glob, random, statistics, sys

suffix = sys.argv[1]
latest = {}
for f in sorted(glob.glob(f"eval/results/*{suffix}_detail.csv")):
    name = f.split("/")[-1].split("\\")[-1][16:].replace("_detail.csv", "")
    latest[name] = f
rows = {}
for name, f in latest.items():
    rows[name] = {r["id"]: r for r in csv.DictReader(open(f, encoding="utf-8-sig"))}
base = sys.argv[2] if len(sys.argv) > 2 else sorted(rows)[0]
random.seed(11)


def boot(vals, n=4000):
    m = len(vals)
    ms = sorted(statistics.mean(random.choices(vals, k=m)) for _ in range(n))
    return ms[int(0.025 * n)], ms[int(0.975 * n)]


print(f"{'config':58}{'n':>4}{'MRR [95% CI]':>22}{'R@1 [95% CI]':>22}{'R@5 [95% CI]':>22}")
for name in sorted(rows):
    r = rows[name]
    ids = sorted(r)
    out = []
    for col in ("rr", "hit@1", "hit@5"):
        v = [float(r[i][col]) for i in ids]
        lo, hi = boot(v)
        out.append(f"{statistics.mean(v):.3f} [{lo:.2f}-{hi:.2f}]")
    print(f"{name:58}{len(ids):>4}{out[0]:>22}{out[1]:>22}{out[2]:>22}")
print(f"\npaired vs baseline = {base}: questions where config is better / worse in reciprocal rank")
for name in sorted(rows):
    if name == base:
        continue
    ids = sorted(set(rows[name]) & set(rows[base]))
    better = sum(float(rows[name][i]["rr"]) > float(rows[base][i]["rr"]) for i in ids)
    worse = sum(float(rows[name][i]["rr"]) < float(rows[base][i]["rr"]) for i in ids)
    print(f"  {name:58} better {better:>2} / worse {worse:>2} / same {len(ids) - better - worse:>2}")
