"""현미경 카메라 점검: PC에서 실제로 나오는 해상도와 속도를 확인하고 사진을 한 장 저장한다.

    pip install opencv-python numpy
    python tools/camera_check.py            # 0번 카메라
    python tools/camera_check.py 1          # 다른 번호 (노트북 내장 카메라가 0번이면 1번)
"""
import sys
import time

import cv2

CANDIDATES = [(640, 480), (1280, 720), (1920, 1080), (2560, 1440), (3840, 2160)]


def main(index: int = 0) -> None:
    backend = cv2.CAP_DSHOW if sys.platform.startswith("win") else cv2.CAP_ANY
    cap = cv2.VideoCapture(index, backend)
    if not cap.isOpened():
        print(f"{index}번 카메라를 열 수 없습니다. 번호를 바꿔 보세요 (0, 1, 2 ...).")
        print("※ USB로 연결해도 안 잡히면, 이 카메라의 USB가 PC 연결(UVC)을 지원하지 않는 것일 수 있습니다.")
        return
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    ok_modes = []
    for w, h in CANDIDATES:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
        for _ in range(3):
            cap.read()
        t, n = time.time(), 0
        while time.time() - t < 1.0:
            ok, frame = cap.read()
            n += ok
        if ok and frame is not None:
            real = (frame.shape[1], frame.shape[0])
            ok_modes.append(real)
            print(f"요청 {w}x{h} → 실제 {real[0]}x{real[1]}, 약 {n} fps")
    if not ok_modes:
        print("영상이 들어오지 않습니다.")
        return
    best = max(ok_modes, key=lambda r: r[0] * r[1])
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, best[0])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, best[1])
    for _ in range(5):
        ok, frame = cap.read()
    cv2.imwrite("camera_check.jpg", frame)
    sharp = cv2.Laplacian(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
    print(f"\n최대 해상도 {best[0]}x{best[1]} — camera_check.jpg 저장 (선명도 {sharp:.0f})")
    print("이 사진과 위 결과를 채팅으로 보내주세요. 자를 같이 찍으면 1mm당 픽셀 수도 계산해 드립니다.")
    cap.release()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
