# IC 7493 4-Bit Counter Breadboard 3D Viewer

Interactive 3D breadboard models and step-by-step wiring guide for **CPE 223 — Experiment 1 (IC 7493 Asynchronous 4-Bit / Mod-N Counters)** on an 830-tie-point MB-102 breadboard.

**Live Viewer:** <https://myngl.github.io/cpe223-7493-breadboard-3d/>

## Included 3D Models (`assets/*.glb`)

Every counter configuration is exported across **two power supplies** and **two clock sources** (20 `.glb` builds total), all switchable live in the viewer:
- **Power:** **MB-102 breadboard power supply module** *(default, both yellow jumpers set to `5V`)* or discrete **`LM7805`** 5V regulator + `0.1 µF` decoupling caps.
- **Clock:** **`NE555` + 3-Pin Rotary Potentiometer** *(default — uses `1 kΩ` `R_A`, `1 kΩ` `R_Bmin`, and your rotary pot for variable clock speed)* or **debounced tall-shaft 6×6mm tactile push-button** (`1 kΩ` pull-up + `0.1 µF (104)` debounce cap + active-LOW red pulse LED — click the 3D button or press `Space`!).
- **Live 3D Component Value Labels:** Floating 3D labels (`330 Ω`, `1 kΩ`, `104`, `103`, `10 µF`, `POT (RB)`, `NE555`, `74LS93`, `QD–QA`) with a built-in resistor color-code key so you can wire without a multimeter.

| Mode | Count Range | Reset State | `R0(1)` Pin 2 (`31e`) | `R0(2)` Pin 3 (`32e`) | MB-102 Model |
| --- | --- | --- | --- | --- | --- |
| **Mod-16 Binary** | `0–15` (`0000`–`1111`) | None | `GND` (`30-`) | `GND` (`33-`) | `assets/exp1-mod16-binary-mb102.glb` |
| **Mod-10 BCD** | `0–9` (`0000`–`1001`) | `1010` (`10`) | `QB` Pin 9 (`35g`) | `QD` Pin 11 (`33g`) | `assets/exp1-mod10-bcd-mb102.glb` |
| **Mod-6** | `0–5` (`0000`–`0101`) | `0110` (`6`) | `QB` Pin 9 (`35g`) | `QC` Pin 8 (`36g`) | `assets/exp1-mod6-mb102.glb` |
| **Mod-8** | `0–7` (`0000`–`0111`) | `1000` (`8`) | Tied to `R0(2)` (`31b→32b`) | `QD` Pin 11 (`33g`) | `assets/exp1-mod8-mb102.glb` |
| **Mod-12** | `0–11` (`0000`–`1011`) | `1100` (`12`) | `QC` Pin 8 (`36g`) | `QD` Pin 11 (`33g`) | `assets/exp1-mod12-mb102.glb` |

## Bill of Materials

- 1× 830-tie-point MB-102 breadboard
- 1× `74LS93` or `74HC93` 4-bit binary counter (DIP-14 — note **Pin 5 = VCC**, **Pin 10 = GND**)
- 1× `NE555` timer IC (DIP-8, configured as ~1.05 Hz astable clock)
- 1× `LM7805` 5V voltage regulator + 9V battery clip *(or MB-102 5V breadboard power module / 4× NiMH AA directly on the `+5V`/`GND` rails)*
- 5× `330 Ω` resistors (4× output LEDs + 1× clock heartbeat LED), 1× `1 kΩ` resistor (`R_A`), 1× `68 kΩ` resistor (`R_B`)
- 1× `10 µF` electrolytic capacitor (555 timing), 4× `0.1 µF (104)` ceramic decoupling capacitors, 1× `0.01 µF (103)` ceramic capacitor (555 Pin 5)
- 4× 5mm green LEDs (`QD, QC, QB, QA`) + 1× 5mm red LED (1 Hz clock heartbeat)
- Male-to-male breadboard jumper wires

## Regenerating the `.glb` Assets

Requires Blender 5.2+:

```bash
blender --background --factory-startup --python scripts/build_breadboard_3d.py
```
