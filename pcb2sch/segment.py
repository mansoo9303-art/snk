"""영상 분할: 동박(배선), 패드, 구멍(비아/스루홀) 마스크 만들기.

일반적인 녹색 솔더마스크 기판 기준:
  - 솔더마스크 아래 배선은 주변보다 밝게 보인다.
  - 노출된 패드는 은색(HASL, 채도 낮고 밝음) 또는 금색(ENIG)이다.
  - 구멍은 매우 어둡고 둥글다.
  - 실크스크린(흰 글씨)은 가는 선이므로 형태학적 열림 연산으로 걸러낸다.
"""
from __future__ import annotations

import cv2
import numpy as np


def _remove_small(mask: np.ndarray, min_area: int) -> np.ndarray:
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    keep = np.zeros(n, dtype=bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_area
    return (keep[labels] * 255).astype(np.uint8)


def pad_mask(img: np.ndarray, min_pad_px: int = 7) -> np.ndarray:
    """노출된 금속 패드(은색/금색) 마스크."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    silver = (s < 50) & (v > 170)
    gold = (h >= 12) & (h <= 35) & (s > 80) & (v > 120)
    mask = ((silver | gold) * 255).astype(np.uint8)
    # 가는 실크스크린 글씨 제거: 패드 최소 크기보다 가는 구조는 사라진다
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (min_pad_px, min_pad_px))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k)
    # 구멍이 뚫린 패드도 하나의 덩어리가 되도록 닫기
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    # 패드는 꽉 찬 원/사각형 → 볼록도(solidity)가 낮은 덩어리(글씨 잔재)는 버린다
    out = np.zeros_like(mask)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:
        area = cv2.contourArea(c)
        hull = cv2.contourArea(cv2.convexHull(c))
        if hull > 0 and area / hull > 0.85:
            cv2.drawContours(out, [c], -1, 255, -1)
    return out


def hole_mask(img: np.ndarray, pads: np.ndarray, max_v: int = 70) -> np.ndarray:
    """패드 안쪽의 어두운 원형 구멍 마스크 (비아/스루홀)."""
    v = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 2]
    dark = ((v < max_v) * 255).astype(np.uint8)
    near_pad = cv2.dilate(pads, np.ones((9, 9), np.uint8))
    dark &= near_pad
    out = np.zeros_like(dark)
    contours, _ = cv2.findContours(dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:
        area = cv2.contourArea(c)
        if area < 6:
            continue
        peri = cv2.arcLength(c, True)
        circularity = 4 * np.pi * area / (peri * peri + 1e-9)
        if circularity > 0.6:
            cv2.drawContours(out, [c], -1, 255, -1)
    return out


def copper_mask(
    img: np.ndarray,
    mode: str = "auto",
    min_area: int = 40,
    hsv_lo: tuple[int, int, int] | None = None,
    hsv_hi: tuple[int, int, int] | None = None,
) -> np.ndarray:
    """배선(동박) 마스크.

    mode:
      auto  - 밝기 기반 (솔더마스크 아래 배선이 더 밝다는 가정) + Otsu 이진화
      bare  - 코팅 없는 구리 기판 (주황색 구리 vs 갈색/노란 기재)
      hsv   - 사용자가 지정한 HSV 범위
    """
    if mode == "hsv":
        if hsv_lo is None or hsv_hi is None:
            raise ValueError("hsv 모드는 hsv_lo, hsv_hi 가 필요합니다")
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, np.array(hsv_lo), np.array(hsv_hi))
    elif mode == "bare":
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        mask = (((h <= 20) | (h >= 170)) & (s > 90) & (v > 90)).astype(np.uint8) * 255
    elif mode == "auto":
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        light = lab[:, :, 0]
        # 조명 불균일 보정: 큰 블러로 배경 밝기를 추정해서 뺀다
        bg = cv2.GaussianBlur(light, (0, 0), sigmaX=25)
        flat = cv2.subtract(light, bg)
        flat = cv2.normalize(flat, None, 0, 255, cv2.NORM_MINMAX)
        _, mask = cv2.threshold(flat, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    else:
        raise ValueError(f"알 수 없는 mode: {mode}")

    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    return _remove_small(mask, min_area)
