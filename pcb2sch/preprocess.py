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
        if corners is not None:
            return warp_board(img, corners, width)
    if width and img.shape[1] != width:
        h = int(img.shape[0] * width / img.shape[1])
        img = cv2.resize(img, (width, h), interpolation=cv2.INTER_AREA)
    return img
