"""Mounting, reading a stream by its address, and the serial panel: checked without a panel on the bench."""

import struct
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from PIL import Image

from jaeger_hardware.display import Calibration, SerialPanel, convert, frames
from jaeger_hardware.display.drive import run
from jaeger_hardware.display.serial_panel import line

CORNERS = Image.new("RGB", (2, 2))
CORNERS.putdata([(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255)])  # red green / blue white


def corners(**mounting):
    out = convert(CORNERS.tobytes(), (2, 2), Calibration(width=2, height=2, **mounting))
    return [tuple(out[i : i + 3]) for i in range(0, 12, 3)]


RED, GREEN, BLUE, WHITE = (255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255)


def test_a_panel_mounted_turned_or_mirrored_shows_the_picture_upright():
    assert corners() == [RED, GREEN, BLUE, WHITE]
    assert corners(rotate=90) == [BLUE, RED, WHITE, GREEN]  # a quarter turn clockwise
    assert corners(rotate=180) == [WHITE, BLUE, GREEN, RED]
    assert corners(rotate=270) == [GREEN, WHITE, RED, BLUE]
    assert corners(flip=True) == [GREEN, RED, WHITE, BLUE]
    for bad in (dict(rotate=45), dict(flip="yes")):
        with pytest.raises(ValueError):
            Calibration(**bad)


def test_a_wide_panel_mounted_on_its_side_is_not_stretched():
    square = Image.new("RGB", (8, 8), (255, 255, 255)).tobytes()
    out = Image.frombytes("RGB", (4, 2), convert(square, (8, 8), Calibration(width=4, height=2, rotate=90)))
    lit = [(x, y) for y in range(2) for x in range(4) if out.getpixel((x, y)) != (0, 0, 0)]
    assert lit == [(1, 0), (2, 0), (1, 1), (2, 1)]  # a 2 x 2 square in the middle, as on the upright panel


def test_a_panel_that_is_gone_is_said_not_fed_for_ever():
    class Dead:
        def write(self, data):
            raise OSError("device not configured")

        def close(self):
            pass

    panel = SerialPanel("x", 1, 1, 1, opener=lambda p, b: Dead())
    with pytest.raises(ConnectionError, match="30 in a row"):
        for _ in range(40):
            panel.show(b"\x00\x00\x00")
    assert panel.dropped == 30


def test_a_frame_goes_down_the_line_as_the_matrix_command():
    assert line(bytes([255, 0, 16, 1, 2, 3])) == b"FM[ff0010010203]\n"


class Port:
    def __init__(self, fail_on=()):
        self.written, self.closed, self.fail_on = [], False, set(fail_on)

    def write(self, data):
        if len(self.written) + 1 in self.fail_on:
            self.written.append(None)
            raise OSError("write timeout")
        self.written.append(data)

    def close(self):
        self.closed = True


def test_the_serial_panel_refuses_a_wrong_sized_frame_and_drops_one_the_line_would_not_take():
    port = Port(fail_on={2})
    panel = SerialPanel("/dev/nowhere", 115200, 1, 2, opener=lambda p, b: port)
    with pytest.raises(ValueError, match="1 x 2"):
        panel.show(b"\x00" * 5)
    for _ in range(3):
        panel.show(b"\x01\x02\x03\x04\x05\x06")
    assert (panel.sent, panel.dropped) == (2, 1) and port.written[0] == b"FM[010203040506]\n"
    panel.close()
    assert port.closed


@pytest.fixture
def stream():
    """A tiny server giving three 2 x 1 frames (the first empty, as a stream is before its first picture), then ending."""
    body = struct.pack("<HHI", 0, 0, 0) + b"".join(struct.pack("<HHI", 2, 1, n) + bytes([n] * 6) for n in (1, 2))

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body + (b"\x02\x00\x01\x00" if self.path == "/cut" else b""))

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def test_frames_are_read_from_an_address_and_empty_ones_skipped(stream):
    assert list(frames(stream + "/", attempts=1)) == [(2, 1, 1, bytes([1] * 6)), (2, 1, 2, bytes([2] * 6))]
    assert len(list(frames(stream + "/cut", attempts=1))) == 2  # a stream cut mid-frame gives what was whole


def test_an_app_that_is_not_up_is_waited_for_not_crashed_on():
    waits = []
    assert list(frames("http://127.0.0.1:9/", attempts=3, wait=waits.append, timeout=1)) == []
    assert waits == [2.0, 2.0]


def test_driving_a_panel_from_a_stream_and_refusing_one_of_another_size(stream):
    port = Port()
    assert run(stream + "/", SerialPanel("x", 1, 2, 1, opener=lambda p, b: port), attempts=1) == 2
    assert port.written == [b"FM[010101010101]\n", b"FM[020202020202]\n"]
    with pytest.raises(ValueError, match="2 x 1 and the panel is 64 x 64"):
        run(stream + "/", SerialPanel("x", 1, 64, 64, opener=lambda p, b: Port()), attempts=1)
