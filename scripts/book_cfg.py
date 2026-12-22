"""책 설정: 처리 단계 스크립트들이 책 파일·데이터 폴더·쪽수를 여기서 읽는다(환경변수 BOOK, 기본 b11 = 1권 1부).
1권 1부는 예전 폴더(data/hansu)를 그대로 쓰므로 예전 결과와 같다. 새 책은 BOOKS에 한 줄 추가.
  BOOK=b12 python -X utf8 scripts/figure_extract.py ..."""
import os
SRC = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료"
# skip: 검색에서 빼는 쪽 (원고 작성자 명단·개정 이력·참고문헌·판권·뒤표지: 교재 내용이 아니고 사람 이름이 있음)
BOOKS = {
    "b11": {"title": "신입계통기초 1권 1부", "pdf": rf"{SRC}\한수원_신입계통기초1(표준형)1.pdf", "data": r"C:\lyn\dify-lab\data\hansu", "kordoc": r"C:\lyn\kordoc-test\out\json", "front": 8, "doc": "원자력계통기초I", "img": "", "skip": []},
    "b12": {"title": "신입계통기초 1권 2부", "pdf": rf"{SRC}\한수원_신입계통기초1(표준형)2.pdf", "data": r"C:\lyn\dify-lab\data\books\b12", "kordoc": r"C:\lyn\kordoc-test\out\json_b12", "front": None, "doc": "원자력계통기초I-2", "img": "b12/", "skip": [203, 204, 205, 207, 208]},
    "b21": {"title": "신입계통기초 2권 1부", "pdf": rf"{SRC}\한수원_신입계통기초2(표준형)1.pdf", "data": r"C:\lyn\dify-lab\data\books\b21", "kordoc": r"C:\lyn\kordoc-test\out\json_b21", "front": None, "doc": "원자력계통기초II-1", "img": "b21/", "skip": []},
    "b22": {"title": "신입계통기초 2권 2부", "pdf": rf"{SRC}\한수원_신입계통기초2(표준형)2.pdf", "data": r"C:\lyn\dify-lab\data\books\b22", "kordoc": r"C:\lyn\kordoc-test\out\json_b22", "front": None, "doc": "원자력계통기초II-2", "img": "b22/", "skip": [145, 146, 147, 148]},
    "b31": {"title": "신입계통기초 3권 1부", "pdf": rf"{SRC}\한수원_신입계통기초3(표준형)1.pdf", "data": r"C:\lyn\dify-lab\data\books\b31", "kordoc": r"C:\lyn\kordoc-test\out\json_b31", "front": None, "doc": "원자력계통기초III-1", "img": "b31/", "skip": []},
    "b32": {"title": "신입계통기초 3권 2부", "pdf": rf"{SRC}\한수원_신입계통기초3(표준형)2.pdf", "data": r"C:\lyn\dify-lab\data\books\b32", "kordoc": r"C:\lyn\kordoc-test\out\json_b32", "front": None, "doc": "원자력계통기초III-2", "img": "b32/", "skip": [218, 219, 220, 221, 222, 223, 224]},
}
BOOK = os.environ.get("BOOK", "b11")
B = BOOKS[BOOK]
PDF, D, KJ = B["pdf"], B["data"], B["kordoc"]
IMG_URL = "http://127.0.0.1:8099/" + B["img"]   # 그림 주소 앞부분 (화면에서는 /figs/ 로 바뀜)
os.makedirs(D, exist_ok=True)


def pages():
    import fitz
    return fitz.open(PDF).page_count
