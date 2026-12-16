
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
import time
import board
import displayio
import terminalio
from adafruit_display_text import label

import supervisor
from functions import *

supervisor.runtime.autoreload = False # Configure the supervisor to require manual reloads (less annoying during development)

# Setup peripherals
button_pins = {
    "TOGGLE": board.A1,
    "UP": board.A2,
    "DOWN": board.A3
}
buttons = ButtonController(button_pins)
sensor = SHT4xSensor(board.STEMMA_I2C()) # Set up temperature/humidity sensor
heater = HeaterController(board.A0) # Set up heater controller

# Set up screen output
i2c = board.I2C()
import i2cdisplaybus
import adafruit_displayio_ssd1305
display_bus = i2cdisplaybus.I2CDisplayBus(i2c,device_address=0x3c, reset=None)
display = adafruit_displayio_ssd1305.SSD1305(display_bus, width=128, height=64)

# Main control loop
while True:
    # pass
    button = buttons.read()

    if button == "TOGGLE" and heater.toggle_armed:
        heater.toggle()
    elif button is None:
        heater.toggle_armed = True
    
    print(button,", ",sensor.read(),", ",heater.heater.value)
    time.sleep(0.1) # debounce delay
    