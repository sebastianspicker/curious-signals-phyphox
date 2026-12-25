<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo/lockup-dark.svg">
    <img src="docs/images/logo/lockup.svg" alt="Curious Signals" height="48">
  </picture>
</h1>

[![ci](https://github.com/sebastianspicker/curious-signals-phyphox/actions/workflows/ci.yml/badge.svg)](https://github.com/sebastianspicker/curious-signals-phyphox/actions/workflows/ci.yml)
[![pages](https://github.com/sebastianspicker/curious-signals-phyphox/actions/workflows/pages.yml/badge.svg)](https://github.com/sebastianspicker/curious-signals-phyphox/actions/workflows/pages.yml)

> **Archived research project.** This repository is no longer maintained and is provided "as is", without warranty or support. It was part of a research project on classroom physics and astronomy experiments with an Arduino Nano 33 BLE Sense and phyphox. **Alternatives:** [phyphox](https://phyphox.org/), [Vernier Go Direct](https://www.vernier.com/go-direct), [PASCO wireless sensors](https://www.pasco.com/products/sensors). See [Alternatives](#alternatives).

Plug an original Arduino Nano 33 BLE Sense into a laptop, flash one sketch, and
read its sensors live in the [phyphox](https://phyphox.org) app on a phone. No
server, no account, and no mobile app to build.

> _Claude was used to polish and proof-read the code and documentation of this repository._

<details>
<summary>Status and limitations</summary>

**Project status: archived research project.** Curious Signals was part of a research
project on classroom physics and astronomy experiments with an Arduino Nano 33 BLE Sense
and phyphox. It is no longer maintained and is provided "as is".
The kit and analysis tools are reference implementations; review and test them before
reuse. Responsibility for adapting them to a particular apparatus and teaching context
lies with you. Draft app, BLE and apparatus checks remain outstanding where documented.
The firmware compiles with the pinned toolchain. Three of its changes have not been
bench-tested on hardware: the colour sensor re-armed after each read (RGBC on every
frame), the restart after a stalled Bluetooth link, and the fresh first
temperature reading after a pause.

**Disclaimer.** Review calibration, acquisition and interpretation limits for each experiment,
and validate the actual hardware and phyphox setup. Example workflows and lesson measurements
do not certify educational outcomes or establish instrument accuracy. You are responsible for
the apparatus, measurement decisions and classroom use.

</details>

This repository packages that workflow as a classroom kit: the firmware, seven
ready-to-import experiments, a separate astronomy collection that uses phone and
lab sensors on its own, and a web page that finds an experiment by topic and by
the equipment you have.

```mermaid
flowchart LR
  Nano[Nano 33 BLE Sense sensors] --> BLE[Bluetooth stream]
  BLE --> Phone[Readings in the phyphox app]
  Example[Fixed example traces] --> Page[Experiment finder in the browser]
```

**Experiment finder:** <https://sebastianspicker.github.io/curious-signals-phyphox/>

## What is in the box

| Part | What it gives you |
| --- | --- |
| **Arduino + phyphox kit** | Firmware for the original Nano 33 BLE Sense, plus seven importable experiments (`experiments/*.phyphox`) |
| **Astronomy collection** | Eight self-contained experiments for phone sensors, TI SensorTags, a Bluetooth HID mouse, or Owon multimeters (`experiments/astronomy/`) |
| **Additional drafts** | Twenty-eight experiment drafts covering optics, photometry, mechanics, external observations and hardware adapters (`experiments/drafts/`) |
| **Experiment finder** | A static page in English, German and French that lists all 43 experiments, opens them in phyphox by button or QR code, and shows example curves for the seven Arduino experiments (`demo/`) |

## Screenshot tour

Tick a topic and the equipment you have; the list then shows only what you can
run. Every experiment page says what you need and offers a button and a QR code
that open the file in phyphox. The links lead to the `main` branch on GitHub.

![The experiment finder at desktop width, with the topic and equipment filters, the experiment list and an acceleration chart](docs/images/preview-1440.png)

On a phone, the list and the selected experiment are shown one at a time:

<img src="docs/images/preview-390.png" alt="The experiment finder at mobile width" width="320">

The charts render fixed example traces, so what you see here is reproducible and
not recorded hardware data. **Play example** redraws a trace point by point.
Each mode has its own chart, units, and readouts:

| Acceleration (mode 1) | Light and RGB (mode 6) | Analog input (mode 9) |
| --- | --- | --- |
| ![Acceleration chart with x, y, z, and magnitude](docs/images/mode-1.png) | ![Light chart with ambient, red, green, and blue](docs/images/mode-6.png) | ![Analog input chart with A0, A1, and A2](docs/images/mode-9.png) |

## Get the experiments

The quickest way is the [experiment finder](https://sebastianspicker.github.io/curious-signals-phyphox/).

Until the first release is published, get the files from this repository: choose
**Code, Download ZIP** (this includes the Arduino sketch), or open a single file
under `experiments/` and use **Download raw file**. Once a release is published,
you do not need the repository: each
[GitHub release](https://github.com/sebastianspicker/curious-signals-phyphox/releases/latest)
carries:

- `phyphox-experiments.zip`: the seven Arduino experiments;
- `astronomy-experiments.zip`: the eight astronomy experiments and their
  single-sensor variants;
- `curious-signals-draft-experiments.zip`: the twenty-eight draft experiments
  (not yet tested in the phyphox app or on hardware);
- every `.phyphox` file on its own, and the licence texts.

Open a downloaded `.phyphox` file with phyphox on the phone, or turn a file's
link into a QR code and scan it from phyphox. Links of the form
`https://github.com/sebastianspicker/curious-signals-phyphox/releases/latest/download/pressure_plot_v1-2.phyphox`
always point at the newest release.

## Flash the firmware

1. In the Arduino IDE **Boards Manager**, install **Arduino Mbed OS Nano
   Boards** 4.5.0.
2. In the **Library Manager**, install ArduinoBLE 1.5.0, Arduino_LSM9DS1 1.1.1,
   Arduino_HTS221 1.0.0, Arduino_LPS22HB 1.0.2, and Arduino_APDS9960 1.0.4.
   These are the versions pinned in `arduino/toolchain.json` and checked by CI.
3. Open `arduino/phyphox_ble_sense/phyphox_ble_sense.ino`, choose the board
   **Arduino Nano 33 BLE** (the same entry covers the original Sense), pick the
   board's port, and upload the sketch.
4. Put one of the seven experiment files on a phone or tablet (see
   [Get the experiments](#get-the-experiments)).
5. Open it in phyphox, allow Bluetooth, select `phyphox-sense` and start the
   experiment.

Prefer the command line? Install
[arduino-cli](https://arduino.github.io/arduino-cli/) first (CI uses 1.4.1) and find
the port with `arduino-cli board list`; on macOS it looks like `/dev/cu.usbmodem…`.

```sh
make provision   # install the pinned board core and libraries (uses the network)
make compile     # verify the installed pins and compile
arduino-cli upload -p /dev/ttyACM0 \
  --fqbn arduino:mbed_nano:nano33ble arduino/phyphox_ble_sense
```

`make provision` is the only step that downloads packages. `make compile` checks
the installed versions and builds; it never installs anything or touches a
connected board.

The firmware targets the original Nano 33 BLE Sense (LSM9DS1, HTS221, LPS22HB,
APDS9960). The Rev2 board is not supported.

## The seven core experiments

The firmware advertises as `phyphox-sense`. Each experiment selects one sensor
mode and receives five little-endian `float32` values per BLE notification:
device time, then four mode-dependent channels.

| Mode | Experiment file | Measurement |
| --- | --- | --- |
| 1 | `accelerometer_plot_v1-2.phyphox` | x, y, z, magnitude |
| 2 | `gyroscope_plot_v1-2.phyphox` | x, y, z, magnitude |
| 3 | `magnetometer_plot_v1-2.phyphox` | x, y, z, magnitude |
| 4 | `pressure_plot_v1-2.phyphox` | pressure |
| 5 | `temperature_plot_v1-2.phyphox` | temperature, humidity |
| 6 | `light_plot_v1-2.phyphox` | clear, red, green, blue |
| 9 | `analog_input_plot_v1-2.phyphox` | A0, A1, A2 |

Modes 7 and 8 are reserved. Channels a mode cannot produce are sent as `NaN`.

The importable files in `experiments/` are generated. Edit the sources in
`src/phyphox/` and rebuild, rather than changing the root files by hand.

All seven include translated setup instructions and editable calibration
controls. Original readings, corrected values, settings, and both device and
Bluetooth receive timestamps can be exported. See the
[calibration guide](src/phyphox/README.md#calibration-and-physical-setup) for the
measurement models and physical preparation each sensor needs.

## The astronomy collection

`experiments/astronomy/` is a separate, hand-maintained set of eight activities
covering reflected light, comparative warming, thermal response to distance,
pressure, pressure and temperature trends, tidal locking, and transit light
curves. They run on phone sensors, TI SensorTags, a Bluetooth HID mouse, or
supported Owon multimeters, and they never touch the Arduino firmware.

`owon_digital_multimeter-debug.phyphox` is an integration helper rather than a
standalone lesson, so its name is not a sign that it can be deleted.

phyphox records only when every Bluetooth device named in a file is connected.
`experiments/astronomy/single-source/` therefore holds generated variants for
one sensor each: transit with the phone, a SensorTag or an Owon meter, and
reflected light and air pressure with the phone alone.

Every astronomy file keeps English as the root locale and ships German and
French translations. The [astronomy companion](docs/ASTRONOMY_EXPERIMENTS_COMPANION.md)
explains what each activity measures and where its interpretation stops.

The revised activities use separate sensor time axes, baseline-based thermal
comparisons, dark/reference optical ratios and signed infrared temperatures.
Transit analysis selects one input explicitly and reports threshold-based
timing from the available complete events. Setup guidance describes the
mounting, illumination, equilibration and reference measurements needed before
interpreting those results physically.

## Additional experiment drafts

The draft collection adds twenty-eight phyphox experiments.
Start with detector characterization, RGB transmission, Nano transit, exomoons
and starspot crossings. The collection also covers Malus' law, seasons, mechanics,
external observation tables and legacy hardware adapters.

Drafts have their own phyphox category and are hand-maintained under
`experiments/drafts/`. Software checks are included; native app,
BLE and apparatus validation remain outstanding. Run `make check-drafts` to
check them locally.

## Build and verify

The internals are a Python package you never have to import. `make` is the
interface:

```sh
make lint             # Ruff lint and format checks, ShellCheck
make validate         # protocol, XML, and scientific analysis regression fixtures
make check-experiment-math  # run the numerical/cycle fixtures separately
make check-generated  # non-mutating byte parity check
make build            # rewrite the generated experiments and demo/catalog.js
make provision        # install pinned Arduino packages (network)
make compile          # check installed pins and compile, no installs or upload
make security         # credential-pattern scan
make ci               # every gate above except build; provisions, so needs network
make bundle           # deterministic core experiment ZIP
```

Requirements: Make, Bash, Git, Python 3.11+, `xmllint`, ShellCheck for `make lint`, `arduino-cli` for firmware compilation,
and `ripgrep` for the security scan.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

To build into a temporary directory without touching tracked artifacts:

```sh
PYTHONPATH=src python3 -m curious_signals build --output /tmp/phyphox-output
```

## The BLE contract

- Device and local name: `phyphox-sense`.
- Data characteristic: notify-only, 20 bytes, five little-endian `float32`
  values.
- Config characteristic: readable/writable, one little-endian `float32` mode.
- Minimum notification interval: 50 ms.
- Unavailable sensor channels are sent as `NaN`.

`protocol/contract.json` is the normative record of the device name, UUIDs,
frame encoding, mode numbers, channel meanings, and filenames. The firmware, the
experiment XML, and the page are concrete implementations. `make validate`
checks the firmware literals and the experiment XML against that record, and
`make check-generated` does the same for the modes in `demo/fixtures.js`.

Know the limits before you build a lesson around it:

- Every board uses the same name and UUIDs, so you cannot tell two boards apart.
- If BLE initialization fails, the orange LED blinks three times, pauses, and
  repeats while the sketch keeps retrying. A serial monitor at 115200 baud shows
  which sensors started; see the
  [firmware notes](arduino/phyphox_ble_sense/README.md#diagnostics).
- The checks in this repository are software checks. They cannot confirm real
  sensor readings, radio behavior, analog wiring, calibration, whether phyphox
  imports and renders a file, content rights, or classroom safety.

## Repository layout

| Path | Responsibility |
| --- | --- |
| `protocol/contract.json` | Normative cross-component protocol and mode data |
| `arduino/phyphox_ble_sense/` | Firmware and hardware notes |
| `arduino/toolchain.json` | Pinned board core, sensor libraries, and FQBN |
| `src/phyphox/` | Editable core experiment sources |
| `experiments/*.phyphox` | Generated importable core artifacts |
| `experiments/astronomy/` | Hand-edited astronomy collection |
| `experiments/astronomy/single-source/` | Generated single-sensor variants |
| `experiments/drafts/` | Additional experiment and adapter drafts |
| `demo/` | Static experiment finder with example curves |
| `src/curious_signals/` | Internal build and validation package |
| `scripts/` | Scientific XML checks, page catalogue, Markdown link check and credential scan |

Start with [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the dependency rules
and the reasoning behind them, [CONTRIBUTING.md](CONTRIBUTING.md) for the
day-to-day workflows, and [docs/ci.md](docs/ci.md) for what runs in CI.

## Alternatives

These projects are maintained and cover similar classroom sensor experiments.

| Project | What it is | Type | Link |
| --- | --- | --- | --- |
| phyphox | Smartphone sensors as physics experiments (RWTH Aachen) | open source | <https://phyphox.org/> |
| Vernier Go Direct | Wireless and USB classroom science sensors | commercial | <https://www.vernier.com/go-direct> |
| PASCO wireless sensors | Bluetooth classroom physics sensors | commercial | <https://www.pasco.com/products/sensors> |

## License

Terms differ by component:

| Component | License | Text |
| --- | --- | --- |
| Core experiments: `src/phyphox/` and the generated `experiments/*.phyphox` | LGPL-3.0-or-later (each source and generated file's header says "LGPL-3.0+"; the include fragments follow the files they expand into) | [COPYING.LESSER](COPYING.LESSER) together with [LICENSE](LICENSE) |
| Page fonts in `demo/fonts/` | SIL Open Font License 1.1 | `demo/fonts/OFL-*.txt` |
| Astronomy collection: `experiments/astronomy/` | GPL-3.0-or-later, matching phyphox; stated in each file's header | [LICENSE](LICENSE) |
| Additional drafts: `experiments/drafts/` | GPL-3.0-or-later; the PocketLab adaptation stays GPL-3.0 like its source; colour-temperature adaptation retains LGPL-3.0-or-later attribution | [LICENSE](LICENSE); the colour-temperature draft also [COPYING.LESSER](COPYING.LESSER) |
| Everything else: firmware, tooling, scripts, page code, and documentation | GPL-3.0 | [LICENSE](LICENSE) |

The LGPL is a set of additional permissions on top of the GPL, which is why the
core experiments need both texts. Attribution for the core experiments lives in
[src/phyphox/README.md](src/phyphox/README.md).

The astronomy experiments were written by Sebastian J. Spicker at the Astrolab,
University of Cologne. The icons of the astronomy experiments and drafts were
drawn for this repository. The icons of the seven core experiments are
unchanged from the original files.
