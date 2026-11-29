"""가상 기판으로 파이프라인 정답 검증: python -m pytest tests"""
import sys
from pathlib import Path

import cv2
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import make_synthetic as syn  # noqa: E402
from pcb2sch.cli import run  # noqa: E402


def _groups_by_name(result, scale_x=1.0, scale_y=1.0):
    """추출된 패드를 가장 가까운 정답 패드 이름으로 매핑해서 넷 그룹(이름 집합)으로 변환."""
    pos = {p["id"]: (p["x"] / scale_x, p["y"] / scale_y) for p in result["pads"]}

    def nearest(pid):
        x, y = pos[pid]
        return min(syn.TOP_PADS, key=lambda n: (syn.TOP_PADS[n][0] - x) ** 2 + (syn.TOP_PADS[n][1] - y) ** 2)

    groups = {frozenset(nearest(pid) for pid in net["pads"]) for net in result["nets"]}
    return groups


@pytest.fixture
def samples(tmp_path):
    cv2.imwrite(str(tmp_path / "top.png"), syn.make_top())
    cv2.imwrite(str(tmp_path / "bottom.png"), syn.make_bottom())
    cv2.imwrite(str(tmp_path / "photo.png"), syn.place_on_table(syn.make_top()))
    return tmp_path


def test_top_only(samples):
    r = run(str(samples / "top.png"), str(samples / "out1"), no_warp=True, width=syn.W)
    assert len(r["pads"]) == len(syn.TOP_PADS)  # 실크스크린 글씨를 패드로 오인하지 않음
    assert _groups_by_name(r) == {frozenset(g) for g in syn.EXPECTED_TOP_ONLY}


def test_two_layer_via_merge(samples):
    r = run(str(samples / "top.png"), str(samples / "out2"),
            bottom_path=str(samples / "bottom.png"), no_warp=True, width=syn.W)
    assert _groups_by_name(r) == {frozenset(g) for g in syn.EXPECTED_TWO_LAYER}


def test_perspective_photo(samples):
    r = run(str(samples / "photo.png"), str(samples / "out3"), width=syn.W)
    assert len(r["pads"]) == len(syn.TOP_PADS)
    # 원근 보정 후 크기가 약간 다를 수 있으므로 정답 좌표계로 스케일 맞춤
    img = cv2.imread(str(samples / "out3" / "overlay_top.png"))
    sx, sy = img.shape[1] / syn.W, img.shape[0] / syn.H
    assert _groups_by_name(r, sx, sy) == {frozenset(g) for g in syn.EXPECTED_TOP_ONLY}


def test_meter_parse_reading():
    """측정기 펌웨어 JSON → Reading → 판단."""
    from pcb2sch.probe.classify import Kind, judge
    from pcb2sch.probe.meter import parse_reading
    short = parse_reading('{"r_ohm":0.012,"dvdt":0,"kick_v":0,"vf_fwd":null,"vf_rev":null,"r_hv":0.012,"range":0}')
    assert judge(short).kind == Kind.SHORT
    diode = parse_reading('{"r_ohm":null,"dvdt":0,"kick_v":0,"vf_fwd":0.61,"vf_rev":null,"r_hv":1220,"range":-1}')
    assert judge(diode).kind == Kind.DIODE
    coil = parse_reading('{"r_ohm":0.03,"dvdt":0,"kick_v":0.08,"vf_fwd":null,"vf_rev":null,"r_hv":0.03,"range":0}')
    assert judge(coil).kind == Kind.INDUCTOR


def test_dmm_judgement():
    """멀티미터 방식 판단: 2Ω 이하 같은 선, 방향 차이 큰 고저항은 다이오드."""
    import math
    from pcb2sch.probe.classify import Kind
    from pcb2sch.probe.dmm import judge_dmm
    assert judge_dmm(0.8, None).kind == Kind.SHORT
    assert judge_dmm(4700, 4710).kind == Kind.RESISTIVE
    assert judge_dmm(2500, math.inf).kind == Kind.DIODE
    assert judge_dmm(math.inf, math.inf).kind == Kind.OPEN
