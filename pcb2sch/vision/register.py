"""앞면/뒷면 자동 정렬.

기판을 뒤집어 찍으면 뒷면 영상은 좌우(또는 상하)가 반전되고 위치·각도도 조금 틀어진다.
양면에서 모두 보이는 구멍(스루홀 패드, 비아, 고정 나사 구멍)의 중심점을 짝지어
'반전 + 회전 + 이동 + 배율' 변환을 RANSAC 으로 추정한다. 짝을 모르는 상태에서도 동작한다.
"""
from __future__ import annotations

import cv2
import numpy as np


def find_holes(img: np.ndarray, px_per_mm: float, min_d_mm: float = 0.25, max_d_mm: float = 4.0) -> np.ndarray:
    """어두운 원형 구멍(또는 금속 링 안쪽 구멍) 중심 목록 [N,2]."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    g = cv2.GaussianBlur(g, (5, 5), 0)
    _, dark = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    cnts, _ = cv2.findContours(dark, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cnts:
        area = cv2.contourArea(c)
        d = 2 * np.sqrt(area / np.pi) / px_per_mm
        if not (min_d_mm <= d <= max_d_mm):
            continue
        peri = cv2.arcLength(c, True)
        if peri == 0 or 4 * np.pi * area / peri ** 2 < 0.75:
            continue
        m = cv2.moments(c)
        out.append((m["m10"] / m["m00"], m["m01"] / m["m00"]))
    return np.array(out, np.float32).reshape(-1, 2)


def _nn_inliers(src: np.ndarray, dst: np.ndarray, m: np.ndarray, tol: float) -> tuple[np.ndarray, np.ndarray]:
    proj = src @ m[:, :2].T + m[:, 2]
    d = np.linalg.norm(proj[:, None, :] - dst[None, :, :], axis=2)
    j = d.argmin(axis=1)
    ok = d[np.arange(len(src)), j] < tol
    return ok, j


def register_points(top: np.ndarray, bottom: np.ndarray, bottom_width: float, tol: float = 6.0,
                    max_rot_deg: float = 5.0) -> tuple[np.ndarray, int]:
    """뒷면 점 → 앞면 좌표 변환행렬(2x3)과 일치한 점 개수.

    1) 뒷면을 좌우반전
    2) 회전각 후보별 이동량 투표로 거친 정렬 (짝을 몰라도 됨, 가려진 구멍·잡음 점에 강함)
    3) ICP: 최근접 짝으로 닮음변환을 반복 재추정
    """
    flip = np.float32([[-1, 0, bottom_width - 1], [0, 1, 0]])
    b = bottom @ flip[:, :2].T + flip[:, 2]
    if len(top) < 3 or len(b) < 3:
        raise ValueError("정렬에 쓸 구멍이 부족합니다 (최소 3개)")

    # 1) 거친 탐색: 회전각 후보마다 '모든 점 쌍의 이동량'을 투표 → 가장 많이 겹치는 이동량
    #    (기계에서 뒤집으므로 배율은 같고 각도 오차는 수 도 이내)
    center = b.mean(axis=0)
    best, best_n = None, -1
    for deg in np.arange(-max_rot_deg, max_rot_deg + 1e-6, 0.5):
        a = np.deg2rad(deg)
        r = np.float32([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        br = (b - center) @ r.T + center
        d = (top[None, :, :] - br[:, None, :]).reshape(-1, 2)
        keys = np.round(d / (2 * tol)).astype(np.int64)
        uniq, counts = np.unique(keys, axis=0, return_counts=True)
        k = counts.argmax()
        if counts[k] > best_n:
            t = d[(keys == uniq[k]).all(axis=1)].mean(axis=0)
            m = np.hstack([r, (center - r @ center + t)[:, None]]).astype(np.float32)
            best, best_n = m, int(counts[k])
    if best is None:
        raise RuntimeError("정렬 실패")
    # 2) ICP 다듬기: 최근접 짝 → 닮음변환 재추정 반복
    m = best
    for _ in range(10):
        ok, j = _nn_inliers(b, top, m, tol)
        if ok.sum() < 3:
            break
        m2, _ = cv2.estimateAffinePartial2D(b[ok], top[j[ok]], method=cv2.LMEDS)
        if m2 is None:
            break
        m = m2.astype(np.float32)
    ok, j = _nn_inliers(b, top, m, tol)
    # 반전과 합성: bottom 원좌표 → top 좌표
    full = m[:, :2] @ flip[:, :2]
    t = m[:, :2] @ flip[:, 2] + m[:, 2]
    return np.hstack([full, t[:, None]]).astype(np.float32), int(ok.sum())


def warp_bottom(bottom_img: np.ndarray, m: np.ndarray, top_shape: tuple[int, int]) -> np.ndarray:
    return cv2.warpAffine(bottom_img, m, (top_shape[1], top_shape[0]))
