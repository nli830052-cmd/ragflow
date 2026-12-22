"""Summary table image for the offline re-run note."""
from PIL import Image, ImageDraw, ImageFont
OUT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-26 우리방식 오프라인 재실행\첨부\01_오프라인_확인_요약.png"
import os; os.makedirs(os.path.dirname(OUT), exist_ok=True)
FN = r"C:\Windows\Fonts\malgun.ttf"; FB = r"C:\Windows\Fonts\malgunbd.ttf"
f = ImageFont.truetype(FN, 14); fb = ImageFont.truetype(FB, 14); ft = ImageFont.truetype(FB, 18)
rows = [("구성요소", "어떻게 확인했나", "결과", "상태"),
        ("OCR (RapidOCR)", "외부 네트워크를 막고 106쪽을 새로 OCR", "기존 결과와 글줄 106/106쪽 완전 동일", "확인"),
        ("레이아웃 (Docling)", "네트워크 없는 컨테이너에서 10쪽 실행", "그림·표 사각형이 기존과 동일(겹침 1.0)", "확인*"),
        ("임베딩 (bge-m3, TEI)", "인터넷이 막힌 내부 네트워크의 컨테이너", "벡터가 기존 서버와 동일(코사인 1.0)", "확인*"),
        ("리랭커 (bge-reranker-v2-m3)", "같은 내부 네트워크", "점수가 기존 서버와 동일", "확인*"),
        ("합본 만들기", "외부 네트워크를 막고 3쪽(16, 26, 70) 재생성", "기존 합본 쪽과 완전 동일", "확인"),
        ("LLM (Ollama, gemma3n)", "생성 중 Ollama 프로세스의 연결을 관찰", "외부 연결 없음(로컬만). 차단 상태 실행은 아님", "부분 확인"),
        ("Dify", "확인하지 않음", "플러그인 설치·갱신, 외부 호출 여부 미확인", "미확인"),
        ("kordoc (비교용)", "네트워크 차단 + OFFLINE 플래그로 106쪽", "정상 변환(모델 선다운로드 필요)", "확인")]
W = [210, 400, 330, 90]; rh = 34; Wt = sum(W) + 20; H = 52 + rh * len(rows) + 40
im = Image.new("RGB", (Wt, H), "white"); d = ImageDraw.Draw(im); d.text((10, 10), "우리 방식 오프라인 재실행: 구성요소별 확인 결과", font=ft, fill="#111")
col = {"확인": "#d9f2d9", "확인*": "#d9f2d9", "부분 확인": "#fff3c4", "미확인": "#fbd0d0"}
y = 44
for i, r in enumerate(rows):
    x = 10
    for j, (t, w) in enumerate(zip(r, W)):
        fill = "#dfe6f3" if i == 0 else (col.get(r[3], "white") if j == 3 else ("white" if i % 2 else "#f7f9fc"))
        d.rectangle([x, y, x + w, y + rh], fill=fill, outline="#9ab"); d.text((x + 6, y + 8), t, font=fb if i == 0 or j == 0 else f, fill="#111"); x += w
    y += rh
d.text((10, y + 8), "* 컨테이너 시험은 Docling 10쪽 / 임베딩 3문장·리랭커 1쌍 표본. 전체를 네트워크 없이 처음부터 끝까지 한 번에 돌린 것은 아님", font=f, fill="#666")
im.save(OUT); print("saved")
