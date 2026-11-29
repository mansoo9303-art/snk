// 멀티미터 방식 탐침 보조 펌웨어 (ESP32-S3, Arduino-ESP32 3.x)
// - 4채널 릴레이로 탐침 A/B 를 멀티미터에 정방향/역방향 연결 (다이오드 방향 확인)
// - 탐침 서보 2개 (헤드 A, B) 올림/내림
// - 탐침 접촉 광센서 2개 읽기
// 시리얼 명령 (115200, 줄 단위):
//   ID            → RELAY_PROBE v1
//   POL 0|1       → 0 = 정방향(A→COM... ), 1 = 역방향
//   SERVO n deg   → n = 0(헤드 A) / 1(헤드 B), deg = 0~180
//   TOUCH?        → {"a":0|1,"b":0|1}  (1 = 탐침이 기판에 닿음)
#include <ESP32Servo.h>

// 릴레이 모듈: 대부분 LOW 입력에서 켜짐 (로우 트리거)
const int PIN_RELAY[4] = {4, 5, 6, 7};
const bool RELAY_ACTIVE_LOW = true;
const int PIN_SERVO[2] = {15, 16};
const int PIN_TOUCH[2] = {17, 18};        // 광 엔드스톱 출력 (막히면 HIGH 인 모듈 기준)

Servo servo[2];

void relay(int i, bool on) { digitalWrite(PIN_RELAY[i], (on ^ RELAY_ACTIVE_LOW) ? HIGH : LOW); }

void setPolarity(bool rev) {
  // 릴레이 1·2: 탐침 A 를 V/Ω 또는 COM 으로, 릴레이 3·4: 탐침 B 를 반대쪽으로
  // (각 릴레이 COM = 탐침, NO = 멀티미터 COM 쪽, NC = 멀티미터 V/Ω 쪽 으로 배선)
  for (int i = 0; i < 4; i++) relay(i, rev);
}

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < 4; i++) { pinMode(PIN_RELAY[i], OUTPUT); relay(i, false); }
  for (int i = 0; i < 2; i++) {
    pinMode(PIN_TOUCH[i], INPUT_PULLUP);
    servo[i].attach(PIN_SERVO[i], 500, 2400);
    servo[i].write(0);                    // 시작: 탐침 올림
  }
}

void loop() {
  if (!Serial.available()) return;
  String line = Serial.readStringUntil('\n');
  line.trim();
  if (line == "ID") Serial.println("RELAY_PROBE v1");
  else if (line.startsWith("POL")) { setPolarity(line.substring(3).toInt() == 1); Serial.println("OK"); }
  else if (line.startsWith("SERVO")) {
    int n = 0, deg = 0;
    sscanf(line.c_str(), "SERVO %d %d", &n, &deg);
    if (n >= 0 && n < 2) servo[n].write(constrain(deg, 0, 180));
    Serial.println("OK");
  } else if (line == "TOUCH?") {
    Serial.printf("{\"a\":%d,\"b\":%d}\n", digitalRead(PIN_TOUCH[0]), digitalRead(PIN_TOUCH[1]));
  } else if (line.length()) Serial.println("{\"error\":\"unknown_command\"}");
}
