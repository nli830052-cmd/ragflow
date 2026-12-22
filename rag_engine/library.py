"""서가(여러 책): 엔진 안의 쪽 번호(책마다 1000씩 더함: 1047 = 1권 2부 47쪽)를 사용자에게 보일 이름으로 바꾸고, 쪽 이미지·그림 파일을 찾는다.
서가 파일은 scripts/build_library.py가 만든다 (config.yaml의 library). 서가가 없으면 책 한 권 그대로 동작한다."""
import json, os, re

_LIB = None


def books(path=None):
    global _LIB
    if _LIB is None:
        _LIB = json.load(open(path, encoding="utf-8")) if path and os.path.exists(path) else []
    return _LIB


def book_of(p):
    """engine page -> (book entry, page inside the book)"""
    p = int(p)
    for b in sorted(books(), key=lambda b: -b["base"]):
        if p > b["base"]: return b, p - b["base"]
    return None, p


def label(p):
    """1047 -> '1권 2부 47쪽' (no library: '47쪽')"""
    b, n = book_of(p)
    return f"{b['label']} {n}쪽" if b and len(books()) > 1 else f"{n}쪽"


def display(text):
    """'문서 1047쪽' / '[문서 1047쪽 그림]' in an answer -> '1권 2부 47쪽' / '[1권 2부 47쪽 그림]'"""
    if len(books()) < 2: return text
    return re.sub(r"문서 (\d+)쪽", lambda m: label(int(m.group(1))), text)


def page_file(p):
    """engine page -> original page image path"""
    b, n = book_of(p)
    return os.path.join(b["page_img"], f"p{n:03d}.jpg") if b else None
