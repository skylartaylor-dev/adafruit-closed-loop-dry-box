"""
Closed-Loop Dry Cabinet - Main Control Loop
===========================================

Purpose:
    Main entry point for the dry cabinet controller. This program reads the
    SHT45 temperature/humidity sensor, responds to three front-panel buttons,
    switches the PTC heater through a MOSFET module, and shows live status on
    the OLED display.

    Control classes live in functions.py so that hardware details stay out of
    this file. The main loop below runs continuously and, each iteration:
        1. Reads which button (if any) is pressed and reads the sensor.
        2. Acts on the button input (toggle heater override, or change set point).
        3. Updates the OLED with temperature, humidity, set point, mode, and
           heater status.
        4. Pauses briefly to rate-limit button reads (simple debounce).

Button-to-action mapping:
    TOGGLE (A1) -> enter/leave manual override
    UP     (A2) -> raise the target temperature
    DOWN   (A3) -> lower the target temperature

Hardware:
    QT Py ESP32-S3 running CircuitPython.

Notes:
    All four IO pins (A0-A3) are consumed by the MOSFET signal and the three
    buttons, so the OLED reset line is handled in hardware (see DisplayController).
    Networked/Wi-Fi control is a planned later phase and is not implemented here.
"""

# --- Import libraries ---
import time  # CircuitPython time functions, including sleep()
import board  # Names for the board's pins and built-in connections
# Import the controller classes defined in functions.py
from functions import (
    ButtonController, 
    SHT4xSensor, 
    HeaterController, 
    DisplayController)  

# --- Operating constants ---
INITIAL_SET_TEMP = 23.0  # Starting temperature target, in degrees Celsius
MAX_SAFE_TEMP = 100.0  # Safety ceiling; largest temperature the controller allows

# --- Setup peripherals ---
# The dictionary gives each physical button a simple name used in the loop.
button_pins = {
    "TOGGLE": board.A1,
    "UP": board.A2,
    "DOWN": board.A3
}
buttons = ButtonController(button_pins)
sensor = SHT4xSensor(board.STEMMA_I2C())  # Temperature and humidity sensor
heater = HeaterController(
    board.A0, 
    initial_set_temp=INITIAL_SET_TEMP, 
    max_temp=MAX_SAFE_TEMP
)  # Heater's switch pin and temperature limits

# Set up screen output
display = DisplayController(board.I2C())

# Tracks whether the heater is under manual override (True) or AUTO (False).
manual_override = False

# --- Main control loop ---
# --- Main control loop ---
while True:
    # Check for new input and read the sensor once per loop.
    button = buttons.read()
    temp, humidity = sensor.read()

    # Handle button input.
    # TOGGLE enters or leaves manual override. UP and DOWN change the target.
    if button == "TOGGLE" and heater.toggle_armed:
        heater.toggle_override()
    elif button is None:
        heater.toggle_armed = True  # Re-arm once the button is released
    elif button == "UP":
        heater.change_set_temp(1.0)
    elif button == "DOWN":
        heater.change_set_temp(-1.0)

    # Apply the heater control decision (AUTO comparison or forced off).
    heater.update(temp)

    # Build the short status strings shown on the display.
    auto_state = "" if heater.manual_override else "AUTO"
    heater_state = "ON" if heater.heater.value else "   OFF"

    # Format values with one decimal place before sending them to the screen.
    display.update_label(
        f"{temp:.1f}C",
        f"{humidity:.1f}%",
        f"Set:{int(heater.set_temp)}C",
        f"{auto_state}",
        heater_state,
    )

    # Diagnostic values can be echoed to the CircuitPython console if needed:
    # print(button, temp, humidity, heater.heater.value)

    time.sleep(0.1)  # Wait briefly to reduce repeated button readings (debounce)
