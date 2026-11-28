"""간단한 파라메트릭 CAD 도우미 (manifold3d 기반). 단위 mm, z 위쪽 = 출력 방향."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, Manifold

SEG = 64

# ---- 표준 부품 치수 (실물과 다르면 여기만 고치면 됨) ----
M3, M3_HEAD, M3_NUT = 3.4, 6.2, 6.5          # 통과 구멍, 머리 지름, 너트 대각(여유 포함)
M5, M5_HEAD = 5.4, 9.5
MGN12H = dict(w=27, l=45.4, hx=20, hy=20)    # 블록 윗면, 구멍 간격 (가로, 세로)
MGN9H = dict(w=20, l=39.9, hx=15, hy=16)
MGN9_RAIL_PITCH = 20                          # MGN9 레일 구멍 간격
NEMA17 = dict(hole=31.0, boss=23.0)
LM8UU = dict(d=15.0, l=24.0)
B608 = dict(d=22.0, w=7.0)                    # 608ZZ 베어링
T8_NUT = dict(flange=22.0, body=10.2, pcd=16.0)
FIT = 0.2                                     # 출력 공차


def box(x, y, z, at=(0, 0, 0), center_xy=False):
    m = Manifold.cube((x, y, z))
    if center_xy:
        m = m.translate((-x / 2, -y / 2, 0))
    return m.translate(at)


def cyl(d, h, at=(0, 0, 0), axis="z", seg=SEG, d2=None):
    m = Manifold.cylinder(h, d / 2, (d2 if d2 else d) / 2, seg)
    if axis == "x":
        m = m.rotate((0, 90, 0))
    elif axis == "y":
        m = m.rotate((-90, 0, 0))
    return m.translate(at)


def hexagon(af, h, at=(0, 0, 0), axis="z"):
    """육각 너트 구멍 (af = 맞변 거리)."""
    r = af / math.sqrt(3)
    cs = CrossSection.circle(r, 6)
    m = cs.extrude(h)
    if axis == "x":
        m = m.rotate((0, 90, 0))
    elif axis == "y":
        m = m.rotate((-90, 0, 0))
    return m.translate(at)


def holes_rect(d, h, cx, cy, sx, sy, z=0, axis="z"):
    """사각 배열 4구멍 (중심 cx,cy / 간격 sx,sy)."""
    out = Manifold()
    for dx in (-sx / 2, sx / 2):
        for dy in (-sy / 2, sy / 2):
            out += cyl(d, h, (cx + dx, cy + dy, z), axis)
    return out


def counterbored(d, head, depth, h, at):
    x, y, z = at
    return cyl(d, h, (x, y, z)) + cyl(head, depth, (x, y, z + h - depth))


def slot_x(w, length, h, at):
    """x 방향 장공 (끝이 둥근 홈)."""
    x, y, z = at
    if length < 0.5:
        return cyl(w, h, (x, y, z))
    return (box(length, w, h, (x, y - w / 2, z)) + cyl(w, h, (x, y, z)) + cyl(w, h, (x + length, y, z)))


def belt_clamp(length, at, axis="y"):
    """GT2 6mm 벨트 고정 홈: 1.7mm 폭 홈 + 2mm 간격 이빨 (빼낼 부피를 반환)."""
    x, y, z = at
    groove = box(1.7, length, 7, (x, y, z))
    teeth = Manifold()
    for i in range(int(length / 2)):
        teeth += box(0.9, 1.0, 7, (x - 0.75, y + i * 2.0, z))
    cut = groove + teeth
    if axis == "x":
        cut = cut.rotate((0, 0, -90)).translate((0, 0, 0))
    return cut


def save_stl(m: Manifold, path: Path) -> dict:
    import trimesh
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts), process=False)
    tm.export(path)
    bb = m.bounding_box()
    return {"file": path.name, "size_mm": [round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)],
            "volume_cm3": round(m.volume() / 1000, 1), "watertight": bool(tm.is_watertight)}
