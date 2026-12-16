import digitalio
import adafruit_sht4x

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
    def __init__(self, heater_pin):
        self.heater = digitalio.DigitalInOut(heater_pin)
        self.heater.direction = digitalio.Direction.OUTPUT
        self.toggle_armed = True

    def toggle(self):
        self.heater.value = not self.heater.value
        self.toggle_armed = False

