# STATUS

Release CI follow-up: use the supported macOS 15 runner; GitHub cancelled
the macOS 14 jobs before execution because that runner configuration is no longer
supported. The published version tag is unchanged. Follow-up import formatting and a
small serial-opener cleanup satisfy the newer hosted Ruff defaults without
changing driver behavior.

> Truthful, or it's worthless. Any commit that changes behavior updates
> this file in the same commit — see `CONVENTIONS.md` → "STATUS stays
> truthful."

## Release 0.2.0 — December 2, 2026

Publishes the committed hardware work with the package and release marker at
0.2.0. Implemented functionality includes calibrated panel conversion, mounting
transforms, resilient frame-stream reading, the serial display driver and the
`python -m jaeger_hardware.display.drive` command with dry-run operation. These supersede the
initial display-driver limitation in the historical entry below.

Validation: 17 tests passed; full Ruff checks passed after test formatting fixes.
A clean wheel builds without bytecode. The module still has no JaegerOS bus node
or module.yaml, and this release does not claim physical-device qualification.

## Initial state — November 30, 2026

- **Repo:** `jaeger-module-hardware` (JaegerHardware, `jaeger_hardware`)
  — the hardware side of a Jaeger robot.
- **Version:** 0.1.0 (`jaeger_hardware/__init__.py`).
- **JaegerOS pin:** none yet. Nothing imports `jaeger_os`; the pin lands
  with the first bus node.

### Works

- `jaeger_hardware.display.panel`: `Calibration` (size, fps, brightness,
  gamma, colour order, validated) and `convert()`, which letterboxes a
  stream frame into the panel, box-averages it down, applies gamma then
  brightness, and reorders colours. Copied from Mochi's `hardware/panel.py`.
- `jaeger_hardware.display.stream.panel_stream()`: turns the universal
  stream's wire frames into wire frames at the panel's size, reading the
  calibration again for each frame. Copied from Mochi's
  `interfaces/screen/hardware.py`, with the avatar lookup left to the caller.
- Tests: `pytest` (9 tests, from Mochi's `dev/tests/test_hardware_output.py`
  plus one for the stream).

### Not yet here (planned)

- **Mochi still has its own copy.** Mochi's `hardware/` and
  `interfaces/screen/hardware.py` have not been switched to import this
  module. Until they are, a fix in one is made in the other.
- **Display drivers:** nothing yet writes bytes to a real panel (SPI, serial,
  HUB75, LED ring). JP01's matrix driver is the first candidate.
- **Bus node and `module.yaml`:** no `driver`-kind node consuming
  `/act/display/frame` yet, so JaegerOS cannot discover this module.
- **Standalone runner** (`python -m jaeger_hardware`): not written; it needs a
  driver to have anything to show.
