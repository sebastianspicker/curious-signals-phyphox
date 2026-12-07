# Architecture

<!-- markdownlint-disable MD013 -->

Curious Signals is a repository of teaching artifacts, not a deployed service or
a single application. It maintains an Arduino and phyphox classroom kit, a
separate astronomy experiment collection, and a static browser preview. The
Python package in `src/curious_signals/` exists only to build and verify those
deliverables; nothing at runtime depends on it.

## System overview

```mermaid
flowchart LR
    Contract["protocol/contract.json<br/>shared BLE and mode contract"]
    Firmware["Arduino firmware<br/>original Nano 33 BLE Sense"]
    CoreSource["Core phyphox sources<br/>src/phyphox/"]
    Tooling["Repository tooling<br/>src/curious_signals/"]
    CoreArtifacts["Seven generated experiments<br/>experiments/*.phyphox"]
    Astronomy["Eight hand-edited astronomy experiments"]
    App["phyphox mobile app"]
    Preview["Static deterministic preview<br/>demo/"]
    Browser["Web browser"]
    Tests["Contract and behavior tests<br/>maintained outside this repository"]

    Contract -. conformance rules .-> Firmware
    Contract -. source and artifact rules .-> CoreSource
    CoreSource --> Tooling --> CoreArtifacts --> App
    Firmware -->|BLE samples and mode selection| App
    Astronomy --> App
    Preview --> Browser
    Contract --> Tests
    Firmware --> Tests
    CoreSource --> Tests
    CoreArtifacts --> Tests
    Preview --> Tests
```

The dashed edges are conformance expectations, not imports. The firmware, the
experiment files, and the preview never load the JSON contract at runtime; each
duplicates the few values it needs, and checks derived from the contract stop
those copies from drifting apart:

- **Firmware:** the sketch stays one self-contained `.ino` that teachers can
  copy into the Arduino IDE; `make validate` checks its UUID, device-name,
  timing, frame-size and mode literals against `protocol/contract.json`.
- **Core experiments:** `make validate` checks sources and generated files
  against the parsed contract (UUIDs, offsets, conversions, mode per filename).
- **Preview:** keep the modes and channel shapes in the preview data module in step
  with the contract.

## Components and ownership

| Path | Responsibility | Runtime or distribution boundary |
| --- | --- | --- |
| `protocol/contract.json` | Device identity, UUIDs, frame encoding, timing, modes, channel meanings, and core filenames | Normative repository contract; not deployed |
| `arduino/phyphox_ble_sense/` | Sensor acquisition, mode selection, BLE service, and notifications | Independently compiled and flashed firmware |
| `src/phyphox/` | Seven editable core experiment definitions and local XInclude fragments | Generator inputs; not distributed directly |
| `experiments/*.phyphox` | Seven generated, importable core experiments | Tracked distributable artifacts |
| `experiments/astronomy/` | Eight directly maintained astronomy experiments | Independent importable artifacts |
| `experiments/drafts/` | Twenty-eight directly maintained additional drafts | Separate draft category; actual acquisition identified per file |
| `demo/` | Deterministic example traces for the core mode shapes | Static browser content; not a BLE client |
| `arduino/toolchain.json` | Pinned board core, sensor libraries, and FQBN | Firmware build reproducibility contract |
| `src/curious_signals/` | Contract parsing, XML generation, validation, parity, bundling, and Arduino provisioning/compilation | Internal contributor tooling |
| `scripts/secret-scan.sh` | Credential-pattern scan behind `make security` | Contributor and CI guardrail |
| `scripts/check_experiment_math.py` | Focused XML analysis interpreter and independent scientific regression fixtures | Software verification behind `make validate`; no runtime dependency |

The astronomy collection may use phone sensors, TI SensorTags, Bluetooth HID, or
supported Owon multimeters. It has no dependency on the Arduino protocol and
never enters the core generator.

Additional drafts may use the existing Nano protocol, external sensor protocols
or explicitly entered observations. `scripts/check_drafts.py` validates their
coverage, structural references and acquisition contracts, then calls
five focused XML fixture groups.

## Runtime data flow

What happens when a student opens a core experiment (here
`pressure_plot_v1-2.phyphox`, mode 4) and connects to the board:

```mermaid
sequenceDiagram
    autonumber
    actor S as Student
    participant app as phyphox app
    participant fw as Firmware loop()
    participant sens as Board sensors
    S->>app: Open experiment, pick phyphox-sense
    app->>fw: BLE connect
    Note over fw: BLE.central() found,<br/>device time restarts
    app->>fw: Write config: float32 4.0
    fw->>fw: pollConfigCharacteristic()<br/>setModeFromConfig()
    app->>fw: Subscribe to data
    loop every 50 ms while connected
        fw->>sens: readChannels(mode)
        sens-->>fw: values or NaN
        fw--)app: Notify 20 bytes: t, CH2..CH5
    end
    app-->>S: Graphs and readouts
```

Each experiment hard-codes its mode in a `<config>` output and maps the five
data offsets to `CH1`–`CH5` through the shared include; `CH0` is the phone's
receive time (step 8). The firmware starts streaming as soon as a subscription
exists (step 5): it does not know whether the student has pressed play. When
phyphox writes the config and subscribes (steps 3 and 5) is phyphox app
behaviour (`subscribeOnStart="false"`), inferred from the phyphox file format
rather than from code in this repository.

Where in the code:

- [arduino/phyphox_ble_sense/phyphox_ble_sense.ino](../arduino/phyphox_ble_sense/phyphox_ble_sense.ino):
  `loop()`, `pollConfigCharacteristic()`, `setModeFromConfig()`, `readChannels()`, `sendSample()`
- [src/phyphox/pressure_plot_v1-2.phyphox.xml](../src/phyphox/pressure_plot_v1-2.phyphox.xml):
  the `<bluetooth>` input and `<config>` output
- [src/phyphox/includes/bluetooth_outputs_ch1_ch5.xml](../src/phyphox/includes/bluetooth_outputs_ch1_ch5.xml):
  byte offsets and `float32LittleEndian` conversion

The firmware advertises as `phyphox-sense`. A connected app picks one active
mode by writing to the configuration characteristic. While it is subscribed to
data, the firmware samples only that mode and notifies device time plus four
mode-dependent channels, no faster than every 50 ms.

Mode writes that are reserved, invalid, non-finite, or the wrong size leave the
active mode unchanged, and sensor values that are unavailable are encoded as
`NaN`. BLE polling, configuration, and the 50 ms schedule keep running even with
no subscriber; only sensor acquisition and frame packing are skipped. The
configuration characteristic keeps five bytes of private backing storage so it
can detect oversized writes that ArduinoBLE would otherwise truncate. Only an
exactly four-byte value is decoded, and every handled write restores the
four-byte readback. That extra storage byte is not a protocol field.

Every board shares the same name and UUIDs. The protocol carries no unique board
identifier, pairing policy, authorization layer, or application-level
encryption, so operate one intended board within discovery range. The repository
does not claim multi-board selection or any form of access control.

The static preview runs separately. It renders fixed deterministic example
traces in a browser and makes no Bluetooth, sensor, network, or storage calls.
It illustrates the hardware and data shapes.

## Build and artifact flow

`make` is the contributor-facing interface. It invokes the internal Python
module for generation, validation, parity checks, and bundling.

```mermaid
flowchart LR
    Contract["Protocol contract"]
    Sources["Core XML sources and includes"]
    Preflight["Contract, inventory,<br/>and XInclude checks"]
    Expand["xmllint XInclude expansion<br/>and metadata stripping"]
    Validate["Temporary rendered XML validation"]
    Artifacts["Tracked core experiments"]
    Parity["Temporary rebuild and byte comparison"]
    Bundle["Deterministic ZIP"]

    Contract --> Preflight
    Sources --> Preflight --> Expand --> Validate
    Validate --> Artifacts
    Validate --> Parity
    Validate --> Bundle
```

Generation validates every input and every rendered result before it writes any
destination. XInclude references may resolve only to repository-owned files
under `src/phyphox/includes/`. URLs, absolute paths, parent traversal, query or
fragment components, missing files, and resolved symlink escapes are all
rejected before `xmllint` runs.

`make build` is the intentional mutation path for the seven tracked core
artifacts. `make check-generated` builds in a temporary directory and compares
those files byte for byte. `make bundle` also builds in isolation, then writes
`phyphox-experiments.zip` with stable names, permissions, ordering, and
timestamps. Astronomy files and the preview are not part of that bundle.

## Toolchain and trust boundaries

- Python 3.11 or newer plus `defusedxml` run the repository tooling; `xmllint`
  does XML syntax checks and XInclude expansion.
- `make provision` needs the network: it updates the Arduino package index and
  installs the board core and libraries pinned in
  `arduino/toolchain.json`. `make compile` then verifies those installed
  versions and compiles without installing anything. The full `make ci` gate
  provisions before compiling. None of those downloads are vendored, so hosted
  CI verifies the Arduino CLI checksum separately.
- The repository holds no runtime service configuration, persistence layer or
  credentials. Its only delivery paths are the two manually dispatched
  workflows shown under [Delivery](#delivery).
- Validation is structural and behavioral software evidence. It cannot prove a
  physical sensor, a BLE radio, an external circuit, mobile import and
  rendering, calibration, classroom safety, content provenance, or distribution
  rights.

Hosted job details and their local equivalents are in [ci.md](ci.md).

## Delivery

How the artifacts reach teachers and the preview reaches the web:

```mermaid
flowchart LR
    tag["v* tag on main"]
    rel["release.yml"]
    ghr["GitHub release"]
    app["phyphox app"]
    demo["demo/"]
    pages["pages.yml"]
    site["GitHub Pages"]

    tag -->|manual dispatch| rel
    rel -->|"validate, bundle,<br/>gh release create"| ghr
    ghr -.->|"latest/download URL or QR"| app
    demo -->|manual dispatch| pages
    pages -->|upload demo/ as is| site
```

`release.yml` refuses a tag that is not on the default branch, runs
`make validate` and `make check-generated`, then publishes the three ZIPs
(`make bundle`, the astronomy folder, the drafts folder) and every
`.phyphox` file under one flat namespace. `pages.yml` deploys `demo/` with no
build step. In `ci.yml`, only the security scan runs on every push; the XML
and Arduino jobs run on manual dispatch and Dependabot pull requests.

Where in the code:

- [.github/workflows/release.yml](../.github/workflows/release.yml),
  [.github/workflows/pages.yml](../.github/workflows/pages.yml),
  [.github/workflows/ci.yml](../.github/workflows/ci.yml)

## Tooling internals

`python -m curious_signals` is the only entry point, and Make is its only
supported caller. The package is organized by responsibility, and its
dependencies point one way:

```text
__main__ ──► generation ──► phyphox_xml ──► protocol
   │   │         │   └────► xmllint ──► xinclude
   │   │         └────────► xinclude
   │   └──► validation ──► generation, phyphox_xml, protocol, xmllint
   └──► arduino   (standard library only)
__main__, generation, validation ──► checkout (paths)
__main__, arduino, protocol, xmllint, generation, validation ──► ToolError
```

| Module | Owns |
| --- | --- |
| `checkout.py` | Every repository path, derived from one `Checkout` root |
| `protocol.py` | Reading `contract.json`, its schema errors, and the frozen `Protocol` model the rest of the tooling consumes |
| `xinclude.py` | The XInclude safety boundary enforced before `xmllint` runs |
| `xmllint.py` | Locating and running `xmllint`, XInclude expansion, and stripping generator-only metadata |
| `phyphox_xml.py` | Structural and protocol checks for core and astronomy experiment XML |
| `generation.py` | Render preflight, fail-closed rendering, `build`, `check-generated`, and `bundle` |
| `validation.py` | The complete non-mutating `make validate` sequence |
| `arduino.py` | Provisioning, pin verification, and compilation with `arduino-cli` |

`__main__` imports command modules lazily, so `make provision` and
`make compile` never need `defusedxml`. Every failure the command line reports is
a `ToolError`, which exits 2 without a traceback; validation findings exit 1.
New checks belong in the module that owns the artifact they inspect. Tests build
a disposable `Checkout` copy instead of patching module internals.

## Change invariants

- Change shared wire or mode facts in `protocol/contract.json`, update every
  affected concrete implementation (firmware, XML sources and includes, preview
  data, docs tables), and describe the compatibility impact. `make validate`
  checks the XML and the firmware literals against the contract; the preview is
  kept in step by hand here and by the maintainer's separate behaviour tests.
- Edit core experiments under `src/phyphox/` and rebuild their matching root
  artifacts. Generated root experiments never become source inputs.
- Edit astronomy files directly and retain English root content plus the German
  and French translations.
- Keep validation and parity checks non-mutating on checkout. Reach for
  `make build` only when you intend to update a generated artifact.
- Preserve the separation between independently usable artifacts. This project
  has no service, plugin, database, or framework extension layer.
