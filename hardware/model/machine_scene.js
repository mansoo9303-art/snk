// PCB 자동 분석기 3D 모델 (단위: mm, three.js 좌표: x=가로, y=높이, z=앞뒤)
// 치수는 hardware/README 의 설계값과 같게 유지할 것.
import * as THREE from "three";

// B안: 기성품 리니어 모듈 (실제 구매품 치수로 나중에 고칠 것)
export const MOD = {
  x: { stroke: 700, w: 60, h: 60, end: 70, carriage: 90 },       // 볼스크루 단축 모듈 SFU1610 (갠트리 빔 겸용)
  z: { stroke: 100, w: 60, t: 45, len: 265 },                     // SFU1605 슬라이딩 테이블 + NEMA17
  lift: { stroke: 300, w: 80, t: 55, carriage: 90, end: 45 },      // SFU1605 볼스크루 모듈
};
export const xModuleLen = MOD.x.stroke + MOD.x.carriage + 2 * MOD.x.end;   // 880

// 모든 기계 치수는 '최대 기판 크기'에서 계산된다 (기판을 뒤집을 때 그리는 원이 핵심 제약)
export function computeDim(boardW, boardD) {
  const cradleHalfX = boardW / 2 + 60;          // 회전 프레임 반폭 (축 방향)
  const cradleHalfZ = boardD / 2 + 40;          // 회전 프레임 반깊이 (집게 포함)
  const swingR = Math.round(Math.hypot(cradleHalfZ + 10, 10) + 5);  // 회전 반경
  const axisY = swingR + 60;                    // 회전축 높이 (아래 바닥과 여유)
  const supportX = cradleHalfX + 35;            // 회전축 지지대 위치
  const headBelowBeam = 218;                    // 주차한 헤드가 빔 아래로 내려오는 길이 (탐침 끝)
  const beamY = axisY + swingR + 50 + headBelowBeam;   // 회전 원 꼭대기 + 50mm 여유
  const railY = beamY - 38;
  return {
    boardW, boardD, cradleHalfX, cradleHalfZ, swingR, axisY, supportX,
    // 폭: X 모듈 길이 + 양끝 Y 블록, 그리고 리프트 모듈·기둥 자리 중 큰 값
    liftX: supportX + 35,                          // 리프트 모듈 중심 (회전축 베어링 바깥)
    frameW: Math.max(xModuleLen + 40, 2 * (supportX + 35 + 27.5 + 20 + 40 + 20)),
    // 깊이: 회전 공간 + 탐침 A가 기판 앞 가장자리까지 닿는 여유 (시뮬레이터 검사로 결정: 탐침이 갠트리보다 약 107mm 앞)
    frameD: 2 * Math.max(swingR + 60, boardD / 2 + 160),
    frameH: railY - 2,
    railY,
    zStroke: beamY - headBelowBeam - axisY - 8, // 주차 ↔ 측정(탐침이 기판에 닿음)
    // 리프트 방식: 헤드 Z는 짧게, 대신 회전 프레임 전체가 위아래로 이동
    zShort: 95,                                  // 헤드 Z 이동 (시뮬레이터: 기판 닿기까지 87.6mm 필요 → 여유 포함 95)
    axisHigh: beamY - headBelowBeam - 80 - 8,   // 측정할 때 회전축 높이 (리프트 올림)
    liftStroke: beamY - headBelowBeam - 80 - 8 - axisY,
  };
}
export let DIM = computeDim(500, 500);          // 최대 기판 50 x 50 cm
export function setBoardSize(w, d) { DIM = computeDim(w, d); }

const M = {
  alu: new THREE.MeshStandardMaterial({ color: 0xb9c0c8, metalness: 0.75, roughness: 0.35 }),
  aluDark: new THREE.MeshStandardMaterial({ color: 0x8d949c, metalness: 0.7, roughness: 0.4 }),
  steel: new THREE.MeshStandardMaterial({ color: 0xe3e6ea, metalness: 0.9, roughness: 0.2 }),
  black: new THREE.MeshStandardMaterial({ color: 0x1c1d20, metalness: 0.3, roughness: 0.6 }),
  print: new THREE.MeshStandardMaterial({ color: 0xff7a1a, metalness: 0.0, roughness: 0.55 }),
  printBlue: new THREE.MeshStandardMaterial({ color: 0x2f6fde, metalness: 0.0, roughness: 0.55 }),
  pcb: new THREE.MeshStandardMaterial({ color: 0x1f7a3a, metalness: 0.1, roughness: 0.5 }),
  gold: new THREE.MeshStandardMaterial({ color: 0xd8b04a, metalness: 0.9, roughness: 0.25 }),
  white: new THREE.MeshStandardMaterial({ color: 0xf1efe8, roughness: 0.6 }),
  tan: new THREE.MeshStandardMaterial({ color: 0xe0c08a, roughness: 0.6 }),
  capGreen: new THREE.MeshStandardMaterial({ color: 0x9cb58a, roughness: 0.5 }),
  base: new THREE.MeshStandardMaterial({ color: 0x3a3d42, roughness: 0.8 }),
  light: new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff6d8, emissiveIntensity: 1.6 }),
  belt: new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.9 }),
};

// 조립 단계 번호: 만들어지는 부품마다 붙음 (조립 시뮬레이터용)
let STEP = 0;
function box(w, h, d, mat, x = 0, y = 0, z = 0, parent) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true;
  m.userData.step = STEP;
  parent && parent.add(m);
  return m;
}

function cyl(r, len, mat, axis = "y", x = 0, y = 0, z = 0, parent, seg = 32) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, seg), mat);
  if (axis === "x") m.rotation.z = Math.PI / 2;
  if (axis === "z") m.rotation.x = Math.PI / 2;
  m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true;
  m.userData.step = STEP;
  parent && parent.add(m);
  return m;
}

// 2040/4040 알루미늄 프로파일 (홈 표현용 얇은 선 포함)
function extrusion(lx, ly, lz, x, y, z, parent) {
  const g = new THREE.Group();
  box(lx, ly, lz, M.alu, 0, 0, 0, g);
  const long = Math.max(lx, ly, lz);
  const slot = 0.6;
  if (long === lx) { box(lx + 0.2, 6, slot, M.aluDark, 0, 0, lz / 2, g); box(lx + 0.2, 6, slot, M.aluDark, 0, 0, -lz / 2, g); }
  if (long === ly) { box(6, ly + 0.2, slot, M.aluDark, 0, 0, lz / 2, g); box(slot, ly + 0.2, 6, M.aluDark, lx / 2, 0, 0, g); }
  if (long === lz) { box(slot, 6, lz + 0.2, M.aluDark, lx / 2, 0, 0, g); box(slot, 6, lz + 0.2, M.aluDark, -lx / 2, 0, 0, g); }
  g.position.set(x, y, z);
  parent.add(g);
  return g;
}

function nema17(len, parent, x, y, z, axis = "y") {
  const g = new THREE.Group();
  box(42, len, 42, M.black, 0, 0, 0, g);
  box(43, 8, 43, M.aluDark, 0, len / 2 - 4, 0, g);
  box(43, 8, 43, M.aluDark, 0, -len / 2 + 4, 0, g);
  cyl(2.5, 20, M.steel, "y", 0, len / 2 + 10, 0, g);
  if (axis === "x") g.rotation.z = -Math.PI / 2;
  if (axis === "-x") g.rotation.z = Math.PI / 2;
  if (axis === "-y") g.rotation.x = Math.PI;
  g.position.set(x, y, z);
  parent.add(g);
  return g;
}

// ---------------- 기판 (부품 실장 상태 예시) ----------------
function buildBoard() {
  const g = new THREE.Group();
  const { boardW: W, boardD: D } = DIM;
  box(W, 1.6, D, M.pcb, 0, 0, 0, g);
  const top = 0.8;
  // 중앙 DSP (QFP) + 다리
  box(28, 2.2, 28, M.black, 10, top + 1.1, -10, g);
  for (let i = -6; i <= 6; i++) {
    for (const s of [-1, 1]) {
      box(1.2, 0.4, 3, M.steel, 10 + i * 2, top + 0.3, -10 + s * 15.5, g);
      box(3, 0.4, 1.2, M.steel, 10 + s * 15.5, top + 0.3, -10 + i * 2, g);
    }
  }
  // PLCC 소켓
  box(30, 6, 30, M.black, 80, top + 3, 40, g);
  box(20, 2, 20, M.white, 80, top + 6.5, 40, g);
  // SOIC 칩들
  const ics = [[-40, -80], [0, -80], [40, -80], [-60, 60], [-20, 70], [20, 70], [110, -40], [110, 0], [120, 90], [70, 110]];
  for (const [x, z] of ics) box(18, 2.5, 8, M.black, x, top + 1.25, z, g);
  // 포토커플러 + 저항 줄 (왼쪽, 반복 회로)
  for (let i = 0; i < 18; i++) {
    const z = -120 + i * 13;
    box(7, 4, 6, M.tan, -125, top + 2, z, g);
    box(4, 1, 2, M.black, -145, top + 0.5, z, g);
    box(4, 1, 2, M.black, -138, top + 0.5, z, g);
    box(4, 1, 2, M.black, -105, top + 0.5, z, g);
  }
  // 작은 SMD 부품 흩뿌리기
  const rnd = mulberry32(7);
  for (let i = 0; i < 160; i++) {
    const x = -90 + rnd() * 250, z = -130 + rnd() * 260;
    if (Math.abs(x - 10) < 22 && Math.abs(z + 10) < 22) continue;
    const big = rnd() < 0.2;
    box(big ? 3.2 : 2, 0.8, big ? 1.6 : 1.2, rnd() < 0.5 ? M.black : M.tan, x, top + 0.4, z, g);
  }
  // 커넥터 (흰색, 검정 박스 헤더)
  box(40, 12, 10, M.white, -60, top + 6, -140, g);
  box(50, 12, 10, M.white, 30, top + 6, -140, g);
  box(10, 10, 70, M.black, -168, top + 5, -50, g);
  box(14, 14, 60, M.black, 165, top + 7, 30, g);
  box(60, 12, 14, M.black, 120, top + 6, 140, g);
  box(30, 14, 16, M.aluDark, -120, top + 7, 145, g); // D-SUB
  box(30, 14, 16, M.aluDark, -70, top + 7, 145, g);
  // 전해콘덴서 (키 큰 부품)
  for (const [x, z] of [[-70, -95], [-52, -95]]) {
    cyl(8, 18, M.capGreen, "y", x, top + 9, z, g);
    cyl(8.1, 1, M.aluDark, "y", x, top + 18, z, g);
  }
  // 릴레이
  box(28, 20, 26, M.black, -130, top + 10, 95, g);
  box(26, 20, 22, M.black, 140, top + 10, -100, g);
  // 패드/비아 (금색 점) — 뒷면 쪽에도 일부
  for (let i = 0; i < 60; i++) {
    const x = -160 + rnd() * 320, z = -140 + rnd() * 280;
    cyl(0.9, 0.2, M.gold, "y", x, -top - 0.1, z, g, 10);
  }
  // 뒷면 SMD 몇 개
  for (let i = 0; i < 30; i++) box(2, 0.8, 1.2, M.tan, -150 + rnd() * 300, -top - 0.4, -130 + rnd() * 260, g);
  // 부품 배치는 35x30cm 기준으로 만들었으므로, 큰 기판에서는 위치만 넓게 퍼뜨린다 (부품 크기는 그대로)
  const fx = W / 350, fz = D / 300;
  g.children.forEach((c, i) => { if (i > 0) { c.position.x *= fx; c.position.z *= fz; } });
  return g;
}

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ---------------- 회전 프레임 (기판 뒤집기) ----------------
function buildCradle() {
  const g = new THREE.Group();
  const halfD = DIM.cradleHalfZ, halfX = DIM.cradleHalfX;
  // 사각 프레임 (2020)
  extrusion(2 * halfX, 20, 20, 0, 0, -halfD, g);
  extrusion(2 * halfX, 20, 20, 0, 0, halfD, g);
  extrusion(20, 20, 2 * halfD + 20, -halfX, 0, 0, g);
  extrusion(20, 20, 2 * halfD + 20, halfX, 0, 0, g);
  // 크기 조절 클램프: 레일 + 집게
  for (const s of [-1, 1]) {
    box(2 * halfX - 40, 6, 10, M.steel, 0, 6, s * (halfD - 18), g);    // 슬라이드 축
    const jaw = new THREE.Group();
    box(DIM.boardW + 22, 10, 14, M.print, 0, 0, 0, jaw);
    box(DIM.boardW + 22, 3, 6, M.black, 0, -1, -s * 8, jaw);           // V홈 고무
    for (const x of [-0.4, 0, 0.4]) cyl(5, 14, M.black, "z", x * DIM.boardW, 0, s * 12, jaw, 16); // 조절 노브
    jaw.position.set(0, 0, s * (DIM.boardD / 2 + 6));
    g.add(jaw);
  }
  // 축과 원점 센서 깃발
  cyl(6, 60, M.steel, "x", -halfX - 30, 0, 0, g);
  cyl(6, 60, M.steel, "x", halfX + 30, 0, 0, g);
  box(4, 30, 14, M.print, -halfX - 5, 20, 0, g);
  // 기판
  const board = buildBoard();
  g.add(board);
  return g;
}

// ---------------- 헤드 ----------------
function buildHeadA() {
  // 현미경 + 초점축 + 탐침 A
  const g = new THREE.Group();
  box(80, 90, 8, M.print, 0, 0, 0, g);                        // 캐리지 판
  // 초점용 소형 리니어 스테이지
  box(16, 110, 14, M.aluDark, -18, -30, 14, g);
  nema17(30, g, -18, 38, 14);
  // 카메라 몸체 + 매크로 줌렌즈
  box(38, 38, 38, M.black, -18, -60, 40, g);
  cyl(14, 70, M.aluDark, "y", -18, -114, 40, g);
  cyl(15.5, 8, M.black, "y", -18, -92, 40, g);
  // 링 조명
  const ring = new THREE.Mesh(new THREE.TorusGeometry(24, 4, 12, 40), M.light);
  ring.rotation.x = Math.PI / 2; ring.position.set(-18, -152, 40); ring.userData.step = STEP; g.add(ring);
  box(52, 3, 52, M.black, -18, -147, 40, g);
  // 탐침 A: 서보 + 스프링 캐리지 + 비스듬한 바늘
  box(24, 30, 14, M.printBlue, 26, -10, 14, g);
  box(10, 60, 10, M.print, 26, -50, 18, g);
  const arm = new THREE.Group();
  cyl(1.6, 120, M.gold, "y", 0, -60, 0, arm, 12);
  cyl(3, 18, M.steel, "y", 0, -6, 0, arm, 12);
  arm.rotation.x = -0.42;                                     // 앞쪽(+z)으로 기울어짐
  arm.position.set(26, -78, 18);
  g.add(arm);
  g.userData.arm = arm; arm.userData.baseY = arm.position.y;
  addZColumn(g);
  g.userData.tip = marker(arm, 0, -120, 0);
  g.userData.lens = marker(g, -18, -150, 40);
  return g;
}

function marker(parent, x, y, z) {
  const o = new THREE.Object3D(); o.position.set(x, y, z); parent.add(o); return o;
}

// Z축: 헤드 뒤 수직 프로파일 + 위쪽 Z 모터 (캐리지를 관통해 위아래로 이동)
let zColLen = 330;                       // 긴 Z축 330mm / 리프트 방식 170mm
function addZColumn(g) {
  // Z 모듈의 움직이는 테이블 (헤드 판이 볼트로 붙음)
  box(80, 60, 12, M.aluDark, 0, 70, -9, g);
}

// Z 모듈의 고정부 (X 캐리지에 붙음): 몸체 + 볼스크루 + 위쪽 모터
function zModuleBase(parent, faceSign, topY) {
  const g = new THREE.Group();
  const L = MOD.z.len;
  box(MOD.z.w, L, MOD.z.t, M.alu, 0, topY - L / 2, 0, g);
  box(12, L - 30, 8, M.steel, 0, topY - L / 2, MOD.z.t / 2 + 2, g);
  cyl(8, L - 40, M.steel, "y", 0, topY - L / 2, MOD.z.t / 2 + 8, g);
  nema17(47, g, 0, topY + 24, 0);
  g.position.z = faceSign * 28;
  parent.add(g);
  return g;
}

function buildHeadB() {
  const g = new THREE.Group();
  box(70, 80, 8, M.print, 0, 0, 0, g);
  box(24, 30, 14, M.printBlue, 0, -10, -14, g);
  box(10, 60, 10, M.print, 0, -50, -18, g);
  const arm = new THREE.Group();
  cyl(1.6, 120, M.gold, "y", 0, -60, 0, arm, 12);
  cyl(3, 18, M.steel, "y", 0, -6, 0, arm, 12);
  arm.rotation.x = 0.42;                                      // 뒤쪽(-z)으로 기울어짐
  arm.position.set(0, -78, -18);
  g.add(arm);
  g.userData.arm = arm; arm.userData.baseY = arm.position.y;
  addZColumn(g);
  g.userData.tip = marker(arm, 0, -120, 0);
  return g;
}

function buildGantry(z, head, headX, faceSign, motorSide, zDrop) {
  const g = new THREE.Group();
  const y = DIM.railY + 38;
  const hx = DIM.frameW / 2 - 20;
  STEP = 3;
  const L = xModuleLen;                                        // 벨트 리니어 모듈 (기성품) = 갠트리 빔
  box(L, MOD.x.h, MOD.x.w, M.alu, 0, y, 0, g);
  box(L - 10, 4, MOD.x.w + 2, M.aluDark, 0, y + MOD.x.h / 2, 0, g);
  for (const s of [-1, 1]) box(MOD.x.end, MOD.x.h + 6, MOD.x.w + 6, M.black, s * (L / 2 - MOD.x.end / 2), y, 0, g);
  nema17(40, g, motorSide * (L / 2 + 22), y, 0, motorSide > 0 ? "x" : "-x");    // X 모터 (모듈 끝)
  for (const s of [-1, 1]) {
    box(50, 30, 60, M.print, s * hx, y - 38, 0, g);            // Y 캐리지 블록
    box(27, 10, 40, M.steel, s * hx, DIM.railY + 5, 0, g);     // MGN12 블록
  }
  STEP = 4;
  nema17(40, g, motorSide * (hx - 60), y + 52, 0);             // Y 모터
  cyl(4, 2 * hx - 40, M.steel, "x", 0, y + 40, -faceSign * 20, g);   // Y 동기 샤프트
  STEP = 5;
  const xc = new THREE.Group();                                // 모듈 캐리지 + Z 모듈 + 헤드
  xc.position.x = headX;
  box(MOD.x.carriage, MOD.x.h + 10, 12, M.aluDark, 0, y, faceSign * (MOD.x.w / 2 + 6), xc);
  zModuleBase(xc, faceSign, y + 50);                           // 모듈 아래 끝이 키 큰 부품보다 약 55mm 위
  head.userData.baseY = y - 30;
  head.position.set(0, y - 30 - zDrop, faceSign * 40);         // zDrop: 측정 자세로 내려온 높이
  if (faceSign < 0) head.rotation.y = Math.PI;
  xc.add(head);
  g.add(xc);
  g.userData.xc = xc;
  g.userData.label = marker(g, -hx * 0.55, y + 75, 0);
  g.position.z = z;
  return g;
}

// ---------------- 전체 ----------------
export function buildMachine({ angleDeg = 0, parked = angleDeg !== 0, lift = false, down = lift && angleDeg !== 0 } = {}) {
  const root = new THREE.Group();
  const parts = { lift };
  const { frameW: W, frameD: D, frameH: H } = DIM;
  // 리프트: 측정할 때는 위로(axisHigh), 뒤집을 때는 아래로(axisY) 내려서 회전
  const axisY = lift && !down ? DIM.axisHigh : DIM.axisY;
  parts.axisY = axisY;
  zColLen = lift ? 170 : 330;
  const hx = W / 2 - 20, hz = D / 2 - 20;
  // 리프트와 함께 오르내리는 부분 (내린 위치 기준으로 만들고 그룹 높이로 이동)
  const mover = new THREE.Group();
  const baseAxis = lift ? DIM.axisY : axisY;
  mover.position.y = axisY - baseAxis;
  root.add(mover);
  parts.mover = mover; parts.baseAxis = baseAxis;

  STEP = 1;
  box(W + 80, 8, D + 80, M.base, 0, -4, 0, root);              // 바닥판
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) extrusion(40, H, 40, sx * hx, H / 2, sz * hz, root);
  for (const y of [20, H - 20]) {
    for (const sz of [-1, 1]) extrusion(W - 80, 40, 40, 0, y, sz * hz, root);
    for (const sx of [-1, 1]) extrusion(40, 40, D - 80, sx * hx, y, 0, root);
  }
  STEP = 2;
  // Y 레일 (프레임 윗면, 앞뒤 방향)
  for (const sx of [-1, 1]) box(12, 8, D - 20, M.steel, sx * hx, DIM.railY - 2, 0, root);
  STEP = 4;
  // Y 벨트
  for (const sx of [-1, 1]) box(6, 2, D - 40, M.belt, sx * (hx - 26), DIM.railY + 8, 0, root);

  // 회전 프레임 지지대
  for (const sx of [-1, 1]) {
    const x = sx * DIM.supportX;
    STEP = 7;
    extrusion(40, 40, D - 80, x, 20, 0, root);
    if (!lift) {
      extrusion(40, axisY - 40, 40, x, (axisY - 40) / 2 + 40, 0, root);
    } else {
      // 리프트: 볼스크루 리니어 모듈(기성품)을 2040 세움 기둥에 볼트로, 모터는 아래
      const lx = sx * DIM.liftX, L = MOD.lift.stroke + MOD.lift.carriage + 2 * MOD.lift.end;
      const y0 = baseAxis - MOD.lift.carriage / 2 - MOD.lift.end - 5;
      const postX = lx + sx * (MOD.lift.t / 2 + 20);
      extrusion(40, H - 80, 40, postX, H / 2, 0, root);
      box(MOD.lift.t, L, MOD.lift.w, M.alu, lx, y0 + L / 2, 0, root);
      cyl(8, L - 20, M.steel, "y", lx - sx * (MOD.lift.t / 2 + 4), y0 + L / 2, 0, root);
      nema17(47, root, lx, y0 - 26, 0, "-y");
      box(MOD.lift.t + 6, 12, MOD.lift.w + 6, M.black, lx, y0 + 6, 0, root);
      box(MOD.lift.t + 6, 12, MOD.lift.w + 6, M.black, lx, y0 + L - 6, 0, root);
      box(14, MOD.lift.carriage, MOD.lift.w + 20, M.aluDark, lx - sx * (MOD.lift.t / 2 + 7), baseAxis, 0, mover);
      STEP = 8;
      box(30, 70, 60, M.print, x, baseAxis, 0, mover);              // 베어링 어댑터 (출력)
      if (sx === 1) parts.liftLabel = marker(root, lx, y0 + L + 30, 0);
    }
    STEP = 8;
    box(50, 40, 34, M.print, x, baseAxis, 0, mover);            // 베어링 블록
    cyl(11, 36, M.steel, "x", x, baseAxis, 0, mover);
  }
  // 회전 모터: NEMA17 + 27:1 유성기어 (회전축을 무게중심에 맞춰 작은 모터로 충분)
  const sxm = DIM.supportX;
  STEP = 9;
  nema17(48, mover, sxm - 30, baseAxis - 75, 0, "x");           // 회전 모터 (축 아래, 벨트로 감속)
  cyl(18, 30, M.aluDark, "x", sxm - 60, baseAxis - 75, 0, mover);
  cyl(26, 8, M.black, "x", sxm - 22, baseAxis, 0, mover);       // 80T 풀리
  box(4, 80, 8, M.belt, sxm - 22, baseAxis - 38, 0, mover);
  box(16, 24, 12, M.black, -sxm + 5, baseAxis + 40, 20, mover); // 원점 센서

  STEP = 8;
  const cradle = buildCradle();
  cradle.position.y = baseAxis;
  cradle.rotation.x = THREE.MathUtils.degToRad(angleDeg);
  mover.add(cradle);
  parts.cradle = cradle;
  parts.cradleLabel = marker(cradle, -DIM.cradleHalfX * 0.4, 12, DIM.cradleHalfZ);
  parts.motorLabel = marker(mover, DIM.supportX - 40, baseAxis - 110, 0);

  STEP = 5;
  const headA = buildHeadA();
  const headB = buildHeadB();
  parts.railLabel = marker(root, -(W / 2 - 20), DIM.railY + 10, D / 2 - 60);
  const zDrop = parked ? 0 : (lift ? DIM.zShort : DIM.zStroke);   // 주차: 헤드를 끝까지 올림
  parts.gantryA = buildGantry(-70, headA, -40, 1, 1, zDrop);
  parts.gantryB = buildGantry(110, headB, 70, -1, -1, zDrop);
  root.add(parts.gantryA, parts.gantryB);
  parts.gantryALabel = parts.gantryA.userData.label;
  parts.gantryBLabel = parts.gantryB.userData.label;
  parts.headA = headA; parts.headB = headB;
  parts.xcA = parts.gantryA.userData.xc; parts.xcB = parts.gantryB.userData.xc;
  parts.tipA = headA.userData.tip; parts.tipB = headB.userData.tip; parts.lens = headA.userData.lens;

  // 제어부 / 측정부 / 전원: 프레임 뒷면 바깥에 세워서 장착 (기판 회전 공간 확보)
  const zb = -D / 2 - 32;
  STEP = 6;
  const ctrl = box(180, 120, 24, M.black, -190, 140, zb, root);
  box(160, 100, 2, M.aluDark, -190, 140, zb - 13, root);
  STEP = 10;
  const meas = box(130, 100, 24, M.printBlue, 20, 130, zb, root);
  STEP = 6;
  const psu = box(120, 70, 50, M.aluDark, 210, 115, zb - 10, root);
  parts.ctrl = ctrl; parts.meas = meas; parts.psu = psu;

  return { root, parts };
}

// 라벨 위치 (부품 기준 월드 좌표 근사)
export const LABELS = [
  { text: "기판 회전 프레임 (최대 50×50cm)", obj: "cradleLabel" },
  { text: "회전 모터 (NEMA17 + 27:1 감속기)", obj: "motorLabel" },
  { text: "리프트 모듈 (볼스크루, 기성품)", obj: "liftLabel" },
  { text: "현미경 카메라 + 링조명", obj: "lens", off: [-40, 60, 0] },
  { text: "탐침 A", obj: "tipA", off: [0, 22, 0] },
  { text: "탐침 B", obj: "tipB", off: [0, 22, 0] },
  { text: "갠트리 A (X 벨트 모듈 + Z 모듈)", obj: "gantryALabel" },
  { text: "갠트리 B", obj: "gantryBLabel", off: [500, 0, 0] },
  { text: "Y 리니어 레일", obj: "railLabel" },
  { text: "제어부 (ESP32+FluidNC)", at: [-190, 210, -350], views: ["4"] },
  { text: "측정부 (탐침 측정회로)", at: [20, 190, -350], views: ["4"] },
  { text: "24V 전원", at: [210, 160, -360], views: ["4"] },
];

// 회전 간섭 검사: 회전 프레임이 그리는 원의 꼭대기 vs 주차한 헤드의 가장 낮은 점
export function clearanceReport(THREEref = THREE) {
  const parked = buildMachine({ angleDeg: 0, parked: true });
  parked.root.updateMatrixWorld(true);
  const c = parked.parts.cradle;
  let r = 0;
  const v = new THREE.Vector3();
  c.traverse(o => {
    if (!o.isMesh) return;
    const pos = o.geometry.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
      r = Math.max(r, Math.hypot(v.y - DIM.axisY, v.z));
    }
  });
  let headMin = Infinity;
  for (const h of [parked.parts.headA, parked.parts.headB]) {
    const b = new THREE.Box3().setFromObject(h);
    headMin = Math.min(headMin, b.min.y);
  }
  return { swingRadius: Math.round(r), swingTop: Math.round(DIM.axisY + r), swingBottom: Math.round(DIM.axisY - r),
           parkedHeadLowest: Math.round(headMin), margin: Math.round(headMin - DIM.axisY - r) };
}

// ---------------- 시뮬레이터용: 상태 → 자세 ----------------
// state: { aZ, aX, aDrop, aArm, bZ, bX, bDrop, bArm, lift(0=내림..1=올림), rot(도) }
//   aZ/bZ: 갠트리 앞뒤 위치, aX/bX: 헤드 좌우 위치, aDrop/bDrop: Z 하강량(mm), aArm/bArm: 탐침 내림(1) / 올림(0)
export function applyState(parts, st) {
  parts.gantryA.position.z = st.aZ; parts.gantryB.position.z = st.bZ;
  parts.xcA.position.x = st.aX; parts.xcB.position.x = st.bX;
  parts.headA.position.y = parts.headA.userData.baseY - st.aDrop;
  parts.headB.position.y = parts.headB.userData.baseY - st.bDrop;
  const armA = parts.headA.userData.arm, armB = parts.headB.userData.arm;
  armA.position.y = armA.userData.baseY + (1 - st.aArm) * 22;
  armB.position.y = armB.userData.baseY + (1 - st.bArm) * 22;
  if (parts.lift) parts.mover.position.y = st.lift * DIM.liftStroke;
  parts.cradle.rotation.x = THREE.MathUtils.degToRad(st.rot);
}

// 헤드 기준점 대비 탐침 끝 / 렌즈 위치 (기판 위 목표점 → 갠트리 좌표 변환에 사용)
export function headOffsets(parts) {
  const zero = { aZ: 0, aX: 0, aDrop: 0, aArm: 1, bZ: 0, bX: 0, bDrop: 0, bArm: 1, lift: 1, rot: 0 };
  applyState(parts, zero);
  parts.gantryA.parent.updateMatrixWorld(true);
  const v = new THREE.Vector3();
  const tipA = parts.tipA.getWorldPosition(v.clone()), tipB = parts.tipB.getWorldPosition(v.clone());
  const lens = parts.lens.getWorldPosition(v.clone());
  return { tipA, tipB, lens };
}
