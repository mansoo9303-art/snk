"""현미경 타일 이어붙이기 (모자이크).

기계가 현미경을 격자로 옮겨가며 찍은 타일들을, 갠트리 좌표(대략 위치)로 먼저 놓고
이웃 타일과 겹치는 부분의 위상 상관(phase correlation)으로 위치를 미세 보정한 뒤 합친다.

  tiles: [(image, x_px, y_px), ...]   # x/y = 갠트리가 알려준 타일 왼쪽 위 위치(모자이크 픽셀 단위)
"""
from __future__ import annotations

import cv2
import numpy as np


def _overlap_shift(a: np.ndarray, b: np.ndarray, dx: int, dy: int, max_corr: int) -> tuple[float, float, float]:
    """b 가 a 기준 (dx, dy) 에 있다고 할 때, 겹친 영역으로 보정량을 구한다."""
    ha, wa = a.shape[:2]
    hb, wb = b.shape[:2]
    x0, y0 = max(0, dx), max(0, dy)
    x1, y1 = min(wa, dx + wb), min(ha, dy + hb)
    if x1 - x0 < 32 or y1 - y0 < 32:
        return 0.0, 0.0, 0.0
    ra = a[y0:y1, x0:x1]
    rb = b[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    ga = cv2.cvtColor(ra, cv2.COLOR_BGR2GRAY).astype(np.float32)
    gb = cv2.cvtColor(rb, cv2.COLOR_BGR2GRAY).astype(np.float32)
    win = cv2.createHanningWindow(ga.shape[::-1], cv2.CV_32F)
    (sx, sy), resp = cv2.phaseCorrelate(ga, gb, win)
    if abs(sx) > max_corr or abs(sy) > max_corr:
        return 0.0, 0.0, 0.0
    # b 의 내용이 (sx, sy) 만큼 밀려 보인다 → b 를 반대로 옮겨야 맞는다
    return -sx, -sy, resp


def refine_positions(tiles: list[tuple[np.ndarray, float, float]], max_corr: int = 40,
                     iterations: int = 3) -> list[tuple[float, float]]:
    """이웃 타일 쌍의 상대 보정량을 모아 반복적으로 위치를 조정 (첫 타일 고정)."""
    pos = [(float(x), float(y)) for _, x, y in tiles]
    n = len(tiles)
    pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            (ai, xi, yi), (aj, xj, yj) = tiles[i], tiles[j]
            if abs(xi - xj) < ai.shape[1] and abs(yi - yj) < ai.shape[0]:
                pairs.append((i, j))
    # 각 이웃 쌍의 '실제 상대 위치'를 측정한 뒤, 전체를 최소자승으로 한 번에 푼다 (첫 타일 고정).
    # 측정은 현재 추정 위치 기준이므로 몇 번 반복하면 더 정확해진다.
    for _ in range(iterations):
        rows, rhs_x, rhs_y, wts = [], [], [], []
        for i, j in pairs:
            dx = int(round(pos[j][0] - pos[i][0]))
            dy = int(round(pos[j][1] - pos[i][1]))
            sx, sy, w = _overlap_shift(tiles[i][0], tiles[j][0], dx, dy, max_corr)
            if w < 0.05:
                continue
            rows.append((i, j)); rhs_x.append(dx + sx); rhs_y.append(dy + sy); wts.append(w)
        if not rows:
            break
        a = np.zeros((len(rows) + 1, n))
        for r, (i, j) in enumerate(rows):
            a[r, j], a[r, i] = 1, -1
        a[-1, 0] = 1                                   # 첫 타일 고정
        w = np.sqrt(np.array(wts + [1e3]))[:, None]
        bx = np.array(rhs_x + [pos[0][0]])
        by = np.array(rhs_y + [pos[0][1]])
        xs = np.linalg.lstsq(a * w, bx * w[:, 0], rcond=None)[0]
        ys = np.linalg.lstsq(a * w, by * w[:, 0], rcond=None)[0]
        moved = max(abs(xs[k] - pos[k][0]) + abs(ys[k] - pos[k][1]) for k in range(n))
        pos = [(float(xs[k]), float(ys[k])) for k in range(n)]
        if moved < 0.2:
            break
    return pos


def compose(tiles: list[tuple[np.ndarray, float, float]], positions: list[tuple[float, float]] | None = None) -> np.ndarray:
    """가장자리로 갈수록 가중치가 줄어드는 블렌딩으로 합친다 (이음매 최소화)."""
    positions = positions or [(x, y) for _, x, y in tiles]
    x_min = min(x for x, _ in positions)
    y_min = min(y for _, y in positions)
    W = int(max(x - x_min + t.shape[1] for (t, _, _), (x, _) in zip(tiles, positions))) + 1
    H = int(max(y - y_min + t.shape[0] for (t, _, _), (_, y) in zip(tiles, positions))) + 1
    acc = np.zeros((H, W, 3), np.float32)
    wsum = np.zeros((H, W), np.float32)
    for (t, _, _), (x, y) in zip(tiles, positions):
        h, w = t.shape[:2]
        wy = np.minimum(np.arange(h) + 1, h - np.arange(h)).astype(np.float32)
        wx = np.minimum(np.arange(w) + 1, w - np.arange(w)).astype(np.float32)
        wt = np.outer(wy, wx)
        m = np.float32([[1, 0, x - x_min], [0, 1, y - y_min]])
        acc += cv2.warpAffine(t.astype(np.float32), m, (W, H)) * cv2.warpAffine(wt, m, (W, H))[..., None]
        wsum += cv2.warpAffine(wt, m, (W, H))
    return (acc / np.maximum(wsum, 1e-6)[..., None]).clip(0, 255).astype(np.uint8)


def stitch(tiles: list[tuple[np.ndarray, float, float]]) -> tuple[np.ndarray, list[tuple[float, float]]]:
    pos = refine_positions(tiles)
    return compose(tiles, pos), pos
