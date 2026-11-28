"""측정값 → 판단: 두 탐침 사이에 무엇이 있는가?

부품이 실장된(전원 OFF) 기판에서 두 점을 찍으면 결과는 다음 중 하나다.

  SHORT      같은 넷 (동박으로 직접 연결)          → 넷 병합
  INDUCTOR   저항은 거의 0인데 전류 계단에 역기전력  → 다른 넷 (코일/초크)
  RESISTIVE  수 Ω 이상의 저항 (저항기, 또는 여러 부품 경로)
  DIODE      저전압에선 끊김, 고전압(2V)에선 한 방향만 도통
  CAPACITIVE 전압이 시간에 따라 계속 오름 (콘덴서 충전 중)
  OPEN       아무것도 측정 안 됨

측정 방법 (펌웨어 firmware/probe_meter 참고):
  1) 저전압 모드: 정전류(10mA/1mA/100µA/10µA 자동 전환), 최대 0.2V 제한
     → 반도체(다이오드, IC 보호다이오드)가 켜지지 않아 저항만 보인다 (0.2V/10µA = 20kΩ 까지)
     4선식(켈빈) 측정이라 탐침 접촉저항이 빠지고 mΩ 단위까지 읽힌다.
  2) 계단 응답: 전류를 켠 직후 수십 µs 전압 튐(L·di/dt) → 코일 판별
  3) 시간 변화: 10ms 간격 두 번 측정 → dV/dt 로 콘덴서 판별
  4) 고전압 모드: 최대 2V, 양방향 → 다이오드 방향/순방향 전압
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Kind(str, Enum):
    SHORT = "short"
    INDUCTOR = "inductor"
    RESISTIVE = "resistive"
    DIODE = "diode"
    CAPACITIVE = "capacitive"
    OPEN = "open"


@dataclass
class Reading:
    """측정기 한 번의 결과 (단위: Ω, V/s, V)."""
    r_ohm: float                 # 저전압 4선식 저항 (inf = 한계 초과)
    dvdt: float = 0.0            # 저전압 모드 전압 상승률 [V/s]
    kick_v: float = 0.0          # 전류 계단 직후 튀는 전압 [V]
    vf_fwd: float | None = None  # 고전압 모드 A→B 전압 (None = 도통 없음)
    vf_rev: float | None = None  # 고전압 모드 B→A 전압
    r_hv: float = float("inf")   # 고전압(2V) 모드 실효 저항 — 다이오드/IC 보호다이오드 경로까지 포함
    contact_ok: bool = True      # 켈빈 탐침 접촉 확인 (각 헤드의 force-sense 핀 사이 도통)


@dataclass
class Judgement:
    kind: Kind
    value: float | None = None   # 저항[Ω] 또는 다이오드 Vf[V]
    note: str = ""
    confident: bool = True

    def __str__(self) -> str:
        v = "" if self.value is None else f" {self.value:.4g}"
        return f"{self.kind.value}{v}{'' if self.confident else ' (?)'} {self.note}".strip()


# 판단 임계값 — 실제 기계에서 교정(calibration)으로 조정
SHORT_MAX_OHM = 0.5       # 이하면 동박 연결 후보
SURE_SHORT_OHM = 0.05     # 이하면 확실한 동박 연결
KICK_MIN_V = 0.02         # 이 이상 튀면 코일
DVDT_MIN = 0.5            # V/s 이상이면 콘덴서 충전 중
OPEN_OHM = 20_000.0       # 0.2V / 10µA 이상 → 저전압 모드 측정 한계


def judge(r: Reading) -> Judgement:
    if r.r_ohm <= SHORT_MAX_OHM:
        if r.kick_v >= KICK_MIN_V:
            return Judgement(Kind.INDUCTOR, r.r_ohm, "전류 계단에 역기전력 → 코일/초크")
        if r.r_ohm <= SURE_SHORT_OHM:
            return Judgement(Kind.SHORT, r.r_ohm)
        # 0.05~0.5Ω: 긴 배선 또는 전류검출 션트 저항 — 확신 낮음 표시
        return Judgement(Kind.SHORT, r.r_ohm, "긴 배선 또는 션트저항 가능성", confident=False)

    if r.dvdt >= DVDT_MIN:
        return Judgement(Kind.CAPACITIVE, None, f"dV/dt={r.dvdt:.3g} V/s")

    if r.r_ohm < OPEN_OHM:
        return Judgement(Kind.RESISTIVE, r.r_ohm)

    # 저전압에서 안 통함 → 고전압 결과로 다이오드 판단
    f, b = r.vf_fwd, r.vf_rev
    if f is not None and b is None:
        return Judgement(Kind.DIODE, f, "A→B 순방향 (A=애노드)")
    if b is not None and f is None:
        return Judgement(Kind.DIODE, b, "B→A 순방향 (B=애노드)")
    if f is not None and b is not None:
        return Judgement(Kind.RESISTIVE, None, "양방향 도통 (고저항 또는 복합 경로)", confident=False)
    return Judgement(Kind.OPEN)
