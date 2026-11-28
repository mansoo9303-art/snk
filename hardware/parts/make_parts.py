"""PCB 분석기 3D 출력 부품 생성기.

    python hardware/parts/make_parts.py          → hardware/parts/stl/*.stl + parts.json

실물을 받은 뒤 아래 '실측값'만 고쳐서 다시 실행하면 된다.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from manifold3d import CrossSection, Manifold

sys.path.insert(0, str(Path(__file__).parent))
from cadlib import (B608, FIT, LM8UU, M3, M3_HEAD, M5, M5_HEAD, MGN9_RAIL_PITCH, MGN9H, MGN12H, NEMA17,  # noqa: E402
                    T8_NUT, box, counterbored, cyl, hexagon, holes_rect, save_stl, slot_x)

# ---------------- 실측값 (부품을 받으면 캘리퍼스로 재서 고치기) ----------------
MICROSCOPE_D = 50.0      # 현미경 렌즈 몸통 지름 (C마운트 줌렌즈는 보통 50mm 거치 링 — 실측 후 수정)
POGO_HOLE = 1.7          # 포고핀 리셉터클 구멍 (P75 리셉터클 ≈ 1.67mm, 출력 후 드릴로 맞춤)
POGO_SPACING = 2.0       # 켈빈 탐침 두 핀 간격
SERVO = dict(w=12.6, l=23.2, tab_holes=27.8)   # MG90S
ENDSTOP_HOLES = 19.0     # 광 엔드스톱 모듈 장착 구멍 간격
# --------------------------------------------------------------------------


def gusset_xz(p0, p1, p2, thickness, y):
    """XZ 평면 삼각형을 y 방향 두께로 만든 보강대."""
    cs = CrossSection([[p0, p1, p2]])
    return cs.extrude(thickness).rotate((90, 0, 0)).translate((0, y + thickness, 0))


# 1. Y 캐리지 엔드블록 ×4 -------------------------------------------------------
def y_carriage_block():
    plate = box(50, 60, 8)
    wall = box(8, 60, 48, (42, 0, 0))
    g = gusset_xz((22, 8), (42, 8), (42, 40), 8, 0) + gusset_xz((22, 8), (42, 8), (42, 40), 8, 52)
    m = plate + wall + g
    # MGN12H 블록 고정 (머리가 판 안에 묻히도록 깊은 카운터보어 → 위에 빔을 올림)
    for dx in (-MGN12H["hx"] / 2, MGN12H["hx"] / 2):
        for dy in (-MGN12H["hy"] / 2, MGN12H["hy"] / 2):
            m -= counterbored(M3, M3_HEAD, 3.6, 8, (25 + dx, 30 + dy, 0))
    # 2040 빔 끝면 볼트 (빔 중심 구멍에 M5 탭)
    for z in (18, 38):
        m -= cyl(M5, 10, (40, 30, z), "x")
        m -= cyl(M5_HEAD, 4, (46.5, 30, z), "x")
    # 동기 샤프트 베어링 블록 고정용 M3 ×2 (벽 바깥면)
    for y in (8, 52):
        m -= cyl(M3, 10, (40, y, 30), "x")
    return m


# 2. X 캐리지 ×2 (뒤: MGN12H, 앞: MGN9 Z레일, 위: Z 모터 선반) ----------------------
def x_carriage():
    W, H, T = 70, 150, 8
    m = box(W, H, T)
    shelf = box(W, 6, 50, (0, H - 6, T))
    m += shelf
    for x in (0, W - 6):
        m += box(6, 40, 40, (x, H - 46, T)) - cyl(80, 6, (x - 1, H - 46, T + 80), "x")  # 측면 보강 (원호로 깎음)
    # MGN12H 블록 (앞에서 볼트, 머리 묻힘)
    for dx in (-10, 10):
        for dy in (-10, 10):
            m -= counterbored(M3, M3_HEAD, 3.2, T, (35 + dx, 120 + dy, 0))
    # MGN9 레일 구멍 (x=10, 뒤쪽 너트 트랩)
    for i in range(7):
        y = 15 + i * MGN9_RAIL_PITCH
        m -= cyl(M3, T, (10, y, 0))
        m -= hexagon(5.7, 2.8, (10, y, 0))
    # Z 모터 (NEMA17) — 리드스크류 축: x=50, 판 앞 30mm
    sx, sz = 50, 30
    m -= cyl(NEMA17["boss"] + 0.6, 6, (sx, H - 6, sz), "y")
    for dx in (-NEMA17["hole"] / 2, NEMA17["hole"] / 2):
        for dz in (-NEMA17["hole"] / 2, NEMA17["hole"] / 2):
            m -= cyl(M3, 6, (sx + dx, H - 6, sz + dz), "y")
    # X 벨트 클램프 고정 구멍 (양쪽 가장자리)
    for x in (5, W - 5):
        for y in (100, 140):
            m -= cyl(M3, T, (x, y, 0))
    return m


# 3. 헤드 판 (A: 현미경 + 탐침, B: 탐침만) -----------------------------------------
def head_plate(with_microscope: bool):
    W, H, T = 104, 90, 6
    GX = 64                                         # 탐침 가이드 시작 x (현미경 링 오른쪽)
    m = box(W, H, T)
    # MGN9H 블록 (x=20 중심 = X 캐리지의 레일 위치)
    m -= holes_rect(M3, T, 20, 60, MGN9H["hx"], MGN9H["hy"])
    # T8 너트 탭 (리드스크류 축: x=60, 판 뒷면에서 12mm 앞)
    tab = box(30, 6, 26, (45, H - 6, T))
    m += tab
    m -= cyl(T8_NUT["body"] + 0.4, 6, (60, H - 6, 12), "y")
    for a in (45, 135, 225, 315):
        import math
        r = T8_NUT["pcd"] / 2
        m -= cyl(M3, 6, (60 + r * math.cos(math.radians(a)), H - 6, 12 + r * math.sin(math.radians(a))), "y")
    # 탐침 가이드 (사각 구멍 10.4, 세로)
    guide = box(16, 50, 22, (GX, 0, T)) - box(10.4, 50, 10.4, (GX + 2.8, 0, T + 5.8))
    m += guide
    # 서보 브라켓
    br = box(20, 6, 36, (GX + 20, 55, T)) - box(SERVO["w"], 6, SERVO["l"], (GX + 30 - SERVO["w"] / 2, 55, T + 18 - SERVO["l"] / 2))
    for dz in (-SERVO["tab_holes"] / 2, SERVO["tab_holes"] / 2):
        br -= cyl(2.2, 6, (GX + 30, 55, T + 18 + dz), "y")
    m += br
    if with_microscope:
        d = MICROSCOPE_D + FIT * 2
        ring_c = (32, 0, T + d / 2 + 4)
        ring = cyl(d + 9, 22, ring_c, "y") - cyl(d, 22, ring_c, "y")
        neck = box(26, 22, 5, (19, 0, T - 1))
        ear = box(10, 22, 12, (27, 0, T + d + 6))
        ring = ring + neck + ear - box(2.5, 22, 20, (30.75, 0, T + d + 2))   # 조임 틈
        ring -= cyl(M3, 12, (26, 11, T + d + 12), "x")
        m += ring
    return m


# 4. 탐침 슬라이드 (서보가 내리고 올림) + 떠 있는 켈빈 탐침 홀더 -----------------------
def probe_sled():
    m = box(10, 10, 60, center_xy=True)
    m -= cyl(6.4, 60)
    flange = box(34, 12, 3, (-17, -6, 60)) - cyl(3, 3, (0, 0, 60))
    for dx in (-ENDSTOP_HOLES / 2, ENDSTOP_HOLES / 2):
        flange -= cyl(M3, 3, (dx, 0, 60))
    lug = box(6, 4, 8, (5, -2, 36)) - cyl(1.6, 6, (4, 0, 40), "x")
    return m + flange + lug


def probe_holder():
    head = box(8, 8, 10, center_xy=True)
    shaft = cyl(6.0, 52, (0, 0, 10))
    flag = box(1.5, 5, 14, (-0.75, -2.5, 62))
    m = head + shaft + flag
    for dx in (-POGO_SPACING / 2, POGO_SPACING / 2):
        m -= cyl(POGO_HOLE, 10, (dx, 0, 0))
    m -= box(8, 1.2, 4, (-4, -0.6, 7))              # 전선 2가닥 빼는 홈
    m -= cyl(1.6, 8, (-4, 0, 58), "x")              # 빠짐 방지 핀 구멍
    return m


# 5. 리프트 캐리지 ×2 (LM8UU 4개, T8 너트, 회전축 608 베어링) --------------------------
def lift_carriage():
    L, H, T = 150, 100, 10
    m = box(L, H, T)
    for x in (15, 135):
        hous = box(24, H, 28, (x - 12, 0, 0))
        m += hous
        m -= cyl(LM8UU["d"] + 0.15, H, (x, 0, 17), "y")
        m -= box(4, H, 12, (x - 2, 0, 24))           # 살짝 벌어지게 (압입 조절)
    # T8 너트 브라켓 (리드스크류: x=45, z=17)
    br = box(36, 8, 30, (27, 0, 0))
    m += br
    m -= cyl(T8_NUT["body"] + 0.4, 8, (45, 0, 17), "y")
    import math
    for a in (45, 135, 225, 315):
        r = T8_NUT["pcd"] / 2
        m -= cyl(M3, 8, (45 + r * math.cos(math.radians(a)), 0, 17 + r * math.sin(math.radians(a))), "y")
    m -= cyl(9.0, 40, (45, 8, 17), "y")             # 리드스크류 통과
    # 608 베어링 (회전축, 판을 관통) — 안쪽 면(z=0)에서 압입
    m += cyl(34, 6, (95, 70, T))                    # 보스
    m -= cyl(B608["d"] + 0.1, B608["w"], (95, 70, 0))
    m -= cyl(10, 30, (95, 70, 0))
    # 0°/180° 멈춤쇠 고정 구멍
    for x in (70, 120):
        m -= cyl(M3, T, (x, 92, 0))
    return m


# 6. 회전 프레임 축 허브 ×2 (2020 바깥면 + 8mm 축 + 균형추 구멍) ----------------------
def cradle_hub():
    m = box(60, 70, 8, center_xy=True)
    m += cyl(24, 26, (0, 0, 8))
    m -= cyl(8.1, 34, (0, 0, 0))
    m -= cyl(M3, 12, (0, 0, 26), "x").translate((-6, 0, 0))   # 멈춤나사
    m -= hexagon(5.7, 2.8, (6, 0, 26 - 2.85), "x").translate((-3, 0, 0))
    for x in (-20, 20):                             # 2020 슬롯 T너트 (간격 40)
        m -= counterbored(M5, M5_HEAD, 3, 8, (x, 0, 0))
    for y in (-27, 27):                             # 균형추 볼트 (위/아래)
        for x in (-20, 20):
            m -= cyl(M5, 8, (x, y, 0))
    m += box(6, 10, 14, (24, -5, 8))                # 원점 센서 깃발
    return m


# 7. 0°/180° 멈춤쇠 ×2 ---------------------------------------------------------
def hard_stop():
    m = box(30, 20, 16)
    v = CrossSection([[(9, 16.01), (15, 8), (21, 16.01)]]).extrude(20).rotate((90, 0, 0)).translate((0, 20, 0))
    m -= v
    for x in (7, 23):
        m -= counterbored(M3, M3_HEAD, 3, 8, (x, 10, 0))
    return m


# 8. 기판 받침 캡 ×6 (M5 볼트 + T너트로 높이 조절) ----------------------------------
def support_cap():
    m = cyl(14, 10)
    m -= hexagon(8.2, 4.2, (0, 0, 0))
    m -= cyl(M5, 10)
    m += cyl(10, 2, (0, 0, 10), d2=6)
    return m


# 9. 기판 클램프 집게 조각 ×6 (175mm 조각 3개 = 한쪽 525mm, 2020 바에 볼트) -----------
def clamp_jaw_segment():
    L = 175
    m = box(L, 14, 12)
    m -= box(L, 3, 4, (0, 0, 8))                    # 기판 가장자리 홈 (안쪽 면)
    for x in range(25, L, 50):
        m -= counterbored(M5, M5_HEAD, 4, 12, (x, 9, 0)).rotate((0, 0, 0))
    m += box(8, 6, 6, (L, 4, 3))                    # 끼움 돌기
    m -= box(8.4, 6.4, 6.4, (-0.01, 3.8, 2.8))      # 끼움 홈
    return m


# 10. NEMA17 L-브라켓 (2040용) ×5: Y 2, X 2, 리프트 1 -------------------------------
def nema17_bracket():
    m = box(60, 42, 6) + box(60, 6, 48, (0, 0, 6))
    for x in (0, 54):
        m += CrossSection([[(0, 6), (36, 6), (0, 42)]]).extrude(6).rotate((90, 0, 90)).translate((x + 6, 0, 0)).translate((-6, 0, 0)).rotate((0, 0, 0))
    c = (30, 6, 30)
    m -= cyl(NEMA17["boss"] + 0.6, 6, c, "y").translate((0, -6, 0))
    for dx in (-15.5, 15.5):
        for dz in (-15.5, 15.5):
            m -= cyl(M3, 6, (30 + dx, 0, 30 + dz), "y")
    for x in (12, 48):
        m -= slot_x(M5, 0.01, 6, (x, 26, 0))
        m -= slot_x(M5, 8, 6, (x - 4, 26, 0))
    return m


# 11. 아이들러 브라켓 ×6 (Y 4, X 2) ------------------------------------------------
def idler_bracket():
    m = box(40, 30, 6) + box(40, 6, 30, (0, 0, 6))
    m -= cyl(5.3, 6, (20, 0, 22), "y")              # M5 아이들러 축
    for x in (10, 30):
        m -= slot_x(M5, 6, 6, (x - 3, 18, 0))
    return m


# 12. 동기 샤프트 베어링 블록 ×4 (608, Y 캐리지 엔드블록 벽에 고정) --------------------
def shaft_bearing_block():
    m = box(34, 60, 12)
    m -= cyl(B608["d"] + 0.1, B608["w"], (17, 30, 12 - B608["w"]))
    m -= cyl(10, 12, (17, 30, 0))
    for y in (8, 52):
        m -= counterbored(M3, M3_HEAD, 3, 12, (17, y, 0))
    return m


# 13. GT2 벨트 클램프 ×8 -----------------------------------------------------------
def belt_clamp():
    m = box(24, 12, 9)
    m -= box(24, 1.7, 7, (0, 5.15, 2))
    for i in range(12):
        m -= box(1.0, 0.9, 7, (i * 2.0, 4.4, 2))
    for x in (4, 20):
        m -= cyl(M3, 9, (x, 1.5 + 0.0, 0)).translate((0, 0, 0))
    return m


# 14. 상향 보정 카메라 마운트 ×1 (2040 + 웹캠 기판, 장공으로 위치 조절) -------------------
def camera_mount_up():
    m = box(60, 40, 5) + box(5, 40, 50, (0, 0, 0))
    for y in (10, 30):
        m -= slot_x(M5, 0.01, 5, (25, y, 0)).rotate((0, 0, 0))
    for z in (15, 35):
        m -= cyl(M5, 5, (0, 20, z), "x")
    for x in (30, 50):
        for y in (8, 32):
            m -= slot_x(2.4, 6, 5, (x - 3, y, 0))
    return m


# 15. 손 탐침 펜 ×2 (책상 시험용, probe_holder 를 끼워 씀) ---------------------------
def hand_probe_pen():
    m = cyl(16, 110)
    for z in range(40, 90, 6):                      # 손잡이 홈
        m -= cyl(17, 2, (0, 0, z)) - cyl(14.6, 2, (0, 0, z))
    m -= box(8.5, 8.5, 32, (-4.25, -4.25, 0))       # 홀더 머리 + 스프링 공간
    m -= cyl(6.5, 110)                              # 홀더 축 통과
    m -= cyl(4.2, 110, (4.6, 0, 0))                 # 4선 케이블 통로
    m -= box(3, 16, 4, (-1.5, -8, 70))              # 빠짐 방지 핀 창
    return m


# 16. 리프트 모터 마운트 ×1 (바닥판 위, 모터는 아래로 매달리고 축은 위로) -----------------
def lift_motor_mount():
    # 출력 방향: 윗판이 출력판 쪽 (뒤집어서 출력), 다리가 위로
    top = box(58, 58, 5, center_xy=True)
    m = top
    for sx in (-1, 1):
        for sy in (-1, 1):
            m += box(8, 8, 45, (sx * 25 - 4, sy * 25 - 4, 0))
            foot = box(22, 8, 4, (sx * 25 - 11 + sx * 8, sy * 25 - 4, 41))
            m += foot
            m -= slot_x(4.4, 8, 4, (sx * 25 - 4 + sx * 8 - 4, sy * 25, 41))   # 벨트 장력 조절 장공
    m -= cyl(NEMA17["boss"] + 0.6, 5)
    for dx in (-15.5, 15.5):
        for dy in (-15.5, 15.5):
            m -= counterbored(M3, M3_HEAD, 2, 5, (dx, dy, 0))
    return m


# 17. 리프트 리드스크류 하단 베어링 홀더 ×2 (2040 바닥 가로대 윗면) -----------------------
def lift_bottom_holder():
    m = box(40, 70, 10, center_xy=True)
    m -= cyl(B608["d"] + 0.1, B608["w"], (0, 0, 10 - B608["w"]))
    m -= cyl(10, 10)
    for x in (-10, 10):
        for y in (-25, 25):
            m -= counterbored(M5, M5_HEAD, 3, 10, (x, y, 0))
    return m


# 18. 리프트 상단판 ×2 (기둥 2개를 묶고, 리드스크류 위 베어링 + 높이 멈춤 볼트 + 광센서) -------
def lift_top_plate():
    m = box(60, 160, 10, center_xy=True)
    for y in (-60, 60):                             # 2040 기둥 끝면 중심 구멍
        for x in (-10, 10):
            m -= counterbored(M5, M5_HEAD, 4, 10, (x, y, 0))
    m -= cyl(B608["d"] + 0.1, B608["w"], (-4, 0, 0))                 # 리드스크류 위 베어링 (아래에서 압입)
    m -= cyl(10, 10, (-4, 0, 0))
    m -= cyl(M5, 10, (18, -30, 0))                  # 멈춤 볼트 (아래로, 캐리지가 닿는 높이 조절)
    m -= hexagon(8.2, 4.2, (18, -30, 10 - 4.2))
    sensor = box(6, 34, 30, (24, 10, 10))           # 광센서 브라켓 (판 위로 솟음 → 뒤집어 장착)
    for z in (0, 0):
        pass
    sensor -= slot_x(M3, 10, 6, (0, 0, 0)).rotate((0, -90, 0)).translate((24, 17.5, 22))
    sensor -= slot_x(M3, 10, 6, (0, 0, 0)).rotate((0, -90, 0)).translate((24, 17.5 + ENDSTOP_HOLES, 22))
    return m + sensor


# 19. 케이블 체인 고정구 ×6 (10×15 체인, 2040 T너트) -----------------------------------
def cable_chain_mount():
    m = box(40, 22, 4)
    for x in (8, 32):
        m -= cyl(M5, 4, (x, 11, 0))
    for y in (6, 16):
        m -= slot_x(M3, 12, 4, (14, y, 0))          # 체인 끝 브라켓 (위치 조절 장공)
    m += box(40, 3, 12, (0, 19, 0))
    for x in (6, 20, 34):
        m -= box(4, 3, 2.2, (x - 2, 19, 7))         # 케이블 타이 구멍
    return m


# 20. 제어부 보드 판 ×2 (구멍 격자 10mm → 보드·전원 모듈을 자유롭게 고정, 프레임 뒷면 2040) ---
def electronics_tray():
    W, H = 200, 170
    m = box(W, H, 3)
    m += box(W, 3, 8, (0, 0, 0)) + box(W, 3, 8, (0, H - 3, 0)) + box(3, H, 8) + box(3, H, 8, (W - 3, 0, 0))
    for x in range(15, W - 10, 10):
        for y in range(15, H - 10, 10):
            m -= cyl(2.9, 3, (x, y, 0))              # M3 셀프탭 / 스페이서
    for x in (20, W - 20):
        for y in (-0.01, H - 10):
            m += box(16, 10, 3, (x - 8, y if y > 0 else 0, 0))
    for x in (20, W - 20):
        m -= slot_x(M5, 6, 3, (x - 3, 5, 0))
        m -= slot_x(M5, 6, 3, (x - 3, H - 5, 0))
    return m


PARTS = {
    "y_carriage_block": (y_carriage_block, 4, "Y 캐리지 엔드블록 (갠트리 빔 양끝)"),
    "x_carriage": (x_carriage, 2, "X 캐리지 + Z 레일·모터 선반"),
    "head_a": (lambda: head_plate(True), 1, "헤드 A 판 (현미경 링 + 탐침 가이드 + 서보)"),
    "head_b": (lambda: head_plate(False), 1, "헤드 B 판 (탐침 가이드 + 서보)"),
    "probe_sled": (probe_sled, 2, "탐침 슬라이드 (서보로 오르내림, 위에 광센서)"),
    "probe_holder": (probe_holder, 2, "켈빈 탐침 홀더 (포고핀 2개, 스프링으로 떠 있음)"),
    "lift_carriage": (lift_carriage, 2, "리프트 캐리지 (LM8UU 4 + T8 너트 + 608 베어링)"),
    "cradle_hub": (cradle_hub, 2, "회전 프레임 축 허브 (균형추 구멍 + 원점 깃발)"),
    "hard_stop": (hard_stop, 2, "0°/180° 기계식 멈춤쇠"),
    "support_cap": (support_cap, 6, "기판 받침 캡 (M5 볼트로 높이 조절)"),
    "clamp_jaw_segment": (clamp_jaw_segment, 6, "기판 클램프 조각 (3개 이어서 한쪽)"),
    "nema17_bracket": (nema17_bracket, 5, "NEMA17 L-브라켓 (Y 2, X 2, 리프트 1)"),
    "idler_bracket": (idler_bracket, 6, "아이들러 브라켓 (Y 4, X 2)"),
    "shaft_bearing_block": (shaft_bearing_block, 4, "동기 샤프트 608 베어링 블록"),
    "belt_clamp": (belt_clamp, 8, "GT2 벨트 클램프"),
    "camera_mount_up": (camera_mount_up, 1, "상향 보정 카메라 마운트"),
    "hand_probe_pen": (hand_probe_pen, 2, "손 탐침 펜 (책상 시험용, 켈빈 홀더 장착)"),
    "lift_motor_mount": (lift_motor_mount, 1, "리프트 모터 마운트 (바닥판, 장공으로 벨트 장력)"),
    "lift_bottom_holder": (lift_bottom_holder, 2, "리드스크류 하단 608 베어링 홀더"),
    "lift_top_plate": (lift_top_plate, 2, "리프트 상단판 (위 베어링 + 멈춤 볼트 + 광센서)"),
    "cable_chain_mount": (cable_chain_mount, 6, "케이블 체인 고정구"),
    "electronics_tray": (electronics_tray, 2, "제어부 보드 판 (10mm 구멍 격자)"),
}


def main(out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    report = []
    for name, (fn, qty, desc) in PARTS.items():
        m = fn()
        info = save_stl(m, out_dir / f"{name}.stl")
        info.update({"name": name, "qty": qty, "desc": desc})
        report.append(info)
        fits = all(s <= 220 for s in info["size_mm"][:2]) and info["size_mm"][2] <= 250
        print(f"{name:20s} x{qty}  {info['size_mm']}  {info['volume_cm3']} cm3  "
              f"{'OK' if info['watertight'] else 'NOT WATERTIGHT'}  {'' if fits else 'TOO BIG'}")
    (out_dir.parent / "parts.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(r["volume_cm3"] * r["qty"] for r in report)
    print(f"총 부피 {total:.0f} cm3 → PETG 약 {total * 1.27 * 0.6:.0f} g (채움 40~50% 기준 추정)")


if __name__ == "__main__":
    main(Path(__file__).parent / "stl")
