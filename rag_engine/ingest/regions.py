"""쪽 안의 영역 분리: 글자 상자로 설명되지 않는 잉크(선·도형·사진·표 테두리)가 몰린 곳을 '그림 영역'으로 잡는다.
나머지 글자는 '문장 영역'. 문서·형식에 상관없이 쪽 이미지와 OCR 상자 위치만 쓴다."""
import cv2, numpy as np


def ink_mask(gray):
    """배경 보정 후 이진화: 잉크=255"""
    bg = cv2.medianBlur(cv2.resize(gray, None, fx=0.25, fy=0.25), 21); bg = cv2.resize(bg, (gray.shape[1], gray.shape[0]))
    b = cv2.threshold(cv2.divide(gray, bg, scale=255), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    return 255 - b


def detect(gray, boxes, min_area=0.04, min_side=0.06, pad=6, link=0.02):
    """반환: [(x0, y0, x1, y1), ...] 그림 영역(쪽 픽셀 좌표). boxes: OCR 글자 상자 4점 리스트"""
    H, W = gray.shape; ink = ink_mask(gray); tm = np.zeros_like(ink)
    for b in boxes: cv2.fillPoly(tm, [np.array(b, np.int32)], 255)
    tm = cv2.dilate(tm, np.ones((pad * 2 + 1, pad * 2 + 1), np.uint8))
    res = cv2.bitwise_and(ink, cv2.bitwise_not(tm))                      # 글자로 설명되지 않는 잉크
    res = cv2.morphologyEx(res, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))   # 점 잡음 제거
    k = max(3, int(link * W)); res = cv2.dilate(res, np.ones((k, k), np.uint8))   # 가까운 조각을 한 덩어리로
    n, lab, st, _ = cv2.connectedComponentsWithStats(res, 8); out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if w * h >= min_area * W * H and min(w, h) >= min_side * min(W, H): out.append((int(x), int(y), int(x + w), int(y + h)))
    return merge(out)


def merge(rs):
    rs = [list(r) for r in rs]; ch = True
    while ch:
        ch = False
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                a, b = rs[i], rs[j]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    rs[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]; rs.pop(j); ch = True; break
            if ch: break
    return [tuple(r) for r in rs]


def split_text(boxes, txts, regions):
    """글자 상자를 그림 영역 안/밖으로 나눈다. 반환: (밖 인덱스 목록, {영역번호: 안 인덱스 목록})"""
    outside, inside = [], {i: [] for i in range(len(regions))}
    for k, b in enumerate(boxes):
        cx = sum(p[0] for p in b) / 4; cy = sum(p[1] for p in b) / 4; hit = None
        for i, r in enumerate(regions):
            if r[0] <= cx <= r[2] and r[1] <= cy <= r[3]: hit = i; break
        (outside.append(k) if hit is None else inside[hit].append(k))
    return outside, inside
