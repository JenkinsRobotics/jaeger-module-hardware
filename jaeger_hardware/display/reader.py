"""The frames of a stream, read from its address: what a display driver in its own process starts from.

    for width, height, number, pixels in frames("http://127.0.0.1:5000/hardware/stream"): ...

The address is any stream in the wire format (stream.py): the engine's own (/stream) or an app's panel stream
(/hardware/stream). It reconnects when the app restarts, so a driver started once keeps its panel lit.
"""
import http.client
import struct
import time
import urllib.request

HEAD = struct.Struct("<HHI")


def frames(url, retry_s=2.0, timeout=10, attempts=None, wait=time.sleep):
    """(width, height, number, pixels) for each frame with a picture. attempts: how many times to connect (None: for ever)."""
    tried = 0
    while attempts is None or tried < attempts:
        tried += 1
        try:
            with urllib.request.urlopen(url, timeout=timeout) as stream:
                while len(head := stream.read(HEAD.size)) == HEAD.size:
                    width, height, number = HEAD.unpack(head)
                    pixels = stream.read(width * height * 3)
                    if len(pixels) < width * height * 3:
                        break                              # cut off mid-frame: connect again
                    if width:
                        yield width, height, number, pixels
        except (OSError, http.client.HTTPException):
            pass                                           # the app is not up yet, or went away
        if attempts is None or tried < attempts:
            wait(retry_s)
