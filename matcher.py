"""Screen capture and template matching helpers, built on mss + OpenCV."""

from dataclasses import dataclass

import cv2
import mss
import numpy as np


@dataclass
class MatchResult:
    x: int
    y: int
    width: int
    height: int
    confidence: float

    @property
    def center(self) -> tuple[int, int]:
        return (self.x + self.width // 2, self.y + self.height // 2)


def list_monitors() -> list[dict]:
    """Return mss's monitor list. Index 0 = full virtual screen, 1..N = individual monitors."""
    with mss.mss() as sct:
        return list(sct.monitors)


def get_virtual_screen_bounds() -> tuple[int, int, int, int]:
    """Return (min_x, min_y, max_x, max_y) of the full virtual screen."""
    with mss.mss() as sct:
        mon = sct.monitors[0]
        return (mon["left"], mon["top"], mon["left"] + mon["width"], mon["top"] + mon["height"])


def capture_screen(monitor_index: int | None = None, region: dict | None = None):
    """Grab a screenshot.

    - If region is given, capture exactly that {x, y, width, height} (virtual-screen coords).
    - Else if monitor_index is given, capture that mss monitor (1-based).
    - Else capture the full virtual screen (all monitors combined).

    Returns (image_bgr, offset_x, offset_y) where offset is the top-left of the
    captured area in virtual-screen coordinates.
    """
    with mss.mss() as sct:
        if region is not None:
            monitor = {
                "left": region["x"],
                "top": region["y"],
                "width": region["width"],
                "height": region["height"],
            }
        elif monitor_index is not None:
            monitor = sct.monitors[monitor_index]
        else:
            monitor = sct.monitors[0]

        sct_img = sct.grab(monitor)
        img_bgra = np.array(sct_img)
        img_bgr = cv2.cvtColor(img_bgra, cv2.COLOR_BGRA2BGR)
        return img_bgr, monitor["left"], monitor["top"]


def to_grayscale(img_bgr: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)


def load_template(path: str) -> np.ndarray:
    """Load a template image from disk as grayscale."""
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(f"Could not load template image: {path}")
    return to_grayscale(img)


def find_template(haystack_gray: np.ndarray, template_gray: np.ndarray, threshold: float) -> MatchResult | None:
    """Search for template_gray inside haystack_gray. Returns MatchResult if the best
    match's confidence >= threshold, else None. Coordinates are relative to
    haystack_gray's top-left corner."""
    h, w = template_gray.shape[:2]
    hh, hw = haystack_gray.shape[:2]
    if hh < h or hw < w:
        return None

    result = cv2.matchTemplate(haystack_gray, template_gray, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)

    if max_val >= threshold:
        return MatchResult(x=max_loc[0], y=max_loc[1], width=w, height=h, confidence=float(max_val))
    return None
