import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { CSS2DRenderer, CSS2DObject } from "three/addons/renderers/CSS2DRenderer.js";

const MODE_CONFIG = {
  "exp1-mod16-binary": {
    shortLabel: "Mod-16",
    title: "Mod-16 Binary Counter",
    modulus: 16,
    summary:
      "Full 4-bit asynchronous ripple counter (0 to 15). Both reset pins R0(1) and R0(2) are tied to GND so the internal reset gate stays inactive.",
    step6: {
      title: "Step 6: Tie both resets LOW (Mod-16)",
      desc: "Ground R0(1) and R0(2) so the 7493 counts through all 16 binary states (0 to 15) and naturally rolls over to 0000.",
      wires: [
        { label: "R0(1) Pin 2 to GND", coord: "31b to 30(-)", color: "#1c1f24" },
        { label: "R0(2) Pin 3 to GND", coord: "32b to 33(-)", color: "#1c1f24" },
      ],
    },
  },
  "exp1-mod10-bcd": {
    shortLabel: "Mod-10 BCD",
    title: "Mod-10 BCD Decade Counter",
    modulus: 10,
    summary:
      "Decade counter (0 to 9). On the 10th pulse (1010, QD and QB HIGH), both R0(1) and R0(2) trigger and clear the counter back to 0000.",
    step6: {
      title: "Step 6: Mod-10 reset jumpers (resets on 1010)",
      desc: "Connect R0(1) to QB and R0(2) to QD so binary 10 (QD=1, QB=1) triggers an instant reset to 0000.",
      wires: [
        { label: "R0(1) Pin 2 to QB Pin 9", coord: "31c to 35g", color: "#db248f" },
        { label: "R0(2) Pin 3 to QD Pin 11", coord: "32c to 33g", color: "#eaedf0" },
      ],
    },
  },
  "exp1-mod6": {
    shortLabel: "Mod-6",
    title: "Mod-6 Counter",
    modulus: 6,
    summary:
      "Divide-by-6 counter (0 to 5). On state 6 (0110, QC and QB HIGH), both reset pins go HIGH and clear the outputs to 0000.",
    step6: {
      title: "Step 6: Mod-6 reset jumpers (resets on 0110)",
      desc: "Connect R0(1) to QB and R0(2) to QC so binary 6 (QC=1, QB=1) resets the counter to 0000.",
      wires: [
        { label: "R0(1) Pin 2 to QB Pin 9", coord: "31c to 35g", color: "#db248f" },
        { label: "R0(2) Pin 3 to QC Pin 8", coord: "32c to 36g", color: "#eaedf0" },
      ],
    },
  },
  "exp1-mod8": {
    shortLabel: "Mod-8",
    title: "Mod-8 Counter",
    modulus: 8,
    summary:
      "3-bit octal counter (0 to 7). Bridging R0(1) and R0(2) together to QD makes binary 8 (1000) immediately clear back to 0000.",
    step6: {
      title: "Step 6: Mod-8 reset jumpers (resets on 1000)",
      desc: "Tie R0(1) and R0(2) together, then jumper to QD so the first rising edge of QD (state 8) resets to 0000.",
      wires: [
        { label: "R0(1) Pin 2 to R0(2) Pin 3", coord: "31b to 32b", color: "#db248f" },
        { label: "R0(2) Pin 3 to QD Pin 11", coord: "32c to 33g", color: "#eaedf0" },
      ],
    },
  },
  "exp1-mod12": {
    shortLabel: "Mod-12",
    title: "Mod-12 Counter",
    modulus: 12,
    summary:
      "Divide-by-12 counter (0 to 11). On state 12 (1100, QD and QC HIGH), both reset inputs go HIGH and clear the outputs to 0000.",
    step6: {
      title: "Step 6: Mod-12 reset jumpers (resets on 1100)",
      desc: "Connect R0(1) to QC and R0(2) to QD so binary 12 (QD=1, QC=1) resets the counter to 0000.",
      wires: [
        { label: "R0(1) Pin 2 to QC Pin 8", coord: "31c to 36g", color: "#db248f" },
        { label: "R0(2) Pin 3 to QD Pin 11", coord: "32c to 33g", color: "#eaedf0" },
      ],
    },
  },
};

const POWER_STEP1 = {
  mb102: {
    title: "Step 1: MB-102 power supply (both jumpers on 5V)",
    desc: "Snap the MB-102 module onto the left end of the breadboard (cols 2 to 6). Confirm both yellow jumpers are on 5V and align + and - with the red and blue rails.",
    wires: [
      { label: "MB-102 rail header pins", coord: "Cols 2-3, 5-6 (+ / -)", color: "#1c1f24" },
      { label: "Top and bottom yellow jumpers", coord: "Set both to 5V", color: "#eab308" },
      { label: "Input supply (DC jack or USB)", coord: "7-12V DC or 5V USB", color: "#d61c1c" },
      { label: "White power switch", coord: "Press ON (green LED)", color: "#16a34a" },
    ],
  },
  lm7805: {
    title: "Step 1: LM7805 5V regulator and rail bridges",
    desc: "Build regulated +5V with an LM7805 and 9V battery clip, then bridge the bottom and top power rails at cols 9 and 10.",
    wires: [
      { label: "LM7805 (IN / GND / OUT)", coord: "3e / 4e / 5e", color: "#2d323b" },
      { label: "0.1 uF (104) C_in and C_out", coord: "3d-4d, 4b-5b", color: "#e09f29" },
      { label: "Regulator GND to bottom (-)", coord: "4a to 4(-)", color: "#1c1f24" },
      { label: "Regulator +5V to bottom (+)", coord: "5a to 5(+)", color: "#d61c1c" },
      { label: "Rail bridges (+5V and GND)", coord: "9(+) and 10(-)", color: "#d61c1c" },
    ],
  },
};

const CLOCK_STEP2 = {
  555: {
    title: "Step 2: NE555 astable clock with rotary pot",
    desc: "Uses two 1 k ohm resistors (Brn-Blk-Red), one 330 ohm LED resistor (Orn-Orn-Brn), 103 and 104 ceramic caps, 10 uF timing cap, and the sideways rotary pot. Adjust Rate below to test speed.",
    wires: [
      { label: "NE555 DIP-8 (notch left)", coord: "16e-19e / 16f-19f", color: "#2d323b" },
      { label: "RA 1 k ohm, RBmin 1 k ohm", coord: "17(+)-17i, 17h-21h", color: "#dc2626" },
      { label: "Rotary pot (Pin 1 / Wiper / 3)", coord: "24j / 26j / 28j", color: "#737373" },
      { label: "RBmin to Pot1, Wiper to Node", coord: "21g-24h, 26h-22j", color: "#f97316" },
      { label: "10 uF timing, 103 (0.01 uF) Pin 5", coord: "22i(+)-23i(-), 19i-20i", color: "#eab308" },
      { label: "Red CLK LED + 330 ohm, OUT to CKA", coord: "18b-22b, 18d to 30g", color: "#14b8a6" },
    ],
  },
  button: {
    title: "Step 2: Debounced tactile push-button clock",
    desc: "Tall 6x6 mm tactile switch straddles the trench (cols 18 and 20). 1 k ohm pulls CKA HIGH; pressing pulls CKA LOW (falling edge increments 7493). Click the 3D button or press Space.",
    wires: [
      { label: "6x6 mm tactile switch", coord: "18e, 18f / 20e, 20f", color: "#2d323b" },
      { label: "Pull-up 1 k ohm (Brn-Blk-Red)", coord: "18(+) to 18i", color: "#dc2626" },
      { label: "104 (0.1 uF) debounce cap", coord: "18h to 20h", color: "#eab308" },
      { label: "Switch side B to GND", coord: "20a to 20(-)", color: "#1c1f24" },
      { label: "Red pulse LED + 330 ohm", coord: "23(+)-23c, 22c-18b", color: "#f97316" },
      { label: "Switch node to 7493 Pin 14 CKA", coord: "18g to 30g", color: "#14b8a6" },
    ],
  },
};

const LABEL_RULES = [
  { match: "R_QD_330",         text: "330 ohm",      cls: "is-res", dy: 0.0115 },
  { match: "R_QC_330",         text: "330 ohm",      cls: "is-res", dy: 0.0115 },
  { match: "R_QB_330",         text: "330 ohm",      cls: "is-res", dy: 0.0115 },
  { match: "R_QA_330",         text: "330 ohm",      cls: "is-res", dy: 0.0115 },
  { match: "R_LED_330",        text: "330 ohm",      cls: "is-res", dy: 0.0038 },
  { match: "R_A_1k",           text: "1k RA",        cls: "is-res", dy: 0.0110 },
  { match: "R_Bmin_1k",        text: "1k RBmin",     cls: "is-res", dy: 0.0055 },
  { match: "R_Pullup_1k",      text: "1k pull-up",   cls: "is-res", dy: 0.0055 },
  { match: "Cap_Ctrl_103",     text: "103 (0.01uF)", cls: "is-cap", dy: 0.0085 },
  { match: "Cap_Decouple_104", text: "104 (0.1uF)",  cls: "is-cap", dy: 0.0065 },
  { match: "Cap_Debounce_0u1", text: "104 (0.1uF)",  cls: "is-cap", dy: 0.0065 },
  { match: "Cap_Decouple_0u1", text: "104 (0.1uF)",  cls: "is-cap", dy: 0.0065 },
  { match: "Cap_Timing_10uF",  text: "10 uF",        cls: "is-cap", dy: 0.0050 },
  { match: "Pot_Shaft",        text: "POT (RB)",     cls: "is-pot", dy: 0.0055 },
  { match: "PushBtn_Plunger",  text: "CLK BTN",      cls: "is-pot", dy: 0.0050 },
  { match: "IC_NE555",         text: "NE555",        cls: "is-ic",  dy: 0.0045 },
  { match: "IC7493_Chip",      text: "74LS93",       cls: "is-ic",  dy: 0.0065 },
  { match: "LED_QD_Dome",      text: "QD (8)",       cls: "is-led", dy: 0.0020 },
  { match: "LED_QC_Dome",      text: "QC (4)",       cls: "is-led", dy: 0.0020 },
  { match: "LED_QB_Dome",      text: "QB (2)",       cls: "is-led", dy: 0.0020 },
  { match: "LED_QA_Dome",      text: "QA (1)",       cls: "is-led", dy: 0.0020 },
];

const BASE_STEPS = {
  1: POWER_STEP1.mb102,
  2: CLOCK_STEP2["555"],
  3: {
    title: "Step 3: IC 7493 counter and decoupling",
    desc: "DIP-14 straddles cols 30 to 36 with notch on the left at col 30. Verify Pin 5 (+5V) and Pin 10 (GND) before applying power.",
    wires: [
      { label: "74LS93 / 74HC93 DIP-14", coord: "30e-36e / 30f-36f", color: "#2d323b" },
      { label: "Pin 5 VCC to +5V rail", coord: "34a to 34(+)", color: "#d61c1c" },
      { label: "Pin 10 GND to GND rail", coord: "34j to 34(-)", color: "#1c1f24" },
      { label: "0.1 uF (104) decoupling cap", coord: "35(+) to 35(-)", color: "#e09f29" },
    ],
  },
  4: {
    title: "Step 4: 4-bit LED output bar (QD to QA)",
    desc: "330 ohm resistors straddle the center trench (g to d). LEDs read MSB to LSB left to right (QD=8, QC=4, QB=2, QA=1).",
    wires: [
      { label: "QD (8, Pin 11) to LED", coord: "33i-41i (R 41g-41d)", color: "#9333ea" },
      { label: "QC (4, Pin 8) to LED", coord: "36h-46h (R 46g-46d)", color: "#2563eb" },
      { label: "QB (2, Pin 9) to LED", coord: "35i-51i (R 51g-51d)", color: "#eab308" },
      { label: "QA (1, Pin 12) to LED", coord: "32j-56j (R 56g-56d)", color: "#16a34a" },
      { label: "4 LED cathodes to GND", coord: "42a, 47a, 52a, 57a to (-)", color: "#1c1f24" },
    ],
  },
  5: {
    title: "Step 5: QA to CKB cascade jumper",
    desc: "Connects the 1-bit flip-flop (QA) to the 3-bit ripple stage (CKB) so the 7493 counts as one 4-bit binary counter.",
    wires: [
      { label: "QA Pin 12 to CKB Pin 1", coord: "32g to 30d", color: "#f97316" },
    ],
  },
};

const CAM_PRESETS = {
  iso:    { pos: [-0.008, 0.172, 0.228], target: [-0.008, 0.010, 0.0] },
  top:    { pos: [-0.008, 0.255, 0.016], target: [-0.008, 0.010, 0.0] },
  ic7493: { pos: [0.014, 0.070, 0.076], target: [0.008, 0.014, 0.0] },
  clock:  { pos: [-0.032, 0.072, 0.076], target: [-0.030, 0.014, 0.0] },
  leds:   { pos: [0.054, 0.074, 0.084], target: [0.050, 0.014, 0.006] },
  power:  { pos: [-0.066, 0.068, 0.072], target: [-0.064, 0.016, 0.004] },
};

const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

const workspace = document.querySelector("#workspace");
const viewer = document.querySelector("#viewer");
const loadingState = document.querySelector("#loadingState");
const loadingLabel = document.querySelector("#loadingLabel");
const guidePanel = document.querySelector("#guidePanel");
const ne555Notice = document.querySelector("#ne555Notice");
const toggleGuideBtn = document.querySelector("#toggleGuide");
const toggleLabelsBtn = document.querySelector("#toggleLabels");
const potCtrl = document.querySelector("#potCtrl");
const potSlider = document.querySelector("#potSlider");
const potHzEl = document.querySelector("#potHz");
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
let labelRenderer;
let labelGroup;
let controls;
let showLabels = window.innerWidth > 820;
let activeMode = "exp1-mod10-bcd";
let activePower = "mb102";
let activeClock = "555";
let activeStep = 6;
let clockHz = 1.2;

function assetKey(modeId = activeMode, power = activePower, clock = activeClock) {
  const pSuf = power === "mb102" ? "-mb102" : "";
  const cSuf = clock === "button" ? "-btn" : "";
  return `${modeId}${pSuf}${cSuf}`;
}

let currentModel = null;
let ledMeshes = {};
let btnPlunger = null;
let potShaft = null;
let btnRestY = 0;
let btnPressUntil = 0;
let isPlaying = true;
let countVal = 0;
let clkPhase = false;
let lastTickMs = 0;

const raycaster = new THREE.Raycaster();
const pointerNdc = new THREE.Vector2();
let pointerDownPos = null;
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
  renderer.toneMappingExposure = 1.04;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.domElement.setAttribute("role", "img");
  renderer.domElement.setAttribute(
    "aria-label",
    "Interactive 3D IC 7493 breadboard model. Drag to orbit, right-drag to pan, scroll to zoom.",
  );
  viewer.appendChild(renderer.domElement);

  labelRenderer = new CSS2DRenderer();
  labelRenderer.domElement.className = "label-layer";
  viewer.appendChild(labelRenderer.domElement);

  labelGroup = new THREE.Group();
  scene.add(labelGroup);

  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.58;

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
  toggleLabelsBtn.classList.toggle("is-active", showLabels);
  toggleLabelsBtn.setAttribute("aria-pressed", String(showLabels));
  resize();

  const ro = new ResizeObserver(resize);
  ro.observe(viewer);
  window.addEventListener("resize", resize);

  updateGuideUI();
  loadMode(activeMode);
  renderer.setAnimationLoop(animate);
}

function addLights() {
  scene.add(new THREE.HemisphereLight(0xffffff, 0xd4d4d0, 0.9));

  const key = new THREE.DirectionalLight(0xffffff, 2.0);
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

  const fill = new THREE.DirectionalLight(0xf5f5f4, 0.65);
  fill.position.set(-0.18, 0.16, -0.14);
  scene.add(fill);

  const shadowFloor = new THREE.Mesh(
    new THREE.PlaneGeometry(0.6, 0.6),
    new THREE.ShadowMaterial({ opacity: 0.16 }),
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
      loadMode(activeMode, activePower, activeClock);
    });
  }

  for (const btn of document.querySelectorAll(".clk-btn")) {
    btn.addEventListener("click", () => {
      const c = btn.dataset.clock;
      if (c === activeClock) return;
      activeClock = c;
      for (const b of document.querySelectorAll(".clk-btn")) {
        b.classList.toggle("is-active", b === btn);
      }
      if (activeClock === "button") {
        isPlaying = false;
        clkPhase = false;
        playToggle.textContent = "Auto";
        playToggle.classList.remove("is-primary");
        stepPulseBtn.textContent = "Press (+1)";
        stepPulseBtn.classList.add("is-primary");
      } else {
        isPlaying = true;
        playToggle.textContent = "Pause";
        playToggle.classList.add("is-primary");
        stepPulseBtn.textContent = "+1";
        stepPulseBtn.classList.remove("is-primary");
      }
      updateGuideUI();
      updateLedVisuals();
      loadMode(activeMode, activePower, activeClock);
    });
  }

  renderer.domElement.addEventListener("pointerdown", (e) => {
    pointerDownPos = { x: e.clientX, y: e.clientY };
  });
  renderer.domElement.addEventListener("pointerup", (e) => {
    if (!pointerDownPos || !btnPlunger || activeClock !== "button") return;
    const dx = e.clientX - pointerDownPos.x;
    const dy = e.clientY - pointerDownPos.y;
    if (dx * dx + dy * dy > 36) return;
    const rect = renderer.domElement.getBoundingClientRect();
    pointerNdc.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointerNdc.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointerNdc, camera);
    const hits = raycaster.intersectObject(btnPlunger, true);
    if (hits.length > 0) {
      triggerButtonPress();
    }
  });

  window.addEventListener("keydown", (e) => {
    if (e.code === "Space" && activeClock === "button" && !e.repeat) {
      e.preventDefault();
      triggerButtonPress();
    }
  });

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

  for (const tab of document.querySelectorAll(".drawer-tab")) {
    tab.addEventListener("click", () => {
      switchDrawerTab(tab.dataset.tab, true);
    });
  }

  const hashTab = window.location.hash.replace(/^#/, "");
  if (hashTab === "ne555" || hashTab === "ic7493") {
    switchDrawerTab(hashTab, false);
  }

  for (const btn of document.querySelectorAll(".cam-btn")) {
    btn.addEventListener("click", () => {
      selectCamPreset(btn.dataset.cam);
    });
  }

  toggleGuideBtn.addEventListener("click", () => {
    const collapsed = guidePanel.classList.toggle("is-collapsed");
    workspace.classList.toggle("is-guide-hidden", collapsed);
    toggleGuideBtn.classList.toggle("is-active", !collapsed);
    toggleGuideBtn.setAttribute("aria-expanded", String(!collapsed));
    resize();
  });

  toggleLabelsBtn.addEventListener("click", () => {
    showLabels = !showLabels;
    toggleLabelsBtn.classList.toggle("is-active", showLabels);
    toggleLabelsBtn.setAttribute("aria-pressed", String(showLabels));
    applyStepVisibility();
  });

  potSlider.addEventListener("input", () => {
    clockHz = Number(potSlider.value);
    potHzEl.textContent = `${clockHz.toFixed(1)} Hz`;
    updatePotShaftRotation();
  });

  playToggle.addEventListener("click", () => {
    isPlaying = !isPlaying;
    playToggle.textContent = isPlaying ? "Pause" : activeClock === "button" ? "Auto" : "Play";
    playToggle.classList.toggle("is-primary", isPlaying);
  });

  stepPulseBtn.addEventListener("click", () => {
    isPlaying = false;
    playToggle.textContent = activeClock === "button" ? "Auto" : "Play";
    playToggle.classList.remove("is-primary");
    if (activeClock === "button") {
      triggerButtonPress();
    } else {
      advanceCount();
    }
  });

  resetCountBtn.addEventListener("click", () => {
    countVal = 0;
    clkPhase = false;
    updateLedVisuals();
  });
}

function loadMode(modeId, power = activePower, clock = activeClock) {
  const key = assetKey(modeId, power, clock);
  if (currentModel) {
    scene.remove(currentModel);
    currentModel = null;
  }

  if (modelCache.has(key)) {
    attachModel(modelCache.get(key));
    return;
  }

  loadingState.classList.remove("is-hidden", "is-error");
  loadingLabel.textContent = `Loading ${MODE_CONFIG[modeId].shortLabel}`;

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
      loadingLabel.textContent = `Loading ${pct}%`;
    },
    (err) => {
      console.error("Failed to load GLB:", err);
      if (key !== assetKey()) return;
      loadingState.classList.add("is-error");
      loadingLabel.textContent = "Could not load 3D model. Run Open_3D_Viewer_Offline.bat for local access.";
    },
  );
}

function attachModel(root) {
  currentModel = root;
  scene.add(root);

  ledMeshes = {};
  btnPlunger = null;
  potShaft = null;
  root.traverse((obj) => {
    if (obj.name === "Step2_Clock_Pot_Shaft") {
      potShaft = obj;
    }
    if (!obj.isMesh) return;
    if (obj.name.includes("LED_CLK_Dome")) ledMeshes.CLK = obj;
    if (obj.name.includes("LED_QD_Dome")) ledMeshes.QD = obj;
    if (obj.name.includes("LED_QC_Dome")) ledMeshes.QC = obj;
    if (obj.name.includes("LED_QB_Dome")) ledMeshes.QB = obj;
    if (obj.name.includes("LED_QA_Dome")) ledMeshes.QA = obj;
    if (obj.name.includes("PushBtn_Plunger")) {
      btnPlunger = obj;
      btnRestY = obj.position.y;
    }
    if (!potShaft && obj.name.includes("Pot_Shaft")) {
      potShaft = obj.parent && obj.parent.name.includes("Pot_Shaft") ? obj.parent : obj;
    }
  });

  rebuildLabels(root);
  updatePotShaftRotation();
  potCtrl.classList.toggle("is-hidden", activeClock !== "555");
  applyStepVisibility();
  updateLedVisuals();
  loadingState.classList.add("is-hidden");
}

function rebuildLabels(root) {
  while (labelGroup.children.length > 0) {
    labelGroup.remove(labelGroup.children[0]);
  }
  root.updateMatrixWorld(true);

  const grouped = new Map();
  const tmpBox = new THREE.Box3();
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const rule = LABEL_RULES.find((r) => obj.name.includes(r.match));
    if (!rule) return;
    const baseName =
      obj.parent && obj.parent.name && obj.parent.name.includes(rule.match)
        ? obj.parent.name
        : obj.name.replace(/_\d+$/, "");
    const stepMatch = /^Step(\d+)_/.exec(baseName);
    const stepNum = stepMatch ? Number(stepMatch[1]) : 0;

    tmpBox.setFromObject(obj);
    if (!grouped.has(baseName)) {
      grouped.set(baseName, { rule, stepNum, box: tmpBox.clone() });
    } else {
      grouped.get(baseName).box.union(tmpBox);
    }
  });

  const center = new THREE.Vector3();
  for (const { rule, stepNum, box } of grouped.values()) {
    box.getCenter(center);

    const el = document.createElement("div");
    el.className = `comp-tag ${rule.cls}`;
    el.textContent = rule.text;

    const tag = new CSS2DObject(el);
    tag.position.set(center.x, box.max.y + rule.dy, center.z);
    tag.userData.stepNum = stepNum;
    labelGroup.add(tag);
  }
}

function updatePotShaftRotation() {
  if (!potShaft) return;
  const frac = (clockHz - 0.5) / 4.5;
  potShaft.rotation.z = -(frac - 0.5) * Math.PI * 1.4;
}

function applyStepVisibility() {
  if (!currentModel) return;
  currentModel.traverse((obj) => {
    const match = /^Step(\d+)_/.exec(obj.name);
    if (!match) return;
    const stepNum = Number(match[1]);
    obj.visible = stepNum <= activeStep;
  });
  for (const tag of labelGroup.children) {
    const stepNum = tag.userData.stepNum ?? 0;
    tag.visible = showLabels && stepNum <= activeStep;
  }
}

function updateGuideUI() {
  const cfg = MODE_CONFIG[activeMode];
  const key = assetKey();
  modeTitle.textContent = cfg.title;
  modeSummary.textContent = cfg.summary;
  downloadGlb.href = `./assets/${key}.glb`;
  downloadGlb.setAttribute("download", `${key}.glb`);

  if (ne555Notice) {
    ne555Notice.classList.toggle("is-hidden", activeClock === "555");
  }

  stepCounter.textContent = activeStep === 6 ? "All 6 steps" : `Step ${activeStep} of 6`;
  const stepData =
    activeStep === 6
      ? cfg.step6
      : activeStep === 1
        ? POWER_STEP1[activePower]
        : activeStep === 2
          ? CLOCK_STEP2[activeClock]
          : BASE_STEPS[activeStep];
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

function triggerButtonPress() {
  const mod = MODE_CONFIG[activeMode].modulus;
  countVal = (countVal + 1) % mod;
  clkPhase = true;
  btnPressUntil = performance.now() + 190;
  updateLedVisuals();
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

function switchDrawerTab(target, animateCam = true) {
  for (const t of document.querySelectorAll(".drawer-tab")) {
    const active = t.dataset.tab === target;
    t.classList.toggle("is-active", active);
    t.setAttribute("aria-selected", String(active));
  }
  for (const pane of document.querySelectorAll(".tab-pane")) {
    pane.classList.toggle("is-hidden", pane.dataset.pane !== target);
  }
  guidePanel.scrollTop = 0;

  if (target === "ne555") {
    selectCamPreset("clock", animateCam);
  } else if (target === "ic7493") {
    selectCamPreset("ic7493", animateCam);
  }
}

function selectCamPreset(key, animateCam = true) {
  for (const b of document.querySelectorAll(".cam-btn")) {
    b.classList.toggle("is-active", b.dataset.cam === key);
  }
  if (!animateCam) {
    const preset = CAM_PRESETS[key];
    if (preset) {
      camera.position.set(...preset.pos);
      controls.target.set(...preset.target);
      camAnim = null;
    }
    return;
  }
  flyToPreset(key);
}

function flyToPreset(key) {
  const preset = CAM_PRESETS[key];
  if (!preset) return;
  if (prefersReducedMotion.matches) {
    camera.position.set(...preset.pos);
    controls.target.set(...preset.target);
    camAnim = null;
    return;
  }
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
  labelRenderer.setSize(w, h);
}

function animate(nowMs) {
  if (activeClock === "button") {
    const pressed = nowMs < btnPressUntil;
    if (btnPlunger) {
      const targetY = pressed ? btnRestY - 0.0007 : btnRestY;
      btnPlunger.position.y += (targetY - btnPlunger.position.y) * 0.35;
    }
    if (clkPhase !== pressed) {
      clkPhase = pressed;
      updateLedVisuals();
    }
  }

  const halfPeriodMs = activeClock === "button" ? 500 : Math.max(80, Math.round(500 / clockHz));
  if (isPlaying && nowMs - lastTickMs >= halfPeriodMs) {
    lastTickMs = nowMs;
    if (activeClock === "button") {
      triggerButtonPress();
    } else {
      clkPhase = !clkPhase;
      if (clkPhase) {
        const mod = MODE_CONFIG[activeMode].modulus;
        countVal = (countVal + 1) % mod;
      }
      updateLedVisuals();
    }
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
  labelRenderer.render(scene, camera);
}
