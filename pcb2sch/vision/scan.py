"""기계 탑재 스캔: 현미경 카메라로 기판을 한 칸씩 찍어 전체 고해상도 지도를 만든다.

  1. 기판 크기 + 카메라 시야(FOV) + 겹침 비율 → 촬영 격자 계획 (지그재그 순서로 이동 최소화)
  2. 칸마다: 이동 → 자동 초점(Z 를 훑으며 선명도 최대 지점) → 촬영
  3. 이어붙이기(stitch) → 패턴 분석(pattern)
  4. 기판 뒤집기 → 뒷면도 같은 방식 → 구멍으로 앞뒷면 정렬(register)

기계 쪽은 아래 Camera/Stage 인터페이스만 구현하면 된다 (실제: FluidNC + USB 카메라, 시험: SimRig).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import cv2
import numpy as np

from . import stitch


class Rig(Protocol):
    """기계가 제공해야 하는 동작."""
    def move_camera(self, x_mm: float, y_mm: float) -> None: ...
    def set_focus(self, z_mm: float) -> None: ...
    def capture(self) -> np.ndarray: ...
    def rotate_board(self, deg: float) -> None: ...


@dataclass
class ScanConfig:
    board_w_mm: float
    board_h_mm: float
    fov_w_mm: float = 12.0          # 현미경 한 장이 보는 가로 폭
    fov_h_mm: float = 9.0
    overlap: float = 0.25           # 이웃 타일 겹침 (정합용)
    px_per_mm: float = 100.0        # 타일 해상도 (12MP, 12mm 시야 ≈ 330px/mm, 축소 저장 가능)
    focus_range_mm: float = 1.5     # 자동 초점 탐색 범위 (± 기준)
    focus_steps: int = 7


def plan_tiles(c: ScanConfig) -> list[tuple[float, float]]:
    """카메라 중심 좌표 목록 (지그재그)."""
    sx, sy = c.fov_w_mm * (1 - c.overlap), c.fov_h_mm * (1 - c.overlap)
    nx = max(1, int(np.ceil((c.board_w_mm - c.fov_w_mm) / sx)) + 1)
    ny = max(1, int(np.ceil((c.board_h_mm - c.fov_h_mm) / sy)) + 1)
    pts = []
    for j in range(ny):
        row = [(c.fov_w_mm / 2 + i * sx, c.fov_h_mm / 2 + j * sy) for i in range(nx)]
        pts.extend(row if j % 2 == 0 else row[::-1])
    return pts


def sharpness(img: np.ndarray) -> float:
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def autofocus(rig: Rig, z0: float, c: ScanConfig) -> tuple[float, np.ndarray]:
    """Z 를 훑어 가장 선명한 위치를 찾고, 포물선 보간으로 미세 조정."""
    zs = np.linspace(z0 - c.focus_range_mm, z0 + c.focus_range_mm, c.focus_steps)
    scores, imgs = [], []
    for z in zs:
        rig.set_focus(float(z))
        im = rig.capture()
        imgs.append(im)
        scores.append(sharpness(im))
    k = int(np.argmax(scores))
    z_best = float(zs[k])
    if 0 < k < len(zs) - 1:
        s0, s1, s2 = scores[k - 1], scores[k], scores[k + 1]
        den = s0 - 2 * s1 + s2
        if den < 0:
            z_best += 0.5 * (s0 - s2) / den * (zs[1] - zs[0])
            rig.set_focus(z_best)
            return z_best, rig.capture()
    return z_best, imgs[k]


def scan_side(rig: Rig, c: ScanConfig, z0: float = 0.0, progress=None) -> tuple[np.ndarray, list]:
    """한 면 스캔 → (모자이크, 타일 정보)."""
    tiles, meta = [], []
    z = z0
    pts = plan_tiles(c)
    for n, (cx, cy) in enumerate(pts):
        rig.move_camera(cx, cy)
        z, img = autofocus(rig, z, c)          # 이전 칸 초점에서 시작 → 탐색 빠름
        x_px = (cx - c.fov_w_mm / 2) * c.px_per_mm
        y_px = (cy - c.fov_h_mm / 2) * c.px_per_mm
        tiles.append((img, x_px, y_px))
        meta.append({"x_mm": cx, "y_mm": cy, "z_mm": round(z, 3)})
        if progress:
            progress(n + 1, len(pts))
    mosaic, pos = stitch.stitch(tiles)
    for m, (x, y) in zip(meta, pos):
        m["x_px"], m["y_px"] = round(x, 1), round(y, 1)
    return mosaic, meta


def scan_both_sides(rig: Rig, c: ScanConfig) -> dict:
    """앞면 스캔 → 180° 뒤집기 → 뒷면 스캔 → 원위치."""
    top, top_meta = scan_side(rig, c)
    rig.rotate_board(180)
    bottom, bot_meta = scan_side(rig, c)
    rig.rotate_board(0)
    return {"top": top, "bottom": bottom, "top_tiles": top_meta, "bottom_tiles": bot_meta}


class SimRig:
    """시험용 가상 기계: 큰 기판 이미지를 '진짜 기판'으로 보고 카메라 시야를 잘라낸다.

    갠트리 위치 오차, 초점 흐림(Z 가 실제 높이에서 멀수록 블러), 뒤집기(좌우반전)를 흉내 낸다.
    """
    def __init__(self, top: np.ndarray, bottom: np.ndarray | None, c: ScanConfig,
                 pos_err_mm: float = 0.08, true_focus_mm: float = 0.4, seed: int = 0):
        self.sides = {0: top, 180: bottom if bottom is not None else top}
        self.c, self.err = c, pos_err_mm
        self.true_focus = true_focus_mm
        self.rng = np.random.default_rng(seed)
        self.deg, self.x, self.y, self.z = 0, 0.0, 0.0, 0.0
        self.n_captures = 0

    def move_camera(self, x_mm, y_mm):
        self.x = x_mm + self.rng.normal(0, self.err)
        self.y = y_mm + self.rng.normal(0, self.err)

    def set_focus(self, z_mm):
        self.z = z_mm

    def rotate_board(self, deg):
        self.deg = int(deg) % 360

    def capture(self):
        self.n_captures += 1
        img = self.sides[self.deg]
        c = self.c
        w, h = int(c.fov_w_mm * c.px_per_mm), int(c.fov_h_mm * c.px_per_mm)
        x0 = int(round((self.x - c.fov_w_mm / 2) * c.px_per_mm))
        y0 = int(round((self.y - c.fov_h_mm / 2) * c.px_per_mm))
        pad = cv2.copyMakeBorder(img, h, h, w, w, cv2.BORDER_CONSTANT, value=(60, 60, 60))
        tile = pad[y0 + h:y0 + 2 * h, x0 + w:x0 + 2 * w].copy()
        blur = abs(self.z - self.true_focus) * 6
        if blur > 0.3:
            tile = cv2.GaussianBlur(tile, (0, 0), blur)
        return tile
