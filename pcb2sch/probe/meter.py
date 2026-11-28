"""측정기(ESP32 probe_meter) PC 연결.

    pip install pyserial
    python -m pcb2sch.probe.meter COM5          # 윈도우
    python -m pcb2sch.probe.meter /dev/ttyACM0  # 리눅스

엔터를 누를 때마다 한 번 재고 판단 결과를 출력한다. 'c 10' 처럼 치면 보정(CAL 10).
"""
from __future__ import annotations

import json
import math
import sys

from .classify import Reading, judge


def parse_reading(line: str) -> Reading:
    d = json.loads(line)
    if "error" in d:
        raise RuntimeError(d["error"])
    inf = lambda v: math.inf if v is None else float(v)  # noqa: E731
    return Reading(
        r_ohm=inf(d.get("r_ohm")), dvdt=float(d.get("dvdt", 0)), kick_v=float(d.get("kick_v", 0)),
        vf_fwd=None if d.get("vf_fwd") is None else float(d["vf_fwd"]),
        vf_rev=None if d.get("vf_rev") is None else float(d["vf_rev"]),
        r_hv=inf(d.get("r_hv")), contact_ok=bool(d.get("contact_ok", True)),
    )


class Meter:
    def __init__(self, port: str, baud: int = 115200, timeout: float = 5.0):
        import serial  # pyserial
        self.ser = serial.Serial(port, baud, timeout=timeout)
        self.ser.reset_input_buffer()

    def _cmd(self, cmd: str) -> str:
        self.ser.write((cmd + "\n").encode())
        return self.ser.readline().decode(errors="replace").strip()

    def ident(self) -> str:
        return self._cmd("ID")

    def measure(self) -> Reading:
        return parse_reading(self._cmd("MEAS"))

    def vi_curve(self, n: int = 25, vmax: float = 2.0) -> list[tuple[float, float]]:
        d = json.loads(self._cmd(f"VI {n} {vmax}"))
        if "error" in d:
            raise RuntimeError(d["error"])
        return [tuple(p) for p in d["vi"]]

    def calibrate(self, ohms: float) -> dict:
        return json.loads(self._cmd(f"CAL {ohms}"))


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        return
    m = Meter(sys.argv[1])
    print("연결:", m.ident())
    print("엔터 = 측정, 'c 0' / 'c 10' / 'c 1000' = 보정, 'v' = V-I 곡선, 'q' = 종료")
    while True:
        cmd = input("> ").strip()
        if cmd == "q":
            break
        try:
            if cmd.startswith("c"):
                print(m.calibrate(float(cmd[1:] or 0)))
            elif cmd == "v":
                for v, i in m.vi_curve():
                    print(f"{v:+.3f} V  {i * 1000:+.4f} mA")
            else:
                r = m.measure()
                print(f"{judge(r)}   (r={r.r_ohm:.4g}Ω, dV/dt={r.dvdt:.3g}, kick={r.kick_v:.3g}V, "
                      f"Vf={r.vf_fwd}, Vr={r.vf_rev})")
        except RuntimeError as e:
            print("오류:", e, "(잔류 전압이면 기판 콘덴서를 방전시키세요)")


if __name__ == "__main__":
    main()
