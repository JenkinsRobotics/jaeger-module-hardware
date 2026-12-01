"""Put a panel stream on a real panel.

    python -m jaeger_hardware.display.drive --url http://127.0.0.1:5000/hardware/stream --port /dev/tty.usbmodem1101 --baud 115200

The stream is one already converted for the panel (an app's /hardware/stream): this reads it and writes each frame
to the panel's serial line. --dry prints what would be sent instead of opening a port. Runs until stopped.
"""
import argparse
import sys

from .reader import frames
from .serial_panel import SerialPanel, line


def run(url, panel, limit=None, **reading):
    """Every frame of the stream onto the panel; a frame of another size is refused by name. Returns frames shown."""
    shown = 0
    for width, height, _number, pixels in frames(url, **reading):
        if (width, height) != (panel.width, panel.height):
            raise ValueError(f"The stream is {width} x {height} and the panel is {panel.width} x {panel.height}: set the panel's size where the stream is made")
        panel.show(pixels)
        shown += 1
        if limit and shown >= limit:
            break
    return shown


class Dry:
    """Stands in for the panel: says what would go down the line."""
    def __init__(self, width, height):
        self.width, self.height = width, height

    def show(self, pixels):
        sent = line(pixels)
        print(f"{len(sent)} bytes: {sent[:19].decode()}...", flush=True)

    def close(self):
        pass


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", required=True, help="the panel stream, such as an app's /hardware/stream")
    parser.add_argument("--port", help="the panel's serial port")
    parser.add_argument("--baud", type=int, help="the line's speed, as the panel's controller is set")
    parser.add_argument("--width", type=int, default=64)
    parser.add_argument("--height", type=int, default=64)
    parser.add_argument("--dry", action="store_true", help="open no port; print what would be sent")
    parser.add_argument("--frames", type=int, help="stop after this many frames")
    args = parser.parse_args(argv)
    if not args.dry and not (args.port and args.baud):
        parser.error("a real panel needs --port and --baud (or use --dry)")
    panel = Dry(args.width, args.height) if args.dry else SerialPanel(args.port, args.baud, args.width, args.height)
    try:
        print(f"{run(args.url, panel, limit=args.frames)} frames shown")
    except (ValueError, ConnectionError, KeyboardInterrupt) as exc:
        sys.exit(str(exc) or 0)
    finally:
        panel.close()


if __name__ == "__main__":
    main()
