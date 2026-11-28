"""가상 '부품 실장 기판' — 하드웨어 없이 판단 알고리즘을 검증하기 위한 시뮬레이터.

정답 넷과 넷 사이 부품(저항, 다이오드, 콘덴서, 코일)을 무작위로 만들고,
두 패드를 찍었을 때 측정기가 내놓을 값을 물리적으로 그럴듯하게 계산한다.

  - 저전압 모드 저항: 저항+코일로 된 회로망의 '실효 저항'을 라플라시안 유사역행렬로 계산
    (병렬 경로 때문에 실제 저항값보다 작게 읽히는 현상까지 재현)
  - 코일: 회로망에서 코일을 뺐을 때 저항이 크게 오르면 전류 계단에 역기전력이 생긴다
  - 큰 콘덴서: 충전되는 동안 dV/dt
  - 다이오드: 고전압 모드에서 한 방향만 도통
  - 탐침 접촉 불량: 일정 확률로 OPEN 으로 읽힘
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .classify import Reading


@dataclass
class SimPad:
    id: str
    net: int
    x: float
    y: float
    side: str = "top"   # top / bottom / both(스루홀·비아: 양면에서 찍을 수 있음)


@dataclass
class Part:
    kind: str      # R, L, C, D
    a: int         # 넷 번호 (D 는 a=애노드)
    b: int
    value: float   # Ω, H 대신 DCR[Ω], F, Vf[V]


@dataclass
class VirtualBoard:
    pads: list[SimPad]
    parts: list[Part]
    n_nets: int
    contact_fail: float = 0.0
    rng: np.random.Generator = field(default_factory=lambda: np.random.default_rng(0))
    n_touches: int = 0

    def __post_init__(self) -> None:
        self.by_id = {p.id: p for p in self.pads}
        self._r_with_l = self._eff_matrix(include_l=True)
        self._r_without_l = self._eff_matrix(include_l=False)
        self._r_hv = self._eff_matrix(include_l=True, include_d=True)

    # ---- 회로망 계산 ----
    def _eff_matrix(self, include_l: bool, include_d: bool = False) -> np.ndarray:
        # include_d: 고전압 모드 근사 — 도통한 다이오드를 수백 Ω 저항으로 취급
        n = self.n_nets
        lap = np.zeros((n, n))
        for p in self.parts:
            if p.kind == "R" or (p.kind == "L" and include_l) or (p.kind == "D" and include_d):
                g = 1.0 / max(p.value if p.kind != "D" else 300.0 * p.value / 0.6, 1e-6)
                lap[p.a, p.a] += g
                lap[p.b, p.b] += g
                lap[p.a, p.b] -= g
                lap[p.b, p.a] -= g
        lap += np.eye(n) * 1e-12  # 떠 있는 넷 수치 안정화 (≈ 1TΩ 누설)
        pinv = np.linalg.pinv(lap, hermitian=True)
        d = np.diag(pinv)
        return d[:, None] + d[None, :] - 2 * pinv

    def _cap_between(self, a: int, b: int) -> float:
        return sum(p.value for p in self.parts if p.kind == "C" and {p.a, p.b} == {a, b})

    def _diode(self, a: int, b: int) -> tuple[float | None, float | None]:
        fwd = rev = None
        for p in self.parts:
            if p.kind == "D" and p.a == a and p.b == b:
                fwd = p.value
            if p.kind == "D" and p.a == b and p.b == a:
                rev = p.value
        return fwd, rev

    # ---- 측정 ----
    def touch_ok(self) -> bool:
        self.n_touches += 1
        return self.rng.random() >= self.contact_fail

    def measure(self, pad_a: str, pad_b: str) -> Reading:
        ok = self.touch_ok() & self.touch_ok()
        if not ok:  # 켈빈 탐침이라 접촉 불량은 측정기가 스스로 알아챈다
            return Reading(r_ohm=math.inf, contact_ok=False)
        pa, pb = self.by_id[pad_a], self.by_id[pad_b]
        noise = lambda s: float(self.rng.normal(0, s))  # noqa: E731
        if pa.net == pb.net:
            length_mm = math.hypot(pa.x - pb.x, pa.y - pb.y) * 1.5
            r = 0.0005 * length_mm + 0.001 + abs(noise(0.001))  # 1oz 동박 ~0.5mΩ/mm
            return Reading(r_ohm=r, r_hv=r)
        a, b = pa.net, pb.net
        r_hv = float(self._r_hv[a, b]) * (1 + noise(0.01))
        r_hv = math.inf if r_hv > 200_000 else r_hv
        r = float(self._r_with_l[a, b]) * (1 + noise(0.01))
        r_no_l = float(self._r_without_l[a, b])
        kick = 0.0
        if r < 1.0 and r_no_l > 10 * max(r, 1e-3):
            kick = 0.05 + abs(noise(0.01))
        c = self._cap_between(a, b)
        dvdt = 1e-3 / c if (c >= 10e-6 and r > 50) else 0.0  # 1mA 로 큰 콘덴서 충전
        fwd, rev = self._diode(a, b)
        if r > 20_000:
            r = math.inf
        return Reading(r_ohm=r, dvdt=dvdt, kick_v=kick, vf_fwd=fwd, vf_rev=rev, r_hv=r_hv)

    def true_nets(self) -> list[set[str]]:
        groups: dict[int, set[str]] = {}
        for p in self.pads:
            groups.setdefault(p.net, set()).add(p.id)
        return list(groups.values())


def random_board(
    n_nets: int = 60,
    n_pads: int = 300,
    size_mm: tuple[float, float] = (150, 200),
    contact_fail: float = 0.02,
    seed: int = 0,
    channels: int = 0,
    through_hole_ratio: float = 0.3,
) -> VirtualBoard:
    """GND/전원처럼 큰 넷 몇 개 + 작은 신호 넷 다수인, 실제 기판과 비슷한 분포."""
    rng = np.random.default_rng(seed)
    w, h = size_mm
    # 넷 크기: GND 가 가장 크고 나머지는 2~6핀 위주
    weights = np.ones(n_nets)
    weights[0] = n_pads * 0.25 / max(1, n_nets)  # GND
    if n_nets > 2:
        weights[1] = weights[0] * 0.4               # VCC
    weights = weights / weights.sum()
    counts = np.maximum(1, rng.multinomial(n_pads - n_nets, weights) + 1)
    centers = rng.uniform([0, 0], [w, h], size=(n_nets, 2))
    pads = []
    for net, cnt in enumerate(counts):
        spread = 60 if net < 2 else 12
        for _ in range(cnt):
            x, y = np.clip(centers[net] + rng.normal(0, spread, 2), [0, 0], [w, h])
            pads.append(SimPad(id="", net=net, x=float(x), y=float(y)))
    # 똑같은 회로가 반복되는 채널 (예: 포토커플러 입력 8채널) — 지문이 서로 같아지는 어려운 경우
    ch_parts: list[Part] = []
    for c in range(channels):
        base = n_nets
        n_nets += 3                      # 입력, 중간, 출력 넷
        cx, cy = 10 + c * (w - 20) / max(1, channels), h * 0.85
        for k, cnt in enumerate((2, 2, 3)):
            for j in range(cnt):
                pads.append(SimPad(id="", net=base + k, x=cx + j * 2.5, y=cy + k * 4))
        ch_parts += [Part("R", base, base + 1, 1000.0), Part("D", base + 1, 0, 0.7),
                     Part("R", base + 2, 1, 10_000.0), Part("C", base + 2, 0, 100e-9)]
    rng.shuffle(pads)
    for i, p in enumerate(pads, 1):
        p.id = f"P{i}"
        r = rng.random()
        p.side = "both" if r < through_hole_ratio else ("top" if r < 0.85 else "bottom")

    parts: list[Part] = []
    n_rand = n_nets - 3 * channels
    for net in range(2, n_rand):  # 모든 신호 넷은 어떤 부품으로든 다른 넷과 이어짐
        other = int(rng.integers(0, n_rand))
        if other == net:
            other = 0
        kind = rng.choice(["R", "R", "R", "C", "D", "L"], p=[0.3, 0.2, 0.1, 0.2, 0.12, 0.08])
        if kind == "R":
            val = float(10 ** rng.uniform(0, 5))          # 1Ω ~ 100kΩ
        elif kind == "C":
            val = float(10 ** rng.uniform(-9, -3))        # 1nF ~ 1000µF
        elif kind == "D":
            val = float(rng.choice([0.25, 0.6, 0.7]))     # 쇼트키 / 실리콘
        else:
            val = float(10 ** rng.uniform(-2.3, -0.5))    # 코일 DCR 5mΩ ~ 0.3Ω
        parts.append(Part(str(kind), net, other, val))
    parts.append(Part("C", 1, 0, 1000e-6))  # 전원 평활 콘덴서
    parts += ch_parts
    return VirtualBoard(pads=pads, parts=parts, n_nets=n_nets, contact_fail=contact_fail, rng=rng)
