"""사진 전처리: 기판 영역 찾기 + 원근(기울기) 보정."""
from __future__ import annotations

import cv2
import numpy as np


def order_corners(pts: np.ndarray) -> np.ndarray:
    """네 꼭짓점을 좌상, 우상, 우하, 좌하 순서로 정렬."""
    pts = pts.reshape(4, 2).astype(np.float32)
    s = pts.sum(axis=1)
    d = np.diff(pts, axis=1).ravel()
    return np.array(
        [pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]],
        dtype=np.float32,
    )


def find_board_corners(img: np.ndarray, min_area_ratio: float = 0.2) -> np.ndarray | None:
    """배경 위에 놓인 사각형 기판의 네 꼭짓점을 찾는다. 못 찾으면 None."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (7, 7), 0)
    edges = cv2.Canny(blur, 30, 100)
    edges = cv2.dilate(edges, np.ones((5, 5), np.uint8))
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    biggest = max(contours, key=cv2.contourArea)
    if cv2.contourArea(biggest) < min_area_ratio * img.shape[0] * img.shape[1]:
        return None
    peri = cv2.arcLength(biggest, True)
    approx = cv2.approxPolyDP(biggest, 0.02 * peri, True)
    if len(approx) != 4:
        rect = cv2.minAreaRect(biggest)
        approx = cv2.boxPoints(rect)
    return order_corners(np.asarray(approx))


def find_board_corners_green(img: np.ndarray, min_area_ratio: float = 0.15) -> np.ndarray | None:
    """녹색 솔더마스크 영역으로 기판 네 꼭짓점 찾기 (나무 책상, 손 등 복잡한 배경에 강함)."""
    small = 1000 / max(img.shape[:2])
    s = cv2.resize(img, None, fx=small, fy=small, interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(s, cv2.COLOR_BGR2HSV)
    green = cv2.inRange(hsv, (35, 40, 30), (90, 255, 255))
    green = cv2.morphologyEx(green, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))  # 부품·글씨 구멍 메우기
    green = cv2.morphologyEx(green, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    cnts, _ = cv2.findContours(green, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None
    c = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(c) < min_area_ratio * s.shape[0] * s.shape[1]:
        return None
    # 네 변을 직선으로 맞춘 뒤 교점을 꼭짓점으로 쓴다:
    # 커넥터에 가려 모서리가 잘려 보여도, 각 변에서 가장 긴 직선 구간이 실제 기판 변이다.
    # 볼록껍질의 변 중 '실제 녹색 경계 점이 많이 붙어 있는' 변을 고른다 (가려진 곳을 건너뛰는 현은 지지 점이 적음)
    hull = cv2.convexHull(c).reshape(-1, 2).astype(np.float64)
    boundary = c.reshape(-1, 2).astype(np.float64)
    cx, cy = hull.mean(axis=0)
    sides: dict[str, tuple[float, np.ndarray, np.ndarray]] = {}
    for i in range(len(hull)):
        p, q = hull[i], hull[(i + 1) % len(hull)]
        d = q - p
        seg_len = float(np.hypot(*d))
        if seg_len < 20:
            continue
        t = np.clip(((boundary - p) @ d) / seg_len ** 2, 0, 1)
        dist = np.linalg.norm(boundary - (p + t[:, None] * d), axis=1)
        on = boundary[dist < 3]
        length = float(np.ptp(on @ (d / seg_len))) if len(on) > 1 else 0.0  # 경계가 실제로 덮는 길이
        mid = (p + q) / 2
        horiz = abs(d[0]) > abs(d[1])
        key = ("top" if mid[1] < cy else "bottom") if horiz else ("left" if mid[0] < cx else "right")
        if key not in sides or length > sides[key][0]:
            sides[key] = (length, p, q)
    if len(sides) < 4:
        return order_corners(cv2.boxPoints(cv2.minAreaRect(hull.astype(np.float32))) / small)

    def intersect(a, b):
        (_, p1, p2), (_, p3, p4) = a, b
        d1, d2 = p2 - p1, p4 - p3
        den = d1[0] * d2[1] - d1[1] * d2[0]
        t = ((p3[0] - p1[0]) * d2[1] - (p3[1] - p1[1]) * d2[0]) / den
        return p1 + t * d1

    pts = np.array([intersect(sides["top"], sides["left"]), intersect(sides["top"], sides["right"]),
                    intersect(sides["bottom"], sides["right"]), intersect(sides["bottom"], sides["left"])])
    return order_corners(pts.astype(np.float32) / small)


def warp_board(img: np.ndarray, corners: np.ndarray, width: int | None = None) -> np.ndarray:
    """꼭짓점 기준으로 기판을 정면에서 본 직사각형 이미지로 펼친다."""
    tl, tr, br, bl = corners
    w = int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl)))
    h = int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr)))
    if width:
        h = int(h * width / w)
        w = width
    dst = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32)
    m = cv2.getPerspectiveTransform(corners, dst)
    return cv2.warpPerspective(img, m, (w, h))


def normalize_board(img: np.ndarray, warp: bool = True, width: int | None = 1600) -> np.ndarray:
    """기판을 찾아 펼치고 크기를 맞춘다. 기판을 못 찾으면 원본을 크기만 맞춰 반환."""
    if warp:
        corners = find_board_corners(img)
        if corners is None:
            corners = find_board_corners_green(img)
        if corners is not None:
            return warp_board(img, corners, width)
    if width and img.shape[1] != width:
        h = int(img.shape[0] * width / img.shape[1])
        img = cv2.resize(img, (width, h), interpolation=cv2.INTER_AREA)
    return img
