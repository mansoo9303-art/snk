"""연결성 분석: 마스크 → 패드 목록 + 넷(전기적으로 연결된 그룹)."""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np


@dataclass
class Pad:
    id: str
    layer: str
    x: float
    y: float
    area: int
    has_hole: bool = False
    net: str | None = None


@dataclass
class LayerResult:
    name: str
    labels: np.ndarray            # 동박 연결요소 라벨 이미지
    pads: list[Pad] = field(default_factory=list)
    holes: list[tuple[float, float]] = field(default_factory=list)


class UnionFind:
    def __init__(self) -> None:
        self.parent: dict = {}

    def find(self, a):
        self.parent.setdefault(a, a)
        while self.parent[a] != a:
            self.parent[a] = self.parent[self.parent[a]]
            a = self.parent[a]
        return a

    def union(self, a, b) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _label_at(labels: np.ndarray, region: np.ndarray) -> int:
    """영역 안에서 가장 많이 나오는 0이 아닌 라벨."""
    vals = labels[region > 0]
    vals = vals[vals > 0]
    if vals.size == 0:
        return 0
    return int(np.bincount(vals).argmax())


def analyze_layer(
    name: str, copper: np.ndarray, pads: np.ndarray, holes: np.ndarray, min_pad_area: int = 30
) -> LayerResult:
    # 패드 가장자리 블러 때문에 배선과 1~2px 끊기는 것을 막기 위해 패드를 살짝 키워서 합친다
    grown = cv2.dilate(pads, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    conductive = cv2.bitwise_or(copper, grown)
    _, labels = cv2.connectedComponents(conductive, connectivity=8)
    result = LayerResult(name=name, labels=labels)

    n, plabels, stats, cents = cv2.connectedComponentsWithStats(pads, connectivity=8)
    hole_px = holes > 0
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area < min_pad_area:
            continue
        region = (plabels == i).astype(np.uint8)
        filled = cv2.morphologyEx(region, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        has_hole = bool((hole_px & (cv2.dilate(filled, np.ones((3, 3), np.uint8)) > 0)).any())
        result.pads.append(
            Pad(id="", layer=name, x=float(cents[i][0]), y=float(cents[i][1]), area=area, has_hole=has_hole)
        )
        result.pads[-1]._label = _label_at(labels, region)  # type: ignore[attr-defined]

    hn, _, _, hcents = cv2.connectedComponentsWithStats(holes, connectivity=8)
    result.holes = [(float(c[0]), float(c[1])) for c in hcents[1:hn]]
    return result


def _label_near(labels: np.ndarray, x: float, y: float, r: int = 6) -> int:
    h, w = labels.shape
    x0, x1 = max(0, int(x) - r), min(w, int(x) + r + 1)
    y0, y1 = max(0, int(y) - r), min(h, int(y) + r + 1)
    patch = labels[y0:y1, x0:x1]
    vals = patch[patch > 0]
    return int(np.bincount(vals).argmax()) if vals.size else 0


def build_netlist(layers: list[LayerResult]) -> dict:
    """레이어별 결과를 합쳐 최종 넷리스트를 만든다.

    양면 기판이면 구멍(비아/스루홀) 위치에서 앞/뒷면 동박을 하나의 넷으로 합친다.
    뒷면 이미지는 미리 좌우반전 + 정렬되어 앞면과 같은 좌표계라고 가정한다.
    """
    uf = UnionFind()

    if len(layers) == 2:
        top, bot = layers
        holes = top.holes + bot.holes
        for x, y in holes:
            a = _label_near(top.labels, x, y)
            b = _label_near(bot.labels, x, y)
            if a and b:
                uf.union((top.name, a), (bot.name, b))

    # 패드 정렬 및 이름 붙이기 (위→아래, 왼쪽→오른쪽)
    all_pads: list[Pad] = []
    for layer in layers:
        all_pads.extend(layer.pads)
    all_pads.sort(key=lambda p: (round(p.y / 10), p.x))
    for i, p in enumerate(all_pads, 1):
        p.id = f"P{i}"

    groups: dict = {}
    for p in all_pads:
        lbl = p._label  # type: ignore[attr-defined]
        if lbl == 0:
            key = ("isolated", p.id)
        else:
            key = uf.find((p.layer, lbl))
        groups.setdefault(key, []).append(p)

    nets = []
    ordered = sorted(groups.values(), key=lambda ps: min(int(q.id[1:]) for q in ps))
    for i, ps in enumerate(ordered, 1):
        name = f"N{i}"
        for p in ps:
            p.net = name
        nets.append({"name": name, "pads": [p.id for p in ps]})

    return {
        "pads": [
            {
                "id": p.id,
                "layer": p.layer,
                "x": round(p.x, 1),
                "y": round(p.y, 1),
                "area": p.area,
                "through_hole": p.has_hole,
                "net": p.net,
            }
            for p in all_pads
        ],
        "nets": nets,
    }
