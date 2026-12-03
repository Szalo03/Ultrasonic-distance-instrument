"""test_timing.py - measured timing of the sensors and the display.

Runs the same measurement loop as main.py (sensors alternately every 60 ms)
together with a display redraw every 150 ms for 10 s, measures the real
times with ticks_us() and prints the results in the shell:

    Left sensor period:    min / avg / max  ms
    Right sensor period:   min / avg / max  ms
    Display redraw period: min / avg / max  ms
    Display draw + send:   min / avg / max  ms
      of it SPI send:      min / avg / max  ms
    Last distances:        left ... cm, right ... cm

Expected result (before the measurement):
- Each sensor period about 120 ms (2 x 60 ms), even while the display is
  redrawn, because the tasks run with uasyncio.
- Display redraw period a little over 150 ms (150 ms pause + drawing).
- Display draw + send only a few ms; sending 504 bytes over SPI at
  3.2 MHz takes about 1.3 ms in theory.

Measured result: drawing takes about 20 ms (the rotated text is drawn pixel
by pixel), so a sensor period is sometimes up to about 146 ms; see the
Timing section in README.md.

Run it from Thonny; the class files from src/ must be saved on the Pico.

Authors: Marek Šádek, Marek Gláser, Dávid Szalay
Project: Ultrasonic parking sensor (Raspberry Pi Pico W, MicroPython),
https://github.com/Szalo03/Ultrasonic-distance-instrument
"""
import time
import uasyncio as asyncio
from machine import Pin, SPI
from nokia5110 import PCD8544
from ultrasonic import UltrasonicSensor

MEASURE_MS = 60     # same as in main.py
DISPLAY_MS = 150    # same as in main.py
RUN_MS = 10_000     # length of the test

left = UltrasonicSensor(2, 3)
right = UltrasonicSensor(12, 13)
spi = SPI(0, baudrate=3_200_000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(19))
lcd = PCD8544(spi, Pin(17, Pin.OUT), Pin(20, Pin.OUT), Pin(21, Pin.OUT),
              flip_text=True)
Pin(22, Pin.OUT, value=0)   # backlight on

sensor_period = ([], [])    # ms between two readings of the same sensor
redraw_period = []          # ms between two redraws
draw_time = []              # ms for drawing + sending
send_time = []              # ms for sending only (lcd.show)


def stats(values):
    """Return 'min / avg / max' of a list as text."""
    return "{:.1f} / {:.1f} / {:.1f}".format(
        min(values), sum(values) / len(values), max(values))


async def measure_task():
    """Same loop as measure_task in main.py, plus time stamps."""
    sensors = (left, right)
    last = [None, None]
    i = 0
    while True:
        sensors[i].trigger()
        await asyncio.sleep_ms(MEASURE_MS)
        sensors[i].update()
        now = time.ticks_us()
        if last[i] is not None:
            sensor_period[i].append(time.ticks_diff(now, last[i]) / 1000)
        last[i] = now
        i = 1 - i


async def display_task():
    """Redraw a typical screen (bars, texts, big text) every 150 ms."""
    last = None
    while True:
        t0 = time.ticks_us()
        if last is not None:
            redraw_period.append(time.ticks_diff(t0, last) / 1000)
        last = t0
        lcd.clear()
        for k in range(5):                          # five bars on each side
            w = 10 + 6 * k
            lcd.fill_rect(23 - w // 2, 33 - 5 * k, w, 4, 1)
            lcd.fill_rect(61 - w // 2, 33 - 5 * k, w, 4, 1)
        lcd.text(str(left.distance and int(left.distance)), 0, 0, 1)
        lcd.text(str(right.distance and int(right.distance)), 50, 0, 1)
        lcd.big_text("STOP", 10, 12)
        t1 = time.ticks_us()
        lcd.show()
        t2 = time.ticks_us()
        draw_time.append(time.ticks_diff(t2, t0) / 1000)
        send_time.append(time.ticks_diff(t2, t1) / 1000)
        await asyncio.sleep_ms(DISPLAY_MS)


async def main():
    """Run both tasks for RUN_MS, then print the results."""
    print("Measuring for", RUN_MS // 1000, "s ...")
    asyncio.create_task(measure_task())
    asyncio.create_task(display_task())
    await asyncio.sleep_ms(RUN_MS)
    print("Left sensor period:    ", stats(sensor_period[0]), "ms")
    print("Right sensor period:   ", stats(sensor_period[1]), "ms")
    print("Display redraw period: ", stats(redraw_period), "ms")
    print("Display draw + send:   ", stats(draw_time), "ms")
    print("  of it SPI send:      ", stats(send_time), "ms")
    print("Last distances:         left", left.distance, "cm, right",
          right.distance, "cm")


try:
    asyncio.run(main())
finally:
    lcd.clear()
    lcd.show()
