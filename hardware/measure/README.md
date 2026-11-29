> **현재는 멀티미터 방식([MULTIMETER.md](MULTIMETER.md))을 씁니다.** 이 문서의 직접 제작 측정 회로는 나중에 고장 진단 기능이 필요할 때 PCB로 만드는 v2입니다.

# 탐침 측정 회로 v1 (책상 시험용 = 기계용 동일)

전원을 끈 기판에서 두 점 사이를 재서, **같은 선(단락) / 저항 / 다이오드 / 콘덴서 / 코일 / 끊김**을 가려내는 회로.
판단 로직은 `pcb2sch/probe/classify.py`, 펌웨어는 `firmware/probe_meter/`, PC 쪽 연결은 `pcb2sch/probe/meter.py`.

## 1. 동작 원리

```
            ┌──────────── 컴플라이언스 레일 (0.2V 또는 2V, PWM → RC 필터 → 버퍼) ──────────┐
            │                                                                            │
   탐침 A ──┤ F+ (전류 공급)                                                               │
            │ S+ (전압 감지) ──1k──┬── ADS1115 AIN0                                         │
            │                     └── 클램프 다이오드                                       │
         [ 측정 대상 (DUT) ]                                                                │
            │ S− (전압 감지) ──1k──┬── ADS1115 AIN1     (AIN0−AIN1 = DUT 전압, 4선식)        │
   탐침 B ──┤                     └── 클램프 다이오드                                       │
            │ F− (전류 흡수)                                                               │
            └──┬──────┬──────┬──────┬──────┐                                              │
              Q1     Q2     Q3     Q4     Q5   ← 2N7000 (전류 싱크 4개 + V-I 측정용 1개)    │
              10Ω   100Ω    1k    10k    1k(분로)                                          │
              │      │      │      │      └── ADS1115 AIN2 (V-I 모드 전류)                 │
             GND    GND    GND    GND                                                     │
```

- **정전류 싱크 4단:** OP앰프가 MOSFET을 조절해 저항 양단을 50mV로 유지 → 5mA / 0.5mA / 50µA / 5µA.
- **컴플라이언스(최대 전압) 제한:** DUT에 걸리는 전압은 레일 전압을 넘을 수 없음.
  저전압 모드 0.2V면 **실리콘 다이오드·IC 보호다이오드가 켜지지 않아** 저항 성분만 보임.
- **4선식(켈빈):** 전류가 흐르는 선(F)과 전압을 재는 선(S)을 나눠서 **탐침 접촉저항이 결과에 안 들어감** → mΩ 단위.
- **극성 반전:** DPDT 릴레이 2개로 A↔B를 바꿔 다이오드 방향을 확인.
- **고전압 모드 2V:** 다이오드 순방향 전압 측정.
- **V-I 곡선:** 레일 전압을 0→3V로 훑고(극성 반전으로 −3V까지) 분로 저항으로 전류를 잼 → 정상 기판과 비교하는 '아날로그 지문'.
- **코일 판별:** 전류를 갑자기 켠 직후 수백 µs 동안 전압 튐을 ESP32 내장 ADC로 빠르게 기록.
- **콘덴서 판별:** 10ms 간격으로 두 번 재서 전압이 오르는지 확인.
- **잔류 전압 검사:** 측정 전에 전류를 끈 채로 DUT 전압을 재서 50mV 이상이면 중단 (충전된 콘덴서 보호).

측정 범위 (저전압 모드, 레일 0.2V): 약 1mΩ ~ 15kΩ. 그 이상은 '끊김(저항 큼)'으로 판단.

## 2. 회로도 (핀 단위)

### 전원·기준
| 부품 | 연결 |
|---|---|
| ESP32-S3 DevKit | USB로 PC 연결 (전원 겸 통신). 5V 핀 → 아날로그부 전원 |
| TL431 (U1) | 5V —[1kΩ]— K/R 묶음 = **REF 2.495V**, A → GND |
| VSET 분압 | REF —[49.9kΩ 0.1%]— **VSET (≈49.9mV)** —[1.00kΩ 0.1%]— GND, VSET–GND 100nF |
| ADS1115 모듈 | VDD 3.3V, ADDR → GND (주소 0x48), SDA → GPIO8, SCL → GPIO9 |

### 정전류 싱크 ×4 (U2 = MCP6004 쿼드 OP앰프, 5V 전원)
각 채널 n = 1~4:
| 연결 | 내용 |
|---|---|
| U2n(+) | VSET —[10kΩ]— U2n(+). U2n(+) ↔ GND 사이에 **Qen n (2N7000)**: 게이트 ← GPIO (HIGH = 채널 끔), 게이트 풀업 10kΩ → 3.3V (부팅 시 모두 꺼짐) |
| U2n(out) | —[100Ω]— Qn(2N7000) 게이트 |
| Qn | 드레인 → **F− 버스**, 소스 → RSn → GND, 소스 → U2n(−) (피드백) |
| RS1~RS4 | 10Ω / 100Ω / 1.00kΩ / 10.0kΩ (1%, 보정으로 오차 제거) |
| 채널 끄기 GPIO | CH1 GPIO4, CH2 GPIO5, CH3 GPIO6, CH4 GPIO7 |

### V-I 분로 (채널 5)
| 연결 | 내용 |
|---|---|
| Q5 (2N7000) | 드레인 → F− 버스, 소스 → **RSHUNT 1.00kΩ 0.1%** → GND, 게이트 ← GPIO15 (HIGH = 켬), 풀다운 10kΩ |
| 측정 | Q5 소스 → ADS1115 **AIN2** (단일 입력) |

### 컴플라이언스 레일 (U3 = MCP6002, 5V 전원)
| 연결 | 내용 |
|---|---|
| PWM | GPIO16 (LEDC 20kHz, 12비트) —[10kΩ]—┬—[10kΩ]—┬— U3A(+) |
| RC 필터 | 각 노드 → 1µF → GND (2단 필터: 안정 시간 약 50ms, 리플 수 µV) |
| U3A | 전압 팔로워, 출력 —[10Ω]— **F+ 레일** (탐침 A의 F 핀으로, 극성 릴레이 경유) |
| 레일 확인 | F+ 레일 —[10kΩ]—[10kΩ]— GND 분압 중점 → ADS1115 **AIN3** |

### 코일 감지용 차동 증폭 (U3B, 이득 20)
| 연결 | 내용 |
|---|---|
| U3B | S+ —[1kΩ]— (+)—[20kΩ]— 1.65V 기준(3.3V 반분), S− —[1kΩ]— (−) —[20kΩ]— out |
| 출력 | → ESP32 **GPIO1 (ADC1_CH0)** 빠른 샘플링 |

### 극성 반전 (RL1, RL2 = 5V DPDT 신호 릴레이)
| 연결 | 내용 |
|---|---|
| RL1 | F+ 레일 / F− 버스 ↔ 탐침 A-F / 탐침 B-F 교차 연결 |
| RL2 | ADS 감지선 S+ / S− ↔ 탐침 A-S / 탐침 B-S 교차 연결 |
| 구동 | 코일 2개 병렬, GPIO17 → 1kΩ → 2N2222 베이스, 코일 양단 1N4148 역기전력 다이오드 |


### 보드 역할 (보유 보드 기준)
- **ESP32-S3-ETH → 측정 회로** (아래 핀 배치)
- **ESP32-C6 슈퍼미니 → 리프트·회전 제어** (3차, TMC2209 2개 + 센서 2개, 펌웨어는 3차 때 작성)
- ESP32-C3·C6 1개 → 예비 (C3로 측정 회로를 만들 때만 PCF8574 필요)

### ESP32-S3-ETH 사용 시 (보유 보드, 추천)
펌웨어 맨 위 `// #define BOARD_S3_ETH` 의 `//` 를 지우고 보드를 'ESP32S3 Dev Module'로 올린다. 카메라는 꽂지 않는다.
이 보드는 GPIO4~7(SD카드), GPIO8(카메라 전원), GPIO9~14(W5500 이더넷)를 이미 쓰므로 카메라 단자 핀을 대신 쓴다.

| 신호 | 핀 |
|---|---|
| I2C SDA / SCL (ADS1115) | GPIO47 / GPIO48 |
| 레일 PWM | GPIO2 |
| 코일 감지 ADC | GPIO1 (ADC1_CH0) |
| 극성 릴레이 | GPIO21 |
| 채널 1~4 끄기 | GPIO38, 39, 40, 41 |
| V-I 분로 | GPIO42 |
| (3차) 리프트 STEP/DIR, 회전 STEP/DIR | GPIO15/16, GPIO17/18 |
| (3차) 드라이버 EN, 센서 2개 | GPIO43, GPIO44 · GPIO2 대신 쓸 핀은 배선 전 확인 |

- **배선 전에 보드 뒷면 핀 이름과 꼭 대조하세요.** (공식 핀 배치 그림: Waveshare 위키)
- PCF8574 확장 모듈은 필요 없음.
- 덤으로 이더넷이 있어서, 나중에 측정기를 USB 대신 랜선으로 PC와 연결할 수도 있음.

### ESP32-C3 슈퍼미니 사용 시 (보유 보드)
C3는 쓸 수 있는 핀이 약 13개라, 느린 디지털 신호를 **PCF8574 I2C 확장 모듈(주소 0x20)**로 옮긴다.
펌웨어는 Arduino IDE에서 보드를 'ESP32C3 Dev Module'로 고르면 자동으로 이 배치를 쓴다.

| 신호 | ESP32-S3 | **ESP32-C3** |
|---|---|---|
| I2C SDA / SCL (ADS1115 + PCF8574 공용) | GPIO8 / GPIO9 | **GPIO5 / GPIO6** |
| 레일 PWM | GPIO16 | **GPIO1** |
| 코일 감지 ADC | GPIO1 | **GPIO0** (ADC1_CH0) |
| 극성 릴레이 | GPIO17 | **GPIO21** |
| 채널 1~4 끄기 (Qen 게이트) | GPIO4~7 | **PCF P0~P3** (LOW = 켬, 전원 켤 때 모두 꺼짐) |
| V-I 분로 (Q5 게이트) | GPIO15 | **PCF P4** (HIGH = 켬, 게이트 풀다운 10kΩ 유지) |
| 리프트 상단 센서 / 회전 원점 센서 | (3차) | **PCF P6 / P7** (입력) |
| 리프트 STEP / DIR | (3차) | **GPIO3 / GPIO4** |
| 회전 STEP / DIR | (3차) | **GPIO7 / GPIO10** |
| 리프트·회전 드라이버 EN | (3차) | **GPIO20** |

- GPIO 2, 8, 9는 부팅 설정용 핀이라 쓰지 않는다.
- PCF8574의 HIGH 출력은 약해서(약 0.1mA) MOSFET 게이트만 구동한다. 릴레이는 반드시 GPIO21 → 2N2222로.
- PCF8574 모듈 VCC는 3.3V에 연결 (ADS1115와 같은 전원).

### 보호
| 위치 | 부품 |
|---|---|
| S+, S− 감지선 | 직렬 1kΩ + BAT54S (GND / 3.3V 클램프) |
| F+, F− | 폴리퓨즈 50mA (0.5~2Ω, 4선식이라 측정 영향 없음) + 양방향 TVS SMAJ5.0CA |
| 탐침 커넥터 | 4핀 (A-F, A-S, B-F, B-S), 실드선 권장 |

### 보정 패드 (기판에 함께 장착)
| 저항 | 용도 |
|---|---|
| 10.0Ω 0.1% (4선 패드) | 5mA / 0.5mA 채널 보정 |
| 1.00kΩ 0.1% (4선 패드) | 50µA / 5µA 채널 보정 |
| 패드 단락 | 0Ω 오프셋 보정 |

탐침 두 개를 보정 패드에 대고 `CAL` 명령을 보내면 채널별 실제 전류가 저장됩니다(전원을 꺼도 유지).

## 3. 부품 목록 (책상 시험 1차 구매)

| 부품 | 규격 | 수량 | 예상가 | 링크 |
|---|---|---|---|---|
| ESP32-S3 DevKit (또는 보유 ESP32-C3 + PCF8574) | N16R8 | 1 | 0.8~1.5만 | [A](https://www.aliexpress.com/w/wholesale-ESP32-S3-devkit-N16R8.html) |
| PCF8574 I2C 확장 모듈 (C3 사용 시) | 주소 0x20 | 1 | 0.15~0.3만 | [A](https://www.aliexpress.com/w/wholesale-PCF8574-IO-expansion-module.html) |
| ADS1115 모듈 | 16비트 4채널 | 2 (1 예비) | 0.5~1만 | [A](https://www.aliexpress.com/w/wholesale-ADS1115-16-bit-ADC-module.html) |
| MCP6004 | DIP-14, 레일투레일 쿼드 OP앰프 | 2 | 0.3~0.6만 | [A](https://www.aliexpress.com/w/wholesale-MCP6004-DIP.html) |
| MCP6002 | DIP-8, 레일투레일 듀얼 OP앰프 | 2 | 0.2~0.4만 | [A](https://www.aliexpress.com/w/wholesale-MCP6002-DIP.html) |
| TL431 | TO-92 | 5 | 0.1만 | [A](https://www.aliexpress.com/w/wholesale-TL431-TO92.html) |
| 2N7000 | TO-92 MOSFET | 20 | 0.2만 | [A](https://www.aliexpress.com/w/wholesale-2N7000-TO92.html) |
| 2N2222, 1N4148, BAT54S | 소신호 | 각 10 | 0.3만 | [A](https://www.aliexpress.com/w/wholesale-BAT54S-SOT23.html) |
| 정밀저항 0.1% | 10Ω, 1kΩ, 49.9kΩ 각 5개 | | 0.5~1만 | [A](https://www.aliexpress.com/w/wholesale-0.1%25-precision-resistor-kit.html) |
| 1% 저항 키트 | 1/4W 금속피막 | 1 | 0.5만 | [A](https://www.aliexpress.com/w/wholesale-1%25-metal-film-resistor-kit.html) |
| 콘덴서 | 1µF 필름 ×4, 10µF ×4, 100nF ×10 | | 0.2만 | |
| 5V DPDT 신호 릴레이 | HK19F 또는 HFD2 | 2 (+예비) | 0.3~0.5만 | [A](https://www.aliexpress.com/w/wholesale-5V-DPDT-signal-relay-HK19F.html) |
| 폴리퓨즈 50mA, SMAJ5.0CA | | 각 4 | 0.3만 | [A](https://www.aliexpress.com/w/wholesale-SMAJ5.0CA.html) |
| 만능기판 + IC 소켓 + 핀헤더 | 7×9cm | 2 | 0.3~0.5만 | [A](https://www.aliexpress.com/w/wholesale-perfboard-7x9-double-side.html) |
| 4핀 커넥터 + 실드 케이블 | GX12 4핀 ×2쌍, 4심 실드선 2m | | 0.5~1만 | [A](https://www.aliexpress.com/w/wholesale-GX12-4-pin-connector.html) |
| 포고핀 P75 | 크라운 팁 100개 | 1 | 0.5~1만 | [A](https://www.aliexpress.com/w/wholesale-P75-pogo-pin-test-probe-100pcs-crown.html) |
| 압축 스프링 | 외경 7~8mm, 길이 15mm 모음 | 1 | 0.3만 | [A](https://www.aliexpress.com/w/wholesale-compression-spring-assortment-small.html) |
| **합계** | | | **약 6~10만원** | |

손 탐침 펜 2개는 3D 출력 (`hardware/parts/stl/hand_probe_pen.stl` + `probe_holder.stl`).

## 4. 책상 시험 순서

1. **보정:** 탐침을 보정 패드에 대고 `CAL`.
2. **알려진 부품 재기:** 저항(10Ω, 1kΩ, 10kΩ), 1N4148, 100µF 콘덴서, 인덕터를 각각 재서 판단이 맞는지 확인.
   `python -m pcb2sch.probe.meter COM5` (윈도우) — 한 번 잴 때마다 판단 결과 출력.
3. **멀티미터와 비교:** 같은 두 점을 멀티미터 도통 모드와 비교.
4. **실제 기판:** 보내주신 현대 기판 같은 실장 기판에서 같은 선 위의 두 점 / 저항 양끝 / 다이오드 양끝 / IC 핀 사이를 재 보고 판단 결과를 기록.
5. **결과를 채팅으로 보내주세요** → 판단 임계값(`classify.py`)을 실측에 맞게 조정.
