"""명령줄 실행: python -m pcb2sch top.jpg [--bottom bottom.jpg] -o out/"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np

from . import export, netlist, preprocess, segment


def _parse_hsv(s: str | None):
    return tuple(int(v) for v in s.split(",")) if s else None


def process_layer(img: np.ndarray, name: str, args, debug_dir: Path | None):
    pads = segment.pad_mask(img, min_pad_px=args.min_pad_px)
    holes = segment.hole_mask(img, pads)
    copper = segment.copper_mask(
        img, mode=args.mode, min_area=args.min_area,
        hsv_lo=_parse_hsv(args.hsv_lo), hsv_hi=_parse_hsv(args.hsv_hi),
    )
    # 실크스크린(흰 글씨)이 배선을 잇지 않도록 흰색 픽셀 제거 (패드는 다시 합쳐진다)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    white = ((hsv[:, :, 1] < 50) & (hsv[:, :, 2] > 170)).astype(np.uint8) * 255
    copper = cv2.bitwise_and(copper, cv2.bitwise_not(white))
    if debug_dir:
        for tag, m in (("copper", copper), ("pads", pads), ("holes", holes)):
            cv2.imwrite(str(debug_dir / f"{name}_{tag}.png"), m)
    return netlist.analyze_layer(name, copper, pads, holes)


def run(top_path: str, out_dir: str, bottom_path: str | None = None, **kw) -> dict:
    parser = build_parser()
    argv = [top_path, "-o", out_dir] + (["--bottom", bottom_path] if bottom_path else [])
    for k, v in kw.items():
        flag = "--" + k.replace("_", "-")
        if v is True:
            argv.append(flag)
        elif v not in (False, None):
            argv += [flag, str(v)]
    return main(parser.parse_args(argv))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pcb2sch", description="PCB 사진 → 넷리스트/연결도")
    p.add_argument("top", help="앞면(부품면) 사진")
    p.add_argument("--bottom", help="뒷면 사진 (양면 기판일 때)")
    p.add_argument("-o", "--out", default="out", help="결과 폴더")
    p.add_argument("--no-warp", action="store_true", help="기판 자동 검출/원근 보정 끄기")
    p.add_argument("--width", type=int, default=1600, help="보정 후 이미지 가로 픽셀")
    p.add_argument("--mode", choices=["auto", "bare", "hsv"], default="auto", help="배선 검출 방식")
    p.add_argument("--hsv-lo", help="hsv 모드 하한, 예: 40,60,120")
    p.add_argument("--hsv-hi", help="hsv 모드 상한, 예: 80,255,255")
    p.add_argument("--min-area", type=int, default=40, help="이보다 작은 동박 조각은 노이즈로 무시")
    p.add_argument("--min-pad-px", type=int, default=7, help="패드 최소 지름(px)")
    p.add_argument("--debug", action="store_true", help="중간 마스크 이미지 저장")
    return p


def main(args) -> dict:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    debug_dir = out if args.debug else None

    top = cv2.imread(args.top)
    if top is None:
        raise SystemExit(f"이미지를 읽을 수 없습니다: {args.top}")
    top = preprocess.normalize_board(top, warp=not args.no_warp, width=args.width)
    images = {"top": top}
    layers = [process_layer(top, "top", args, debug_dir)]

    if args.bottom:
        bot = cv2.imread(args.bottom)
        if bot is None:
            raise SystemExit(f"이미지를 읽을 수 없습니다: {args.bottom}")
        bot = preprocess.normalize_board(bot, warp=not args.no_warp, width=args.width)
        bot = cv2.resize(bot, (top.shape[1], top.shape[0]))
        bot = cv2.flip(bot, 1)  # 뒷면은 좌우가 뒤집혀 보이므로 앞면 좌표계로 맞춘다
        images["bottom"] = bot
        layers.append(process_layer(bot, "bottom", args, debug_dir))

    result = netlist.build_netlist(layers)
    export.write_json(result, out / "netlist.json")
    export.write_text(result, out / "netlist.txt")
    export.write_svg(result, out / "connections.svg")
    for layer in layers:
        cv2.imwrite(str(out / f"overlay_{layer.name}.png"),
                    export.draw_overlay(images[layer.name], layer.labels, result, layer.name))

    print(f"패드 {len(result['pads'])}개, 넷 {len(result['nets'])}개 → {out}/")
    return result


def entry() -> None:
    main(build_parser().parse_args())
