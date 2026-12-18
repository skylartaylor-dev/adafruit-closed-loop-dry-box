import displayio
import digitalio
import terminalio
import i2cdisplaybus
import adafruit_sht4x
import adafruit_displayio_ssd1305
from adafruit_display_text import label

class ButtonController:
    def __init__(self, button_pins):
        self.buttons = {}
        for name, pin in button_pins.items():
            btn = digitalio.DigitalInOut(pin)
            btn.direction = digitalio.Direction.INPUT
            btn.pull = digitalio.Pull.UP
            self.buttons[name] = btn

    def read(self):
        for name, btn in self.buttons.items():
            if not btn.value: # button pressed (active low)
                return name
        return None

class SHT4xSensor:
    def __init__(self, i2c):
        self.sensor = adafruit_sht4x.SHT4x(i2c)

    def read(self):
        temperature, humidity = self.sensor.measurements
        return temperature, humidity

class HeaterController:
    def __init__(self, heater_pin, initial_set_temp=25.0, max_temp=100.0):
        self.heater = digitalio.DigitalInOut(heater_pin)
        self.heater.direction = digitalio.Direction.OUTPUT
        self.toggle_armed = True
        self.set_temp = initial_set_temp  # Default set temperature in Celsius
        self.max_temp = max_temp  # Maximum safe temperature in Celsius

    def toggle(self):
        self.heater.value = not self.heater.value
        self.toggle_armed = False

    def change_set_temp(self, delta):
        self.set_temp += delta
        if self.set_temp < 0:
            self.set_temp = 0
        elif self.set_temp > 100:
            self.set_temp = 100


class DisplayController:
    def __init__(self, i2c, width=128, height=64):
        self.display_bus = i2cdisplaybus.I2CDisplayBus(i2c, device_address=0x3c, reset=None)
        self.display = adafruit_displayio_ssd1305.SSD1305(self.display_bus, width=width, height=height)
        self.splash = displayio.Group(scale=1)
        self.display.root_group = self.splash

    def draw_label(self, text, font=terminalio.FONT, color=0xFFFFFF, scale=1):
        self.text_area = label.Label(font, text=text, color=color)
        self.text_width = self.text_area.bounding_box[2] * scale
        self.text_height = self.text_area.bounding_box[3] * scale
        self.text_group = displayio.Group(scale=scale, x=(self.display.width - self.text_width) // 2, y=self.display.height // 2 - self.text_height // 2)
        self.splash.append(self.text_group)

    def update_label(self, text):
        self.text_area.text = text