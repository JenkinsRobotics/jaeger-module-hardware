# controllers/ — per-controller code (the spinal-cord tier)

Each compute unit gets its own dir: a bare MCU (Teensy/ESP32/Arduino — flashed
firmware + flash tooling + protocol), an SBC co-processor (Jetson — a program),
or the host itself. Hard real-time and direct-hardware logic live HERE, below
the framework, owned by whoever owns the device: the WORKSPACE for
board-specific controllers (this robot's pinouts/wiring/channel map), or a
DRIVER MODULE's controllers/ dir when the controller+protocol is reusable
(second-consumer rule). Example (JP01): cc01 (Mac host), mc01 (motion MCU),
avc01 (light/AV MCU), vcc01 (Jetson vision/audio co-processor).
