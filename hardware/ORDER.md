# 주문 목록 (리프트 + 자동 회전, 최대 기판 50×50cm)

> 수량은 재단 목록([BUILD.md](BUILD.md))과 출력 부품([parts/](parts/))에서 세어서 맞췄습니다.
> 가격은 2026년 11월 알리익스프레스·국내 쇼핑몰 시세를 바탕으로 한 추정이고, 링크는 **검색 링크**입니다.
> ⚠️ 이 문서는 **A안(직접 조립) 기준의 이전 전체 목록**입니다. 현재(B안) 주문은 order.xlsx를 보세요. 실제 주문용(보유 부품·예비품 제외)은 [order.xlsx](order.xlsx) / [order.csv](order.csv), 전체는 [order_full.csv](order_full.csv), 뺀 목록은 [order_owned.csv](order_owned.csv).

**이미 있는 것:** 현미경 카메라 세트 (구매 완료), 3D프린터.

## 1차: 책상 시험 (측정부 + 탐침 + 공구)  — 약 7~14만원

| 분류 | 품목 | 규격 / 옵션 | 수량 | 예상가 | 링크 | 메모 |
|---|---|---|---|---|---|---|
| 측정부 | ESP32-S3 개발보드 | N16R8, USB-C | 2개 | 0.8~1.5만 | [알리](https://www.aliexpress.com/w/wholesale-ESP32-S3-devkit-N16R8.html) · [네이버](https://search.shopping.naver.com/search/all?query=ESP32-S3%20%EA%B0%9C%EB%B0%9C%EB%B3%B4%EB%93%9C) | 1개 예비 |
| 측정부 | ADS1115 ADC 모듈 | 16비트 4채널, I2C | 2개 | 0.5~1만 | [알리](https://www.aliexpress.com/w/wholesale-ADS1115-16-bit-ADC-module.html) · [네이버](https://search.shopping.naver.com/search/all?query=ADS1115%20%EB%AA%A8%EB%93%88) | 1개 예비 |
| 측정부 | MCP6004 | DIP-14 레일투레일 쿼드 OP앰프 | 2개 | 0.3~0.6만 | [알리](https://www.aliexpress.com/w/wholesale-MCP6004-DIP.html) · [네이버](https://search.shopping.naver.com/search/all?query=MCP6004) |  |
| 측정부 | MCP6002 | DIP-8 레일투레일 듀얼 OP앰프 | 2개 | 0.2~0.4만 | [알리](https://www.aliexpress.com/w/wholesale-MCP6002-DIP.html) · [네이버](https://search.shopping.naver.com/search/all?query=MCP6002) |  |
| 측정부 | TL431 | TO-92 기준전압 | 5개 | 0.1~0.2만 | [알리](https://www.aliexpress.com/w/wholesale-TL431-TO92.html) · [네이버](https://search.shopping.naver.com/search/all?query=TL431) |  |
| 측정부 | 2N7000 | TO-92 MOSFET | 20개 | 0.2~0.3만 | [알리](https://www.aliexpress.com/w/wholesale-2N7000-TO92.html) · [네이버](https://search.shopping.naver.com/search/all?query=2N7000) |  |
| 측정부 | 2N2222 / 1N4148 / BAT54S | 소신호 부품 각 10개 | 1세트 | 0.3~0.5만 | [알리](https://www.aliexpress.com/w/wholesale-BAT54S-SOT23.html) · [네이버](https://search.shopping.naver.com/search/all?query=BAT54S) |  |
| 측정부 | 정밀저항 0.1% | 10Ω, 1kΩ, 49.9kΩ 각 5개 | 1세트 | 0.5~1만 | [알리](https://www.aliexpress.com/w/wholesale-0.1%25-precision-resistor-10R-1K-49.9K.html) · [네이버](https://search.shopping.naver.com/search/all?query=%EC%A0%95%EB%B0%80%EC%A0%80%ED%95%AD%200.1%25) |  |
| 측정부 | 금속피막 저항 키트 | 1% 1/4W, 여러 값 | 1세트 | 0.5~0.8만 | [알리](https://www.aliexpress.com/w/wholesale-1%25-metal-film-resistor-kit.html) · [네이버](https://search.shopping.naver.com/search/all?query=%EA%B8%88%EC%86%8D%ED%94%BC%EB%A7%89%20%EC%A0%80%ED%95%AD%20%ED%82%A4%ED%8A%B8) |  |
| 측정부 | 콘덴서 | 1µF 필름 ×4, 10µF ×4, 100nF ×10 | 1세트 | 0.2~0.4만 | [알리](https://www.aliexpress.com/w/wholesale-1uF-film-capacitor.html) · [네이버](https://search.shopping.naver.com/search/all?query=%ED%95%84%EB%A6%84%20%EC%BD%98%EB%8D%B4%EC%84%9C%201uF) |  |
| 측정부 | 5V DPDT 신호 릴레이 | HK19F 또는 HFD2 | 3개 | 0.3~0.5만 | [알리](https://www.aliexpress.com/w/wholesale-5V-DPDT-signal-relay-HK19F.html) · [네이버](https://search.shopping.naver.com/search/all?query=DPDT%20%EC%8B%A0%ED%98%B8%20%EB%A6%B4%EB%A0%88%EC%9D%B4%205V) | 1개 예비 |
| 측정부 | 폴리퓨즈 50mA + TVS SMAJ5.0CA | 각 4개 | 1세트 | 0.3~0.5만 | [알리](https://www.aliexpress.com/w/wholesale-SMAJ5.0CA.html) · [네이버](https://search.shopping.naver.com/search/all?query=SMAJ5.0CA) |  |
| 측정부 | 만능기판 + IC 소켓 + 핀헤더 | 7×9cm 양면, DIP-14/8 소켓 | 1세트 | 0.3~0.5만 | [알리](https://www.aliexpress.com/w/wholesale-perfboard-7x9-double-side.html) · [네이버](https://search.shopping.naver.com/search/all?query=%EB%A7%8C%EB%8A%A5%EA%B8%B0%ED%8C%90%207x9) |  |
| 측정부 | GX12 4핀 커넥터 + 4심 실드선 | 커넥터 2쌍, 실드선 2m | 1세트 | 0.5~1만 | [알리](https://www.aliexpress.com/w/wholesale-GX12-4-pin-connector.html) · [네이버](https://search.shopping.naver.com/search/all?query=GX12%204%ED%95%80%20%EC%BB%A4%EB%84%A5%ED%84%B0) |  |
| 탐침 | 포고핀 P75 크라운 팁 | 100개 (리셉터클 포함이면 더 좋음) | 1팩 | 0.5~1만 | [알리](https://www.aliexpress.com/w/wholesale-P75-pogo-pin-test-probe-100pcs-crown.html) · [네이버](https://search.shopping.naver.com/search/all?query=%ED%8F%AC%EA%B3%A0%ED%95%80%20P75) |  |
| 탐침 | 소형 압축 스프링 모음 | 외경 7~8mm, 길이 15mm 포함 | 1세트 | 0.3~0.5만 | [알리](https://www.aliexpress.com/w/wholesale-compression-spring-assortment-small.html) · [네이버](https://search.shopping.naver.com/search/all?query=%EC%95%95%EC%B6%95%20%EC%8A%A4%ED%94%84%EB%A7%81%20%EC%84%B8%ED%8A%B8) |  |
| 영상 | USB 웹캠 모듈 | 1080p (상향 보정 카메라) | 1개 | 1~1.5만 | [알리](https://www.aliexpress.com/w/wholesale-USB-webcam-1080p-module.html) · [네이버](https://search.shopping.naver.com/search/all?query=USB%20%EC%9B%B9%EC%BA%A0%201080p) |  |
| 공구 | 디지털 캘리퍼스 | 150mm (없으면 필수: 렌즈·부품 실측) | 1개 | 1~2만 | [알리](https://www.aliexpress.com/w/wholesale-digital-caliper-150mm.html) · [네이버](https://search.shopping.naver.com/search/all?query=%EB%94%94%EC%A7%80%ED%84%B8%20%EC%BA%98%EB%A6%AC%ED%8D%BC%EC%8A%A4) |  |

## 2차: 프레임 + 이동부 + 제어  — 약 46~67만원

| 분류 | 품목 | 규격 / 옵션 | 수량 | 예상가 | 링크 | 메모 |
|---|---|---|---|---|---|---|
| 프레임 | 알루미늄 프로파일 2040 (재단) | 898mm×4, 710mm×4, 740mm×6, 750mm×2, 662mm×4 (합계 15.0m) | 20조각 | 7~10만 | [알리](https://www.aliexpress.com/w/wholesale-2040-v-slot-aluminum-profile.html) · [네이버](https://search.shopping.naver.com/search/all?query=2040%20%EC%95%8C%EB%A3%A8%EB%AF%B8%EB%8A%84%20%ED%94%84%EB%A1%9C%ED%8C%8C%EC%9D%BC%20%EC%9E%AC%EB%8B%A8) | 재단 주문, 끝면 직각 가공 요청 |
| 프레임 | 알루미늄 프로파일 2020 (재단) | 620mm×2, 600mm×5, 170mm×2 (합계 4.6m) | 9조각 | 1.5~2만 | [알리](https://www.aliexpress.com/w/wholesale-2020-v-slot-aluminum-profile.html) · [네이버](https://search.shopping.naver.com/search/all?query=2020%20%EC%95%8C%EB%A3%A8%EB%AF%B8%EB%8A%84%20%ED%94%84%EB%A1%9C%ED%8C%8C%EC%9D%BC%20%EC%9E%AC%EB%8B%A8) | 재단 주문 |
| 프레임 | 코너 브라켓 2040용 | L형, 볼트 4구 | 24개 | 0.8~1.2만 | [알리](https://www.aliexpress.com/w/wholesale-2040-corner-bracket.html) · [네이버](https://search.shopping.naver.com/search/all?query=2040%20%EC%BD%94%EB%84%88%20%EB%B8%8C%EB%9D%BC%EC%BC%93) |  |
| 프레임 | 코너 브라켓 2020용 | L형 | 16개 | 0.4~0.6만 | [알리](https://www.aliexpress.com/w/wholesale-2020-corner-bracket.html) · [네이버](https://search.shopping.naver.com/search/all?query=2020%20%EC%BD%94%EB%84%88%20%EB%B8%8C%EB%9D%BC%EC%BC%93) |  |
| 체결 | M5 T너트 (슬롯 6mm) | 드롭인 또는 해머 T너트 | 200개 | 0.6~1만 | [알리](https://www.aliexpress.com/w/wholesale-M5-t-nut-2020-slot-6.html) · [네이버](https://search.shopping.naver.com/search/all?query=M5%20T%EB%84%88%ED%8A%B8%202020) |  |
| 체결 | M5 볼트 세트 | 육각렌치 볼트 8/10/12/16/20mm | 150개 | 0.6~1만 | [알리](https://www.aliexpress.com/w/wholesale-M5-hex-socket-screw-assortment.html) · [네이버](https://search.shopping.naver.com/search/all?query=M5%20%EB%B3%BC%ED%8A%B8%20%EC%84%B8%ED%8A%B8) |  |
| 체결 | M3 볼트·너트·와셔 세트 | 6~20mm 볼트 + 너트 | 300개 | 0.6~1만 | [알리](https://www.aliexpress.com/w/wholesale-M3-screw-nut-assortment.html) · [네이버](https://search.shopping.naver.com/search/all?query=M3%20%EB%B3%BC%ED%8A%B8%20%EB%84%88%ED%8A%B8%20%EC%84%B8%ED%8A%B8) |  |
| 이동 | 리니어 가이드 MGN12H | Y축 800mm | 2개 | 3~4만 | [알리](https://www.aliexpress.com/w/wholesale-MGN12H-linear-rail-800mm.html) · [네이버](https://search.shopping.naver.com/search/all?query=MGN12%20%EB%A6%AC%EB%8B%88%EC%96%B4%20%EA%B0%80%EC%9D%B4%EB%93%9C%20800mm) | 블록 포함 옵션 |
| 이동 | 리니어 가이드 MGN12H | X축 700mm | 2개 | 2.5~3.5만 | [알리](https://www.aliexpress.com/w/wholesale-MGN12H-linear-rail-700mm.html) · [네이버](https://search.shopping.naver.com/search/all?query=MGN12%20%EB%A6%AC%EB%8B%88%EC%96%B4%20%EA%B0%80%EC%9D%B4%EB%93%9C%20700mm) | 블록 포함 옵션 |
| 이동 | 리니어 가이드 MGN9H | Z축 150mm | 2개 | 1.5~2만 | [알리](https://www.aliexpress.com/w/wholesale-MGN9H-linear-rail-150mm.html) · [네이버](https://search.shopping.naver.com/search/all?query=MGN9%20%EB%A6%AC%EB%8B%88%EC%96%B4%20%EA%B0%80%EC%9D%B4%EB%93%9C%20150mm) | 블록 포함 옵션 |
| 이동 | 스테핑모터 NEMA17 | 42-40, 1.5A 이상, 케이블 포함 | 6개 | 5~7.5만 | [알리](https://www.aliexpress.com/w/wholesale-nema17-stepper-motor-42-40-1.5A.html) · [네이버](https://search.shopping.naver.com/search/all?query=NEMA17%20%EC%8A%A4%ED%85%8C%ED%95%91%EB%AA%A8%ED%84%B0) | 갠트리 2세트 × X·Y·Z |
| 이동 | T8 리드스크류 (Z축) | 150mm, 리드 8mm, 안티백래시 너트 | 2개 | 0.7~1.2만 | [알리](https://www.aliexpress.com/w/wholesale-T8-lead-screw-150mm-anti-backlash-nut.html) · [네이버](https://search.shopping.naver.com/search/all?query=T8%20%EB%A6%AC%EB%93%9C%EC%8A%A4%ED%81%AC%EB%A5%98%20150mm) |  |
| 이동 | 커플러 5×8mm | 유연 커플러 | 4개 | 0.3~0.5만 | [알리](https://www.aliexpress.com/w/wholesale-flexible-coupler-5x8.html) · [네이버](https://search.shopping.naver.com/search/all?query=%EC%BB%A4%ED%94%8C%EB%9F%AC%205x8) | Z 2 + Y 동기축 2 |
| 이동 | GT2 벨트 6mm | 오픈 벨트 | 15m | 0.8~1.5만 | [알리](https://www.aliexpress.com/w/wholesale-GT2-belt-6mm-15m.html) · [네이버](https://search.shopping.naver.com/search/all?query=GT2%20%EB%B2%A8%ED%8A%B8%206mm) |  |
| 이동 | GT2 풀리 20T 5mm 구멍 | 6mm 벨트용 | 4개 | 0.2~0.4만 | [알리](https://www.aliexpress.com/w/wholesale-GT2-20T-pulley-5mm-bore.html) · [네이버](https://search.shopping.naver.com/search/all?query=GT2%20%ED%92%80%EB%A6%AC%2020T%205mm) | X 2 + 리프트 1 + 예비 |
| 이동 | GT2 풀리 20T 8mm 구멍 | 6mm 벨트용 | 8개 | 0.4~0.7만 | [알리](https://www.aliexpress.com/w/wholesale-GT2-20T-pulley-8mm-bore.html) · [네이버](https://search.shopping.naver.com/search/all?query=GT2%20%ED%92%80%EB%A6%AC%2020T%208mm) | Y 동기축 4 + 리프트 2 + 회전 1 + 예비 |
| 이동 | GT2 아이들러 (이빨형 + 민짜형) | 5mm 구멍, 각 10개 | 1세트 | 0.5~0.8만 | [알리](https://www.aliexpress.com/w/wholesale-GT2-idler-20T-5mm-toothed-smooth.html) · [네이버](https://search.shopping.naver.com/search/all?query=GT2%20%EC%95%84%EC%9D%B4%EB%93%A4%EB%9F%AC) |  |
| 이동 | 8mm 동기 샤프트 | 800mm (갠트리마다 Y 양쪽 구동) | 2개 | 0.6~1만 | [알리](https://www.aliexpress.com/w/wholesale-8mm-linear-shaft-800mm.html) · [네이버](https://search.shopping.naver.com/search/all?query=8mm%20%EC%83%A4%ED%94%84%ED%8A%B8%20800mm) |  |
| 이동 | 608ZZ 베어링 | 8×22×7mm | 12개 | 0.3~0.5만 | [알리](https://www.aliexpress.com/w/wholesale-608ZZ-bearing.html) · [네이버](https://search.shopping.naver.com/search/all?query=608ZZ%20%EB%B2%A0%EC%96%B4%EB%A7%81) | 동기축 4 + 리프트 6 + 예비 |
| 제어 | MKS DLC32 (V2.1) | ESP32 3축 보드, 같은 버전으로 2장 | 2개 | 5~6만 | [알리](https://www.aliexpress.com/w/wholesale-MKS-DLC32-ESP32-grbl-board.html) · [네이버](https://search.shopping.naver.com/search/all?query=MKS%20DLC32) | FluidNC 지원 확인 |
| 제어 | TMC2209 드라이버 | 스텝스틱 형식 | 9개 | 3~4만 | [알리](https://www.aliexpress.com/w/wholesale-TMC2209-stepper-driver-module.html) · [네이버](https://search.shopping.naver.com/search/all?query=TMC2209%20%EB%93%9C%EB%9D%BC%EC%9D%B4%EB%B2%84) | 1개 예비 |
| 제어 | 24V 15A 전원 (360W) | SMPS | 1개 | 2.5~3.5만 | [알리](https://www.aliexpress.com/w/wholesale-24V-15A-switching-power-supply-360W.html) · [네이버](https://search.shopping.naver.com/search/all?query=24V%2015A%20SMPS) |  |
| 제어 | AC 인렛 (스위치+퓨즈 내장) | IEC C14 | 1개 | 0.2~0.4만 | [알리](https://www.aliexpress.com/w/wholesale-IEC-C14-inlet-switch-fuse.html) · [네이버](https://search.shopping.naver.com/search/all?query=AC%20%EC%9D%B8%EB%A0%9B%20%EC%8A%A4%EC%9C%84%EC%B9%98%20%ED%93%A8%EC%A6%88) |  |
| 제어 | LM2596 강압 모듈 | 5V 출력 | 2개 | 0.3~0.5만 | [알리](https://www.aliexpress.com/w/wholesale-LM2596-buck-converter-5V.html) · [네이버](https://search.shopping.naver.com/search/all?query=LM2596%20%EA%B0%95%EC%95%95%20%EB%AA%A8%EB%93%88) |  |
| 제어 | 비상정지 버튼 | 22mm, NC 접점 | 1개 | 0.3~0.5만 | [알리](https://www.aliexpress.com/w/wholesale-emergency-stop-button-22mm.html) · [네이버](https://search.shopping.naver.com/search/all?query=%EB%B9%84%EC%83%81%EC%A0%95%EC%A7%80%20%EB%B2%84%ED%8A%BC) | 필수 |
| 제어 | 리밋 스위치 | 3D프린터용 기계식 | 8개 | 0.5~1만 | [알리](https://www.aliexpress.com/w/wholesale-micro-limit-switch-3d-printer-endstop.html) · [네이버](https://search.shopping.naver.com/search/all?query=%EB%A6%AC%EB%B0%8B%20%EC%8A%A4%EC%9C%84%EC%B9%98%20%EC%97%94%EB%93%9C%EC%8A%A4%ED%86%B1) |  |
| 제어 | 광 엔드스톱 모듈 | 슬롯형 (탐침 접촉 2 + 회전 원점 1 + 리프트 1 + 예비) | 6개 | 0.5~1만 | [알리](https://www.aliexpress.com/w/wholesale-optical-endstop-module-3d-printer.html) · [네이버](https://search.shopping.naver.com/search/all?query=%EA%B4%91%20%EC%97%94%EB%93%9C%EC%8A%A4%ED%86%B1%20%EB%AA%A8%EB%93%88) |  |
| 제어 | MG90S 서보 | 금속 기어 (탐침 내리기) | 3개 | 0.6~1만 | [알리](https://www.aliexpress.com/w/wholesale-MG90S-metal-gear-servo.html) · [네이버](https://search.shopping.naver.com/search/all?query=MG90S%20%EC%84%9C%EB%B3%B4) | 1개 예비 |
| 배선 | 전원 공급식 USB 허브 | 7포트 | 1개 | 1.5~2만 | [알리](https://www.aliexpress.com/w/wholesale-powered-USB-hub-7-port.html) · [네이버](https://search.shopping.naver.com/search/all?query=%EC%9C%A0%EC%A0%84%EC%9B%90%20USB%20%ED%97%88%EB%B8%8C%207%ED%8F%AC%ED%8A%B8) |  |
| 배선 | 케이블 체인 | 10×15mm, 1m×3 | 3m | 0.8~1.2만 | [알리](https://www.aliexpress.com/w/wholesale-cable-drag-chain-10x15mm.html) · [네이버](https://search.shopping.naver.com/search/all?query=%EC%BC%80%EC%9D%B4%EB%B8%94%20%EC%B2%B4%EC%9D%B8%2010x15) |  |
| 배선 | 4심 실리콘 전선 | 22AWG, 모터 연장 10m | 1롤 | 0.8~1.2만 | [알리](https://www.aliexpress.com/w/wholesale-4-core-silicone-wire-22AWG.html) · [네이버](https://search.shopping.naver.com/search/all?query=4%EC%8B%AC%20%EC%8B%A4%EB%A6%AC%EC%BD%98%20%EC%A0%84%EC%84%A0%2022AWG) |  |
| 배선 | JST-XH 커넥터 + 수축튜브 | 커넥터 세트, 수축튜브 세트 | 1세트 | 0.5~0.8만 | [알리](https://www.aliexpress.com/w/wholesale-JST-XH-connector-kit-heat-shrink.html) · [네이버](https://search.shopping.naver.com/search/all?query=JST%20XH%20%EC%BB%A4%EB%84%A5%ED%84%B0%20%EC%84%B8%ED%8A%B8) |  |
| 소모품 | PETG 필라멘트 | 1.75mm, 1kg | 2롤 | 3~4만 | [알리](https://www.aliexpress.com/w/wholesale-PETG-filament-1.75mm-1kg.html) · [네이버](https://search.shopping.naver.com/search/all?query=PETG%20%ED%95%84%EB%9D%BC%EB%A9%98%ED%8A%B8%201.75) | 출력 부품 약 1.7kg |

## 3차: 리프트 + 자동 회전 + 마무리  — 약 8~13만원

| 분류 | 품목 | 규격 / 옵션 | 수량 | 예상가 | 링크 | 메모 |
|---|---|---|---|---|---|---|
| 리프트 | 8mm 리니어 샤프트 | 650mm | 4개 | 0.8~1.2만 | [알리](https://www.aliexpress.com/w/wholesale-8mm-linear-shaft-650mm.html) · [네이버](https://search.shopping.naver.com/search/all?query=8mm%20%EB%A6%AC%EB%8B%88%EC%96%B4%20%EC%83%A4%ED%94%84%ED%8A%B8%20650mm) |  |
| 리프트 | LM8UU 리니어 베어링 | 8mm | 10개 | 0.4~0.6만 | [알리](https://www.aliexpress.com/w/wholesale-LM8UU-linear-bearing.html) · [네이버](https://search.shopping.naver.com/search/all?query=LM8UU) | 2개 예비 |
| 리프트 | SK8 샤프트 서포트 | 8mm | 8개 | 0.4~0.6만 | [알리](https://www.aliexpress.com/w/wholesale-SK8-shaft-support-8mm.html) · [네이버](https://search.shopping.naver.com/search/all?query=SK8%20%EC%83%A4%ED%94%84%ED%8A%B8%20%EC%84%9C%ED%8F%AC%ED%8A%B8) |  |
| 리프트 | T8 리드스크류 (리프트) | 400mm, 리드 2mm (스스로 잠김), 황동 너트 | 2개 | 0.8~1.2만 | [알리](https://www.aliexpress.com/w/wholesale-T8-lead-screw-400mm-lead-2mm.html) · [네이버](https://search.shopping.naver.com/search/all?query=T8%20%EB%A6%AC%EB%93%9C%EC%8A%A4%ED%81%AC%EB%A5%98%20400mm%20%EB%A6%AC%EB%93%9C%202mm) | 리드 2mm 옵션 꼭 확인 |
| 리프트 | 스테핑모터 NEMA17 | 42-40, 리프트용 | 1개 | 0.9~1.3만 | [알리](https://www.aliexpress.com/w/wholesale-nema17-stepper-motor-42-40-1.5A.html) · [네이버](https://search.shopping.naver.com/search/all?query=NEMA17%20%EC%8A%A4%ED%85%8C%ED%95%91%EB%AA%A8%ED%84%B0) |  |
| 회전 | NEMA17 + 유성기어 27:1 | 기판 회전용, 출력축 8mm | 1개 | 2.5~4만 | [알리](https://www.aliexpress.com/w/wholesale-nema17-planetary-gearbox-27%3A1-stepper.html) · [네이버](https://search.shopping.naver.com/search/all?query=NEMA17%20%EC%9C%A0%EC%84%B1%EA%B8%B0%EC%96%B4%20%EC%8A%A4%ED%85%8C%ED%95%91%EB%AA%A8%ED%84%B0) |  |
| 회전 | GT2 풀리 80T 8mm 구멍 | 회전축용 | 1개 | 0.3~0.5만 | [알리](https://www.aliexpress.com/w/wholesale-GT2-80-teeth-pulley-8mm-bore.html) · [네이버](https://search.shopping.naver.com/search/all?query=GT2%2080T%20%ED%92%80%EB%A6%AC) |  |
| 회전 | GT2 폐루프 벨트 | 220mm (20T↔80T, 축간 약 60mm) | 2개 | 0.2~0.3만 | [알리](https://www.aliexpress.com/w/wholesale-GT2-closed-loop-belt-220mm-6mm.html) · [네이버](https://search.shopping.naver.com/search/all?query=GT2%20%ED%8F%90%EB%A3%A8%ED%94%84%20%EB%B2%A8%ED%8A%B8%20220mm) | 1개 예비 |
| 회전 | 8mm 샤프트 (회전축) | 100mm | 2개 | 0.2~0.4만 | [알리](https://www.aliexpress.com/w/wholesale-8mm-linear-shaft-100mm.html) · [네이버](https://search.shopping.naver.com/search/all?query=8mm%20%EC%83%A4%ED%94%84%ED%8A%B8%20100mm) |  |
| 제어 | TMC2209 드라이버 (리프트·회전) | 측정용 ESP32에 연결 | 2개 | 0.7~0.9만 | [알리](https://www.aliexpress.com/w/wholesale-TMC2209-stepper-driver-module.html) · [네이버](https://search.shopping.naver.com/search/all?query=TMC2209%20%EB%93%9C%EB%9D%BC%EC%9D%B4%EB%B2%84) |  |
| 영상 | LED 링조명 | 렌즈 지름에 맞춰서 (카메라 실측 후 구매) | 1개 | 1~2만 | [알리](https://www.aliexpress.com/w/wholesale-LED-ring-light-microscope-56-LED.html) · [네이버](https://search.shopping.naver.com/search/all?query=%ED%98%84%EB%AF%B8%EA%B2%BD%20LED%20%EB%A7%81%EC%A1%B0%EB%AA%85) | 렌즈 지름 확인 후 |

## 합계

| 구분 | 금액 |
|---|---|
| 1차: 책상 시험 (측정부 + 탐침 + 공구) | 약 7~14만원 |
| 2차: 프레임 + 이동부 + 제어 | 약 46~67만원 |
| 3차: 리프트 + 자동 회전 + 마무리 | 약 8~13만원 |
| **부품 합계** | **약 62~94만원** |
| 배송비·불량 예비 (+10%) | 약 6~9만원 |
| **총 예상** | **약 69~104만원** (카메라 별도, 이미 구매) |

## 주문할 때 꼭 확인할 것
- **MGN 레일:** '블록 포함(with block)' 옵션으로. 받으면 블록이 덜컹거리지 않는지 바로 확인.
- **T8 리드스크류:** 리프트용은 **길이 400mm + 리드 2mm**, Z축용은 **150mm + 안티백래시 너트**. 옵션 이름이 'Lead 2mm', 'Pitch 2mm Lead 2mm' 처럼 되어 있음.
- **GT2 풀리:** 구멍 지름(5mm / 8mm)과 벨트 폭(6mm)을 옵션에서 꼭 고르기.
- **MKS DLC32:** 2장 모두 **같은 버전**으로.
- **2040 재단:** 끝면 직각 가공, 오차 ±0.5mm 요청. 기둥 4개(898mm)와 갠트리 빔(750mm)은 끝면 중심 구멍 탭(M5) 가공이 되면 조립이 쉬움.
- **알리 Choice 상품:** 1만원 이상 묶으면 무료배송.
- **링조명:** 카메라 렌즈 지름을 잰 뒤에 구매.
