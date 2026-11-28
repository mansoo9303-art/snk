"""손으로 하는 스캔 시험: 기판을 현미경 아래에서 조금씩 옮기며 찍고, 이어붙이고, 패턴을 분석한다.
기계가 완성되기 전에 '현미경 해상도에서 배선이 얼마나 잘 분리되는지' 미리 확인하는 용도.

    pip install opencv-python numpy
    python tools/manual_scan.py [카메라번호]

  스페이스: 사진 찍기 (이웃 사진과 1/3 이상 겹치게 옮기며 찍기)
  Enter   : 찍은 사진 이어붙이기 + 패턴 분석 → scan_out/ 폴더
  q       : 종료
"""
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pcb2sch.vision import pattern  # noqa: E402


def main(index: int = 0) -> None:
    backend = cv2.CAP_DSHOW if sys.platform.startswith("win") else cv2.CAP_ANY
    cap = cv2.VideoCapture(index, backend)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    out = Path("scan_out")
    out.mkdir(exist_ok=True)
    tiles = []
    while True:
        ok, frame = cap.read()
        if not ok:
            print("카메라 영상이 없습니다.")
            break
        view = frame.copy()
        cv2.putText(view, f"tiles: {len(tiles)}  [space]=capture [enter]=stitch [q]=quit",
                    (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)
        cv2.imshow("manual scan", cv2.resize(view, None, fx=0.5, fy=0.5))
        key = cv2.waitKey(1) & 0xFF
        if key == ord(" "):
            tiles.append(frame.copy())
            cv2.imwrite(str(out / f"tile_{len(tiles):03d}.jpg"), frame)
        elif key in (13, 10) and len(tiles) >= 2:
            print(f"{len(tiles)}장 이어붙이는 중...")
            stitcher = cv2.Stitcher_create(cv2.Stitcher_SCANS)   # 평면 스캔 모드
            status, mosaic = stitcher.stitch(tiles)
            if status != cv2.Stitcher_OK:
                print("이어붙이기 실패: 사진끼리 더 많이 겹치게 찍어 보세요.")
                continue
            cv2.imwrite(str(out / "mosaic.jpg"), mosaic)
            px_per_mm = float(input("1mm당 픽셀 수 (모르면 Enter → 100): ") or 100)
            res = pattern.analyze(mosaic, pattern.PatternParams(px_per_mm=px_per_mm))
            cv2.imwrite(str(out / "classes.png"), pattern.render_classes(res.classes))
            cv2.imwrite(str(out / "segments.png"), pattern.render_segments(mosaic, res))
            print("완료:", res.stats, "→ scan_out/ 의 mosaic.jpg, segments.png 를 보내주세요.")
        elif key == ord("q"):
            break
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
