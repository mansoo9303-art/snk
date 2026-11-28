// PCB 자동 분석기 3D 모델 (단위: mm, three.js 좌표: x=가로, y=높이, z=앞뒤)
// 치수는 hardware/README 의 설계값과 같게 유지할 것.
import * as THREE from "three";

export const DIM = {
  frameW: 700, frameD: 600, frameH: 680,   // 프레임 외곽 (높이: 기판 회전 시 헤드와 충돌하지 않도록)
  axisY: 250,                              // 기판 회전축 높이
  boardW: 350, boardD: 300,                // 최대 기판 크기
  railY: 682,                              // Y 레일 윗면
  zStroke: 240,                            // 헤드 Z 이동 거리 (주차 ↔ 측정)
};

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

function box(w, h, d, mat, x = 0, y = 0, z = 0, parent) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true;
  parent && parent.add(m);
  return m;
}

function cyl(r, len, mat, axis = "y", x = 0, y = 0, z = 0, parent, seg = 32) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, seg), mat);
  if (axis === "x") m.rotation.z = Math.PI / 2;
  if (axis === "z") m.rotation.x = Math.PI / 2;
  m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true;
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
  const halfD = 190;
  // 사각 프레임 (2020)
  extrusion(520, 20, 20, 0, 0, -halfD, g);
  extrusion(520, 20, 20, 0, 0, halfD, g);
  extrusion(20, 20, 400, -270, 0, 0, g);
  extrusion(20, 20, 400, 270, 0, 0, g);
  // 크기 조절 클램프: 레일 + 집게
  for (const s of [-1, 1]) {
    box(380, 6, 10, M.steel, 0, 6, s * (halfD - 18), g);               // 슬라이드 축
    const jaw = new THREE.Group();
    box(372, 10, 14, M.print, 0, 0, 0, jaw);
    box(372, 3, 6, M.black, 0, -1, -s * 8, jaw);                       // V홈 고무
    for (const x of [-150, 0, 150]) cyl(5, 14, M.black, "z", x, 0, s * 12, jaw, 16); // 조절 노브
    jaw.position.set(0, 0, s * (DIM.boardD / 2 + 6));
    g.add(jaw);
  }
  // 축과 원점 센서 깃발
  cyl(6, 60, M.steel, "x", -300, 0, 0, g);
  cyl(6, 60, M.steel, "x", 300, 0, 0, g);
  box(4, 30, 14, M.print, -275, 20, 0, g);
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
  ring.rotation.x = Math.PI / 2; ring.position.set(-18, -152, 40); g.add(ring);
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
  addZColumn(g);
  g.userData.tip = marker(arm, 0, -120, 0);
  g.userData.lens = marker(g, -18, -150, 40);
  return g;
}

function marker(parent, x, y, z) {
  const o = new THREE.Object3D(); o.position.set(x, y, z); parent.add(o); return o;
}

// Z축: 헤드 뒤 수직 프로파일 + 위쪽 Z 모터 (캐리지를 관통해 위아래로 이동)
function addZColumn(g) {
  extrusion(20, 330, 20, 0, 195, -14, g);
  box(12, 330, 6, M.steel, 0, 195, -1, g);
  nema17(34, g, 0, 382, -14);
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
  addZColumn(g);
  g.userData.tip = marker(arm, 0, -120, 0);
  return g;
}

function buildGantry(z, head, headX, faceSign, motorSide, zDrop) {
  const g = new THREE.Group();
  const y = DIM.railY + 38;
  extrusion(660, 40, 20, 0, y, 0, g);                          // 브릿지 빔 (2040)
  box(640, 6, 9, M.steel, 0, y + 23, 0, g);                    // X 레일
  for (const s of [-1, 1]) {
    box(50, 60, 60, M.print, s * 330, y - 10, 0, g);           // 양끝 캐리지 블록
    box(27, 10, 40, M.steel, s * 330, DIM.railY + 5, 0, g);    // MGN12 블록
  }
  nema17(40, g, motorSide * 330, y + 52, 0);                   // Y 모터
  nema17(40, g, -motorSide * 290, y + 48, 0, "y");             // X 모터
  box(600, 2, 6, M.belt, 0, y + 30, faceSign * 6, g);          // X 벨트
  box(76, 56, 26, M.print, headX, y + 4, faceSign * 22, g);     // X 캐리지 (Z축 안내 포함)
  head.position.set(headX, y - 30 - zDrop, faceSign * 40);     // zDrop: 측정 자세로 내려온 높이
  if (faceSign < 0) head.rotation.y = Math.PI;
  g.add(head);
  g.position.z = z;
  return g;
}

// ---------------- 전체 ----------------
export function buildMachine({ angleDeg = 0, parked = angleDeg !== 0 } = {}) {
  const root = new THREE.Group();
  const parts = {};
  const { frameW: W, frameD: D, frameH: H, axisY } = DIM;
  const hx = W / 2 - 20, hz = D / 2 - 20;

  box(W + 80, 8, D + 80, M.base, 0, -4, 0, root);              // 바닥판
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) extrusion(40, H, 40, sx * hx, H / 2, sz * hz, root);
  for (const y of [20, H - 20]) {
    for (const sz of [-1, 1]) extrusion(W - 80, 40, 40, 0, y, sz * hz, root);
    for (const sx of [-1, 1]) extrusion(40, 40, D - 80, sx * hx, y, 0, root);
  }
  // Y 레일 (프레임 윗면, 앞뒤 방향)
  for (const sx of [-1, 1]) box(12, 8, D - 20, M.steel, sx * hx, DIM.railY - 2, 0, root);
  // Y 벨트
  for (const sx of [-1, 1]) box(6, 2, D - 40, M.belt, sx * (hx - 26), DIM.railY + 8, 0, root);

  // 회전 프레임 지지대
  for (const sx of [-1, 1]) {
    extrusion(40, 40, D - 80, sx * 305, 20, 0, root);
    extrusion(40, axisY - 40, 40, sx * 305, (axisY - 40) / 2 + 40, 0, root);
    box(50, 40, 34, M.print, sx * 305, axisY, 0, root);        // 베어링 블록
    cyl(11, 36, M.steel, "x", sx * 305, axisY, 0, root);
  }
  // 회전 모터 (기어드 NEMA17)
  nema17(48, root, 395, axisY, 0, "-x");
  cyl(19, 34, M.aluDark, "x", 350, axisY, 0, root);            // 유성기어
  box(16, 24, 12, M.black, -300, axisY + 40, 20, root);        // 원점 센서

  const cradle = buildCradle();
  cradle.position.y = axisY;
  cradle.rotation.x = THREE.MathUtils.degToRad(angleDeg);
  root.add(cradle);
  parts.cradle = cradle;

  const headA = buildHeadA();
  const headB = buildHeadB();
  const zDrop = parked ? 0 : DIM.zStroke;                      // 주차: 헤드를 끝까지 올림
  parts.gantryA = buildGantry(-70, headA, -40, 1, 1, zDrop);
  parts.gantryB = buildGantry(110, headB, 70, -1, -1, zDrop);
  root.add(parts.gantryA, parts.gantryB);
  parts.headA = headA; parts.headB = headB;
  parts.tipA = headA.userData.tip; parts.tipB = headB.userData.tip; parts.lens = headA.userData.lens;

  // 제어부 / 측정부 / 전원: 프레임 뒷면 바깥에 세워서 장착 (기판 회전 공간 확보)
  const zb = -D / 2 - 32;
  const ctrl = box(180, 120, 24, M.black, -190, 140, zb, root);
  box(160, 100, 2, M.aluDark, -190, 140, zb - 13, root);
  const meas = box(130, 100, 24, M.printBlue, 20, 130, zb, root);
  const psu = box(120, 70, 50, M.aluDark, 210, 115, zb - 10, root);
  parts.ctrl = ctrl; parts.meas = meas; parts.psu = psu;

  return { root, parts };
}

// 라벨 위치 (부품 기준 월드 좌표 근사)
export const LABELS = [
  { text: "기판 회전 프레임 (자동 뒤집기)", at: [-120, DIM.axisY + 10, 200] },
  { text: "회전 모터 (기어드 스테퍼)", at: [395, DIM.axisY + 40, 0] },
  { text: "현미경 카메라 + 링조명", obj: "lens", off: [-40, 60, 0] },
  { text: "탐침 A", obj: "tipA", off: [0, 22, 0] },
  { text: "탐침 B", obj: "tipB", off: [0, 22, 0] },
  { text: "갠트리 A (X·Y 독립 이동)", at: [-250, 650, -70] },
  { text: "갠트리 B", at: [250, 650, 110] },
  { text: "Y 리니어 레일", at: [-340, 590, 230] },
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
