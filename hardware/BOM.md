# 가성비 부품 목록 (리프트 방식, 최대 기판 50×50cm)

> 가격은 2026년 11월 기준 알리익스프레스·국내 쇼핑몰 시세를 바탕으로 한 **대략적인 추정**입니다.
> 링크는 특정 판매자 추천이 아니라 **검색 링크**입니다. 구매 전에 규격(길이, 구멍 지름, 전압)과 후기를 꼭 확인하세요.
> 알리(A) = 싸지만 배송 1~3주, 네이버(N) = 비싸지만 빠름. 작은 부품은 알리, 급한 것은 네이버.

## 1. 가성비를 위해 바꾼 설계

| 항목 | 이전 설계 | 가성비 설계 | 절약 | 성능 영향 |
|---|---|---|---|---|
| 회전 모터 | NEMA23 + 50:1 감속기 (약 15~25만) | **NEMA17 + 27:1 유성기어** + 회전축을 무게중심에 맞춤 + 0°/180° 기계식 멈춤쇠 | 약 12~20만 | 없음. 균형을 맞추면 큰 힘이 필요 없고, 각도는 멈춤쇠가 정확히 잡음 |
| 리프트 | 모터 2개 + 리니어 레일 4개 | **모터 1개**로 리드스크류 2개를 GT2 벨트로 함께 돌림 + 8mm 샤프트·LM8UU | 약 5~8만 | 오히려 좋음. 벨트로 묶어서 양쪽이 항상 같이 움직임 |
| 현미경 초점 | 별도 초점 스테이지 + 모터 | **헤드 A의 Z축으로 초점** 맞춤 | 약 2~3만 | 없음 |
| 카메라 | 12MP 산업용 + 매크로 렌즈 (약 20~35만) | **USB 디지털 현미경 1080p (링조명 내장)** | 약 15~30만 | 시야가 좁아 스캔 시간이 약 2배로 늘어남. 해상도는 충분함 (1mm당 약 150~190픽셀) |
| 탐침 Z | 리니어 스테이지 | **MG90S 서보 + 스프링 + 광센서로 접촉 감지** | 약 2~4만 | 없음. 접촉 감지가 있어 기판이 처져도 대응 |
| 제어보드 | 6축 보드 2장 | **MKS DLC32 2장** (갠트리마다 1장, FluidNC) + 측정용 ESP32가 리프트·회전 담당 | 약 3~5만 | 없음 |
| 켈빈 탐침 | 전용 켈빈 프로브 (개당 수만원) | **일반 포고핀 2개를 나란히 붙여 직접 제작** | 약 5~10만 | 약간 있음. 접촉 확인은 됨 |
| 측정 ADC | ADS1220 (24비트) | **ADS1115 (16비트)** | 약 1만 | 0.01Ω 이하 구분은 어려움. 연결 판단에는 충분 |
| PC | 미니PC | **지금 쓰는 PC** | 20~40만 | 없음 |

**합계: 약 70~95만원** (이전 설계 130~210만원 대비 약 절반)

## 2. 돈 거의 안 들이고 성능을 올리는 보완점

1. **상향 보정 카메라 (약 1만원):** 프레임 구석에 위를 보는 웹캠을 달아 두면, 탐침이 그 위로 가서 **바늘 끝 위치를 사진으로 보정**합니다. 바늘이 휘거나 교체돼도 자동으로 맞춰져요. 부품 실장기(픽 앤 플레이스)에서 쓰는 방법이고, 0.1mm 정확도에 가장 효과가 큰 장치입니다.
2. **격자 보정 (0원):** 프린터로 격자 무늬를 인쇄해 기판 자리에 놓고 카메라로 측정하면, 기계 전체의 위치 오차 지도가 만들어지고 소프트웨어가 자동으로 보정합니다. (apertus pcb-prober 방식)
3. **렌즈 왜곡 보정 (0원):** 체커보드 사진 몇 장으로 싼 현미경 렌즈의 휘어짐을 소프트웨어로 보정합니다. 비싼 텔레센트릭 렌즈(수십만 원)를 대신합니다.
4. **회전축 균형 맞춤 (0원):** 회전축을 기판+프레임의 무게중심에 두면 작은 모터로도 돌릴 수 있습니다. 균형추용 볼트 구멍을 미리 뚫어 둡니다.
5. **기계식 멈춤쇠 (3D 출력):** 0°와 180°에 멈춤쇠를 두면 기어 유격과 상관없이 매번 같은 각도로 섭니다.
6. **기판 가운데 받침핀 (3D 출력):** 50cm 기판 처짐을 막는 높이 조절 받침입니다. 부품이 없는 자리에 놓습니다.
7. **헤드 충돌 방지 (0원, 소프트웨어):** 두 갠트리가 부딪히지 않게 금지 구역을 계산합니다.
8. **암막 커버 (약 1만원):** 폼보드나 암막천으로 둘러싸 바깥 빛을 막으면 사진 밝기가 일정해져서 패턴 분석이 정확해집니다.

나중에 돈을 더 쓸 가치가 있는 것 (지금은 생략): 폐루프 스테퍼(MKS SERVO42D), 12MP 카메라, 텔레센트릭 렌즈, 2080 빔.

## 3. 부품 목록

### 기구부 (약 40~55만원)
| 부품 | 규격 / 수량 | 예상가 | 링크 |
|---|---|---|---|
| 알루미늄 프로파일 2040 | 약 15.0m, 재단 목록은 [BUILD.md](BUILD.md) | 7~10만 | [A](https://www.aliexpress.com/w/wholesale-2040-v-slot-aluminum-profile.html) · [N](https://search.shopping.naver.com/search/all?query=2040%20%EC%95%8C%EB%A3%A8%EB%AF%B8%EB%8A%84%20%ED%94%84%EB%A1%9C%ED%8C%8C%EC%9D%BC%20%EC%9E%AC%EB%8B%A8) |
| 알루미늄 프로파일 2020 | 회전 프레임·헤드 Z기둥·클램프 바·받침 바, 약 4.6m | 1.5~2만 | [A](https://www.aliexpress.com/w/wholesale-2020-v-slot-aluminum-profile.html) · [N](https://search.shopping.naver.com/search/all?query=2020%20%EC%95%8C%EB%A3%A8%EB%AF%B8%EB%8A%84%20%ED%94%84%EB%A1%9C%ED%8C%8C%EC%9D%BC%20%EC%9E%AC%EB%8B%A8) |
| 코너 브라켓 + T너트 + M5 볼트 | 브라켓 약 40개, T너트 100개 | 2~3만 | [A](https://www.aliexpress.com/w/wholesale-2020-2040-corner-bracket-t-nut-kit.html) · [N](https://search.shopping.naver.com/search/all?query=%EC%95%8C%EB%A3%A8%EB%AF%B8%EB%8A%84%20%ED%94%84%EB%A1%9C%ED%8C%8C%EC%9D%BC%20%EC%BD%94%EB%84%88%20%EB%B8%8C%EB%9D%BC%EC%BC%93%20T%EB%84%88%ED%8A%B8) |
| 리니어 가이드 MGN12H | Y축 800mm ×2 + 빔 X축 700mm ×2 (블록 포함) | 6~8.5만 | [A](https://www.aliexpress.com/w/wholesale-MGN12H-linear-rail-800mm.html) · [N](https://search.shopping.naver.com/search/all?query=MGN12%20%EB%A6%AC%EB%8B%88%EC%96%B4%20%EA%B0%80%EC%9D%B4%EB%93%9C%20800mm) |
| 리니어 가이드 MGN9H | 헤드 Z축 150mm ×2 | 1.5~2만 | [A](https://www.aliexpress.com/w/wholesale-MGN9H-linear-rail-150mm.html) · [N](https://search.shopping.naver.com/search/all?query=MGN9%20%EB%A6%AC%EB%8B%88%EC%96%B4%20%EA%B0%80%EC%9D%B4%EB%93%9C) |
| 8mm 샤프트 + LM8UU + SK8 | 리프트 안내용 650mm ×4, LM8UU ×8, SK8 ×8 | 2~3만 | [A](https://www.aliexpress.com/w/wholesale-8mm-linear-shaft-700mm-LM8UU-SK8.html) · [N](https://search.shopping.naver.com/search/all?query=8mm%20%EB%A6%AC%EB%8B%88%EC%96%B4%20%EC%83%A4%ED%94%84%ED%8A%B8%20LM8UU) |
| T8 리드스크류 | 리프트용 400mm ×2 (**리드 2mm**, 스스로 잠김) + 헤드 Z용 150mm ×2 (안티백래시 너트) + 커플러 5→8mm ×4 | 2~3만 | [A](https://www.aliexpress.com/w/wholesale-T8-lead-screw-400mm-anti-backlash-nut.html) · [N](https://search.shopping.naver.com/search/all?query=T8%20%EB%A6%AC%EB%93%9C%EC%8A%A4%ED%81%AC%EB%A5%98%20400mm) |
| GT2 벨트·풀리·아이들러 | 벨트 10m, 20T 풀리 ×10, 아이들러 ×10, 리프트 동기용 폐루프 벨트 1개 | 2~3만 | [A](https://www.aliexpress.com/w/wholesale-GT2-belt-10m-20T-pulley-idler-kit-6mm.html) · [N](https://search.shopping.naver.com/search/all?query=GT2%20%EB%B2%A8%ED%8A%B8%20%ED%92%80%EB%A6%AC%20%EC%95%84%EC%9D%B4%EB%93%A4%EB%9F%AC) |
| 8mm 동기 샤프트 + 608ZZ 베어링 | 샤프트 800mm ×2, 608ZZ ×10 (동기 샤프트 4, 회전축 2, 예비) — 베어링 자리는 출력 부품에 포함 | 1~1.5만 | [A](https://www.aliexpress.com/w/wholesale-608ZZ-bearing-10pcs.html) · [N](https://search.shopping.naver.com/search/all?query=608ZZ%20%EB%B2%A0%EC%96%B4%EB%A7%81) |
| 스테핑모터 NEMA17 (42-40) | 갠트리 X·Y·Z ×2세트 = 6개 + 리프트 1개 = **7개** | 6~9만 | [A](https://www.aliexpress.com/w/wholesale-nema17-stepper-motor-42-40-1.5A.html) · [N](https://search.shopping.naver.com/search/all?query=NEMA17%20%EC%8A%A4%ED%85%8C%ED%95%91%EB%AA%A8%ED%84%B0) |
| NEMA17 + 유성기어 27:1 | 기판 회전용 1개 | 2.5~4만 | [A](https://www.aliexpress.com/w/wholesale-nema17-planetary-gearbox-27%3A1-stepper.html) · [N](https://search.shopping.naver.com/search/all?query=NEMA17%20%EC%9C%A0%EC%84%B1%EA%B8%B0%EC%96%B4%20%EC%8A%A4%ED%85%8C%ED%95%91%EB%AA%A8%ED%84%B0) |
| MG90S 서보 | 탐침 누르기 ×2 (+예비 1) | 0.6~1만 | [A](https://www.aliexpress.com/w/wholesale-MG90S-metal-gear-servo.html) · [N](https://search.shopping.naver.com/search/all?query=MG90S%20%EC%84%9C%EB%B3%B4) |
| 포고핀 P75 (크라운 팁) | 100개 세트 (켈빈 탐침 직접 제작용) | 0.5~1만 | [A](https://www.aliexpress.com/w/wholesale-P75-pogo-pin-test-probe-100pcs-crown.html) · [N](https://search.shopping.naver.com/search/all?query=%ED%8F%AC%EA%B3%A0%ED%95%80%20P75%20%ED%85%8C%EC%8A%A4%ED%8A%B8%20%ED%95%80) |
| 광 엔드스톱 | 탐침 접촉 감지 ×2, 회전 원점 ×1, 리프트 상단 ×1 (+예비) | 0.5~1만 | [A](https://www.aliexpress.com/w/wholesale-optical-endstop-module-3d-printer.html) · [N](https://search.shopping.naver.com/search/all?query=%EA%B4%91%20%EC%97%94%EB%93%9C%EC%8A%A4%ED%86%B1%20%EB%AA%A8%EB%93%88) |
| PETG 필라멘트 | 2kg (캐리지, 클램프, 멈춤쇠, 받침핀 등 출력) | 3~4만 | [A](https://www.aliexpress.com/w/wholesale-PETG-filament-1.75mm-1kg.html) · [N](https://search.shopping.naver.com/search/all?query=PETG%20%ED%95%84%EB%9D%BC%EB%A9%98%ED%8A%B8%201.75) |

출력 부품 STL은 [parts/](parts/)에 있습니다 (16종, PETG 약 1.2kg).

### 제어·측정부 (약 18~25만원)
| 부품 | 규격 / 수량 | 예상가 | 링크 |
|---|---|---|---|
| MKS DLC32 | ESP32 기반 3축 보드, 갠트리마다 1장 = 2장 (FluidNC 지원은 구매 전 확인) | 5~6만 | [A](https://www.aliexpress.com/w/wholesale-MKS-DLC32-ESP32-grbl-board.html) · [N](https://search.shopping.naver.com/search/all?query=MKS%20DLC32) |
| TMC2209 드라이버 | 8개 (조용하고 발열이 적음) | 3~4만 | [A](https://www.aliexpress.com/w/wholesale-TMC2209-stepper-driver-module.html) · [N](https://search.shopping.naver.com/search/all?query=TMC2209%20%EB%93%9C%EB%9D%BC%EC%9D%B4%EB%B2%84) |
| ESP32-S3 | 측정 + 리프트·회전 제어 1개 (+예비) | 0.8~1.5만 | [A](https://www.aliexpress.com/w/wholesale-ESP32-S3-devkit-N16R8.html) · [N](https://search.shopping.naver.com/search/all?query=ESP32-S3%20%EA%B0%9C%EB%B0%9C%EB%B3%B4%EB%93%9C) |
| ADS1115 ADC 모듈 | 측정용 2개 | 0.5~1만 | [A](https://www.aliexpress.com/w/wholesale-ADS1115-16-bit-ADC-module.html) · [N](https://search.shopping.naver.com/search/all?query=ADS1115%20%EB%AA%A8%EB%93%88) |
| 측정 회로 부품 | 정밀 OP앰프, 정밀저항, 신호 릴레이, 만능기판 (또는 JLCPCB 주문) | 2~3만 | 회로도 확정 후 품번 목록 제공 |
| 24V 15A 전원 (360W) | 1개 | 2.5~3.5만 | [A](https://www.aliexpress.com/w/wholesale-24V-15A-switching-power-supply-360W.html) · [N](https://search.shopping.naver.com/search/all?query=24V%2015A%20SMPS) |
| LM2596 강압 모듈 | 5V용 2개 | 0.3~0.5만 | [A](https://www.aliexpress.com/w/wholesale-LM2596-buck-converter-5V.html) · [N](https://search.shopping.naver.com/search/all?query=LM2596%20%EA%B0%95%EC%95%95%20%EB%AA%A8%EB%93%88) |
| 비상정지 버튼 | 1개 (**필수**) | 0.3~0.5만 | [A](https://www.aliexpress.com/w/wholesale-emergency-stop-button-22mm.html) · [N](https://search.shopping.naver.com/search/all?query=%EB%B9%84%EC%83%81%EC%A0%95%EC%A7%80%20%EB%B2%84%ED%8A%BC) |
| 리밋 스위치 | 10개 | 0.5~1만 | [A](https://www.aliexpress.com/w/wholesale-micro-limit-switch-3d-printer-endstop.html) · [N](https://search.shopping.naver.com/search/all?query=%EB%A6%AC%EB%B0%8B%20%EC%8A%A4%EC%9C%84%EC%B9%98%20%EC%97%94%EB%93%9C%EC%8A%A4%ED%86%B1) |
| 케이블 체인 + 배선 | 10×15mm 체인 3m, 4심 실리콘 전선 | 2~3만 |
| 전원 공급식 USB 허브 | 7포트 (DLC32 ×2, ESP32, 현미경, 웹캠) | 1.5~2만 | [A](https://www.aliexpress.com/w/wholesale-powered-USB-hub-7-port.html) · [N](https://search.shopping.naver.com/search/all?query=%EC%9C%A0%EC%A0%84%EC%9B%90%20USB%20%ED%97%88%EB%B8%8C%207%ED%8F%AC%ED%8A%B8) | [A](https://www.aliexpress.com/w/wholesale-cable-drag-chain-10x15mm.html) · [N](https://search.shopping.naver.com/search/all?query=%EC%BC%80%EC%9D%B4%EB%B8%94%20%EC%B2%B4%EC%9D%B8%2010x15) |

### 영상부 (약 1~1.5만원, 현미경 카메라 보유)
| 부품 | 규격 / 수량 | 예상가 | 링크 |
|---|---|---|---|
| ~~USB 디지털 현미경~~ | **이미 보유한 C마운트 현미경 카메라 사용** (렌즈 지름 실측 필요) | 0 | [A](https://www.aliexpress.com/w/wholesale-USB-digital-microscope-1080p-8-led-stand.html) · [N](https://search.shopping.naver.com/search/all?query=USB%20%EB%94%94%EC%A7%80%ED%84%B8%20%ED%98%84%EB%AF%B8%EA%B2%BD%201080p) |
| USB 웹캠 모듈 | 상향 보정 카메라 1개 | 1~1.5만 | [A](https://www.aliexpress.com/w/wholesale-USB-webcam-1080p-module.html) · [N](https://search.shopping.naver.com/search/all?query=USB%20%EC%9B%B9%EC%BA%A0%201080p) |

## 4. 합계

| 구분 | 금액 |
|---|---|
| 기구부 | 40~55만원 |
| 제어·측정부 | 18~25만원 |
| 영상부 | 1~1.5만원 |
| **소계** | **약 59~81만원** |
| 배송비, 예비 부품 (+15%) | **총 약 68~93만원** |
| (3D프린터가 없으면) 출력 대행 | +10~15만원 |

## 5. 사는 순서 (실패 비용 줄이기)

1. **1차 (약 10만원):** ESP32-S3, ADS1115, 측정 회로 부품, 포고핀, USB 현미경 → 책상에서 손으로 측정과 촬영을 먼저 시험
2. **2차 (약 50~60만원):** 프레임, 레일, 모터, 제어보드 → 갠트리를 조립하고 스캔 시험
3. **3차 (약 10~15만원):** 리프트와 회전부 → 양면 자동화

## 6. 주의
- **알리 MGN 레일은 품질 편차가 큽니다.** 받으면 블록이 덜컹거리지 않는지 바로 확인하고, 불량이면 교환하세요.
- **USB 현미경은 실제 해상도가 표기보다 낮은 경우가 많습니다.** "1600×1200 실촬영" 후기가 있는 제품을 고르세요.
- **MKS DLC32는 버전마다 핀 배치가 다릅니다.** 같은 버전으로 2장을 사세요.
- 이 기계는 전원을 끈 기판만 측정합니다. 측정 전에 기판의 큰 콘덴서를 방전시키세요. 측정부에도 잔류 전압 감지를 넣습니다.
