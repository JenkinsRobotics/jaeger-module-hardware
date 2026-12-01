"""Displays: turning the universal stream into what a real panel needs."""
from .panel import ORDERS, Calibration, convert, curve
from .stream import panel_stream

__all__ = ["ORDERS", "Calibration", "convert", "curve", "panel_stream"]
