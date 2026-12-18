
"""
Main Control Loop
=================

Purpose:
    Main entry point for the embedded system. Imports support functions from
    separate Python modules and coordinates the application's control loop.

Hardware:
    CircuitPython

Notes:
    Application behavior is implemented in the main loop below.
"""
# Import libraries
import time  # CircuitPython time functions, including sleep()
import board  # Names for the board's pins and built-in connections
from functions import *  # Import the controller classes defined in functions.py

INITIAL_SET_TEMP = 23.0  # Starting temperature target, in degrees Celsius
MAX_SAFE_TEMP = 100.0  # Largest temperature used by the heater controller

# Setup peripherals
# The dictionary gives each physical button a simple name used in the loop.
button_pins = {
    "TOGGLE": board.A1,
    "UP": board.A2,
    "DOWN": board.A3
}
buttons = ButtonController(button_pins)
sensor = SHT4xSensor(board.STEMMA_I2C())  # Temperature and humidity sensor
heater = HeaterController(board.A0, initial_set_temp=INITIAL_SET_TEMP, max_temp=MAX_SAFE_TEMP)  # Heater's switch pin and temperature limits

# Set up screen output
i2c = board.I2C()
display = DisplayController(i2c)

# Main control loop
manual_override = False
while True:
    # Check for new input and read the sensor once per loop.
    button = buttons.read()
    temp, humidity = sensor.read()

    # TOGGLE enters or leaves manual override. UP and DOWN change the target.
    if button == "TOGGLE" and heater.toggle_armed:
        heater.toggle_armed = False
        manual_override = not manual_override
    elif button is None:
        heater.toggle_armed = True
    elif button == "UP":
        heater.change_set_temp(1.0)
    elif button == "DOWN":
        heater.change_set_temp(-1.0)

    # In automatic mode, turn the heater on below the target temperature.
    if not manual_override and temp < heater.set_temp:
        heater.heater.value = True  # Turn on heater in automatic mode
    else:
        heater.heater.value = False # Turn off heater in manual override or if temperature is above set point

    # Build the short status strings shown on the display.
    auto_state = "" if manual_override else "AUTO"
    heater_state = "ON" if heater.heater.value else "   OFF"

    # Format values with one decimal place before sending them to the screen.
    display.update_label(f"{temp:.1f}C", f"{humidity:.1f}%", f"Set:{int(heater.set_temp)}C", f"{auto_state}", heater_state)

    # Print diagnostic values to the CircuitPython console.
    # print(button,", ",temp,", ",humidity,", ",heater.heater.value)
    time.sleep(0.1)  # Wait briefly to reduce repeated button readings
