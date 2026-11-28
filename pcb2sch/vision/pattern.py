"""실제 기판 사진(녹색 솔더마스크, 부품 실장 상태)의 패턴 분석.

픽셀을 다섯 종류로 나눈다:
  TRACE      솔더마스크 아래 동박 (배선, 동박면) — 주변 바닥보다 밝은 녹색
  SUBSTRATE  동박 없는 바닥 — 어두운 녹색
  METAL      노출된 금속 (패드, 비아 링) — 금색(ENIG) 또는 은색(HASL)
  SILK       실크스크린 글씨 — 흰색 가는 선. 배선 위를 덮어 끊어 보이게 만든다
  COMPONENT  부품 몸체 (검정 IC, 탄탈, 전해콘덴서 등) — 아래 배선이 가려진 '모르는' 영역

핵심 기법:
  - 조명 불균일 보정: 녹색 픽셀만으로 정규화 합성곱(normalized convolution)해서
    '그 위치의 바닥 밝기'를 추정하고, 그보다 밝으면 배선으로 본다.
  - 크기 기준 분리: 금색/흰색이라도 크면 부품(탄탈, MLCC), 가늘면 실크, 작은 덩어리면 패드.
  - 실크가 배선을 가로지르는 곳은 '불확실 연결'로 이어 붙이고 목록으로 남긴다 → 탐침이 확인.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

SUBSTRATE, TRACE, METAL, SILK, COMPONENT = 0, 1, 2, 3, 4
CLASS_NAMES = {SUBSTRATE: "substrate", TRACE: "trace", METAL: "metal", SILK: "silk", COMPONENT: "component"}
CLASS_COLORS = {  # BGR, 확인용 이미지 색
    SUBSTRATE: (40, 70, 40), TRACE: (80, 230, 120), METAL: (0, 200, 255),
    SILK: (255, 255, 255), COMPONENT: (160, 60, 200),
}


@dataclass
class PatternParams:
    px_per_mm: float = 16.0          # 해상도 (현미경 타일이면 50~200)
    trace_contrast: float = 8.0      # 바닥 대비 배선 밝기 차 (Lab L 단위)
    bg_sigma_mm: float = 1.3         # 바닥 밝기 추정 반경
    pad_max_mm2: float = 6.0         # 이보다 큰 금속색 덩어리는 부품 몸체로 본다
    silk_max_width_mm: float = 0.35  # 실크 글씨 획 두께 상한
    min_trace_mm2: float = 0.15      # 이보다 작은 배선 조각은 노이즈

    def px(self, mm: float) -> int:
        return max(1, int(round(mm * self.px_per_mm)))

    def px2(self, mm2: float) -> int:
        return max(1, int(round(mm2 * self.px_per_mm ** 2)))


@dataclass
class PatternResult:
    classes: np.ndarray                         # 픽셀별 클래스
    conductor_labels: np.ndarray                # 도체(배선+패드) 연결요소 라벨
    pads: list[dict] = field(default_factory=list)
    uncertain_links: list[dict] = field(default_factory=list)   # 실크를 건너 이어 붙인 곳
    stats: dict = field(default_factory=dict)


def _odd(n: int) -> int:
    return n if n % 2 else n + 1


def classify(img: np.ndarray, p: PatternParams) -> np.ndarray:
    f = cv2.bilateralFilter(img, 7, 30, 5)
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    h, s, v = (hsv[..., i].astype(np.float32) for i in range(3))
    light = cv2.cvtColor(f, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)

    green = (h >= 35) & (h <= 85) & (s >= 35) & (v >= 50)
    goldish = (h >= 10) & (h < 35) & (s >= 60) & (v >= 100)
    whitish = (s < 40) & (v >= 175)
    darkish = ~green & ~goldish & ~whitish

    # 조명 보정된 배선 판별
    g = green.astype(np.float32)
    sig = p.bg_sigma_mm * p.px_per_mm
    bg = cv2.GaussianBlur(light * g, (0, 0), sig) / (cv2.GaussianBlur(g, (0, 0), sig) + 1e-6)
    trace = green & ((light - bg) > p.trace_contrast)

    cls = np.full(img.shape[:2], SUBSTRATE, np.uint8)
    cls[trace] = TRACE

    # 금색/은색: 작으면 패드, 크면 부품 몸체(탄탈 등)
    def split_by_area(mask: np.ndarray, max_area: int) -> tuple[np.ndarray, np.ndarray]:
        m = mask.astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
        big = np.zeros(n, bool)
        big[1:] = st[1:, cv2.CC_STAT_AREA] > max_area
        return (m > 0) & ~big[lab], big[lab]

    gold_small, gold_big = split_by_area(goldish, p.px2(p.pad_max_mm2))

    # 흰색: 가는 획 → 실크, 두꺼운 덩어리 → 은색 패드(작음) 또는 부품(큼)
    w = whitish.astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (_odd(p.px(p.silk_max_width_mm) + 1),) * 2)
    thick = cv2.morphologyEx(w, cv2.MORPH_OPEN, k) > 0
    silk = whitish & ~thick
    white_pad, white_big = split_by_area(thick, p.px2(p.pad_max_mm2))

    cls[silk] = SILK
    cls[gold_small | white_pad] = METAL
    cls[gold_big | white_big] = COMPONENT
    # 어두운/회색 비녹색 영역: 부품 몸체(IC, 트랜지스터, 전해콘덴서)
    dk = darkish.astype(np.uint8)
    dk = cv2.morphologyEx(dk, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    cls[dk] = COMPONENT
    return cls


def analyze(img: np.ndarray, p: PatternParams | None = None) -> PatternResult:
    p = p or PatternParams()
    cls = classify(img, p)

    trace = (cls == TRACE).astype(np.uint8)
    metal = (cls == METAL).astype(np.uint8)
    silk = (cls == SILK).astype(np.uint8)
    trace = cv2.morphologyEx(trace, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))

    conductor = cv2.bitwise_or(trace, metal)
    # 작은 조각 제거
    n, lab, st, _ = cv2.connectedComponentsWithStats(conductor, connectivity=8)
    keep = np.zeros(n, bool)
    keep[1:] = st[1:, cv2.CC_STAT_AREA] >= p.px2(p.min_trace_mm2)
    conductor = keep[lab].astype(np.uint8)

    # 실크를 건너 연결: 실크 픽셀을 통해서만 이어지는 도체 조각들을 '불확실 연결'로 기록
    _, base_lab = cv2.connectedComponents(conductor, connectivity=8)
    bridged = cv2.bitwise_or(conductor, cv2.bitwise_and(silk, cv2.dilate(conductor, np.ones((3, 3), np.uint8))))
    bridged = cv2.morphologyEx(bridged, cv2.MORPH_CLOSE,
                               cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (_odd(p.px(p.silk_max_width_mm) + 2),) * 2))
    bridged &= (conductor | silk)
    _, br_lab = cv2.connectedComponents(bridged, connectivity=8)

    # 브리지 그룹별로 원래 도체 조각들을 묶는다
    groups: dict[int, set[int]] = {}
    ys, xs = np.nonzero(base_lab)
    pairs = np.unique(np.stack([br_lab[ys, xs], base_lab[ys, xs]], axis=1), axis=0)
    for b_lbl, c_lbl in pairs:
        groups.setdefault(int(b_lbl), set()).add(int(c_lbl))
    remap = np.arange(base_lab.max() + 1, dtype=np.int32)
    links: list[tuple[int, int]] = []
    for members in groups.values():
        root = min(members)
        for m in members:
            remap[m] = root
            if m != root:
                links.append((root, m))
    final = remap[base_lab]

    # 불확실 연결 위치: 이어 붙여진 조각의 중심 근처
    _, _, _, cents = cv2.connectedComponentsWithStats(conductor, connectivity=8)
    uncertain = [
        {"from_segment": a, "to_segment": b, "near": [int(cents[b][0]), int(cents[b][1])],
         "reason": "실크 글씨를 건너 이어짐 — 탐침으로 확인 필요"}
        for a, b in links
    ]

    # 패드 목록 (금속 덩어리 중심)
    pads = []
    n, plab, pst, pc = cv2.connectedComponentsWithStats(metal, connectivity=8)
    for i in range(1, n):
        area = int(pst[i, cv2.CC_STAT_AREA])
        if area < p.px2(0.05):
            continue
        x, y = pc[i]
        net = int(np.bincount(final[plab == i]).argmax())
        pads.append({"id": f"V{len(pads) + 1}", "x": float(x), "y": float(y),
                     "area_mm2": round(area / p.px_per_mm ** 2, 3), "segment": net})

    total = cls.size
    stats = {CLASS_NAMES[k]: round(float((cls == k).sum()) / total, 3) for k in CLASS_NAMES}
    stats["segments"] = int(len(np.unique(final)) - 1)
    stats["uncertain_links"] = len(uncertain)
    return PatternResult(classes=cls, conductor_labels=final, pads=pads, uncertain_links=uncertain, stats=stats)


def render_classes(cls: np.ndarray) -> np.ndarray:
    out = np.zeros(cls.shape + (3,), np.uint8)
    for k, col in CLASS_COLORS.items():
        out[cls == k] = col
    return out


def render_segments(img: np.ndarray, res: PatternResult) -> np.ndarray:
    """연결된 도체 조각마다 다른 색 — 사람이 보고 끊김/붙음을 검수하는 이미지."""
    lab = res.conductor_labels
    rng = np.random.default_rng(1)
    colors = rng.integers(60, 255, (lab.max() + 1, 3)).astype(np.uint8)
    colors[0] = 0
    out = (img * 0.25).astype(np.uint8)
    m = lab > 0
    out[m] = colors[lab[m]]
    out[res.classes == 4] = (out[res.classes == 4] * 0.5 + np.array([60, 20, 70]) * 0.5).astype(np.uint8)
    for u in res.uncertain_links:
        cv2.circle(out, tuple(u["near"]), 6, (0, 0, 255), 2)
    return out
