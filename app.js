import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const MODE_CONFIG = {
  "exp1-mod16-binary": {
    badge: "MOD-16 · 0–15",
    title: "Mod-16 Binary Counter",
    modulus: 16,
    summary:
      "Full 4-bit asynchronous ripple counter (0000 to 1111). Both reset pins R0(1) and R0(2) are tied to GND so the internal reset NAND gate stays inactive.",
    step6: {
      title: "Step 6 · Tie Both Resets LOW (Mod-16)",
      desc: "Ground R0(1) and R0(2) so the 7493 counts cleanly through all 16 binary states (0–15) and naturally rolls over to 0000.",
      wires: [
        { label: "R0(1) Pin 2 → GND", coord: "31b → 30(-)", color: "#1c1f24" },
        { label: "R0(2) Pin 3 → GND", coord: "32b → 33(-)", color: "#1c1f24" },
      ],
    },
  },
  "exp1-mod10-bcd": {
    badge: "MOD-10 · 0–9",
    title: "Mod-10 BCD Decade Counter",
    modulus: 10,
    summary:
      "Decade counter (0000 to 1001). On the 10th pulse (1010 = QD·QB), both R0(1) and R0(2) go HIGH and asynchronously clear the counter back to 0000.",
    step6: {
      title: "Step 6 · Mod-10 Reset Jumpers (Resets on 1010)",
      desc: "Connect R0(1) to QB and R0(2) to QD so binary 10 (QD=1, QB=1) triggers instant reset to 0000.",
      wires: [
        { label: "R0(1) Pin 2 → QB Pin 9", coord: "31c → 35g", color: "#db248f" },
        { label: "R0(2) Pin 3 → QD Pin 11", coord: "32c → 33g", color: "#eaedf0" },
      ],
    },
  },
  "exp1-mod6": {
    badge: "MOD-6 · 0–5",
    title: "Mod-6 Counter",
    modulus: 6,
    summary:
      "Divide-by-6 counter (0000 to 0101). On state 6 (0110 = QC·QB), both reset pins go HIGH and clear the outputs to 0000.",
    step6: {
      title: "Step 6 · Mod-6 Reset Jumpers (Resets on 0110)",
      desc: "Connect R0(1) to QB and R0(2) to QC so binary 6 (QC=1, QB=1) resets the counter to 0000.",
      wires: [
        { label: "R0(1) Pin 2 → QB Pin 9", coord: "31c → 35g", color: "#db248f" },
        { label: "R0(2) Pin 3 → QC Pin 8", coord: "32c → 36g", color: "#eaedf0" },
      ],
    },
  },
  "exp1-mod8": {
    badge: "MOD-8 · 0–7",
    title: "Mod-8 Counter",
    modulus: 8,
    summary:
      "3-bit octal counter (0000 to 0111). Bridging R0(1) and R0(2) together to QD makes binary 8 (1000) immediately clear back to 0000.",
    step6: {
      title: "Step 6 · Mod-8 Reset Jumpers (Resets on 1000)",
      desc: "Tie R0(1) and R0(2) together, then jumper to QD so the first rising edge of QD (state 8) resets to 0000.",
      wires: [
        { label: "R0(1) Pin 2 ↔ R0(2) Pin 3", coord: "31b → 32b", color: "#db248f" },
        { label: "R0(2) Pin 3 → QD Pin 11", coord: "32c → 33g", color: "#eaedf0" },
      ],
    },
  },
  "exp1-mod12": {
    badge: "MOD-12 · 0–11",
    title: "Mod-12 Counter",
    modulus: 12,
    summary:
      "Divide-by-12 counter (0000 to 1011). On state 12 (1100 = QD·QC), both reset inputs go HIGH and clear the outputs to 0000.",
    step6: {
      title: "Step 6 · Mod-12 Reset Jumpers (Resets on 1100)",
      desc: "Connect R0(1) to QC and R0(2) to QD so binary 12 (QD=1, QC=1) resets the counter to 0000.",
      wires: [
        { label: "R0(1) Pin 2 → QC Pin 8", coord: "31c → 36g", color: "#db248f" },
        { label: "R0(2) Pin 3 → QD Pin 11", coord: "32c → 33g", color: "#eaedf0" },
      ],
    },
  },
};

const POWER_STEP1 = {
  mb102: {
    title: "Step 1 · MB-102 Breadboard Power Supply (Both Jumpers = 5V)",
    desc: "Snap the MB-102 power supply module straight onto the left end of the breadboard (cols 2–6). Verify BOTH yellow shunt jumpers are on 5V (not 3.3V) and align + / - with the red / blue rails.",
    wires: [
      { label: "MB-102 Rail Header Pins", coord: "Cols 2–3 & 5–6 (+ / -)", color: "#1c1f24" },
      { label: "Top & Bottom Yellow Jumpers", coord: "Set BOTH to 5V", color: "#eab308" },
      { label: "Input Power (DC Jack or USB)", coord: "7–12V DC barrel / 5V USB", color: "#d61c1c" },
      { label: "White Pushbutton Switch", coord: "Press ON (Green LED lit)", color: "#3ddc84" },
    ],
  },
  lm7805: {
    title: "Step 1 · LM7805 5V Regulator & Rail Bridges",
    desc: "Build regulated +5V with LM7805 + 9V battery clip and bridge the bottom and top power rails at cols 9–10.",
    wires: [
      { label: "LM7805 (IN / GND / OUT)", coord: "3e / 4e / 5e", color: "#2d323b" },
      { label: "0.1 µF (104) C_in & C_out", coord: "3d–4d & 4b–5b", color: "#e09f29" },
      { label: "Regulator GND → Bottom (-)", coord: "4a → 4(-)", color: "#1c1f24" },
      { label: "Regulator +5V → Bottom (+)", coord: "5a → 5(+)", color: "#d61c1c" },
      { label: "Rail Bridges (+5V & GND)", coord: "9(+) & 10(-)", color: "#d61c1c" },
    ],
  },
};

const BASE_STEPS = {
  1: POWER_STEP1.mb102,
  2: {
    title: "Step 2 · NE555 ~1 Hz Astable Clock",
    desc: "DIP-8 straddles the center trench (notch LEFT at col 16). R_A=1kΩ, R_B=68kΩ, C=10µF gives f ≈ 1.05 Hz.",
    wires: [
      { label: "NE555 Pins 1–4 / 8–5", coord: "16e–19e / 16f–19f", color: "#2d323b" },
      { label: "Pin 1 GND · Pin 4 & 8 +5V", coord: "16a(-) · 19a(+), 16j(+)", color: "#d61c1c" },
      { label: "R_A 1 kΩ · R_B 68 kΩ", coord: "17(+)-17i · 17h-21h", color: "#d4b582" },
      { label: "10 µF Timing · 0.01 µF Ctrl", coord: "21i(+)-22i(-) · 19i-20i", color: "#1d4ed8" },
      { label: "TRIG–THRESH Node (Pin 2↔6)", coord: "18g→21g→21d→17c", color: "#eab308" },
      { label: "Clock OUT → 7493 Pin 14 CKA", coord: "18d → 30g", color: "#14b8a6" },
    ],
  },
  3: {
    title: "Step 3 · IC 7493 Counter & Decoupling",
    desc: "DIP-14 straddles cols 30–36 (notch LEFT at col 30). Double-check Pin 5 (+5V) and Pin 10 (GND) before powering on!",
    wires: [
      { label: "74LS93 / 74HC93 DIP-14", coord: "30e–36e / 30f–36f", color: "#2d323b" },
      { label: "Pin 5 VCC → +5V Rail", coord: "34a → 34(+)", color: "#d61c1c" },
      { label: "Pin 10 GND → GND Rail", coord: "34j → 34(-)", color: "#1c1f24" },
      { label: "0.1 µF (104) Decoupling Cap", coord: "35(+) → 35(-)", color: "#e09f29" },
    ],
  },
  4: {
    title: "Step 4 · 4-Bit LED Output Bar (QD → QA)",
    desc: "330 Ω resistors straddle the center trench (g→d). LEDs sit MSB-to-LSB left-to-right (QD=8, QC=4, QB=2, QA=1). Note: 74LS93 is brightest sinking current; 74HC93 drives active-HIGH directly.",
    wires: [
      { label: "QD (8s, Pin 11) → R_QD / LED", coord: "33i → 41i (R: 41g–41d)", color: "#9333ea" },
      { label: "QC (4s, Pin 8) → R_QC / LED", coord: "36h → 46h (R: 46g–46d)", color: "#2563eb" },
      { label: "QB (2s, Pin 9) → R_QB / LED", coord: "35i → 51i (R: 51g–51d)", color: "#eab308" },
      { label: "QA (1s, Pin 12) → R_QA / LED", coord: "32j → 56j (R: 56g–56d)", color: "#16a34a" },
      { label: "4× LED Cathodes → GND", coord: "42a, 47a, 52a, 57a → (-)", color: "#1c1f24" },
    ],
  },
  5: {
    title: "Step 5 · QA → CKB Cascade Jumper",
    desc: "Links the 1-bit flip-flop (QA) to the 3-bit ripple stage (CKB) so the 7493 operates as a unified 4-bit binary counter.",
    wires: [
      { label: "QA Pin 12 → CKB Pin 1", coord: "32g → 30d", color: "#f97316" },
    ],
  },
};

// Camera presets in glTF Y-up meters (breadboard center is x=0, y≈0.01, z=0)
const CAM_PRESETS = {
  iso:     { pos: [0.030, 0.168, 0.218], target: [0.024, 0.010, 0.0] },
  top:     { pos: [0.024, 0.255, 0.018], target: [0.024, 0.010, 0.0] },
  ic7493:  { pos: [0.014, 0.070, 0.076], target: [0.008, 0.014, 0.0] },
  clock:   { pos: [-0.032, 0.072, 0.076], target: [-0.030, 0.014, 0.0] },
  leds:    { pos: [0.054, 0.074, 0.084], target: [0.050, 0.014, 0.006] },
  power:   { pos: [-0.066, 0.068, 0.072], target: [-0.064, 0.016, 0.004] },
};

const viewer = document.querySelector("#viewer");
const loadingState = document.querySelector("#loadingState");
const loadingLabel = document.querySelector("#loadingLabel");
const guidePanel = document.querySelector("#guidePanel");
const toggleGuideBtn = document.querySelector("#toggleGuide");
const modeBadge = document.querySelector("#modeBadge");
const modeTitle = document.querySelector("#modeTitle");
const modeSummary = document.querySelector("#modeSummary");
const downloadGlb = document.querySelector("#downloadGlb");
const stepCounter = document.querySelector("#stepCounter");
const stepTitle = document.querySelector("#stepTitle");
const stepDesc = document.querySelector("#stepDesc");
const wiringList = document.querySelector("#wiringList");
const playToggle = document.querySelector("#playToggle");
const stepPulseBtn = document.querySelector("#stepPulse");
const resetCountBtn = document.querySelector("#resetCount");
const binValEl = document.querySelector("#binVal");
const decValEl = document.querySelector("#decVal");
const uiLeds = {
  QD: document.querySelector("#uiLedD"),
  QC: document.querySelector("#uiLedC"),
  QB: document.querySelector("#uiLedB"),
  QA: document.querySelector("#uiLedA"),
};

const loader = new GLTFLoader();
const modelCache = new Map();

let scene;
let camera;
let renderer;
let controls;
let activeMode = "exp1-mod10-bcd";
let activePower = "mb102";
let activeStep = 6;

function assetKey(modeId = activeMode, power = activePower) {
  return power === "mb102" ? `${modeId}-mb102` : modeId;
}
let currentModel = null;
let ledMeshes = {};
let isPlaying = true;
let countVal = 0;
let clkPhase = false;
let lastTickMs = 0;

// Smooth camera lerp state
let camAnim = null;

init();

function init() {
  scene = new THREE.Scene();

  camera = new THREE.PerspectiveCamera(34, 1, 0.005, 5);
  camera.position.set(...CAM_PRESETS.iso.pos);

  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.08;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  viewer.appendChild(renderer.domElement);

  // Crisp studio PBR reflections via RoomEnvironment
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.65;

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.07;
  controls.minDistance = 0.045;
  controls.maxDistance = 0.45;
  controls.maxPolarAngle = Math.PI * 0.49;
  controls.target.set(...CAM_PRESETS.iso.target);
  controls.addEventListener("start", () => {
    camAnim = null;
  });

  addLights();
  bindUI();
  resize();
  window.addEventListener("resize", resize);

  updateGuideUI();
  loadMode(activeMode);
  renderer.setAnimationLoop(animate);
}

function addLights() {
  scene.add(new THREE.HemisphereLight(0xf2f6ff, 0x1b2230, 0.85));

  const key = new THREE.DirectionalLight(0xffffff, 2.2);
  key.position.set(0.14, 0.28, 0.18);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.camera.near = 0.05;
  key.shadow.camera.far = 0.8;
  key.shadow.camera.left = -0.14;
  key.shadow.camera.right = 0.14;
  key.shadow.camera.top = 0.10;
  key.shadow.camera.bottom = -0.10;
  key.shadow.bias = -0.0005;
  scene.add(key);

  const fill = new THREE.DirectionalLight(0xc7dcff, 0.75);
  fill.position.set(-0.18, 0.16, -0.14);
  scene.add(fill);

  // Subtle shadow-catching bench plane under the breadboard
  const shadowFloor = new THREE.Mesh(
    new THREE.PlaneGeometry(0.6, 0.6),
    new THREE.ShadowMaterial({ opacity: 0.28 }),
  );
  shadowFloor.rotation.x = -Math.PI / 2;
  shadowFloor.position.y = -0.0001;
  shadowFloor.receiveShadow = true;
  scene.add(shadowFloor);
}

function bindUI() {
  for (const btn of document.querySelectorAll(".mode-btn")) {
    btn.addEventListener("click", () => {
      const m = btn.dataset.mode;
      if (m === activeMode) return;
      activeMode = m;
      countVal = 0;
      for (const b of document.querySelectorAll(".mode-btn")) {
        b.classList.toggle("is-active", b === btn);
      }
      updateGuideUI();
      updateLedVisuals();
      loadMode(activeMode, activePower);
    });
  }

  for (const btn of document.querySelectorAll(".pwr-btn")) {
    btn.addEventListener("click", () => {
      const p = btn.dataset.power;
      if (p === activePower) return;
      activePower = p;
      for (const b of document.querySelectorAll(".pwr-btn")) {
        b.classList.toggle("is-active", b === btn);
      }
      updateGuideUI();
      loadMode(activeMode, activePower);
    });
  }

  for (const pill of document.querySelectorAll(".step-pill")) {
    pill.addEventListener("click", () => {
      activeStep = Number(pill.dataset.step);
      for (const p of document.querySelectorAll(".step-pill")) {
        p.classList.toggle("is-active", p === pill);
      }
      applyStepVisibility();
      updateGuideUI();
    });
  }

  for (const btn of document.querySelectorAll(".cam-btn")) {
    btn.addEventListener("click", () => {
      const key = btn.dataset.cam;
      for (const b of document.querySelectorAll(".cam-btn")) {
        b.classList.toggle("is-active", b === btn);
      }
      flyToPreset(key);
    });
  }

  toggleGuideBtn.addEventListener("click", () => {
    const collapsed = guidePanel.classList.toggle("is-collapsed");
    toggleGuideBtn.setAttribute("aria-expanded", String(!collapsed));
  });

  playToggle.addEventListener("click", () => {
    isPlaying = !isPlaying;
    playToggle.textContent = isPlaying ? "Pause" : "Play";
    playToggle.classList.toggle("is-primary", isPlaying);
  });

  stepPulseBtn.addEventListener("click", () => {
    isPlaying = false;
    playToggle.textContent = "Play";
    playToggle.classList.remove("is-primary");
    advanceCount();
  });

  resetCountBtn.addEventListener("click", () => {
    countVal = 0;
    clkPhase = false;
    updateLedVisuals();
  });
}

function loadMode(modeId, power = activePower) {
  const key = assetKey(modeId, power);
  if (currentModel) {
    scene.remove(currentModel);
    currentModel = null;
  }

  if (modelCache.has(key)) {
    attachModel(modelCache.get(key));
    return;
  }

  loadingState.classList.remove("is-hidden", "is-error");
  loadingLabel.textContent = `Loading ${MODE_CONFIG[modeId].badge}…`;

  loader.load(
    `./assets/${key}.glb`,
    (gltf) => {
      const root = gltf.scene;
      root.traverse((obj) => {
        if (!obj.isMesh) return;
        obj.castShadow = true;
        obj.receiveShadow = true;
      });
      modelCache.set(key, root);
      if (key === assetKey()) {
        attachModel(root);
      }
    },
    (evt) => {
      if (!evt.total || key !== assetKey()) return;
      const pct = Math.min(100, Math.round((evt.loaded / evt.total) * 100));
      loadingLabel.textContent = `Loading model ${pct}%`;
    },
    (err) => {
      console.error("Failed to load GLB:", err);
      if (key !== assetKey()) return;
      loadingState.classList.add("is-error");
      loadingLabel.textContent = "Failed to load 3D model";
    },
  );
}

function attachModel(root) {
  currentModel = root;
  scene.add(root);

  // Index individual LED dome meshes for live counter animation
  ledMeshes = {};
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    if (obj.name.includes("LED_CLK_Dome")) ledMeshes.CLK = obj;
    if (obj.name.includes("LED_QD_Dome")) ledMeshes.QD = obj;
    if (obj.name.includes("LED_QC_Dome")) ledMeshes.QC = obj;
    if (obj.name.includes("LED_QB_Dome")) ledMeshes.QB = obj;
    if (obj.name.includes("LED_QA_Dome")) ledMeshes.QA = obj;
  });

  applyStepVisibility();
  updateLedVisuals();
  loadingState.classList.add("is-hidden");
}

function applyStepVisibility() {
  if (!currentModel) return;
  currentModel.traverse((obj) => {
    const match = /^Step(\d+)_/.exec(obj.name);
    if (!match) return;
    const stepNum = Number(match[1]);
    obj.visible = stepNum <= activeStep;
  });
}

function updateGuideUI() {
  const cfg = MODE_CONFIG[activeMode];
  const key = assetKey();
  modeBadge.textContent = cfg.badge;
  modeTitle.textContent = cfg.title;
  modeSummary.textContent = cfg.summary;
  downloadGlb.href = `./assets/${key}.glb`;
  downloadGlb.setAttribute("download", `${key}.glb`);

  stepCounter.textContent = activeStep === 6 ? "All 6 Steps" : `Step ${activeStep} of 6`;
  const stepData =
    activeStep === 6 ? cfg.step6 : activeStep === 1 ? POWER_STEP1[activePower] : BASE_STEPS[activeStep];
  stepTitle.textContent = stepData.title;
  stepDesc.textContent = stepData.desc;

  wiringList.replaceChildren();
  for (const w of stepData.wires) {
    const li = document.createElement("li");
    li.innerHTML =
      `<span class="wire-tag"><span class="swatch" style="background:${w.color}"></span>${w.label}</span>` +
      `<span class="hole-coord">${w.coord}</span>`;
    wiringList.appendChild(li);
  }
}

function advanceCount() {
  const mod = MODE_CONFIG[activeMode].modulus;
  countVal = (countVal + 1) % mod;
  clkPhase = !clkPhase;
  updateLedVisuals();
}

function setLedMeshState(mesh, isOn, onColorHex, offColorHex) {
  if (!mesh || !mesh.material) return;
  const mat = mesh.material;
  mat.color.setHex(isOn ? onColorHex : offColorHex);
  mat.emissive.setHex(onColorHex);
  mat.emissiveIntensity = isOn ? 2.6 : 0.04;
}

function updateLedVisuals() {
  const bits = {
    QD: Boolean(countVal & 8),
    QC: Boolean(countVal & 4),
    QB: Boolean(countVal & 2),
    QA: Boolean(countVal & 1),
  };

  for (const k of ["QD", "QC", "QB", "QA"]) {
    uiLeds[k].classList.toggle("is-on", bits[k]);
    setLedMeshState(ledMeshes[k], bits[k], 0x22ff66, 0x104a20);
  }
  setLedMeshState(ledMeshes.CLK, clkPhase, 0xff2b2b, 0x4f0e0e);

  binValEl.textContent = countVal.toString(2).padStart(4, "0");
  decValEl.textContent = String(countVal);
}

function flyToPreset(key) {
  const preset = CAM_PRESETS[key];
  if (!preset) return;
  camAnim = {
    startPos: camera.position.clone(),
    endPos: new THREE.Vector3(...preset.pos),
    startTarget: controls.target.clone(),
    endTarget: new THREE.Vector3(...preset.target),
    t: 0,
  };
}

function resize() {
  const w = viewer.clientWidth || window.innerWidth;
  const h = viewer.clientHeight || window.innerHeight;
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h, false);
}

function animate(nowMs) {
  // 1 Hz counter heartbeat (~500 ms half-period clock LED blink, increment on rising edge)
  if (isPlaying && nowMs - lastTickMs >= 500) {
    lastTickMs = nowMs;
    clkPhase = !clkPhase;
    if (clkPhase) {
      const mod = MODE_CONFIG[activeMode].modulus;
      countVal = (countVal + 1) % mod;
    }
    updateLedVisuals();
  }

  if (camAnim) {
    camAnim.t = Math.min(1, camAnim.t + 0.06);
    const e = 1 - Math.pow(1 - camAnim.t, 3);
    camera.position.lerpVectors(camAnim.startPos, camAnim.endPos, e);
    controls.target.lerpVectors(camAnim.startTarget, camAnim.endTarget, e);
    if (camAnim.t >= 1) camAnim = null;
  }

  controls.update();
  renderer.render(scene, camera);
}
