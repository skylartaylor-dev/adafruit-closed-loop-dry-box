"""
Helper classes for the dry box controller.

This module contains classes that simplify the physical buttons, temperature
sensor, heater switch, and display. The main program in code.py creates and
uses these objects; the code here keeps hardware details out of that loop.

Classes:
    ButtonController - Reads the three momentary buttons (active-low inputs).
    SHT4xSensor      - Reads the SHT45 temperature/humidity sensor over I2C.
    HeaterController - Switches the heater (via the MOSFET) and holds the set point.
    DisplayController - Draws and updates the OLED status layout.
"""
import digitalio
import displayio
import terminalio
import adafruit_sht4x
import adafruit_displayio_ssd1305
from i2cdisplaybus import I2CDisplayBus
from adafruit_display_text import label
from adafruit_display_shapes.rect import Rect

class ButtonController:
    """Read one or more physical buttons with active-low inputs.

    A button is "active low" because it reads as False when pressed.  The
    controller also gives each button the short name from the pin dictionary.
    """

    def __init__(self, button_pins):
        """Create a DigitalInOut button object for every board pin.

        Args:
            button_pins: A dictionary mapping button names to board pin objects.
        """
        self.buttons = {}
        for name, pin in button_pins.items():
            btn = digitalio.DigitalInOut(pin)
            btn.direction = digitalio.Direction.INPUT
            btn.pull = digitalio.Pull.UP
            self.buttons[name] = btn

    def read(self):
        """Return the name of the first pressed button, or None."""
        for name, btn in self.buttons.items():
            if not btn.value:  # False means the button is held down
                return name
        return None

class SHT4xSensor:
    """Provide temperature and humidity readings from an SHT4x sensor."""

    def __init__(self, i2c):
        """Connect to the sensor over the supplied I2C bus."""
        self.sensor = adafruit_sht4x.SHT4x(i2c)

    def read(self):
        """Read and return a temperature/humidity pair from the sensor."""
        temperature, humidity = self.sensor.measurements
        return temperature, humidity

class HeaterController:
    """Control the heater output, its temperature set point, and override state.

    The heater is switched through the MOSFET module. This class owns all
    heater behavior: the output pin, the temperature set point (clamped to a
    safe 0-100 C range), the manual-override flag, and the automatic on/off
    decision. The main loop in code.py only reads buttons and the sensor, then
    calls these methods -- it does not manipulate the output pin directly.
    """

    def __init__(self, heater_pin, initial_set_temp=25.0, max_temp=100.0):
        """Configure the heater pin and starting temperature values.

        Args:
            heater_pin: The board pin connected to the heater (MOSFET) circuit.
            initial_set_temp: Starting target temperature in Celsius.
            max_temp: Value used as the display and safety limit reference.
        """
        self.heater = digitalio.DigitalInOut(heater_pin)
        self.heater.direction = digitalio.Direction.OUTPUT
        # toggle_armed prevents a single held press from toggling repeatedly;
        # it is re-armed by code.py when no button is pressed.
        self.toggle_armed = True
        self.set_temp = initial_set_temp  # Starting target temperature
        self.max_temp = max_temp  # Safety ceiling reference for this controller
        # manual_override True = heater forced off (manual mode);
        # False = AUTO (heater follows the temperature/set-point comparison).
        self.manual_override = False

    def toggle_override(self):
        """Switch between AUTO and manual-override mode, and disarm the toggle."""
        self.manual_override = not self.manual_override
        self.toggle_armed = False

    def change_set_temp(self, delta):
        """Adjust the target temperature and keep it between 0 and 100 Celsius."""
        self.set_temp += delta
        if self.set_temp < 0:
            self.set_temp = 0
        elif self.set_temp > 100:
            self.set_temp = 100

    def update(self, current_temp):
        """Decide the heater output based on mode and current temperature.

        In AUTO mode, the heater turns on when the current temperature is below
        the set point and off otherwise. In manual override, it is forced off.
        """
        if not self.manual_override and current_temp < self.set_temp:
            self.heater.value = True
        else:
            self.heater.value = False


class DisplayController:
    """Draw and update a small SSD1305/1309 OLED status display.

    Layout: two outlined boxes on the left show temperature and humidity; a
    larger box on the right shows the set point, the AUTO indicator, and the
    heater ON/OFF status.

    The display bus is created with reset=None because all GPIO are consumed by
    the three buttons and the MOSFET signal; the OLED reset line is instead
    handled in hardware (pull-up / RC). Do not add a software reset pin here.
    """

    def __init__(self, i2c, width=128, height=64):
        """Create the display and all of the text labels used by the interface.

        Args:
            i2c: An initialized I2C bus that includes the OLED display.
            width: Display width in pixels.
            height: Display height in pixels.
        """
        self.display_bus = I2CDisplayBus(i2c, device_address=0x3c, reset=None)
        self.display = adafruit_displayio_ssd1305.SSD1305(self.display_bus, width=width, height=height)
        self.splash = displayio.Group(scale=1)
        self.display.root_group = self.splash

        # Draw three outlined areas: temperature, humidity, and status.
        self.rect = Rect(8, 8, 48, 23, fill=None, outline=0xFFFFFF)
        self.splash.append(self.rect)
        self.rect = Rect(8, 33, 48, 22, fill=None, outline=0xFFFFFF)
        self.splash.append(self.rect)
        self.rect = Rect(64, 8, 56, 48, fill=None, outline=0xFFFFFF)
        self.splash.append(self.rect)

        # Create text labels and position each one inside the display boxes.
        self.temp_text = label.Label(terminalio.FONT, text="--.-C", color=0xFFFFFF)
        self.temp_group = displayio.Group(scale=1, x=17, y=19)
        self.temp_group.append(self.temp_text)
        self.splash.append(self.temp_group)

        self.humid_text = label.Label(terminalio.FONT, text="--.-%", color=0xFFFFFF)
        self.humid_group = displayio.Group(scale=1, x=17, y=43)
        self.humid_group.append(self.humid_text)
        self.splash.append(self.humid_group)

        self.set_text = label.Label(terminalio.FONT, text="Set:--C", color=0xFFFFFF)
        self.set_group = displayio.Group(scale=1, x=72, y=19)
        self.set_group.append(self.set_text)
        self.splash.append(self.set_group)

        self.auto_text = label.Label(terminalio.FONT, text="AUTO", color=0xFFFFFF)
        self.auto_group = displayio.Group(scale=1, x=80, y=31)
        self.auto_group.append(self.auto_text)
        self.splash.append(self.auto_group)

        self.state_text = label.Label(terminalio.FONT, text="ON OFF", color=0xFFFFFF)
        self.state_group = displayio.Group(scale=1, x=74, y=43)
        self.state_group.append(self.state_text)
        self.splash.append(self.state_group)

    def update_label(self, temp_text, humid_text, set_text, auto_text, state_text):
        """Update the temperature, humidity, set point, and heater status text."""
        self.temp_text.text = temp_text
        self.humid_text.text = humid_text
        self.set_text.text = set_text
        self.auto_text.text = auto_text
        self.state_text.text = state_text
