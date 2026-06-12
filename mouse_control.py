"""Mouse control via pynput, with Windows DPI-awareness setup."""

import sys

from pynput.mouse import Button, Controller

_mouse = Controller()


def setup_dpi_awareness() -> None:
    """Make this process Per-Monitor-V2 DPI aware so mss capture coordinates
    and pynput cursor coordinates share the same physical-pixel space."""
    if sys.platform != "win32":
        return

    import ctypes

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
    except (AttributeError, OSError):
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass


def click_at(x: int, y: int, screen_bounds: tuple[int, int, int, int]) -> bool:
    """Move the cursor to (x, y) and perform a left click.

    screen_bounds = (min_x, min_y, max_x, max_y) of the virtual screen. If (x, y)
    falls outside these bounds, the click is skipped and False is returned.
    """
    min_x, min_y, max_x, max_y = screen_bounds
    if not (min_x <= x < max_x and min_y <= y < max_y):
        return False

    _mouse.position = (x, y)
    _mouse.click(Button.left, 1)
    return True
