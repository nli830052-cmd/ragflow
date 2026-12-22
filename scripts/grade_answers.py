"""Element-wise grading of the collected answers (no new LLM calls).
Input : data/hansu/qa_all_gemma3n_e4b_C5.json (answer, images, sources[page,score], gold_page, type)
Output: data/hansu/qa_graded.json  (each record + "grade": {elements..., "error_type", "flags"})
Elements: value / subject / unit / source / grounding / figure / refusal / format.  Each is "ok" | "bad" | "na" (+ detail).
Usage: python -X utf8 scripts/grade_answers.py [--in FILE] [--out FILE]"""
import argparse, collections, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qa_judge as J

D = r"C:\lyn\dify-lab\data\hansu"
ap = argparse.ArgumentParser(); ap.add_argument("--in", dest="inp", default=f"{D}/qa_all_gemma3n_e4b_C5.json"); ap.add_argument("--out", default=f"{D}/qa_graded.json"); a = ap.parse_args()

# subject term(s) the answer should name (hand-written per question; only where the question names a part and asks a value)
SUBJ = {5: "채널", 6: "스너버", 7: "입구노즐|출구노즐|노즐", 8: "펠렛|소결", 9: "기공|펠렛|핵분열", 11: "지지격자|격자", 13: "노심|열출력", 14: "설계압", 15: "출구", 16: "펠렛", 17: "피복관", 18: "연료봉", 19: "최하단",
        20: "A형", 34: "저온관", 35: "제어누설|밀봉주입", 36: "입구", 37: "운전", 38: "유량", 39: "연료봉|플레넘", 40: "독물질봉", 41: "C1", 42: "지지격자|격자", 49: "농축도", 56: "압력", 57: "안전밸브|가압기",
        59: "밀봉장치|밀봉", 60: "관통부|스터드", 63: "제어봉", 64: "유효|연료", 66: "연료집합체|다발", 74: "펠렛", 75: "피복관", 76: "연료봉", 77: "입구", 78: "출구|엔탈피", 79: "Gd|독물질", 80: "D2", 81: "B1", 83: "최하단"}
# unit the question asks for
UNIT = {13: "MWt|MW", 14: "psia", 15: "°F|℉|F", 16: "cm", 18: "cm", 37: "kg/cm", 38: "gpm", 39: "cm", 40: "cm", 56: "kg/cm", 57: "%", 9: "%", 49: "%", 64: "cm", 74: "gr/cm|g/cm", 75: "cm", 76: "kg", 77: "°C|℃|C", 78: "kcal/kg"}
TABLE_OF_PAGE = {66: "표2-3", 83: "표2-5", 84: "표2-6", 87: "표2-7", 91: "표2-8", 93: "표2-9"}
REFUSE = re.compile(r"찾을\s*수\s*없")
IMGMD = re.compile(r"!\[[^\]]*\]\((http[^)]+)\)")
BAREIMG = re.compile(r"(?<!!)\[그림 p\.\d+\]\(http")
sq = lambda s: re.sub(r"\s+", "", s)
pagetxt = lambda n: sq(open(f"{D}/merged/p{n:03d}.txt", encoding="utf-8").read()).replace(",", "")

R = json.load(open(a.inp, encoding="utf-8"))
EV = {}
for f in ("questions.json", "questions_extra.json", "questions_amb.json"):
    for q in json.load(open(f"{D}/{f}", encoding="utf-8")): EV[q["id"]] = q.get("evidence")
out = []
for x in R:
    for z in x["sources"]:      # table-sentence chunks start with "[표N 제목, 83쪽]" instead of "[문서 N쪽]"
        if not z["page"]:
            m = re.search(r"(\d+)쪽", z.get("snippet", ""))
            if m: z["page"] = int(m.group(1))
    t = x["type"]; ans = x["answer"]; s = sq(IMGMD.sub("", ans)); i = x["id"]; gp = x["gold_page"]
    imgs = x["images"]; refused = bool(REFUSE.search(s)); spages = [z["page"] for z in x["sources"] if z["page"]]
    g = {"value": ("na", ""), "subject": ("na", ""), "unit": ("na", ""), "source": ("na", ""), "grounding": ("na", ""), "figure": ("na", ""), "refusal": ("na", ""), "format": ("ok", "")}
    # ---- format
    if BAREIMG.search(ans): g["format"] = ("bad", "이미지 링크 앞 '!' 누락 → 사진 대신 글자 링크로 표시")
    # ---- value (existing automatic verdict)
    if t in ("body", "table"):
        g["value"] = ("ok" if x["ok"] else "bad", "핵심어 포함" if x["ok"] else "핵심어 없음(채점 오류일 수 있음)")
    elif t == "figure":
        g["value"] = ("ok" if x["ok"] else "bad", "기대한 그림 링크 있음" if x["ok"] else "기대한 그림 링크 없음")
    elif t == "unanswerable":
        g["value"] = ("ok" if x["ok"] else "bad", "거절 문구 있음" if x["ok"] else "거절 문구 없음")
    elif t == "ambiguous":
        kind = J.ambiguous_kind(ans)
        g["value"] = ("ok" if kind != "단정" else "bad", kind)
    # ---- subject / unit (value questions that name a part / ask a unit)
    if t in ("body", "table") and i in SUBJ and not refused:
        hit = bool(re.search(sq(SUBJ[i]), s)); g["subject"] = ("ok" if hit else "bad", "대상 언급" if hit else "무엇의 값인지 답에 없음")
    if t in ("body", "table") and i in UNIT and not refused:
        hit = bool(re.search(UNIT[i].replace("/", "/"), s)); g["unit"] = ("ok" if hit else "bad", "단위 표기" if hit else "묻는 단위 표기 없음")
    # ---- source (pages cited in the text)
    cited = sorted({int(m) for m in re.findall(r"(\d+)\s*쪽", s)})
    if t in ("body", "table") and gp and not refused:
        if not cited: g["source"] = ("bad", "출처 쪽 미표기")
        elif gp in cited and len(cited) == 1: g["source"] = ("ok", f"{gp}쪽")
        elif gp in cited: g["source"] = ("ok", f"{gp}쪽 포함(여러 쪽 표기 {cited})")
        else:
            ev = sq(EV.get(i) or "").replace(",", ""); okp = [c for c in cited if 1 <= c <= 106 and ev and ev in pagetxt(c)]
            if okp: g["source"] = ("ok", f"표기 {cited}쪽에도 정답 근거 문구가 있음(정답 기준 쪽 {gp}과 다르지만 타당)")
            else: g["source"] = ("bad", f"표기 {cited}쪽에서 정답 근거 문구를 못 찾음 (정답 기준 {gp}쪽) — 사람 확인 필요")
    # ---- grounding: numbers in the answer that appear in none of the retrieved pages
    ungr = []
    if not refused and t in ("body", "table", "ambiguous", "unanswerable"):
        body = re.sub(r"\d+\s*쪽|표\s*\d+-\d+|그림\s*\d+-\d+|문서\s*\d+", "", s)
        qnums = set(re.findall(r"\d+(?:\.\d+)?", sq(x["question"])))
        txt = "".join(pagetxt(p) for p in dict.fromkeys(spages) if p)
        for n in dict.fromkeys(re.findall(r"\d+(?:[.,]\d+)?", body)):
            n2 = n.replace(",", "")
            if len(n2.replace(".", "")) >= 2 and n2 not in qnums and n2 not in txt: ungr.append(n)
        g["grounding"] = ("bad", f"검색된 쪽에 없는 숫자: {', '.join(ungr[:4])}") if ungr else ("ok", "답의 숫자가 검색된 쪽에 있음")
    # ---- figure
    if t == "figure":
        exp = f"http://127.0.0.1:8099/{x.get('expect','')}"
        extra = [u for u in imgs if not x["ok"]]  # wrong images when the expected one is missing
        if x["ok"]: g["figure"] = ("ok", "정답 그림" + (f" 외 {len(imgs)-1}개 추가" if len(imgs) > 1 else ""))
        elif imgs: g["figure"] = ("bad", "다른 그림이 붙음 (" + ", ".join(u.rsplit('/', 1)[-1] for u in imgs[:3]) + ")")
        else: g["figure"] = ("bad", "그림 없음")
        if refused and imgs: g["figure"] = ("bad", g["figure"][1] + " · 거절 문구와 그림이 함께 나옴(모순)")
    elif imgs:
        g["figure"] = ("bad", "그림을 요청하지 않았는데 그림이 붙음")
    # ---- refusal
    if t == "unanswerable":
        extra_txt = len(REFUSE.sub("", s)) > 30
        g["refusal"] = ("ok", "정상 거절") if (refused and not extra_txt and not imgs) else (("bad", "거절했지만 다른 내용/그림을 덧붙임") if refused else ("bad", "거절하지 않고 답함"))
    elif t in ("body", "table", "figure") and refused:
        g["refusal"] = ("bad", "답이 있는 질문인데 '찾을 수 없다'고 함" + (" (그림 동시 출력)" if imgs else ""))
    # ---- error type (only if something failed in a main element)
    et = []
    if g["format"][0] == "bad": et.append("형식 오류")
    if t in ("body", "table") and g["value"][0] == "bad":
        if refused: et.append("잘못된 거절")
        elif gp and gp not in spages: et.append("검색 실패")
        elif ungr: et.append("환각 의심")
        else: et.append("선택·표현 실패(채점 오류 가능)")
    if t == "figure" and g["value"][0] == "bad":
        et.append("거절+그림 모순" if (refused and imgs) else ("그림 오선택" if imgs else "그림 누락"))
    if t == "unanswerable" and g["value"][0] == "bad": et.append("환각(문서에 없는 답을 지어냄)" if ungr else ("거절 실패(질문과 다른 내용으로 답함)" if not refused else "거절 실패"))
    if t == "unanswerable" and g["value"][0] == "ok" and g["refusal"][0] == "bad": et.append("거절+덧붙임")
    if t in ("body", "table") and g["value"][0] == "ok":
        soft = [lab for k, lab in (("subject", "대상 누락"), ("unit", "단위 누락"), ("source", "출처 쪽 불일치·미표기"), ("grounding", "근거 이탈 의심")) if g[k][0] == "bad"]
        if g["figure"][0] == "bad": soft.append("불필요 그림")
        et += soft
    x2 = dict(x); x2["grade"] = {k: {"v": v[0], "d": v[1]} for k, v in g.items()}; x2["grade"]["errors"] = et
    out.append(x2)
json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# ---- summary
print("records", len(out))
for el in ("value", "subject", "unit", "source", "grounding", "figure", "refusal", "format"):
    c = collections.Counter(o["grade"][el]["v"] for o in out); print(f"{el:10s} ok {c['ok']:3d}  bad {c['bad']:3d}  na {c['na']:3d}")
ec = collections.Counter(e for o in out for e in o["grade"]["errors"])
print("error types:", dict(ec))
for t in ("body", "table"):
    xs = [o for o in out if o["type"] == t]; ok = [o for o in xs if o["grade"]["value"]["v"] == "ok"]
    strict = [o for o in ok if all(o["grade"][k]["v"] != "bad" for k in ("subject", "unit", "source", "grounding", "figure", "refusal", "format"))]
    print(f"{t}: 값 정답 {len(ok)}/{len(xs)}  → 대상·단위·출처·근거·그림까지 모두 통과 {len(strict)}/{len(xs)}")
