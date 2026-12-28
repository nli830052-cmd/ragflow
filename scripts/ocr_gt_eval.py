"""Ground truth (hand-transcribed from the scan images by Claude; NOT yet reviewed by the user) + OCR scoring.
Metrics (whitespace removed everywhere):
  CER          Levenshtein(GT_text, OCR) / len(GT_text)   -- order-sensitive, reported only for pure-text pages (p26, p30)
  bigram_recall share of GT_text character bigrams found in the OCR output -- order-insensitive, all pages
  label_recall  share of GT label tokens found in the OCR output (figure/table labels)
Usage: python -X utf8 scripts/ocr_gt_eval.py   -> data/hansu/gt_scores.json + prints table"""
import json, re, statistics

D = r"C:\lyn\dify-lab\data\hansu"
GT = {
    26: ("""격납건물퍼지계통은 대용적 퍼지계통, 소용적 퍼지계통 및 원자로냉각재상실사고 후 퍼지계통으로 구성된다. 대용적 퍼지계통은 핵연료재장전 작업 중 격납건물의 대기정화를 위하여 사용하고, 소용적 퍼지계통은 발전소의 정상운전 및 정지기간 동안 격납건물의 대기정화를 위하여 사용하는 계통이다. 원자로냉각재상실사고 후 퍼지계통은 사고 후 정화기능을 보조하기 위하여 원자로냉각재상실사고 후에 운전하여 격납건물 대기의 가소성기체를 제거할 수 있다.
나. 안전주입계통
안전주입계통의 목적은 원자로냉각재계통에 사고가 발생하여 압력이 낮아질 때 노심을 냉각하는 수단으로 사용된다. 냉각재상실사고, 주증기관파열사고, 주급수관파열사고와 증기발생기관파열사고 등이 발생하였을 때 안전주입이 일어날 수 있다.
안전주입계통은 능동적으로 작동하는 고압안전주입계통과 저압안전주입계통이 있고, 수동적으로 작동하는 안전주입탱크로 구성되어 있다. 개략적인 구성은 [그림 1-7]과 같다. 동작초기 이들 계통은 붕산수원을 핵연료재장전수탱크(RWT)로부터 취하는데 핵연료재장전수탱크의 수위가 감소하여 재순환작동신호(RAS)가 발생하면 저압안전주입계통은 자동정지하여 고압안전주입계통만이 안전주입기능을 수행하게 된다. 수동부인 안전주입탱크는 각 냉각재계통의 저온관(4개)에 연결되어 냉각재계통 압력이 탱크압력(질소 압력) 이하로 감소하면 탱크 내의 붕산수는 압력차이에 의해 자동으로 주입된다. 정상시 안전주입탱크는 질소에 의해 약 42kg/㎠의 압력으로 가압되어 있다.
- 21 -""", []),
    30: ("""체를 노심으로 삽입하기 위하여 사용된다.
이것은 부하상실시 발생하는 과도현상 기간 동안 원자로정지나 안전밸브의 개방 없이 증기우회제어계통과 급수제어계통이 핵증기공급계통을 안정한 상태로 유지하도록 해준다.
나. 원자로보호계통
예상 운전과도상태나 사고의 결과를 허용기준 이내로 제한하기 위해 안전관련 운전변수들을 계속 감시하여 미리 설정된 값에 도달하면 자동적으로 원자로를 정지시킨다. 원자로 운전을 허용할 수 있는 영역을 출력, 압력, 유량, 축방향출력 분포와 냉각재 온도 등 계측이 가능한 운전변수들에 의해 정의하고, 원자로의 운전상태가 이 영역을 벗어나면 자동적으로 정지시킨다. 보통의 경우 안전채널은 네 개의 독립된 채널을 설치하여 선정된 운전변수들을 감시한다. 원자로보호계통 논리(Logic)는 하나의 운전변수에 대해 두 개 이상의 신호가 설정치에 도달할 때에는 보호신호가 작동하도록 설계되어 있다. 만약 이러한 경우가 발생하면, 제어봉구동장치로 공급되는 전원이 차단되고 제어봉집합체들은 중력으로 노심 속으로 삽입되어 원자로를 정지시킨다. 2/4 동시논리는 보수 및 운전시험시 한 채널을 우회시킴으로써 2/3 동시논리로 전환될 수 있다. 원자로보호신호는 제어봉집합체 인출금지신호를 제외하고 수동 및 자동 제어계통들로부터 독립적이며 분리되어 있다.
실제로 사용하고 있는 원자로보호신호는 다음과 같다.
가변 과출력(급격한 정반응도 삽입사고시 노심보호)
고-대수 출력(원자로 정지상태에서 임계사고시 연료와 원자로냉각재계통 압력경계의 건전성 확보)
고국부출력밀도(핵연료 건전성 보호)
저핵비등이탈률(DNB 방지)
가압기 고압력(원자로냉각재계통 압력경계의 건전성 확보)
가압기 저압력(저 핵비등이탈률 정지신호 보조, 원자로냉각재 재고량 감소 사고 및 2차계통에 의한 과도한 냉각 사고시 원자로를 정지시키고 공학적안전계통 보조)
- 25 -""", []),
    63: ("""원자로용기 몸통에는 두껍고 구배가 형성되어 있는 6개의 입·출구 노즐이 있다. 이중 4개의 입구관 내경은 30"(76.2cm)이고, 2개의 출구관 내경은 42"(106.7cm)이다.
각 출구노즐 주변의 원자로용기 내부로 돌출된 환형 턱(Boss)은 노심지지통면과 맞닿아서 고온과 저온지역을 분리시켜주며 약간의 틈을 둠으로서 열팽창이 허용되고 노심 우회유량이 적절하게 조절된다.
원자로용기 몸통의 하부 내부에 있는 6개의 스너버(Snubber)들은 노심지지통(CSB)의 반경반향 변위를 제한하며, 원자로용기 내면의 노심 부분에는 감시시편 캡슐 홀더가 위치하며, 냉각재 입·출구 배관을 비롯한 이상의 모든 구성품들은 용접으로 부착되었다.
원자로용기와 헤드플랜지 사이에는 2개의 은도금(Coating)된 인코넬 재질의 "O"
[그림 2-11] 원자로용기 및 노심지지통과 출구노즐 접촉부
- 56 -""", ["CSB", "RV", "GAP", "Typically", "0.1", "Inch", "Reactor", "Vessel/Internals", "Interface", "(CSB", "Vessel", "Outlet", "Nozzles)"]),
    70: ("""하여 삽입됨으로서 상호 정렬된다. 노심통의 상부에는 두 개의 출구노즐이 있는데 압력용기 노즐부위와 잘 접촉되어 있어 입구노즐에서 출구노즐로의 냉각재 누설유량을 최소화시킨다. 노심지지통의 자체하중은 그 상부에서 지지됨으로써 냉각재의 흐름에 의한 구조물 내부에서의 진동이 증가할 수 있다. 따라서 진폭제한 장치로 스너버(Snubbers)가 노심지지통 하단의 외부에 설치되어 있다. 스너버는 노심통 주위에 균등한 간격으로 6개가 있으며, 원자로용기 측의 상대 러그(Lugs)들과 요철 조합형태로 되어있어 원주방향 또는 뒤틀림에 의한 잉여운동 및 진동크기를 최소화 한다. 조립과정에서 내부구조물이 압력용기 내 하단에 장착되면서 원자로용기 측의 러그들은 노심지지통의 러그들과 축 방향으로 맞춰진다. 노심지지통의 반경방향 및 축 방향 팽창은 약간 허용되지만 측면(원주방향)운동은 제한되는 것이다. 원자로용기 측 러그(쉼 : Shims)들은 볼트로 조여져 부착되며, 노심지지통 측의 러그들은 마모를 줄이기 위해 스텔라이트(Stellite)로 된 경화표면(Hardface)으로 되어 있다.
[그림 2-17] 원자로용기와 노심지지통 스너버 집합체
- 63 -""", ["Snubber", "Lug", "(IS)", "Core", "Support", "Barrel", "Lower", "Cylinder", "(Class", "CS)", "Lug", "Hardface", "Surface", "(IS)", "Core", "Stabilizing", "Pin", "(4", "Required)", "Socket", "Head", "Cap", "Screw", "Shim", "Reactor", "Vessel", "(Class", "1)", "CORE", "SUPPORT", "BARREL", "SNUBBER"]),
    93: ("""[표 2-9] 초기노심 연료집합체 장전 현황
연료집합체 형태 수 량 U-235 농축도(w/o) 연료집합체당 연료봉수 연료집합체당 독물질봉 수 Gd2O3 농축도(w/o)
A 45 1.29 236 - -
B 20 2.35 236 - -
B1 8 44 2.36 / 1.28 176 / 52 8 4
B2 16 2.36 232 4 4
C 12 44 2.90 / 2.36 184 / 52 - -
C1 32 2.90 / 2.35 176 / 52 8 4
D 12 44 3.34 / 2.87 184 / 52 - -
D1 8 3.33 / 2.85 176 / 52 8 4
D2 24 3.33 / 2.90 128 / 100 8 4
- 177 - - - -
[그림 2-36] 일반적인 초기노심 장전모형
- 86 -""", ["Full", "Core", "Box", "Number", "Fuel", "Assembly", "ID"]),
}


def strip(s): return re.sub(r"\s+", "", s)


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def bigrams(s): return {s[i:i + 2] for i in range(len(s) - 1)}


out = {}
for n, (text, labels) in GT.items():
    open(f"{D}/gt/p{n:03d}.txt", "w", encoding="utf-8").write(text) if __import__("os").makedirs(f"{D}/gt", exist_ok=True) is None else None
    g = strip(text)
    row = {}
    for kind in ("bin", "raw"):
        o = strip(open(f"{D}/ocr30_{kind}/p{n:03d}.txt", encoding="utf-8").read())
        r = {"bigram_recall": round(len(bigrams(g) & bigrams(o)) / len(bigrams(g)), 3)}
        if n in (26, 30): r["CER"] = round(lev(g, o) / len(g), 3)
        if labels: r["label_recall"] = round(sum(1 for t in labels if strip(t).lower() in o.lower()) / len(labels), 3)
        row[kind] = r
    out[n] = row
json.dump(out, open(f"{D}/gt_scores.json", "w"), indent=1)
for n, row in out.items(): print(n, "bin", row["bin"], "| raw", row["raw"])
