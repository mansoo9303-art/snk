"""PC 연결 멀티미터(OWON XDM1041 등 SCPI 시리얼) + 극성 릴레이(ESP32) 로 측정.

    pip install pyserial
    python -m pcb2sch.probe.dmm COM6 [COM7]      # 멀티미터 포트 [릴레이 ESP32 포트]

엔터 = 측정, 'z' = 탐침 맞대고 0점 보정, 'q' = 종료.

측정 방식:
  1) 저항 측정 (정방향)
  2) 저항이 크면(다이오드 의심) 릴레이로 탐침을 바꿔 역방향도 측정 → 방향 판단
멀티미터는 2선식이라 탐침·선 저항이 들어가므로, 0점 보정값을 빼고
'같은 선' 기준을 2Ω 로 잡는다 (classify 의 기본 0.5Ω 대신).
"""
from __future__ import annotations

import math
import re
import sys
import time

from .classify import Judgement, Kind, Reading

SHORT_MAX_2WIRE = 2.0          # 0점 보정 후 이 값 이하 → 같은 선
OPEN_DMM = 50e6                # 멀티미터가 OL(초과)을 내면 이 이상으로 취급
NUM = re.compile(r"[-+]?\d+(\.\d+)?([eE][-+]?\d+)?")


class Multimeter:
    """SCPI 시리얼 멀티미터. XDM1041/1241 은 115200bps, 'MEAS?' 로 현재 기능 값을 돌려줌."""

    def __init__(self, port: str, baud: int = 115200, timeout: float = 2.0):
        import serial
        self.ser = serial.Serial(port, baud, timeout=timeout)
        time.sleep(0.2)
        self.ser.reset_input_buffer()
        self.zero = 0.0

    def cmd(self, s: str, read: bool = True) -> str:
        self.ser.write((s + "\n").encode())
        return self.ser.readline().decode(errors="replace").strip() if read else ""

    def ident(self) -> str:
        return self.cmd("*IDN?")

    def set_resistance(self) -> None:
        # 공식 프로그래밍 매뉴얼의 CONFigure 명령. 기종에 따라 무시되면 앞판에서 Ω 기능을 직접 선택.
        self.cmd("CONF:RES", read=False)
        time.sleep(0.3)

    def read_ohm(self) -> float:
        txt = self.cmd("MEAS?")
        if not txt or "OL" in txt.upper() or "OVER" in txt.upper():
            return math.inf
        m = NUM.search(txt)
        if not m:
            return math.inf
        v = float(m.group(0))
        return math.inf if v >= OPEN_DMM else v

    def calibrate_zero(self, samples: int = 5) -> float:
        vals = [self.read_ohm() for _ in range(samples)]
        vals = [v for v in vals if math.isfinite(v)]
        self.zero = sorted(vals)[len(vals) // 2] if vals else 0.0
        return self.zero


class PolarityRelay:
    """ESP32 릴레이 펌웨어(firmware/relay_probe) 와 통신. 없으면 극성 바꾸기를 건너뜀."""

    def __init__(self, port: str | None):
        self.ser = None
        if port:
            import serial
            self.ser = serial.Serial(port, 115200, timeout=1)
            time.sleep(1.5)                       # ESP32 재부팅 대기
            self.ser.reset_input_buffer()

    def set(self, reverse: bool) -> None:
        if self.ser:
            self.ser.write(f"POL {1 if reverse else 0}\n".encode())
            self.ser.readline()
            time.sleep(0.05)                      # 릴레이 접점 안정


def judge_dmm(r_fwd: float, r_rev: float | None) -> Judgement:
    if r_fwd <= SHORT_MAX_2WIRE:
        return Judgement(Kind.SHORT, r_fwd, "같은 선")
    if r_rev is not None and (math.isfinite(r_fwd) or math.isfinite(r_rev)):
        hi, lo = max(r_fwd, r_rev), min(r_fwd, r_rev)       # 한쪽이 OL(inf)이어도 다이오드
        if hi > 3 * lo and hi > 1000:
            return Judgement(Kind.DIODE, lo, "A→B 방향으로 잘 통함" if r_fwd < r_rev else "B→A 방향으로 잘 통함",
                             confident=False)
    if math.isfinite(r_fwd):
        return Judgement(Kind.RESISTIVE, r_fwd, "다른 선 (부품을 거쳐 연결)")
    return Judgement(Kind.OPEN, None, "연결 없음")


class DmmProbe:
    """기계 제어 소프트웨어가 쓰는 측정 함수: measure() → Reading (planner 와 호환)."""

    def __init__(self, dmm_port: str, relay_port: str | None = None):
        self.dmm = Multimeter(dmm_port)
        self.dmm.set_resistance()
        self.relay = PolarityRelay(relay_port)

    def measure(self, *_ignored) -> Reading:
        self.relay.set(False)
        fwd = max(0.0, self.dmm.read_ohm() - self.dmm.zero)
        rev = None
        if fwd > SHORT_MAX_2WIRE and self.relay.ser:
            self.relay.set(True)
            rev = max(0.0, self.dmm.read_ohm() - self.dmm.zero)
            self.relay.set(False)
        # classify 와 호환되게: 2선식 기준으로 단락을 판단한 값을 담는다
        r = fwd if fwd > SHORT_MAX_2WIRE else min(fwd, 0.04)
        return Reading(r_ohm=r)

    def judge(self) -> Judgement:
        self.relay.set(False)
        fwd = max(0.0, self.dmm.read_ohm() - self.dmm.zero)
        rev = None
        if fwd > SHORT_MAX_2WIRE and self.relay.ser:
            self.relay.set(True)
            rev = max(0.0, self.dmm.read_ohm() - self.dmm.zero)
            self.relay.set(False)
        return judge_dmm(fwd, rev)


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        return
    p = DmmProbe(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print("멀티미터:", p.dmm.ident() or "(응답 없음 — 포트/속도 확인)")
    print("탐침 두 개를 맞대고 'z' 를 눌러 0점 보정하세요. 엔터 = 측정, q = 종료")
    while True:
        c = input("> ").strip().lower()
        if c == "q":
            break
        if c == "z":
            print(f"0점 = {p.dmm.calibrate_zero():.3f} Ω")
            continue
        t = time.time()
        print(f"{p.judge()}   ({(time.time() - t) * 1000:.0f} ms)")


if __name__ == "__main__":
    main()
