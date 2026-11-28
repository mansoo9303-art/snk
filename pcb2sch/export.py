"""결과 출력: JSON 넷리스트, 텍스트 넷리스트, 색칠된 확인용 이미지, 간단한 회로 연결도(SVG)."""
from __future__ import annotations

import colorsys
import json
from pathlib import Path

import cv2
import numpy as np


def _net_colors(nets: list[dict]) -> dict[str, tuple[int, int, int]]:
    colors = {}
    n = max(1, len(nets))
    for i, net in enumerate(nets):
        r, g, b = colorsys.hsv_to_rgb(i / n, 0.85, 1.0)
        colors[net["name"]] = (int(b * 255), int(g * 255), int(r * 255))
    return colors


def write_json(netlist: dict, path: Path) -> None:
    path.write_text(json.dumps(netlist, ensure_ascii=False, indent=2), encoding="utf-8")


def write_text(netlist: dict, path: Path) -> None:
    lines = ["# PCB 사진에서 추출한 넷리스트", ""]
    for net in netlist["nets"]:
        lines.append(f"{net['name']}: {' '.join(net['pads'])}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def draw_overlay(img: np.ndarray, layer_labels: np.ndarray, netlist: dict, layer: str) -> np.ndarray:
    """같은 넷의 배선을 같은 색으로 칠하고 패드 이름을 적는다 (사람이 검수하기 위한 이미지)."""
    out = (img * 0.35).astype(np.uint8)
    colors = _net_colors(netlist["nets"])
    pads = [p for p in netlist["pads"] if p["layer"] == layer]
    for p in pads:
        lbl = layer_labels[int(p["y"]), int(p["x"])]
        if lbl and p["net"]:
            out[layer_labels == lbl] = colors[p["net"]]
    for p in pads:
        c = (int(p["x"]), int(p["y"]))
        cv2.circle(out, c, 4, (255, 255, 255), -1)
        cv2.putText(out, f"{p['id']}/{p['net']}", (c[0] + 6, c[1] - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    return out


def write_svg(netlist: dict, path: Path) -> None:
    """패드를 점으로, 같은 넷을 버스선으로 이은 단순한 연결도.

    완성된 회로도가 아니라, KiCad 등에서 회로도를 그릴 때 참고할 '연결 지도'다.
    """
    nets = netlist["nets"]
    colors = _net_colors(nets)
    row_h, left, pad_w = 40, 90, 60
    max_pads = max((len(n["pads"]) for n in nets), default=1)
    width = left + pad_w * max_pads + 40
    height = row_h * len(nets) + 40
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'font-family="monospace" font-size="12">',
        f'<rect width="100%" height="100%" fill="white"/>',
    ]
    for i, net in enumerate(nets):
        y = 30 + i * row_h
        b, g, r = colors[net["name"]]
        col = f"rgb({r},{g},{b})"
        x_end = left + pad_w * (len(net["pads"]) - 1)
        parts.append(f'<text x="10" y="{y + 4}" fill="#222">{net["name"]}</text>')
        parts.append(f'<line x1="{left}" y1="{y}" x2="{x_end}" y2="{y}" stroke="{col}" stroke-width="3"/>')
        for j, pid in enumerate(net["pads"]):
            x = left + pad_w * j
            parts.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{col}" stroke="#222"/>')
            parts.append(f'<text x="{x - 8}" y="{y - 9}" fill="#222">{pid}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")
