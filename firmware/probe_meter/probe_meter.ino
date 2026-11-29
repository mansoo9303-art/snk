// 탐침 측정기 펌웨어 v1 (ESP32-S3, Arduino-ESP32 3.x)
// 회로: hardware/measure/README.md   PC 연결: pcb2sch/probe/meter.py
// 필요 라이브러리: Adafruit ADS1X15
//
// 시리얼 명령 (115200, 줄 단위):
//   ID            → PROBE_METER v1
//   MEAS          → 측정 1회, JSON 한 줄
//   VI n vmax     → V-I 곡선 (n점, ±vmax 볼트), JSON 한 줄
//   CAL ohms      → 탐침을 알려진 저항(0, 10, 1000)에 대고 보정
//   RAW           → 디버그: 원시 전압 값
#include <Adafruit_ADS1X15.h>
#include <Preferences.h>
#include <Wire.h>

// ---- 보드 선택 ----
// ESP32-C3 는 자동 인식. ESP32-S3-ETH 보드를 쓰면 아래 줄의 // 를 지우세요.
// #define BOARD_S3_ETH

// ---- 핀 ----
#if defined(CONFIG_IDF_TARGET_ESP32C3)
  // ESP32-C3 슈퍼미니: 핀이 적어서 느린 신호는 PCF8574(I2C 0x20)로
  //   PCF P0~P3 = 채널 1~4 (LOW = 켬, 전원 켤 때 HIGH = 모두 꺼짐)
  //   PCF P4    = V-I 분로 (HIGH = 켬)   PCF P6 = 리프트 상단 센서, P7 = 회전 원점 센서 (입력)
  #define USE_PCF 1
  const int PIN_KICK_ADC = 0;             // ADC1_CH0
  const int PIN_RAIL_PWM = 1;
  const int PIN_SDA = 5, PIN_SCL = 6;     // ADS1115 + PCF8574 공용
  const int PIN_POLARITY = 21;            // HIGH = A/B 뒤바꿈
  // 3차 예약: 리프트 STEP 3 / DIR 4, 회전 STEP 7 / DIR 10, 드라이버 EN 20
  // (GPIO 2, 8, 9 는 부팅용 핀이라 쓰지 않음)
  const int PIN_CH_OFF[4] = {-1, -1, -1, -1};
  const int PIN_VI_SHUNT = -1;
  const uint8_t PCF_ADDR = 0x20;
  uint8_t pcfOut = 0xCF;                  // P0~P3 HIGH(꺼짐), P4 LOW(분로 끔), P5 미사용, P6·P7 HIGH(입력)
  void pcfWrite() { Wire.beginTransmission(PCF_ADDR); Wire.write(pcfOut); Wire.endTransmission(); }
#elif defined(BOARD_S3_ETH)
  // Waveshare/SpotPear ESP32-S3-ETH (카메라 미장착): GPIO4~7 SD카드, 8 카메라 전원, 9~14 W5500 은 사용 금지
  // 카메라 단자 핀을 대신 사용. 3차 예약: 리프트 STEP 15 / DIR 16, 회전 STEP 17 / DIR 18, EN 43, 센서 44·2(입력)
  #define USE_PCF 0
  const int PIN_CH_OFF[4] = {38, 39, 40, 41};
  const int PIN_VI_SHUNT = 42;
  const int PIN_RAIL_PWM = 2;
  const int PIN_POLARITY = 21;
  const int PIN_KICK_ADC = 1;               // ADC1_CH0
  const int PIN_SDA = 47, PIN_SCL = 48;     // 카메라 SIOD/SIOC 자리 (원래 I2C 용도)
#else
  // ESP32-S3 일반 DevKit
  #define USE_PCF 0
  const int PIN_CH_OFF[4] = {4, 5, 6, 7};   // HIGH = 채널 끔
  const int PIN_VI_SHUNT = 15;              // HIGH = V-I 분로 켬
  const int PIN_RAIL_PWM = 16;
  const int PIN_POLARITY = 17;              // HIGH = A/B 뒤바꿈
  const int PIN_KICK_ADC = 1;               // 차동증폭(이득 20) 출력
  const int PIN_SDA = 8, PIN_SCL = 9;
#endif

// ---- 회로 상수 ----
const float VSET = 0.0499f;                         // 싱크 저항 양단 전압
const float RS[4] = {10.0f, 100.0f, 1000.0f, 10000.0f};
const float R_SHUNT = 1000.0f;
const float RAIL_LOW = 0.20f, RAIL_HIGH = 2.0f;
const float KICK_GAIN = 20.0f;
const float RESIDUAL_LIMIT = 0.05f;

Adafruit_ADS1115 ads;
Preferences prefs;
float iCal[4];                 // 보정된 채널별 실제 전류 [A]
float rOffset = 0.0f;          // 0Ω 오프셋
float railNow = -1;

void channelsOff() {
#if USE_PCF
  pcfOut = (pcfOut | 0x0F) & ~0x10; pcfWrite();
#else
  for (int i = 0; i < 4; i++) digitalWrite(PIN_CH_OFF[i], HIGH);
  digitalWrite(PIN_VI_SHUNT, LOW);
#endif
}

void channelOn(int ch) {
  channelsOff();
#if USE_PCF
  pcfOut &= ~(1 << ch); pcfWrite();
#else
  digitalWrite(PIN_CH_OFF[ch], LOW);
#endif
}

void viShunt(bool on) {
#if USE_PCF
  if (on) pcfOut |= 0x10; else pcfOut &= ~0x10;
  pcfWrite();
#else
  digitalWrite(PIN_VI_SHUNT, on ? HIGH : LOW);
#endif
}

// 코일 판별용: 채널을 '바로' 켬 (이미 다른 채널은 꺼진 상태에서 호출)
void channelOnFast(int ch) {
#if USE_PCF
  pcfOut &= ~(1 << ch); pcfWrite();       // I2C 400kHz 에서 약 30µs 지연 — 측정 창(400µs)보다 충분히 짧음
#else
  digitalWrite(PIN_CH_OFF[ch], LOW);
#endif
}

void setRail(float v) {
  if (fabs(v - railNow) < 1e-3) return;
  int duty = (int)(v / 3.3f * 4095.0f);
  ledcWrite(PIN_RAIL_PWM, constrain(duty, 0, 4095));
  railNow = v;
  delay(60);                                // RC 필터 안정
}

void setPolarity(bool rev) {
  digitalWrite(PIN_POLARITY, rev ? HIGH : LOW);
  delay(8);                                 // 릴레이 접점 안정
}

// DUT 전압 (S+ − S−), 범위 자동 선택
float readDut() {
  ads.setGain(GAIN_SIXTEEN);                // ±0.256V
  int16_t raw = ads.readADC_Differential_0_1();
  if (abs(raw) > 32000) {
    ads.setGain(GAIN_ONE);                  // ±4.096V
    raw = ads.readADC_Differential_0_1();
  }
  return ads.computeVolts(raw);
}

float readShunt() { ads.setGain(GAIN_ONE); return ads.computeVolts(ads.readADC_SingleEnded(2)); }
float readRail() { ads.setGain(GAIN_ONE); return 2.0f * ads.computeVolts(ads.readADC_SingleEnded(3)); }

String fnum(float v) { return isinf(v) ? String("null") : String(v, 6); }

// 코일 판별: 전류를 켠 직후 전압 튐
float measureKick(int ch) {
  channelsOff();
  delay(2);
  int base = analogRead(PIN_KICK_ADC);
  channelOnFast(ch);
  int peak = base;
  uint32_t t0 = micros();
  while (micros() - t0 < 400) {
    int v = analogRead(PIN_KICK_ADC);
    if (v > peak) peak = v;
  }
  delay(3);
  int settled = analogRead(PIN_KICK_ADC);
  return (peak - settled) * 3.3f / 4095.0f / KICK_GAIN;
}

void cmdMeas() {
  // 1) 잔류 전압 검사
  channelsOff();
  setPolarity(false);
  setRail(0.0f);
  float vres = readDut();
  if (fabs(vres) > RESIDUAL_LIMIT) {
    Serial.printf("{\"error\":\"residual_voltage\",\"v\":%.4f}\n", vres);
    return;
  }
  // 2) 저전압 4선식 저항 (5mA → 5µA 자동 범위)
  setRail(RAIL_LOW);
  float r = INFINITY, dvdt = 0, kick = 0;
  int used = -1;
  for (int ch = 0; ch < 4; ch++) {
    channelOn(ch);
    delay(3);
    float v1 = readDut();
    float headroom = RAIL_LOW - VSET - 0.02f;          // MOSFET 여유
    if (v1 < headroom * 0.85f) {
      delay(10);
      float v2 = readDut();
      dvdt = (v2 - v1) / 0.0115f;
      r = v2 / iCal[ch] - rOffset;
      if (r < 0) r = 0;
      used = ch;
      break;
    }
  }
  if (used == 0 && r < 1.0f) kick = measureKick(0);
  channelsOff();
  // 3) 저전압에서 안 통하면 고전압(2V)으로 다이오드 확인
  float vf = INFINITY, vr = INFINITY, rhv = INFINITY;
  if (isinf(r)) {
    setRail(RAIL_HIGH);
    channelOn(1);                                      // 0.5mA
    delay(5);
    float f = readDut();
    if (f < RAIL_HIGH * 0.9f) { vf = f; rhv = f / iCal[1]; }
    channelsOff();
    setPolarity(true);
    channelOn(1);
    delay(5);
    float b = readDut();
    if (b < RAIL_HIGH * 0.9f) vr = b;
    channelsOff();
    setPolarity(false);
    setRail(RAIL_LOW);
  }
  Serial.printf("{\"r_ohm\":%s,\"dvdt\":%.4f,\"kick_v\":%.4f,\"vf_fwd\":%s,\"vf_rev\":%s,\"r_hv\":%s,"
                "\"range\":%d,\"contact_ok\":true}\n",
                fnum(r).c_str(), dvdt, kick, fnum(vf).c_str(), fnum(vr).c_str(), fnum(rhv).c_str(), used);
}

void cmdVI(int n, float vmax) {
  channelsOff();
  setRail(0.0f);
  if (fabs(readDut()) > RESIDUAL_LIMIT) { Serial.println("{\"error\":\"residual_voltage\"}"); return; }
  viShunt(true);
  Serial.print("{\"vi\":[");
  bool first = true;
  for (int pol = 0; pol < 2; pol++) {
    setPolarity(pol == 1);
    for (int i = 0; i < n; i++) {
      float v = vmax * i / (n - 1);
      setRail(v);
      float vd = readDut();
      float ia = readShunt() / R_SHUNT;
      float sgn = pol ? -1.0f : 1.0f;
      Serial.printf("%s[%.4f,%.7f]", first ? "" : ",", sgn * vd, sgn * ia);
      first = false;
    }
    setRail(0.0f);
  }
  Serial.println("]}");
  channelsOff();
  setPolarity(false);
  setRail(RAIL_LOW);
}

void cmdCal(float ohms) {
  setRail(RAIL_LOW);
  if (ohms < 0.5f) {                                   // 단락 → 오프셋
    channelOn(0); delay(5);
    rOffset = readDut() / iCal[0];
    prefs.putFloat("roff", rOffset);
    Serial.printf("{\"cal\":\"offset\",\"r_offset\":%.6f}\n", rOffset);
  } else {
    int chs[2] = {0, 1};
    if (ohms > 100) { chs[0] = 2; chs[1] = 3; }
    for (int k = 0; k < 2; k++) {
      int ch = chs[k];
      channelOn(ch); delay(15);
      float v = readDut();
      iCal[ch] = v / (ohms + rOffset);
      prefs.putFloat(("i" + String(ch)).c_str(), iCal[ch]);
    }
    Serial.printf("{\"cal\":\"current\",\"i\":[%.8f,%.8f,%.8f,%.8f]}\n", iCal[0], iCal[1], iCal[2], iCal[3]);
  }
  channelsOff();
}

void setup() {
  Serial.begin(115200);
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(400000);
#if !USE_PCF
  for (int i = 0; i < 4; i++) { pinMode(PIN_CH_OFF[i], OUTPUT); }
  pinMode(PIN_VI_SHUNT, OUTPUT);
#endif
  pinMode(PIN_POLARITY, OUTPUT);
  channelsOff();
  setPolarity(false);
  ledcAttach(PIN_RAIL_PWM, 20000, 12);
  analogReadResolution(12);
  if (!ads.begin(0x48)) Serial.println("{\"error\":\"ads1115_not_found\"}");
  ads.setDataRate(RATE_ADS1115_860SPS);
  prefs.begin("meter", false);
  for (int i = 0; i < 4; i++) iCal[i] = prefs.getFloat(("i" + String(i)).c_str(), VSET / RS[i]);
  rOffset = prefs.getFloat("roff", 0.0f);
  setRail(RAIL_LOW);
}

void loop() {
  if (!Serial.available()) return;
  String line = Serial.readStringUntil('\n');
  line.trim();
  if (line == "ID") Serial.println("PROBE_METER v1");
  else if (line == "MEAS") cmdMeas();
  else if (line.startsWith("VI")) {
    int n = 25; float vmax = 2.0f;
    sscanf(line.c_str(), "VI %d %f", &n, &vmax);
    cmdVI(constrain(n, 3, 200), constrain(vmax, 0.1f, 3.0f));
  } else if (line.startsWith("CAL")) cmdCal(line.substring(3).toFloat());
  else if (line == "RAW") {
    Serial.printf("{\"dut\":%.5f,\"shunt\":%.5f,\"rail\":%.4f}\n", readDut(), readShunt(), readRail());
  } else if (line.length()) Serial.println("{\"error\":\"unknown_command\"}");
}
