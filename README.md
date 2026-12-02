<h1 align="center">JaegerHardware</h1>

<p align="center">
  <em>The hardware side of the stream for JaegerOS robots: calibrated panel conversion and display drivers, with the robot's own values left as knobs.</em>
</p>

<p align="center">
  <a href="https://github.com/JenkinsRobotics/jaeger-module-hardware/releases"><img src="https://img.shields.io/badge/version-0.2.0-2EA44F?style=for-the-badge" alt="Version"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-2EA44F?style=for-the-badge" alt="License"></a>
  <img src="https://img.shields.io/badge/python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+">
</p>

---

## What it is

JaegerHardware turns what a Jaeger robot produces into what its real hardware
needs. Today that means displays: the animation engine draws every avatar into
one universal stream, and this module converts that stream for a physical
panel, covering its size and shape, brightness, gamma and LED colour order.

The split:

| Repo | Owns |
|---|---|
| [jaeger-module-animation](https://github.com/JenkinsRobotics/jaeger-module-animation) | Reading packs, drawing any look, the stream |
| [jaeger-module-agent](https://github.com/JenkinsRobotics/jaeger-module-agent) | The standard robot app: screen, launcher, agent, voice |
| **jaeger-module-hardware** | Panel conversion, the hardware stream, display drivers |
| A robot (Mochi, JP01) | Which pack, which panel, its calibration values |

The module knows no persona and no pack. It reads the stream's wire format, so
it does not import the renderer or the agent.

## Status

Implemented: panel conversion/mounting, resilient stream reading, serial-panel
output and a drive command with a dry-run mode. A JaegerOS bus node and physical
panel qualification remain planned.
See [`dev/docs/reality/STATUS.md`](dev/docs/reality/STATUS.md).

## Install

```bash
git clone https://github.com/JenkinsRobotics/jaeger-module-hardware.git
cd jaeger-module-hardware
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Use

```python
from jaeger_hardware.display import Calibration, convert, panel_stream

cal = Calibration(width=64, height=64, brightness=0.6, gamma=2.2, order="GRB")
panel_bytes = convert(rgb, (512, 512), cal)          # one frame -> 64 x 64 x 3 bytes

for wire in panel_stream(channel.read(), lambda: cal):  # a whole stream, recalibrated per frame
    driver.write(wire[8:])
```

## Layout

```
jaeger_hardware/
├── display/
│   ├── panel.py     ← Calibration + convert(): one frame for one panel
│   └── stream.py    ← panel_stream(): the universal stream, converted per frame
└── tests/
```

Each kind of hardware gets its own subpackage beside `display/` when it arrives.

## Development

Follow [`CONVENTIONS.md`](CONVENTIONS.md): no doc describes behaviour the code
does not have yet (mark it planned), and `STATUS.md` changes in the same commit
as the behaviour it describes.

## License

[Apache-2.0](LICENSE) © Jenkins Robotics
