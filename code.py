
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

INITIAL_SET_TEMP = 23.0 # Default set temperature in Celsius
MAX_SAFE_TEMP = 100.0 # Maximum safe temperature in Celsius

# Setup peripherals
button_pins = {
    "TOGGLE": board.A1,
    "UP": board.A2,
    "DOWN": board.A3
}
buttons = ButtonController(button_pins)
sensor = SHT4xSensor(board.STEMMA_I2C()) # Set up temperature/humidity sensor
heater = HeaterController(board.A0, initial_set_temp=INITIAL_SET_TEMP, max_temp=MAX_SAFE_TEMP) # Set up heater controller

# Set up screen output
WIDTH, HEIGHT = 128, 64

i2c = board.I2C()
import i2cdisplaybus
import adafruit_displayio_ssd1305
display_bus = i2cdisplaybus.I2CDisplayBus(i2c, device_address=0x3c, reset=None)
display = adafruit_displayio_ssd1305.SSD1305(display_bus, width=WIDTH, height=HEIGHT)
splash = displayio.Group(scale=1)
display.root_group = splash

# Draw a label
from adafruit_display_shapes.rect import Rect

rect = Rect(8, 8, 48, 23, fill=None, outline=0xFFFFFF)
splash.append(rect)
rect = Rect(8, 33, 48, 22, fill=None, outline=0xFFFFFF)
splash.append(rect)
rect = Rect(64, 8, 56, 48, fill=None, outline=0xFFFFFF)
splash.append(rect)

temp_text = label.Label(terminalio.FONT,text="--.-C", color=0xFFFFFF)
temp_group = displayio.Group(scale=1, x=17, y=19)
temp_group.append(temp_text)
splash.append(temp_group)

humid_text = label.Label(terminalio.FONT,text="--.-%", color=0xFFFFFF)
humid_group = displayio.Group(scale=1, x=17, y=43)
humid_group.append(humid_text)
splash.append(humid_group)

set_text = label.Label(terminalio.FONT,text="Set:--C",color=0xFFFFFF)
set_group = displayio.Group(scale=1, x=72, y=19)
set_group.append(set_text)
splash.append(set_group)

auto_text = label.Label(terminalio.FONT,text="AUTO",color=0xFFFFFF)
auto_group = displayio.Group(scale=1, x=80, y=31)
auto_group.append(auto_text)
splash.append(auto_group)

state_text = label.Label(terminalio.FONT,text="ON OFF",color=0xFFFFFF)
state_group = displayio.Group(scale=1, x=74, y=43)
state_group.append(state_text)
splash.append(state_group)


# Main control loop
manual_override = False
while True:
    # pass
    button = buttons.read()
    temp, humidity = sensor.read()

    if button == "TOGGLE" and heater.toggle_armed:
        manual_override = not manual_override
    elif button is None:
        heater.toggle_armed = True
    elif button == "UP":
        heater.change_set_temp(1.0)
    elif button == "DOWN":
        heater.change_set_temp(-1.0)

    if not manual_override and temp < heater.set_temp:
        heater.heater.value = True  # Turn on heater in automatic mode
    else:
        heater.heater.value = False # Turn off heater in manual override or if temperature is above set point

    auto_state = "" if manual_override else "AUTO"
    heater_state = "ON" if heater.heater.value else "   OFF"
   
    temp_text.text = f"{temp:.1f}C"
    humid_text.text = f"{humidity:.1f}%"
    set_text.text = f"Set:{int(heater.set_temp)}C"
    auto_text.text = f"{auto_state}"
    state_text.text = heater_state

    print(button,", ",temp,", ",humidity,", ",heater.heater.value)
    time.sleep(0.1) # debounce delay
