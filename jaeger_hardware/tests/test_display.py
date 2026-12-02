"""Converting the stream for a panel. From Mochi's dev/tests/test_hardware_output.py (November 30, 2026)."""

import pytest
from PIL import Image

from jaeger_hardware.display import Calibration, convert, curve, panel_stream
from jaeger_hardware.display.stream import HEAD


def solid(size, colour):
    return Image.new("RGB", size, colour).tobytes()


def test_a_frame_is_averaged_down_to_the_panel():
    left_red_right_blue = Image.new("RGB", (8, 4), (255, 0, 0))
    left_red_right_blue.paste((0, 0, 255), (4, 0, 8, 4))
    out = convert(left_red_right_blue.tobytes(), (8, 4), Calibration(width=2, height=1))
    assert out == bytes([255, 0, 0, 0, 0, 255])
    checker = Image.new("RGB", (2, 2), (0, 0, 0))
    checker.putpixel((0, 0), (255, 255, 255))
    checker.putpixel((1, 1), (255, 255, 255))
    assert convert(checker.tobytes(), (2, 2), Calibration(width=1, height=1)) in (
        bytes([127] * 3),
        bytes([128] * 3),
    )  # averaged, not one pixel picked


def test_a_wide_frame_is_letterboxed_not_stretched():
    out = convert(solid((8, 4), (255, 255, 255)), (8, 4), Calibration(width=4, height=4))
    rows = [out[i * 12 : (i + 1) * 12] for i in range(4)]
    assert rows[0] == bytes(12) and rows[3] == bytes(12) and rows[1] == rows[2] == bytes([255] * 12)


def test_brightness_gamma_and_colour_order():
    grey = solid((1, 1), (128, 128, 128))
    assert convert(grey, (1, 1), Calibration(width=1, height=1, brightness=0.5)) == bytes([64] * 3)
    assert convert(grey, (1, 1), Calibration(width=1, height=1, gamma=2.2))[0] == round(255 * (128 / 255) ** 2.2)
    assert convert(solid((1, 1), (10, 20, 30)), (1, 1), Calibration(width=1, height=1, order="GRB")) == bytes(
        [20, 10, 30]
    )
    assert curve(Calibration(brightness=0))[255] == 0 and curve(Calibration())[255] == 255


@pytest.mark.parametrize("bad", [{"width": 0}, {"brightness": 1.5}, {"gamma": 0}, {"order": "XYZ"}, {"fps": 0}])
def test_a_calibration_that_is_not_a_panel_is_refused(bad):
    with pytest.raises(ValueError):
        Calibration(**bad)


def test_the_stream_comes_out_at_the_panels_size_and_reads_calibration_every_frame():
    wires = [
        HEAD.pack(0, 0, 0),
        HEAD.pack(4, 4, 7) + solid((4, 4), (10, 20, 30)),
        HEAD.pack(4, 4, 8) + solid((4, 4), (10, 20, 30)),
    ]
    cals = iter([Calibration(width=2, height=2), Calibration(width=1, height=1, order="GRB")])
    out = list(panel_stream(wires, lambda: next(cals)))
    assert out[0] == wires[0]  # no picture yet passes through
    assert out[1] == HEAD.pack(2, 2, 7) + bytes([10, 20, 30] * 4)
    assert out[2] == HEAD.pack(1, 1, 8) + bytes([20, 10, 30])
