"""테스트용 가상 PCB 사진 생성기.

실제 기판 사진 없이도 파이프라인을 검증할 수 있도록, 정답(어떤 패드끼리 연결되는지)을
알고 있는 녹색 솔더마스크 기판 이미지를 그린다.

    python tools/make_synthetic.py samples/
"""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np

W, H = 800, 500
MASK = (40, 110, 30)       # 솔더마스크 (BGR)
TRACE = (75, 175, 65)      # 마스크 아래 배선
PAD = (205, 205, 205)      # HASL 패드
HOLE = (20, 20, 20)
SILK = (240, 240, 240)

# 앞면 패드 (x, y, 스루홀 여부)
TOP_PADS = {
    "A": (100, 100, False), "B": (400, 100, False), "C": (400, 300, False),
    "D": (100, 420, False), "E": (700, 420, False),
    "F": (700, 100, False),
    "G": (200, 230, False), "H": (300, 230, False),
    "I": (550, 160, True), "J": (650, 320, True), "K": (750, 320, False),
}
TOP_TRACES = [("A", "B"), ("B", "C"), ("D", "E"), ("G", "H"), ("J", "K")]
BOTTOM_TRACES = [("I", "J")]  # 뒷면 배선: I-J 가 비아를 통해 연결

# 정답 넷 (양면 기준)
EXPECTED_TWO_LAYER = [{"A", "B", "C"}, {"D", "E"}, {"F"}, {"G", "H"}, {"I", "J", "K"}]
# 앞면만 분석했을 때의 정답
EXPECTED_TOP_ONLY = [{"A", "B", "C"}, {"D", "E"}, {"F"}, {"G", "H"}, {"I"}, {"J", "K"}]


def _route(img, p, q, color, width=6):
    (x1, y1), (x2, y2) = p, q
    if x1 == x2 or y1 == y2:
        cv2.line(img, p, q, color, width)
    else:  # L자 배선
        cv2.line(img, p, (x2, y1), color, width)
        cv2.line(img, (x2, y1), q, color, width)


def _board(pads, traces, silk=True, seed=0):
    rng = np.random.default_rng(seed)
    img = np.full((H, W, 3), MASK, np.uint8)
    for a, b in traces:
        _route(img, pads[a][:2], pads[b][:2], TRACE)
    for name, (x, y, th) in pads.items():
        cv2.circle(img, (x, y), 11, PAD, -1)
        if th:
            cv2.circle(img, (x, y), 4, HOLE, -1)
    if silk:
        cv2.putText(img, "SNK-01", (480, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.8, SILK, 2)
        cv2.putText(img, "R1", (130, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, SILK, 1)
    noise = rng.normal(0, 4, img.shape)
    return np.clip(img + noise, 0, 255).astype(np.uint8)


def make_top(seed=0):
    return _board(TOP_PADS, TOP_TRACES, seed=seed)


def make_bottom(seed=1):
    """뒷면: 스루홀 패드만 있고, 뒤에서 찍었으므로 좌우반전된 사진."""
    th_pads = {k: v for k, v in TOP_PADS.items() if v[2]}
    img = _board(th_pads, BOTTOM_TRACES, silk=False, seed=seed)
    return cv2.flip(img, 1)


def place_on_table(board, angle_px=40, margin=120, seed=2):
    """기판을 회색 책상 위에 비스듬히 놓고 찍은 것처럼 원근 왜곡을 준다."""
    rng = np.random.default_rng(seed)
    cw, ch = W + 2 * margin, H + 2 * margin
    canvas = np.full((ch, cw, 3), (95, 95, 100), np.uint8)
    src = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
    dst = np.float32([
        [margin + angle_px, margin], [margin + W - angle_px // 2, margin + angle_px // 2],
        [margin + W, margin + H], [margin - angle_px // 2, margin + H - angle_px // 3],
    ])
    m = cv2.getPerspectiveTransform(src, dst)
    warped = cv2.warpPerspective(board, m, (cw, ch))
    mask = cv2.warpPerspective(np.full((H, W), 255, np.uint8), m, (cw, ch))
    canvas[mask > 0] = warped[mask > 0]
    noise = rng.normal(0, 3, canvas.shape)
    return np.clip(canvas + noise, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "samples")
    out.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out / "synthetic_top.png"), make_top())
    cv2.imwrite(str(out / "synthetic_bottom.png"), make_bottom())
    cv2.imwrite(str(out / "synthetic_top_photo.png"), place_on_table(make_top()))
    print(f"샘플 이미지 저장: {out}/")
