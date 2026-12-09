# IC 7493 Breadboard 3D Viewer

3D breadboard models, wiring steps, and IC pinout notes for the IC 7493 counter lab (CPE 223, Experiment 1).

Live viewer: https://myngl.github.io/cpe223-7493-breadboard-3d/

## What is in the viewer

The viewer lets you switch between five 7493 counter modes on an 830-tie-point MB-102 breadboard. You can toggle the assembly steps from 1 to 6, check component labels on the board, and switch between the NE555 clock and a tactile push-button, or between the MB-102 power module and an LM7805 regulator.

There are also separate tabs in the right panel for the NE555 and 7493 pinouts showing what each pin connects to on the board.

## Counter modes

All five modes use the same base wiring and only move the two reset jumpers on pins 2 and 3 of the 7493.

| Mode | Count | Resets on | R0(1) Pin 2 | R0(2) Pin 3 |
| --- | --- | --- | --- | --- |
| Mod-16 | 0 to 15 | None | GND | GND |
| Mod-10 BCD | 0 to 9 | 1010 (10) | QB (Pin 9) | QD (Pin 11) |
| Mod-6 | 0 to 5 | 0110 (6) | QB (Pin 9) | QC (Pin 8) |
| Mod-8 | 0 to 7 | 1000 (8) | Tied to R0(2) | QD (Pin 11) |
| Mod-12 | 0 to 11 | 1100 (12) | QC (Pin 8) | QD (Pin 11) |

## Parts used

- 830-tie-point MB-102 breadboard
- MB-102 breadboard power supply module (set to 5V) or LM7805 5V regulator
- 74LS93 or 74HC93 4-bit counter (Pin 5 is VCC, Pin 10 is GND)
- NE555 timer IC and rotary potentiometer for the clock, or a 6x6 mm tactile push-button
- Five 330 ohm resistors (orange, orange, brown, gold) for the LEDs
- Two 1 k ohm resistors (brown, black, red, gold) for the 555 timing / pull-up
- One 10 uF electrolytic capacitor
- Ceramic capacitors: 0.1 uF (104) for decoupling and debounce, 0.01 uF (103) for NE555 Pin 5
- Four green LEDs (QD, QC, QB, QA) and one red LED for the clock
- Breadboard jumper wires

## Running offline

Three.js is bundled in `vendor/three`, so the viewer runs without internet access. On Windows, run `Open_3D_Viewer_Offline.bat` to start a local HTTP server and open the page in your browser. Opening `index.html` directly over `file://` will not load the `.glb` files because of browser CORS rules.

## Rebuilding the 3D models

The `.glb` files in `assets/` are generated with Blender 5.2:

```bash
blender --background --factory-startup --python scripts/build_breadboard_3d.py
```
