"""Replace the structured tables inside data/hansu/merged/pNNN.txt by the v2 tables (hybrid2/), rebuild merged_all / merged_struct, write KB files."""
import json, os, re, shutil, subprocess, sys
D = r"C:\lyn\dify-lab\data\hansu"
tables = json.load(open(f"{D}/table_pages_confirmed.json"))["confirmed_table_pages"]
changed = []
for n in tables:
    f = f"{D}/merged/p{n:03d}.txt"; t = open(f, encoding="utf-8").read()
    old = open(f"{D}/hybrid/p{n:03d}_table_lines.md", encoding="utf-8").read(); new = open(f"{D}/hybrid2/p{n:03d}_table_lines2.md", encoding="utf-8").read()
    if old == new: continue
    assert old in t, f"old table text not found in merged p{n}"
    open(f, "w", encoding="utf-8").write(t.replace(old, new)); changed.append(n)
print("merged pages updated:", changed)
allp = [open(f"{D}/merged/p{n:03d}.txt", encoding="utf-8").read() for n in range(1, 107)]
open(f"{D}/merged_all_v2.txt", "w", encoding="utf-8").write("\n\n".join(allp))
print("merged_all_v2 chars", len("\n\n".join(allp)))
