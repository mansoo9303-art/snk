"""패턴 분석 모듈 검증: 타일 이어붙이기, 앞뒷면 정렬, 픽셀 분류."""
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pcb2sch.vision import pattern, register, stitch  # noqa: E402


def _texture(h=900, w=1200, seed=0):
    """타일 정합 시험용 기판 비슷한 무늬 (배선, 패드, 글씨)."""
    rng = np.random.default_rng(seed)
    img = np.full((h, w, 3), (40, 110, 30), np.uint8)
    for _ in range(120):
        x1, y1 = rng.integers(0, w), rng.integers(0, h)
        x2, y2 = (x1 + rng.integers(-300, 300), y1) if rng.random() < .5 else (x1, y1 + rng.integers(-300, 300))
        cv2.line(img, (int(x1), int(y1)), (int(x2), int(y2)), (75, 175, 65), int(rng.integers(3, 8)))
    for _ in range(150):
        cv2.circle(img, (int(rng.integers(0, w)), int(rng.integers(0, h))), int(rng.integers(4, 10)), (60, 190, 230), -1)
    noise = rng.normal(0, 3, img.shape)
    return np.clip(img + noise, 0, 255).astype(np.uint8)


def test_stitch_recovers_gantry_error():
    big = _texture()
    rng = np.random.default_rng(1)
    th, tw, step = 400, 500, 350          # 타일 크기, 이동 간격 (겹침 30%)
    tiles, truth = [], []
    for ty in range(0, big.shape[0] - th + 1, 250):
        for tx in range(0, big.shape[1] - tw + 1, step):
            tiles.append((big[ty:ty + th, tx:tx + tw].copy(),
                          tx + (rng.normal(0, 8) if tiles else 0),   # 갠트리 위치 오차 ±8px
                          ty + (rng.normal(0, 8) if tiles else 0)))
            truth.append((tx, ty))
    pos = stitch.refine_positions(tiles)
    err = max(np.hypot(px - tx, py - ty) for (px, py), (tx, ty) in zip(pos, truth))
    before = max(np.hypot(x - tx, y - ty) for (_, x, y), (tx, ty) in zip(tiles, truth))
    assert err < 1.5, (before, err)
    mosaic = stitch.compose(tiles, pos)
    assert abs(mosaic.shape[1] - (truth[-1][0] + tw)) <= 3


def test_register_top_bottom():
    rng = np.random.default_rng(2)
    W = 2000
    top = rng.uniform([50, 50], [1950, 1450], (60, 2)).astype(np.float32)
    # 뒷면: 좌우반전 + 2도 회전 + 이동, 일부 구멍은 부품에 가려 안 보이고 잡음 점 추가
    ang = np.deg2rad(2.0)
    rot = np.float32([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
    flipped = np.c_[W - 1 - top[:, 0], top[:, 1]]
    bottom = flipped @ rot.T + np.float32([25, -18]) + rng.normal(0, 0.8, top.shape)
    bottom = np.vstack([bottom[:45], rng.uniform([0, 0], [2000, 1500], (10, 2))]).astype(np.float32)
    m, n = register.register_points(top, bottom, bottom_width=W)
    proj = bottom[:45] @ m[:, :2].T + m[:, 2]
    assert n >= 40
    assert np.abs(proj - top[:45]).max() < 3.0


def test_classify_synthetic_classes():
    img = np.full((200, 300, 3), (40, 110, 30), np.uint8)          # 바닥
    cv2.line(img, (10, 50), (290, 50), (75, 175, 65), 8)          # 배선
    cv2.circle(img, (150, 120), 8, (60, 190, 230), -1)            # 금색 패드
    cv2.rectangle(img, (200, 100), (280, 180), (25, 25, 25), -1)  # 검정 IC
    cv2.putText(img, "R1", (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (240, 240, 240), 2)  # 실크
    cls = pattern.classify(img, pattern.PatternParams(px_per_mm=10))
    assert cls[50, 150] == pattern.TRACE
    assert cls[120, 150] == pattern.METAL
    assert cls[140, 240] == pattern.COMPONENT
    assert cls[10, 150] == pattern.SUBSTRATE
    assert (cls[120:155, 15:70] == pattern.SILK).sum() > 30


def test_machine_scan_end_to_end():
    """가상 기계로 앞면 스캔: 한 칸씩 이동·자동초점·촬영 → 이어붙인 지도가 원본과 일치."""
    from pcb2sch.vision import scan
    board = _texture(h=900, w=1200, seed=5)           # 60 x 45 mm @ 20 px/mm
    c = scan.ScanConfig(board_w_mm=60, board_h_mm=45, fov_w_mm=20, fov_h_mm=15, px_per_mm=20)
    rig = scan.SimRig(board, None, c, pos_err_mm=0.4, true_focus_mm=0.4)
    mosaic, meta = scan.scan_side(rig, c)
    assert len(meta) == len(scan.plan_tiles(c))
    assert all(abs(m["z_mm"] - 0.4) < 0.15 for m in meta)   # 자동 초점이 실제 높이를 찾음
    # 첫 타일의 위치 오차만큼 전체가 평행이동해 있을 수 있음 (실제 기계는 기준 구멍으로 원점 보정)
    m = mosaic[:900, :1200]
    g = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)  # noqa: E731
    (sx, sy), _ = cv2.phaseCorrelate(g(board), g(m))
    assert abs(sx) < 12 and abs(sy) < 12
    aligned = cv2.warpAffine(m, np.float32([[1, 0, -sx], [0, 1, -sy]]), (1200, 900))
    diff = np.abs(aligned[30:-30, 30:-30].astype(int) - board[30:-30, 30:-30].astype(int)).mean()
    assert diff < 6, diff
