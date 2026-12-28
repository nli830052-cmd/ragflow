"""Own RAG engine (Jev 없음 version): Qdrant (dense bge-m3 + Kiwi BM25 sparse) -> bge-reranker-v2-m3 -> Ollama gemma3n, prompt v6,
answer fixes (query expansion, figure post-processing). Every call goes to 127.0.0.1 only.
  index(chunks_jsonl)  build the Qdrant collection   (python -X utf8 rag_engine/engine.py index)
  search(q)            -> {"query", "chunks": [{rank, id, page, content, rerank, dense_rank, sparse_rank}], "ms"}
  ask(q)               -> {"answer", "chunks", "sec", ...}"""
import json, math, os, re, sys, time, urllib.request, zlib, collections
import yaml
from qdrant_client import QdrantClient, models as M

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
CFG = yaml.safe_load(open(os.path.join(HERE, "config.yaml"), encoding="utf-8"))
K1, B = 1.2, 0.75
PAGE = re.compile(r"\[문서 (\d+)쪽")

# Dify 'simple' chat prompt (api/core/prompt/prompt_templates/common_chat.json, chat models): context block + pre-prompt = system message
DIFY_CONTEXT = ("Use the following context as your learned knowledge, inside <context></context> XML tags.\n\n<context>\n{context}\n</context>\n\n"
                "When answer to user:\n- If you don't know, just say that you don't know.\n- If you don't know when you are not sure, ask for clarification.\n"
                "Avoid mentioning that you obtained the information from the context.\nAnd answer according to the language of the user's question.\n")


def _post(url, body, timeout=600):
    r = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(r, timeout=timeout).read())


# ---------- keyword side: Kiwi tokens -> BM25 sparse vector ----------
_kiwi = None
KEEP = ("NN", "NR", "NP", "SL", "SN", "SH", "XR", "VV", "VA", "MAG")


def tokens(text):
    global _kiwi
    if _kiwi is None:
        from kiwipiepy import Kiwi
        _kiwi = Kiwi()
    out = []
    for t in _kiwi.tokenize(text):
        if t.tag.startswith(KEEP) and (len(t.form) > 1 or t.tag in ("SN", "SL", "SH", "NNG")):
            out.append(t.form.lower())
    return out


def tid(tok): return zlib.crc32(tok.encode("utf-8")) & 0x7FFFFFFF


def doc_sparse(toks, avgdl):
    tf = collections.Counter(toks); dl = len(toks)
    ids, vals = [], []
    for w, f in tf.items():
        ids.append(tid(w)); vals.append(f * (K1 + 1) / (f + K1 * (1 - B + B * dl / avgdl)))   # BM25 tf part; Qdrant applies IDF (modifier)
    return M.SparseVector(indices=ids, values=vals)


def query_sparse(q):
    ids = sorted({tid(w) for w in tokens(q)})
    return M.SparseVector(indices=ids, values=[1.0] * len(ids))


# ---------- model servers ----------
def embed(texts):
    out = []
    for i in range(0, len(texts), 16):
        out += _post(CFG["embed"]["url"] + "/embed", {"inputs": texts[i:i + 16], "truncate": True})
    return out


def rerank(q, texts):
    out = {}                                        # TEI limits the batch size (413 over 32 texts); each pair is scored on its own
    for i in range(0, len(texts), 32):
        r = _post(CFG["rerank"]["url"] + "/rerank", {"query": q, "texts": texts[i:i + 32], "truncate": True})
        out.update({i + x["index"]: x["score"] for x in r})
    return out


class Engine:
    def __init__(self, collection=None):
        self.qc = QdrantClient(url=CFG["qdrant"]["url"], prefer_grpc=False, check_compatibility=False)
        self.col = collection or CFG["qdrant"]["collection"]
        pf = CFG["prompt"]["file"]
        if pf == "prompt_v6.txt" and not self.col.startswith("hansu"): pf = CFG["prompt"].get("document", pf)      # the textbook prompt names the nuclear textbook and its figure/unit rules: other documents get the general one
        self.prompt = open(os.path.join(HERE, pf), encoding="utf-8").read()
        import answer_fixes as AF
        self.AF = AF

    # ----- indexing -----
    def index(self, chunks_path):
        rows = [json.loads(l) for l in open(chunks_path, encoding="utf-8")]
        toks = [tokens(r["content"]) for r in rows]
        avgdl = sum(map(len, toks)) / len(toks)
        vecs = embed([r["content"] for r in rows])
        if self.qc.collection_exists(self.col): self.qc.delete_collection(self.col)
        self.qc.create_collection(self.col, vectors_config={"dense": M.VectorParams(size=CFG["embed"]["dim"], distance=M.Distance.COSINE)},
                                  sparse_vectors_config={"bm25": M.SparseVectorParams(modifier=M.Modifier.IDF)})
        pts = []
        for i, (r, t, v) in enumerate(zip(rows, toks, vecs)):
            m = PAGE.search(r["content"])
            pts.append(M.PointStruct(id=i, vector={"dense": v, "bm25": doc_sparse(t, avgdl)},
                                     payload={"chunk_id": r["id"], "position": r.get("position", i), "page": r.get("page") or (int(m.group(1)) if m else None),
                                              "content": r["content"], "doc": r.get("doc", ""), "kind": r.get("kind"), "chapter": r.get("chapter"),
                                              "section": r.get("section"), "heading": r.get("heading"), "user_id": None, "grade": r.get("grade")}))
        self.qc.upsert(self.col, pts, wait=True)
        return {"collection": self.col, "chunks": len(pts), "avgdl": round(avgdl, 1)}

    # ----- search -----
    def search(self, q, candidates=None, keyword_weight=None, top_n=None, expand=None, books=None):
        """vector top fetch_k + keyword top fetch_k -> fusion score (1-w)*vector + w*keyword (each min-max normalised)
        -> top `candidates` -> reranker -> top_n (Day 2 ③ 가중치 탐색)."""
        s = CFG["search"]; t0 = time.time()
        n_cand = candidates or s["candidates"]; w = s["keyword_weight"] if keyword_weight is None else keyword_weight; top_n = top_n or s["top_n"]
        qx = self.AF.expand_query(q) if (s["query_expansion"] if expand is None else expand) else q
        dv = embed([qx])[0]
        flt = None
        if books:                               # 찾을 책 (화면 선택): 책 시작 번호 목록, 1권 1부 = 0 -> 1~999쪽, 1권 2부 = 1000 -> 1001~1999쪽
            from qdrant_client import models as M
            flt = M.Filter(should=[M.FieldCondition(key="page", range=M.Range(gte=b + 1, lte=b + 999)) for b in books])
        dh = self.qc.query_points(self.col, query=dv, using="dense", limit=s["fetch_k"], with_payload=True, query_filter=flt).points
        sh = self.qc.query_points(self.col, query=query_sparse(qx), using="bm25", limit=s["fetch_k"], with_payload=True, query_filter=flt).points
        cand = {}
        for key, hits in (("dense", dh), ("sparse", sh)):
            lo, hi = (min(p.score for p in hits), max(p.score for p in hits)) if hits else (0, 1)
            for r, p in enumerate(hits, 1):
                c = cand.setdefault(p.id, {"p": p, "dense_rank": None, "sparse_rank": None, "dense": 0.0, "sparse": 0.0})
                c[key + "_rank"] = r; c[key] = (p.score - lo) / ((hi - lo) or 1)
        exact_ids = []
        if os.environ.get("RAG_EXACT", "1" if s.get("exact") else "0") == "1" and not books:      # literal-string channel (exact.py): chunks holding the question's identifiers join the reranker's candidates
            import exact as EXM
            for r in EXM.find(self, q, s.get("exact_k", 5)):
                cand.setdefault(r.id, {"p": r, "dense_rank": None, "sparse_rank": None, "dense": 0.0, "sparse": 0.0})["exact"] = True; exact_ids.append(r.id)
        fused = sorted(cand, key=lambda i: -((1 - w) * cand[i]["dense"] + w * cand[i]["sparse"]))[:n_cand]
        fused += [i for i in exact_ids if i not in fused]
        cand = {i: cand[i] for i in fused}
        ids = list(cand)
        sc = rerank(qx, [cand[i]["p"].payload["content"] for i in ids]) if ids else {}
        order = sorted(range(len(ids)), key=lambda j: -sc.get(j, -1e9))
        chunks = []
        for rank, j in enumerate(order, 1):
            c = cand[ids[j]]; pl = c["p"].payload
            chunks.append({"rank": rank, "id": pl["chunk_id"], "page": pl["page"], "content": pl["content"], "rerank": round(sc.get(j, 0), 4),
                           "dense_rank": c["dense_rank"], "sparse_rank": c["sparse_rank"], "exact": c.get("exact", False)})
        if s.get("section_tiebreak", True) and chunks:
            # 같은 계통을 개요 장(제1장 계통 개요)과 상세 장(예: 제4장 제4절 정지냉각계통)이 함께 다루면 리랭커 점수가 거의 같다(차이 0.01~0.04).
            # 1위와 0.1 안쪽인 후보끼리는 질문에 이름이 나온 계통의 절('원자로냉각재계통 설계압력' -> 제1절 원자로냉각재계통)을 앞에 둔다. 리랭커 1위는 그대로 둔다.
            hit = _sections_named(qx)
            if hit:
                cut = max(0.5, chunks[0]["rerank"] - 0.1)
                near = [c for c in chunks if c["rerank"] >= cut]
                rest = sorted(near[1:], key=lambda c: (_SECTION.get(c["id"]) not in hit, c["rank"]))   # the reranker's first stays first
                chunks = near[:1] + rest + chunks[len(near):]
        top = chunks[:top_n]
        return {"query": qx, "chunks": top, "candidates": chunks, "ms": round((time.time() - t0) * 1000)}

    # ----- answer -----
    EXPLAIN = re.compile(r"왜|이유|어떻게|역할|기능|목적|설명|구성|원리|하는\s*일|무슨\s*일|무엇을\s*하|뭐\s*하는|어떤\s*일")
    EXPLAIN_NOTE = ("\n이 질문은 이유·방법·역할·구성을 묻는 설명형 질문입니다. 위의 '완전한 한 문장' 대신, [문서]에 나온 관련 요점(무엇을, 왜, 어떻게, 어떤 조건에서, 무엇으로 구성되는지)을 "
                    "빠짐없이 2~4문장으로 답하세요. [문서]에 없는 내용은 덧붙이지 마세요. 출처 줄 형식은 같습니다.")

    def _collection_texts(self):
        """every chunk text of the collection being asked (for the out-of-vocabulary check)"""
        out, off = [], None
        while True:
            pts, off = self.qc.scroll(self.col, limit=256, offset=off, with_payload=["content"], with_vectors=False)
            out += [p.payload["content"] for p in pts]
            if off is None: return out

    def explain(self, q):
        """explanation question ('왜 / 어떻게 / 역할 …', or only a term like '복수기'): the one-sentence answer format drops points the chunks give"""
        q = re.sub(r"\s*\([^)]*\)\s*$", "", q).strip()                          # the expansion '(원자로냉각재펌프)' is not part of the question
        if re.search(r"그림|보여|생겼|사진|도면", q): return False                   # figure requests keep their own format
        return bool(self.EXPLAIN.search(q)) or (len(q) <= 15 and not re.search(r"[?？]|몇|얼마|뭐|무엇|어디|언제|누구|어느|알려|\d|[줘야해돼니까요]$", q))

    def messages(self, q, chunks):
        ctx = "\n".join(c["content"] for c in chunks)
        return [{"role": "system", "content": DIFY_CONTEXT.format(context=ctx) + "\n" + self.prompt + (self.EXPLAIN_NOTE if self.explain(q) else "")}, {"role": "user", "content": q}]

    def ask(self, q, jev=False, history=None, books=None):
        """jev=True adds the judgment layer (judge.py): J1/J2 choose the chunks and may refuse, J3 checks the answer's sentences."""
        t0 = time.time()
        import clarify, followup, coverage
        asked, how = q, ""
        if history: q, how = followup.resolve(q, history, CFG["llm"])        # multi-turn: a follow-up becomes a standalone question
        steps = {"resolve_s": round(time.time() - t0, 2)}; stages = []        # trace for the admin dashboard: time per step, the answer after each step
        def stage(name, text):
            if not stages or stages[-1][1] != text: stages.append([name, text])
        if clarify.ambiguous_term(q) or (clarify.points_at_nothing(q) and not coverage.missing(q, self.AF.colloq_terms(q))) or clarify.missing_subject(q):          # only an attribute, no owner: ask back instead of picking a value (Day 4)
            return {"question": q, "query": q, "asked": asked, "resolved_by": how, "answer": clarify.ambiguous_term(q) or (clarify.ask_which(q) if clarify.points_at_nothing(q) and not clarify.ambiguous_term(q) and not clarify.missing_subject(q) else clarify.ask_back(q)), "raw": "", "refused": False, "asked_back": True, "chunks": [], "jev": None, "candidates": [], "cited": [], "figpages": [],
                    "evidence": [], "search_ms": 0, "sec": round(time.time() - t0, 1), "prompt_tokens": None, "gen_tokens": None, "steps": steps, "stages": [["되물음", clarify.ambiguous_term(q) or (clarify.ask_which(q) if clarify.points_at_nothing(q) and not clarify.ambiguous_term(q) and not clarify.missing_subject(q) else clarify.ask_back(q))]]}
        import coverage
        coverage.bind((self.col, self.qc.count(self.col).count), self._collection_texts)      # key includes the chunk count: documents added later change the word list
        miss = coverage.missing(q, self.AF.colloq_terms(q))
        if miss:                                # the question asks for something the textbook never mentions (kV, 냉각탑, 가격 …): refuse without the model
            ans = "문서에서 찾을 수 없습니다."
            return {"question": q, "query": q, "asked": asked, "resolved_by": how, "answer": ans, "raw": "", "refused": True, "asked_back": False, "chunks": [], "jev": None, "candidates": [], "cited": [], "figpages": [],
                    "evidence": [], "search_ms": 0, "sec": round(time.time() - t0, 1), "prompt_tokens": None, "gen_tokens": None, "steps": steps, "stages": [["교재에 없는 말: " + ", ".join(miss), ans]], "not_in_doc": miss}
        sr = self.search(q, books=books)
        sent = [s for s in re.split(r"(?<=[?.])\s+", q.strip()) if s]
        if len(sent) > 1 and self.AF.FIGQ.search(q):          # 'A는? B 그림도 보여줘': the figure sentence is searched on its own, and its best figure chunk joins the ones found for the whole question
            figpart = " ".join(s for s in sent if self.AF.FIGQ.search(s))
            if figpart != q:
                extra = [c for c in self.search(figpart, books=books)["chunks"] if self.AF.FIGBLK.search(c.get("content", "")) and c["page"] not in {x["page"] for x in sr["chunks"]}]
                if extra: sr["chunks"] = sr["chunks"] + extra[:1]
        halves = [h.strip() for h in re.split(r"(?<=[가-힣\d)])(?:와|과|및)\s+|,\s+", q.strip().rstrip("?")) if len(h.strip()) >= 4]
        if os.environ.get("RAG_SPLIT") == "1" and len(halves) == 2 and re.search(r"(?:은|는|가|인가요|나요|까요|알려줘)$", q.strip().rstrip("?").strip()):   # 'A와 B는?': each half is searched on its own, its best chunk joins the ones found for the whole question
            for h in halves:
                have = {x["page"] for x in sr["chunks"]}
                extra = [c for c in self.search(h, books=books)["chunks"][:2] if c["page"] not in have]
                if extra: sr["chunks"] = sr["chunks"] + extra[:1]
        L = CFG["llm"]; opts = {"temperature": L["temperature"], "num_predict": L["num_predict"]}
        if L.get("num_ctx"): opts["num_ctx"] = L["num_ctx"]
        chunks, enough, log, r = sr["chunks"], True, None, {}
        if jev:
            import judge as JG
            t = time.time(); chunks, enough, log = JG.gather(L, sr["query"], sr["chunks"], sr["candidates"]); steps["judge_before_s"] = round(time.time() - t, 2)
        t = time.time()
        if enough:
            r = _post(L["url"] + "/api/chat", {"model": L["model"], "messages": self.messages(sr["query"], chunks), "stream": False, "options": opts}, timeout=900)
        raw = r["message"]["content"].split("</think>")[-1].strip() if r else "문서에서 찾을 수 없습니다."
        steps["llm_s"] = round(time.time() - t, 2); t = time.time()
        stage("LLM 원래 답" if r else "근거 부족으로 답하지 않음", raw)
        ans = self.AF.fix_figure(q, raw, chunks); stage("그림 처리", ans)
        ans = self.AF.fix_units(ans, chunks); stage("단위 고침", ans)
        import evidence as EV
        refused = bool(re.search(r"찾을\s*수\s*없", ans))
        if jev and not refused: ans, refused = JG.check_answer(L, sr["query"], ans, chunks, log); stage("판정: 근거 없는 문장 뺌", ans)
        pages = list(dict.fromkeys(c["page"] for c in chunks if c["page"]))
        if refused: ans = "문서에서 찾을 수 없습니다."; stage("거절 문구만 남김", ans)      # nothing else the model added around a refusal is shown, and it has no source page
        cited, ev, figpages = [], [], []
        try:
            if pages and not refused:
                ch = [(c["page"], c["content"]) for c in chunks if c["page"]]
                ans, tpages = EV.fix_table_pages(ans, ch)
                cited = list(dict.fromkeys(tpages[:3] + EV.source_pages(q, ans, ch)))
                cited = EV.add_value_pages(q, ans, ch, cited)
                ans = EV.fix_citation(ans, pages, cited, EV.page_strength(q, ans, ch)[cited[0]] >= 0.6); stage("출처 쪽 고침", ans)
                cited, parts = EV.combined(q, ans, ch, cited)
                ev = (EV.locate_clauses(parts) if parts else []) or EV.locate(q, ans, cited)
                if not parts: cited, ev = EV.prune(q, ans, cited, ev)
                else: ev += EV.locate(q, ans, [p for p in cited if p not in {e["page"] for e in ev}])      # clause highlight covered only some source pages: the others (a table page) get the ordinary one
                ev.sort(key=lambda e: cited.index(e["page"]) if e["page"] in cited else 99)
                ans, cited, ev, figpages = EV.figure_sources(ans, ch, cited, ev); stage("그림 출처 고침", ans)
        except Exception: ev = []; cited = cited or ([] if refused else EV.cited_pages(ans, pages))      # highlights are a bonus: never break the answer
        return {"question": q, "asked": asked, "resolved_by": how, "asked_back": False, "query": sr["query"], "answer": ans, "raw": raw, "refused": refused, "chunks": chunks, "jev": log, "candidates": sr["candidates"], "cited": cited, "figpages": figpages, "evidence": ev,
                "search_ms": sr["ms"], "sec": round(time.time() - t0, 1), "prompt_tokens": r.get("prompt_eval_count"), "gen_tokens": r.get("eval_count"),
                "steps": {**steps, "search_s": round(sr["ms"] / 1000, 2), "post_s": round(time.time() - t, 2)}, "stages": stages, "prompt_file": CFG["prompt"]["file"], "model": L["model"]}


if __name__ == "__main__":
    E = Engine()
    if len(sys.argv) > 1 and sys.argv[1] == "index":
        print(E.index(sys.argv[2] if len(sys.argv) > 2 else CFG["chunks"]))
    elif len(sys.argv) > 2 and sys.argv[1] == "ask":
        r = E.ask(sys.argv[2]); print(r["answer"]); print([(c["rank"], c["page"], c["rerank"]) for c in r["chunks"]], r["sec"], "s")
    elif len(sys.argv) > 2 and sys.argv[1] == "search":
        r = E.search(sys.argv[2]); print(r["query"]); [print(c["rank"], c["page"], c["rerank"], c["dense_rank"], c["sparse_rank"], c["content"][:60].replace("\n", " ")) for c in r["candidates"]]


_SECTION, _CORE = {}, {}


def _sections_named(q):
    """sections whose system name appears in the question: '제2절 1차기기 냉각수계통' -> 기기냉각수, '제2절 원자로용기 및 내장품' -> 원자로용기 / 내장품"""
    if not _SECTION:
        for l in open(CFG["chunks"], encoding="utf-8"):
            r = json.loads(l); sec = r.get("section") or ""; _SECTION[r["id"]] = sec
            core = re.sub(r"^제\d+절\s*|\([^)]*\)|\s", "", sec)
            core = re.sub(r"^1차|개요$|계통$", "", core)
            names = [x for x in core.split("및") if len(x) >= 3] if "및" in core and not core.startswith("화학") else [core]
            if core and core != "계통": _CORE[sec] = names
    t = re.sub(r"\s", "", q)
    return {sec for sec, names in _CORE.items() if any(n in t for n in names)}
