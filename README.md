# Ultrasonic Parking Sensor

A rear parking sensor model built on a **Raspberry Pi Pico W** in **MicroPython**. Two ultrasonic sensors on the rear bumper measure the distance to an obstacle on the left and right side. A Nokia 5110 display shows both distances and a car-style distance indicator, and a passive buzzer beeps faster as the obstacle gets closer. A simplified **rear collision warning** detects an obstacle approaching fast from behind and warns with red hazard LEDs, a message on the display and an alarm sound.

---

## Team

| Member | Responsibility |
|---|---|
| [Marek&nbsp;Šádek](https://github.com/SadekMarek) | First prototype ([`tests/prototype.py`](tests/prototype.py)), wiring of the hardware |
| [Marek&nbsp;Gláser](https://github.com/glasermarek) | Software: component classes, main program with `uasyncio` tasks, rear collision warning, tests, Sphinx documentation, README |
| [Dávid&nbsp;Szalay](https://github.com/Szalo03) | Poster, [wiring diagram](Images/Wiring_diagram.png) and component pinouts in the README |

The project design, testing on the hardware and the measurements were done together in the lab.



---

## How it works

Two HC-SR04 sensors are mounted side by side on the rear bumper. They are triggered alternately, because triggering them at the same time would make them pick up each other's echo. Each reading is filtered by a median of the last 3 readings to remove random jumps.

<p align="center">
  <img src="Images/How_Ultrasonic_Works.png" alt="Ultrasonic sensor timing and wave diagram showing Start Pulse, Chirp, Echo, and Echo Time Pulse" width="750" /><br>
  <sub>Source: Beijing Ultrasonic, <a href="https://www.bjultrasonic.com/how-do-ultrasonic-sensors-work/">How Do Ultrasonic Sensors Work</a></sub>
</p>


When the Pico sends a short **Start Pulse** (`TRIG`), the sensor emits an ultrasonic burst (**Chirp**) that travels through the air, bounces off an obstacle, and returns as an **Echo** to the receiver.

At the same time, the sensor outputs an **Echo Time Pulse** (`ECHO`) whose HIGH duration $t$ equals the total travel time of the sound wave from emission to reception. Since the wave travels to the obstacle and back (twice the distance), the Pico calculates the one-way distance $d$ using the speed of sound in air ($v \approx 343\text{ m/s}$, or $0.0343\text{ cm/}\mu\text{s}$):

$$d = \frac{t \times 0.0343}{2}\text{ [cm]}$$

where $t$ is the **Echo Time Pulse** duration in microseconds ($\mu\text{s}$) measured by our pin interrupt.

### Display

The display is mounted upside down in the model, so all text is drawn rotated by 180° (`flip_text` in [`nokia5110.py`](src/nokia5110.py)); the graphics are drawn normally. As seen on the mounted display:

- **Top:** the rear bumper with tail lights, seen from above; `MUTE` is shown in it when the buzzer is muted.
- **Middle:** a distance indicator below each half of the bumper, like in a car. Five bars per side, the one nearest to the bumper is the smallest. The bar for the obstacle's current distance zone is drawn bold, the others are thin lines. The zones from the bumper are ≤ 8, 9–20, 21–40, 41–65 and 66–100 cm; above 100 cm no bar is bold.
- **Bottom:** the distance in cm measured by each sensor, on the side of its bars (`---` when there is no valid echo).
- **STOP:** a big `STOP` over the middle of the screen when the saved STOP distance is reached.

The backlight is on all the time.

<p align="center"><img src="Images/display_screens.png" alt="Display screens: normal operation, STOP distance reached, rear collision warning" width="95%" /></p>

### Buzzer

Like in a car, the tone (440 Hz) and the length of one beep (70 ms) stay the same, only the pause between beeps changes. It gets shorter smoothly with the distance, without steps:

| Distance | Sound |
|---|---|
| above 100 cm | silent |
| 100 cm → 9 cm | beeping, the pause goes linearly from 800 ms down to about 100 ms |
| 8 cm and closer | continuous tone |

Both borders (100 cm and 8 cm) have a 2 cm hysteresis, so the sound does not switch back and forth when the obstacle stays right at a border. When the saved STOP distance is reached, the buzzer plays a continuous tone even if the obstacle is farther than 8 cm.

### Button

| Mode | Action | Function |
|---|---|---|
| Normal | Short press | Mute / unmute the buzzer |
| Normal | Long press (> 1 s) | Enter STOP setting mode |
| STOP setting | Long press | Save the current distance as the STOP distance |
| STOP setting | Short press | Delete the saved STOP distance (if none is saved: back without change) |
| Crash message | Any press | Confirm the crash message |

In STOP setting mode the current distance (the closer of the two sensors) blinks on the display and the buzzer is silent. After saving, `SAVED` and the distance are shown for a moment, after deleting `STOP deleted`. If nothing is pressed for 15 s, the mode is cancelled without a change. The STOP distance is stored in `settings.json` in the Pico's flash, so it stays saved after a restart.

### Rear collision warning

From the last 4 readings of each sensor (about 0.4 s) the approach speed is computed by a least-squares line fit, which is much less noisy than the difference of two readings. Together with the distance it gives the time to collision $TTC = d / v$.

| Level | Condition | Reaction |
|---|---|---|
| Warning | approaching faster than 40 cm/s and TTC < 3 s | red hazard LEDs blink |
| Danger | approaching faster than 40 cm/s and closer than 60 cm | `PREPARE FOR CRASH` blinks, LEDs blink fast, alarm sound (also when muted) |
| Crash | in the Danger level, the obstacle reaches the bumper (≤ 5 cm) or the sensor loses it closer than 30 cm | `CRASH` and `eCall 112` for 5 s (longer while the obstacle stays at the bumper), LEDs keep blinking |

A normal parking approach (slower than 40 cm/s) does not trigger the warning. When the obstacle stops or slows down, the warning ends after 1 s. A jump of more than 40 cm between two readings (e.g. a hand put in front of the sensor from the side) starts the speed calculation again, so it is not taken as a fast approach.

**Limitation:** this is a small-scale model. Real systems use radar with a range of tens of metres; the HC-SR04 measures only up to about 4 m, so a real car at 50 km/h would cross the whole range in 0.3 s. The sensor also measures only the relative speed, so it cannot tell whether our car or the other object is moving.

---

## Components

| Component | Qty | Purpose |
|---|---|---|
| [Raspberry Pi Pico W](https://pip-assets.raspberrypi.com/categories/686-raspberry-pi-pico-w/documents/RP-008312-DS-2-pico-w-datasheet.pdf) | 1 | Main controller |
| [DFRobot Gravity Expansion Board for Pico (DFR0848)](https://wiki.dfrobot.com/dfr0848/) | 1 | Plug-in connectors instead of a breadboard |
| [HC-SR04 ultrasonic sensor](https://cdn.sparkfun.com/datasheets/Sensors/Proximity/HCSR04.pdf) | 2 | Distance measurement, 2–400 cm |
| [Nokia 5110 LCD, SPI](https://cdn.sparkfun.com/assets/b/1/b/e/f/Nokia5110.pdf) | 1 | 84 × 48 px display |
| [HW-508 passive buzzer](https://www.datasheethub.com/datasheets/others/hw-508-small-passive-buzzer-module-datasheet.pdf) | 1 | Sound warning, tone set by PWM |
| [Push button](Images/Push_Button.png) | 1 | Mute, STOP distance setting |
| Red LED with a 330 Ω series resistor | 2 | Hazard lights of the rear collision warning |
| Resistor 1 kΩ | 2 | ECHO voltage divider |
| Resistor 2 kΩ | 2 | ECHO voltage divider |


**Sensor supply:** Our HC-SR04 modules are the original 5 V version and do not work reliably on 3.3 V, so they are powered from VBUS (5 V, available when the Pico is powered over USB). The ECHO output then also has 5 V, while the Pico pins accept max. 3.3 V. Each ECHO is therefore connected through a voltage divider: 1 kΩ between ECHO and the GPIO pin, 2 kΩ between the GPIO pin and GND, which gives 5 V · 2/3 ≈ 3.3 V. TRIG is connected directly. The divider was verified on real hardware.

**Hazard LEDs:** both red LEDs are driven by one pin (GP26) in the active-high configuration: the anode is connected to the GPIO through the resistor and the cathode to GND, so the LEDs light when the pin is `1`. Each LED has its own 330 Ω series resistor, which limits the current to about (3.3 V − 2.0 V) / 330 Ω ≈ 4 mA per LED.

<details>
<summary>Component pinouts</summary>

<p align="center">
  <img src="Images/raspberry_pinout.png" alt="Raspberry Pi Pico W pinout" /><br>
  <sub>Source: Raspberry Pi Ltd, <a href="https://datasheets.raspberrypi.com/picow/PicoW-A4-Pinout.pdf">Pico W Pinout Diagram</a></sub>
</p>
<br>

<p align="center">
  <img src="Images/dfrobot_gravity_board.png" alt="DFRobot Gravity board" /><br>
  <sub>Source: T. Fryza, <a href="https://gitlab.fekt.vut.cz/fryza/micropython-course-labs/-/blob/main/lab2-gpio/images/dfrobot_gravity_board.png">MicroPython course labs, Lab 2</a></sub>
</p>
<br>

<p align="center">
  <img src="Images/HC_SR04_Pinout.png" alt="HC-SR04 pinout" /><br>
  <sub>Source: Yash Raj Ghosh, <a href="https://medium.com/@yashrajghosh1323/distance-measurement-with-respect-to-time-by-using-ultrasonic-sensor-c7e0fb742c6">Distance measurement with respect to Time by using Ultrasonic Sensor</a></sub>
</p>
<br>

<p align="center">
  <img src="Images/Nokia_5110_LCD_Pinout.png" alt="Nokia 5110 pinout" /><br>
  <sub>Source: Arduino Forum, <a href="https://forum.arduino.cc/t/wiring-nokia-5110-lcd-display-module-to-arduino-uno/594250">Wiring Nokia 5110 LCD display module to Arduino UNO</a></sub>
</p>
<br>

<p align="center">
  <img src="Images/Buzzer_Pinout.jpg" alt="Passive buzzer pinout" /><br>
  <sub>Source: The Geek Pub, <a href="https://www.thegeekpub.com/wiki/sensor-wiki-ky-006-passive-piezo-buzzer-module/">Sensor Wiki: KY-006 Passive Piezo-Buzzer Module</a></sub>
</p>
<br>

<p align="center">
  <img src="Images/Push_Button.png" alt="Push button" width="400" /><br>
  <sub>Cut out from the button schematic in T. Fryza, <a href="https://gitlab.fekt.vut.cz/fryza/micropython-course-labs/-/blob/main/lab2-gpio/images/schema_button.png">MicroPython course labs, Lab 2</a></sub>
</p>

</details>

---

## Schematic

<p align="center"><img src="Images/schematic.svg" alt="Schematic" width="100%" /></p>

---

## Pin assignment

All signal wires use the **Digital** header on the left side of the Gravity board (each row has signal / 3V3 / GND), the hazard LEDs use the **Analog** header (GP26). Only the sensor supply comes from the VBUS pin.

| Device | Signal | GPIO | Pico pin | Supply |
|---|---|---|---|---|
| Nokia 5110 | CLK | GP18 (SPI0 SCK) | 24 | VCC → 3V3, GND → GND |
| | DIN | GP19 (SPI0 MOSI) | 25 | |
| | CE | GP17 | 22 | |
| | DC | GP20 | 26 | |
| | RST | GP21 | 27 | |
| | LIGHT (backlight) | GP22 | 29 | |
| HC-SR04 left | TRIG | GP2 | 4 | VCC → VBUS (pin 40), GND → GND |
| | ECHO (via divider) | GP3 | 5 | |
| HC-SR04 right | TRIG | GP12 | 16 | VCC → VBUS (pin 40), GND → GND |
| | ECHO (via divider) | GP13 | 17 | |
| Buzzer | S (PWM) | GP14 | 19 | + → 3V3, − → GND |
| Button | to GND, internal pull-up | GP15 | 20 | |
| Hazard LEDs (2×) | anode via 330 Ω (active high) | GP26 | 31 | cathode → GND |

GP16 (SPI0 MISO) is not used, because the display only receives data. The SPI driver still assigns it to SPI0, so the LEDs use GP26.

---

## Software structure

The files in [`src/`](src/) are saved on the Pico. [`main.py`](src/main.py) starts automatically after power-on.

| File | Class | Purpose |
|---|---|---|
| [`main.py`](src/main.py) | – | Creates all components, runs the uasyncio tasks, application modes and drawing |
| [`nokia5110.py`](src/nokia5110.py) | `PCD8544` | Display driver based on `framebuf`, enlarged and 180° rotated text; adapted from [micropython-pcd8544](https://github.com/mcauser/micropython-pcd8544) by Mike Causer (MIT License) |
| [`ultrasonic.py`](src/ultrasonic.py) | `UltrasonicSensor` | TRIG pulse, ECHO time by a pin interrupt, median filter, distance in cm |
| [`buzzer.py`](src/buzzer.py) | `Buzzer` | PWM tone, pause between beeps by distance, continuous tone at STOP, mute; zones for the display bars |
| [`button.py`](src/button.py) | `Button` | Debounce, short / long press |
| [`led.py`](src/led.py) | `Led` | Hazard LEDs |
| [`collision.py`](src/collision.py) | `CollisionWarning` | Approach speed, time to collision, warning levels (logic only, no hardware) |

Only built-in MicroPython modules are used: `machine`, `time`, `framebuf`, `uasyncio`, `json`, `micropython`.


### Tests

Each component has its own test in [`tests/`](tests/), run from Thonny with the class files saved on the Pico. The expected result is described at the top of each file.

| Test | Tests |
|---|---|
| [`test_ultrasonic.py`](tests/test_ultrasonic.py) | Both sensors, raw and filtered distance |
| [`test_display.py`](tests/test_display.py) | Display text and drawing |
| [`test_buzzer.py`](tests/test_buzzer.py) | Tone and beeping at several distances |
| [`test_button.py`](tests/test_button.py) | Short / long press, debounce |
| [`test_led.py`](tests/test_led.py) | Hazard LEDs on, off, blinking |
| [`test_collision.py`](tests/test_collision.py) | Approach speed and warning levels with the left sensor |
| [`test_timing.py`](tests/test_timing.py) | Measured sensor period and display redraw time |
| [`prototype.py`](tests/prototype.py) | First prototype from week 2 (all in one file) |

---

## Timing plan

The program runs five `uasyncio` tasks that take turns, so no task has to wait for a whole loop of another one. The interrupt handler only stores the time of the ECHO edges, all calculations run in the tasks. Drawing the screen (about 20 ms) can delay the next measurement a little, but not the measured distance, because the echo time is taken in the interrupt (see [Timing](#timing)).

| Task | Interval | Responsibility |
|---|---|---|
| ECHO interrupt | on each edge | Stores the time of the rising and falling edge |
| `measure_task` | 60 ms, sensors alternate (each side every 120 ms, measured average 124 ms) | Trigger a sensor, compute and filter the distance, update the collision warning |
| `button_task` | 20 ms | Read the button, switch the modes |
| `buzzer_task` | 20 ms | Beeping by distance, STOP tone, collision alarm |
| `light_task` | 50 ms | Hazard LEDs blinking |
| `display_task` | 150 ms pause (≈ 170 ms with drawing) | Redraw the screen |

---

## Setup and usage

1. The Pico W needs the MicroPython firmware (on our lab board it was already installed). If it is missing, download the firmware for the **Raspberry Pi Pico W** ([download](https://micropython.org/download/RPI_PICO_W/)), hold BOOTSEL, connect USB and copy the `.uf2` file to the `RPI-RP2` drive.
2. Wire the components according to the [schematic](#schematic) and the [pin assignment](#pin-assignment).
3. Copy all files from [`src/`](src/) to the Pico, e.g. in Thonny: open each file and use *File → Save as → Raspberry Pi Pico* with the same name.
4. Reset the Pico (reconnect USB, or press **Ctrl+D** in the Thonny shell). [`main.py`](src/main.py) starts automatically.

Only built-in MicroPython modules are needed: `machine`, `time`, `framebuf`, `uasyncio`, `json`, `micropython`.

**Operation:** the display and the buzzer react to the closer obstacle automatically. Short press of the button mutes the buzzer, a long press (> 1 s) opens the STOP distance setting (see [Button](#button)).

**Tests:** each file in [`tests/`](tests/) can be run from Thonny (*Run*) with the class files saved on the Pico; the expected result is described at the top of the file.

---

## Testing

### Distance measurement

Left sensor, flat obstacle perpendicular to the sensor, readings printed by [`test_ultrasonic.py`](tests/test_ultrasonic.py), 17–18 raw readings at each distance. The distance was set only roughly with a tape measure, so the table mainly shows how much the readings vary when nothing moves.

| Distance (tape measure, approx.) | Mean | Min – max | Spread | Std. deviation |
|---|---|---|---|---|
| 5 cm | 5.32 cm | 5.16 – 5.75 cm | 0.58 cm | 0.16 cm |
| 10 cm | 10.19 cm | 10.10 – 10.27 cm | 0.17 cm | 0.06 cm |
| 20 cm | 20.94 cm | 20.65 – 21.20 cm | 0.55 cm | 0.23 cm |
| 50 cm | 49.34 cm | 49.25 – 49.43 cm | 0.17 cm | 0.05 cm |
| 100 cm | 98.65 cm | 98.30 – 99.28 cm | 0.98 cm | 0.33 cm |
| 150 cm | 150.00 cm | 148.96 – 151.40 cm | 2.44 cm | 0.69 cm |

- Up to 50 cm the readings vary by less than 0.6 cm, at 100 cm by about 1 cm and at 150 cm by about 2.4 cm, because the echo from a farther obstacle is weaker.
- The median filter removes single jumps: at 5 cm one raw reading of 5.75 cm did not get into the filtered value (5.30 cm).
- The display shows whole centimetres. Up to 50 cm the displayed value stays the same when the obstacle does not move; at 100–150 cm it changes by ±1 cm.


### Timing

Measured by [`test_timing.py`](tests/test_timing.py): the same measurement loop as `main.py` and a display redraw every 150 ms run together for 10 s. The test screen has the bars, two distances and a big `STOP` text, similar to the normal screen when the STOP distance is reached. Screens with more text, e.g. `PREPARE FOR CRASH`, take longer to draw, because the drawing time grows with the amount of rotated text. Three runs, values as min / average / max:

| Quantity | Planned | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|
| Left sensor period | 120 ms | 119.7 / 124.4 / 143.2 ms | 120.2 / 124.1 / 145.7 ms | 120.3 / 124.0 / 142.9 ms |
| Right sensor period | 120 ms | 119.8 / 124.4 / 143.1 ms | 120.1 / 124.3 / 145.7 ms | 120.2 / 124.0 / 141.9 ms |
| Display redraw period | 150 ms + drawing | 170.7 / 171.8 / 174.2 ms | 169.1 / 171.0 / 174.3 ms | 168.0 / 170.1 / 174.7 ms |
| Display draw + send | – | 20.9 / 21.6 / 24.4 ms | 19.1 / 20.7 / 24.4 ms | 17.9 / 19.6 / 24.4 ms |
| of it SPI send | ≈ 1.3 ms (504 B at 3.2 MHz) | 2.0 / 2.0 / 2.1 ms | 2.0 / 2.0 / 2.1 ms | 2.0 / 2.0 / 2.1 ms |

- Drawing one screen takes about 20 ms, of which sending it over SPI is only 2 ms. Most of the time is spent on the text rotated by 180°, which is drawn pixel by pixel in Python (`flip_text`).
- The uasyncio tasks take turns, so while the screen is being drawn the measurement task has to wait. One sensor period is then up to about 146 ms instead of 120 ms, on average 124 ms. This only delays the next reading; the measured distance is not affected, because the ECHO edges are timed in a hard interrupt.
- The display is redrawn every 150 ms pause + about 20 ms drawing, i.e. about 6 times per second.
- **Possible improvement:** each rotated character could be prepared only once, stored, and then copied to the screen with the built-in `blit()` (written in C) instead of the pixel-by-pixel loop in Python. This would shorten the drawing to a few ms. It was not done, because it could no longer be tested on the hardware.



### Edge cases

All cases were tested on the hardware.

| Situation | Expected | Result |
|---|---|---|
| Nothing in front of the sensor / no echo | `---` on the display, buzzer silent | ✓ as expected |
| Obstacle farther than 400 cm | `---` (out of range) | ✓ as expected |
| Sensor disconnected | `---` for that sensor, the other one keeps working | ✓ as expected |
| Obstacle very close to the sensor | below its minimum range about 2–3 cm, or `---` when there is no echo | ✗ different: closer than about 2 cm `---`; a little farther the value jumps between about 4 and 10 cm; from about 5 cm it measures correctly |
| Hand put in front of the sensor from the side | no collision warning (jump in distance is ignored) | ✓ as expected |
| Slow approach (normal parking) | only beeping, no collision warning | ✓ as expected |
| Fast approach up to the bumper | WARNING → DANGER → CRASH | ✓ as expected |


### Limitations

- Range of the HC-SR04 is 2–400 cm and its measuring angle is 15° (datasheet); in our measurement it reads reliably only from about 5 cm. Soft or strongly angled surfaces may not reflect enough sound.
- The speed of sound is taken as constant (343 m/s at 20 °C); without temperature compensation the error is about 0.18 % per °C.
- The rear collision warning is a small-scale model (see [Rear collision warning](#rear-collision-warning)).
- The display only receives data, so a disconnected display cannot be detected by the program.

---

## Documentation

The documentation of all classes, functions and coroutines is generated by [Sphinx](https://www.sphinx-doc.org/) from the docstrings in [`src/`](src/). The Sphinx source is in [`docs/`](docs/): [`conf.py`](docs/conf.py) (settings), [`index.rst`](docs/index.rst) (home page), [`usage.rst`](docs/usage.rst) (getting started) and one page per source file in [`docs/modules/`](docs/modules/).

Build it on a PC (Python 3) from the repository root:

```
pip install -r docs/requirements.txt
sphinx-build -b html docs docs/_build/html
```

or inside the `docs` folder with `make html` (Linux, macOS) or `make.bat html` (Windows). Then open `docs/_build/html/index.html`. The folder [`docs/_stubs/`](docs/_stubs/) contains empty stand-ins of the MicroPython-only modules (`machine`, `framebuf`, ...), so that the code can be imported on a PC.

---

## Poster and video

### Poster

<p align="center"><a href="Images/Poster.pdf"><img src="Images/Poster.png" alt="Project poster" width="100%" /></a></p>

Click the poster to open the A3 PDF.

### Video

https://github.com/user-attachments/assets/b361f52b-8adf-487e-a710-acbe254a5d97

---


## Progress

**Week 1** – Topic chosen, components selected, functionality and button control designed, pin assignment and timing plan drafted.

**Week 2** – First prototype tested on real hardware ([`tests/prototype.py`](tests/prototype.py)): one HC-SR04 sensor with the ECHO voltage divider, Nokia 5110 display, buzzer and button. The display showed the measured distance, the buzzer beeped faster as the obstacle got closer and the button muted the buzzer. Schematic and planned software structure added.

<p align="center"><img src="Images/week2_prototype.jpg" alt="Week 2 prototype" width="350" /></p>

**Week 3** – Code split into reusable classes in [`src/`](src/) with a test for each component in [`tests/`](tests/); the tests of the sensors, display, buzzer and button passed on real hardware. Main program with `uasyncio` tasks tested on hardware: both sensors measured alternately, distances and bars on the display, beeping by distance, mute. Then added: STOP distance setting (save / delete, stored in flash), new car-style display layout, smooth beeping by distance and the rear collision warning with hazard LEDs.

*Integration issues and fixes:*
- After stopping the program in Thonny, the display kept showing the last screen. The display and the buzzer are now switched off when the program ends.
- The first beeping used high tones that changed in steps, which sounded unnatural. Now the tone is constant (440 Hz) and only the pause between beeps changes smoothly, like in a car.

*Improvements over the prototype:* the distance is filtered by a median of the last 3 readings, and a 2 cm hysteresis keeps the bars and the sound from flickering at a border.

<p align="center"><img src="Images/week3_display.jpg" alt="Week 3 first display layout" width="350" /></p>


**Week 4** – The complete program tested on real hardware and everything works: distances from both sensors, the new car-style display layout with distance bars, bumper, tail lights and `MUTE`, smooth beeping by distance, the STOP distance setting (save / delete) and the rear collision warning with the hazard LEDs (warning, danger and crash levels). Documentation of all methods and coroutines completed (docstrings), the [Sphinx documentation](#documentation) added in [`docs/`](docs/) and the source of the display driver added.

*Integration issues and fixes:*
- The first Nokia 5110 module did not show anything at all; it most likely had badly soldered pins. It was replaced by another module, which works.
- With the bumper at the bottom and the distances at the top, the screen looked more like a front parking sensor and was hard to read in the model. The display is therefore mounted upside down and all text is drawn rotated by 180°, while the graphics stay the same (see the photo before the change and the [display screens](#display) after it).

<p align="center"><img src="Images/week4_display.jpg" alt="Week 4 display before the text rotation" width="350" /></p>

**Week 5** – Distance and timing measured on real hardware (see [Testing](#testing)). The readings vary by less than 0.6 cm up to 50 cm, and the sensor measures reliably from about 5 cm. The timing test showed that drawing one screen takes about 20 ms, mostly because of the rotated text drawn pixel by pixel; it can delay the next measurement by up to about 25 ms, but it does not affect the measured distance. The poster and the demo video were finished (see [Poster and video](#poster-and-video)).

<p align="center">
  <img src="Images/week5_prototype.jpg" alt="Final prototype" width="24%" />
  <img src="Images/week5_display.jpg" alt="Real display: left 19 cm, right 92 cm, buzzer muted" width="24%" />
  <img src="Images/week5_crash.jpg" alt="Prototype after a detected crash" width="24%" />
  <img src="Images/week5_measurement.jpg" alt="Distance measurement with a tape measure" width="24%" />
</p>
<p align="center"><sub>Final prototype · real display (19 cm / 92 cm, muted) · detected crash · distance measurement</sub></p>
