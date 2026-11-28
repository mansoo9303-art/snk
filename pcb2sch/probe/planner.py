"""탐침 계획 + 자동 판단 → 넷리스트.

기계가 스스로 "어느 두 점을 찍을지" 정하고, 측정값을 판단(classify.judge)해서
같은 넷이면 합치고, 아니면 넷 사이에 어떤 부품이 있는지 기록한다.

전략 (패드 N개, 넷 K개일 때 N²/2 번 대신 대략 N × (몇 번) 으로 줄이기):
  1. 각 패드를 '기존 넷 대표'와만 비교한다 (넷 안의 모든 패드와 비교할 필요 없음).
  2. 후보 넷을 '가까운 순 + 큰 넷 우선(GND/VCC)'으로 정렬 → 대개 처음 몇 번 안에 맞는 넷을 찾는다.
  3. 카메라가 이미 이어진 것으로 본 패드(prior_group)는 그 넷부터 확인한다.
  4. 어떤 넷에도 안 맞으면(새 넷) 탐침 접촉 불량일 수 있으므로 다시 찍어 재확인한다.

이동 기구: 같은 Y 레일 위의 갠트리 두 개(헤드 A, B). 탐침 팔이 앞/뒤로 비스듬히 뻗어 있어
Y 가 작은 패드는 A, 큰 패드는 B 가 맡으면 충돌 없이 가까운 두 점도 찍을 수 있다.
"""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

from .classify import Judgement, Kind, Reading, judge


@dataclass
class PadInfo:
    id: str
    x: float
    y: float
    prior_group: int | None = None   # 카메라가 같은 배선으로 본 그룹 번호


@dataclass
class MachineModel:
    speed_mm_s: float = 150.0     # XY 이동 속도
    touch_s: float = 0.35         # Z 하강 + 안정 + 상승
    measure_s: float = 0.08       # 측정 시간 (저전압 + 계단 + dV/dt)


@dataclass
class PlanResult:
    nets: list[list[str]]
    links: list[dict]                       # 넷 사이 판단 결과 (부품 힌트)
    uncertain: list[dict]                   # 사람이 확인하면 좋은 판단
    n_measure: int = 0
    travel_mm: float = 0.0
    est_seconds: float = 0.0
    log: list[tuple[str, str, str]] = field(default_factory=list)


class Planner:
    def __init__(
        self,
        pads: list[PadInfo],
        measure: Callable[[str, str], Reading],
        machine: MachineModel | None = None,
        retry_new_net: int = 3,
        keep_log: bool = False,
    ) -> None:
        self.pads = {p.id: p for p in pads}
        self.measure_fn = measure
        self.m = machine or MachineModel()
        self.retry_new_net = retry_new_net
        self.keep_log = keep_log
        self.head = {"A": (0.0, 0.0), "B": (0.0, 1e3)}
        self.result = PlanResult(nets=[], links=[], uncertain=[])

    # ---- 기계 동작 (이동거리/시간 집계) ----
    def _probe(self, pa: str, pb: str) -> Judgement:
        a, b = self.pads[pa], self.pads[pb]
        lo, hi = (a, b) if a.y <= b.y else (b, a)
        for head, pad in (("A", lo), ("B", hi)):
            hx, hy = self.head[head]
            self.result.travel_mm += math.hypot(pad.x - hx, pad.y - hy)
            self.head[head] = (pad.x, pad.y)
        self.result.n_measure += 1
        j = judge(self.measure_fn(pa, pb))
        if self.keep_log:
            self.result.log.append((pa, pb, str(j)))
        return j

    # ---- 계획 ----
    def _candidates(self, p: PadInfo, nets: list[list[str]], group_net: dict[int, int]) -> list[int]:
        def score(i: int) -> float:
            d = min(math.hypot(self.pads[q].x - p.x, self.pads[q].y - p.y) for q in nets[i])
            return d / (1.0 + math.log(len(nets[i])))
        order = sorted(range(len(nets)), key=score)
        if p.prior_group is not None and p.prior_group in group_net:
            g = group_net[p.prior_group]
            order.remove(g)
            order.insert(0, g)
        return order

    def _nearest_member(self, p: PadInfo, net: list[str], skip: set[str] = frozenset()) -> str | None:
        members = [q for q in net if q not in skip]
        if not members:
            return None
        return min(members, key=lambda q: math.hypot(self.pads[q].x - p.x, self.pads[q].y - p.y))

    def run(self) -> PlanResult:
        nets: list[list[str]] = []
        group_net: dict[int, int] = {}
        links: dict[tuple[int, int], Judgement] = {}

        # 카메라 그룹끼리 묶어서, 가까운 순서로 진행 (헤드 이동 최소화)
        order = sorted(self.pads.values(), key=lambda p: (round(p.y / 20), p.x if round(p.y / 20) % 2 == 0 else -p.x))

        for p in order:
            found = None
            seen_any = False
            pending: list[tuple[int, Judgement]] = []
            cands = self._candidates(p, nets, group_net) if nets else []
            for i in cands:
                rep = self._nearest_member(p, nets[i])
                j = self._probe(rep, p.id)
                if j.kind == Kind.SHORT:
                    found = i
                    if not j.confident:
                        self.result.uncertain.append({"pads": [rep, p.id], "judgement": str(j)})
                    break
                if j.kind != Kind.OPEN:
                    seen_any = True
                    pending.append((i, j))

            # 새 넷 판정 전 재확인: 접촉 불량이면 모든 측정이 OPEN 으로 나온다
            if found is None and nets:
                tried: dict[int, set[str]] = {}
                for attempt in range(self.retry_new_net):
                    for i in cands[: max(3, 8 // (attempt + 1))] if seen_any else cands:
                        used = tried.setdefault(i, {self._nearest_member(p, nets[i])})
                        rep = self._nearest_member(p, nets[i], skip=used) or next(iter(used))
                        used.add(rep)
                        j = self._probe(rep, p.id)
                        if j.kind == Kind.SHORT:
                            found = i
                            break
                        if j.kind != Kind.OPEN:
                            seen_any = True
                    if found is not None or seen_any:
                        break

            if found is None:
                nets.append([p.id])
                found = len(nets) - 1
            else:
                nets[found].append(p.id)
            if p.prior_group is not None:
                group_net.setdefault(p.prior_group, found)
            for i, j in pending:
                if i != found:
                    links.setdefault((min(i, found), max(i, found)), j)

        names = {i: f"N{k + 1}" for k, i in enumerate(sorted(range(len(nets)), key=lambda i: -len(nets[i])))}
        self.result.nets = [sorted(nets[i], key=lambda s: int(s[1:])) for i in sorted(names, key=lambda i: int(names[i][1:]))]
        self.result.links = [
            {"nets": [names[a], names[b]], "kind": j.kind.value, "value": j.value, "note": j.note}
            for (a, b), j in links.items()
        ]
        r = self.result
        r.est_seconds = r.travel_mm / 2 / self.m.speed_mm_s + r.n_measure * (self.m.touch_s + self.m.measure_s)
        return r
