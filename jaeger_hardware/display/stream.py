"""The avatar's stream converted for a panel, as a stream of its own.

    for wire in panel_stream(channel.read(), lambda: Calibration(**settings["panel"])): ...

Takes wire frames from the universal stream and yields wire frames at the panel's size and in its colour order. A
display driver reads these and lights its panel. The calibration is read again for every frame, so a change made
while the robot runs shows at once.

From Mochi's interfaces/screen/hardware.py (November 30, 2026), with the avatar lookup left to the caller.
"""
import struct

from .panel import convert

# ponytail: the wire format is owned by jaeger_animation/avatar/stream.py (8 bytes: width, height as 16-bit, frame
# number as 32-bit, little-endian; then RGB rows). Read here with struct, not imported, so this module needs no
# renderer. If that format changes, this line changes with it.
HEAD = struct.Struct("<HHI")


def panel_stream(wires, calibration):
    """wires: wire frames from the stream. calibration: () -> Calibration."""
    for wire in wires:
        width, height, number = HEAD.unpack(wire[:HEAD.size])
        if not width:
            yield wire                                      # no picture yet
            continue
        cal = calibration()
        yield HEAD.pack(cal.width, cal.height, number) + convert(wire[HEAD.size:], (width, height), cal)
