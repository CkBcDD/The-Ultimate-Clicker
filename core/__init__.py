"""Core package public API."""

from .clicker import WindowsClicker
from .utils import InputBlockingDetector, get_cursor_position

__all__ = [
    "WindowsClicker",
    "InputBlockingDetector",
    "get_cursor_position",
]
