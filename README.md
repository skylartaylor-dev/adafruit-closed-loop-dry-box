# Closed-Loop Dry Cabinet

A microcontroller-driven filament drying cabinet that automatically regulates
internal temperature and humidity for storing 3D-printing filament. The system
reads a temperature/humidity sensor, switches a PTC heating element through a
MOSFET module, and displays live status on an OLED. Three front-panel buttons
provide manual control, and a continuously running fan circulates the interior
air for even mixing.

> Prepared by Skylar Taylor. Networked/Wi-Fi monitoring and a computer GUI are
> planned as a future phase and are **not** yet implemented in this codebase.

## Features

- Closed-loop temperature control via a PTC ceramic heater 
- Live temperature and humidity readout from an SHT45 sensor 
- On-screen status display (temperature, humidity, set point, mode, heater state) 
- Three momentary buttons: adjust set point up/down and toggle manual override 
- On-screen heater status indicator in place of a physical LED 

## Hardware

| Component | Part | Notes |
|-----------|------|-------|
| Microcontroller | Adafruit QT Py ESP32-S3 (PID 5426) | 8 MB Flash / No PSRAM  |
| Sensor | Adafruit SHT45 (PID 6174) | Temp/humidity over I²C (STEMMA QT port)  |
| Display | Monochrome 2.42" 128x64 OLED Kit (PID 2719) | SSD1305/1309-class controller  |
| Heater | 12V 100W PTC Ceramic Air Heater (PID B0FF1QY6H7) | Switched via MOSFET  |
| Heater switch | Dual High-Power MOSFET Trigger Module | 15A / 400W rating |
| Power supply | 12V 150W LED driver (AC 110V → 12V 8.5A) | Powers heater, fan, electronics |
| Fan | GDSTIME 80mm × 25mm 12V | Continuous air circulation |
| Buttons | DS-402 momentary pushbutton switches | Active-low with internal pull-ups |
| Power converter | Adafruit DC Power BFF (PID 5882) | Regulates 12V → 5V for the QT Py |
| Connectors/wire | WAGO 221 lever nuts, 16AWG & 20AWG wire, inline fuses | Power distribution and protection |

### Pin assignments

| Pin | Function |
|-----|----------|
| A0 | MOSFET signal (heater control output) |
| A1 | Button: TOGGLE (manual override) |
| A2 | Button: UP (raise set point) |
| A3 | Button: DOWN (lower set point) |
| SDA / SCL | OLED display (wired directly to the SDA/SCL pins, with 10 kΩ resistors in the data lines) |
| STEMMA QT port | SHT45 sensor |

> **I²C bus note:** The OLED is wired directly to the QT Py's SDA and SCL pins,
> while the SHT45 connects via the STEMMA QT port. Both devices share the same
> I²C bus electrically — the STEMMA QT connector and the SDA/SCL pins are the
> same bus. In the code, the display is initialized with `board.I2C()` and the
> sensor with `board.STEMMA_I2C()`.

> **Note on the OLED reset line:** All four IO pins (A0–A3) are consumed by the
> MOSFET signal and the three buttons, so the display reset is handled in
> hardware and the driver is initialized with `reset=None`. Do not add a
> software reset pin.

## Wiring Diagram

The full circuit is documented in Cirkit Designer. GitHub READMEs do not render
embedded iframes, so use the link below to view the interactive diagram:

**[View the interactive wiring diagram in Cirkit Designer](https://app.cirkitdesigner.com/project/2cec1dbf-e742-4629-8327-d7fb99662e32?view=interactive_preview)**

<!--
If hosting these docs somewhere that supports embedded iframes (e.g., a docs
site or GitHub Pages), the interactive preview can be embedded with:

<div style="position: relative; width: 100%; padding-top: calc(max(56.25%, 400px));">
  <iframe src="https://app.cirkitdesigner.com/project/2cec1dbf-e742-4629-8327-d7fb99662e32?view=interactive_preview" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; border: none;"></iframe>
</div>
<p style="margin-top: 5px;">Edit this project interactively in <a href="https://app.cirkitdesigner.com/project/2cec1dbf-e742-4629-8327-d7fb99662e32" target="_blank">Cirkit Designer</a>.</p>
-->

## Software Overview

The firmware is written in CircuitPython and split into two files to keep the
control flow readable and the hardware details reusable:

- **`code.py`** — program entry point. Defines operating constants, initializes
  the peripherals, and runs the main control loop.
- **`functions.py`** — helper module with one class per piece of hardware, so
  hardware details stay out of the main loop.

### Helper classes (`functions.py`)

- **`ButtonController`** — Configures each button as an active-low input using
  internal pull-ups; returns the name of the first pressed button, or `None`.
- **`SHT4xSensor`** — Connects to the SHT45 over I²C and returns a
  temperature/humidity pair.
- **`HeaterController`** — Drives the heater pin through the MOSFET, holds the
  set point (clamped to 0–100 °C), and manages the toggle/override state.
- **`DisplayController`** — Initializes the OLED (SSD1305/1309-compatible driver)
  and lays out the status interface with outlined boxes for temperature,
  humidity, set point, an AUTO indicator, and the heater ON/OFF status.

### Main loop (`code.py`)

Each iteration, the loop:

1. Reads which button (if any) is pressed and reads the sensor once.
2. Acts on the button input — toggles manual override, or adjusts the set point.
3. Updates the OLED with temperature, humidity, set point, mode, and heater
   status, formatted to one decimal place.
4. Pauses ~0.1 s to rate-limit repeated button reads (simple debounce).

## Getting Started

### Requirements

- A QT Py ESP32-S3 flashed with CircuitPython
- The following libraries copied into the `lib/` folder on the `CIRCUITPY` drive:
  - `adafruit_sht4x`
  - `adafruit_displayio_ssd1305`
  - `adafruit_display_text`
  - `adafruit_display_shapes`
  - `i2cdisplaybus` (included with recent CircuitPython builds)

You can install the Adafruit libraries with `circup`:  
```circup install adafruit_sht4x adafruit_displayio_ssd1305 adafruit_display_text adafruit_display_shapes```

### Installation

1. Clone this repository.
2. Copy `code.py` and `functions.py` to the root of the `CIRCUITPY` drive.
3. Ensure the required libraries are in the `lib/` folder (see above).
4. The board auto-reloads and runs `code.py` on save.

### Development

This project is developed using VS Code. The serial console (via the
CircuitPython extension or a serial monitor) is useful for debugging — a
commented-out diagnostic `print()` in the main loop can be enabled to echo the
button, temperature, humidity, and heater state.

#### Connecting to the Microcontroller via VS Code

Follow these steps to connect to the QT Py ESP32-S3 and access the
CircuitPython REPL for running and debugging code:

1. **Install the CircuitPython extension.** In VS Code, install the
   **CircuitPython** extension — specifically **version 0.1.20**, as it is the
   only version compatible with the current version of CircuitPython used in
   this project.

2. **Connect the board.** Plug in the QT Py ESP32-S3 using a **data-capable
   USB-C cable** (charge-only cables will not establish a data connection).

3. **Open the serial monitor.** In the bottom-right corner of VS Code, click the
   plug icon labeled **"Open Serial Monitor,"** then select
   **"Adafruit: QT Py ESP32S3 no psram."**

4. **Use the REPL.** Press **Ctrl+C** to stop the running program and enter the
   REPL, and **Ctrl+D** to restart the program (reload) and exit the REPL.

> **Troubleshooting:** If the board does not appear in the "Open Serial Monitor"
> list, confirm you are using a data-capable USB-C cable (not charge-only),
> verify the CircuitPython extension is version 0.1.20, and try reconnecting the
> board or reopening VS Code.

## Configuration

Operating constants are defined at the top of `code.py`:

- `INITIAL_SET_TEMP` — starting target temperature in °C (default 23.0)
- `MAX_SAFE_TEMP` — safety ceiling reference for the heater controller (100.0)

The set point is clamped to a safe 0–100 °C range inside `HeaterController`.

## Planned Features

- Networked monitoring and control across multiple cabinets
- Web-based GUI / dashboard for remote monitoring and set-point control
- Keep physical controls and the GUI in sync via shared internal state

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file
for details.