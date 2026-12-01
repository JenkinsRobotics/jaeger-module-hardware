"""A panel on a serial line that takes whole frames as text: `FM[<RRGGBB for every pixel, row by row>]`.

    panel = SerialPanel("/dev/tty.usbmodem1101", baud=115200, width=64, height=64)
    panel.show(pixels)            # 64 x 64 x 3 bytes, already converted for the panel (panel.py)
    panel.close()

This is JP01's matrix controller's frame command (JP01_Firmware, avc01_driver/led_matrix.py: build_matrix_frame).
Any controller that speaks it works. The port and the baud rate are the robot's to say: they differ per board and
per cable, so neither has a default that could be mistaken for the truth. Not yet run against a physical panel.
"""


def line(pixels):
    """One frame as the bytes sent down the line."""
    return b"FM[" + pixels.hex().encode() + b"]\n"


class SerialPanel:
    def __init__(self, port, baud, width, height, opener=None):
        """opener: (port, baud) -> something with write(bytes) and close(); pyserial's Serial when not given."""
        if opener is None:
            import serial                       # pyserial, only when a real port is opened
            opener = lambda p, b: serial.Serial(p, b, write_timeout=1)   # noqa: E731
        self.width, self.height = width, height
        self.line = opener(port, baud)
        self.sent = self.dropped = 0

    def show(self, pixels):
        if len(pixels) != self.width * self.height * 3:
            raise ValueError(f"This panel takes {self.width} x {self.height} x 3 bytes, not {len(pixels)}")
        try:
            self.line.write(line(pixels))
            self.sent += 1
        except OSError:                          # the line is busy or timed out: this frame is dropped, the next is tried
            self.dropped += 1

    def close(self):
        self.line.close()
