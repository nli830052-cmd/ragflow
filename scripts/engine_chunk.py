"""Chunker of the own engine = Dify 'general' rule used for H5 (separator '\\n\\n', max 1024 chars, overlap 10%, remove extra spaces):
each blank-line block is one chunk; a longer block is split recursively (newline -> sentence -> space) and packed up to 1024 with overlap.
  python -X utf8 scripts/engine_chunk.py <kb text file> <out.jsonl>      (check: --compare data/hansu/engine/chunks_H5.jsonl)"""
import json, re, sys
SIZE, OVER = 1024, 102
SEPS = ["\n", ". ", " ", ""]


def _clean(s):  # Dify 'remove_extra_spaces': collapse runs of spaces/tabs, keep at most 2 newlines
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[\t\f\r\x20\u3000]{2,}", " ", s))


def _split(text, seps):
    if len(text) <= SIZE: return [text]
    sep = next((s for s in seps if s == "" or s in text), "")
    parts = list(text) if sep == "" else [p + (sep if i < len(text.split(sep)) - 1 else "") for i, p in enumerate(text.split(sep))]
    rest = seps[seps.index(sep) + 1:] if sep in seps else [""]
    pieces = []
    for p in parts:
        pieces += _split(p, rest) if len(p) > SIZE else [p]
    out, cur = [], ""
    for p in pieces:                      # pack, carrying ~OVER chars of overlap into the next chunk
        if len(cur) + len(p) > SIZE and cur:
            out.append(cur.strip()); tail = cur[-OVER:]
            cur = tail[tail.find(" ") + 1:] if " " in tail else tail
        cur += p
    if cur.strip(): out.append(cur.strip())
    return out


def chunk(text):
    out = []
    for block in _clean(text).split("\n\n"):
        b = block.strip()
        if b: out += _split(b, SEPS)
    return out


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    ch = chunk(open(src, encoding="utf-8").read())
    with open(dst, "w", encoding="utf-8") as f:
        for i, c in enumerate(ch, 1): f.write(json.dumps({"id": f"c{i:04d}", "doc": src.split("\\")[-1].split("/")[-1], "position": i, "content": c}, ensure_ascii=False) + "\n")
    print("chunks", len(ch), "max len", max(map(len, ch)), "->", dst)
    if "--compare" in sys.argv:
        ref = [json.loads(l)["content"] for l in open(sys.argv[sys.argv.index("--compare") + 1], encoding="utf-8")]
        n = lambda s: re.sub(r"\s+", " ", s).strip()
        a, b = set(map(n, ref)), set(map(n, ch))
        print("reference", len(ref), "same", len(a & b), "ref-only", len(a - b), "mine-only", len(b - a))
