"""Helper to capture the button template image for Allow Bash.

Usage:
    python capture_template_tool.py templates/button.png

Move the mouse to the top-left corner of the area you want to capture and
press F8, then move to the bottom-right corner and press F8 again. The
selected region is cropped from a fresh screenshot and saved as a PNG.
"""

import os
import sys

import cv2
from pynput import keyboard, mouse

import config
import matcher
import mouse_control


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python capture_template_tool.py <output_path.png>")
        print("Example: python capture_template_tool.py templates/button.png")
        sys.exit(1)

    output_path = config.resolve_path(sys.argv[1])
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    mouse_control.setup_dpi_awareness()

    mouse_ctl = mouse.Controller()
    points: list[tuple[int, int]] = []

    print("Move the mouse to the TOP-LEFT corner of the area to capture and press F8.")

    def on_press(key):
        if key == keyboard.Key.f8:
            x, y = mouse_ctl.position
            points.append((int(x), int(y)))
            print(f"Captured point {len(points)}: ({int(x)}, {int(y)})")
            if len(points) == 1:
                print("Now move the mouse to the BOTTOM-RIGHT corner and press F8 again.")
            elif len(points) == 2:
                return False  # stop the listener

    with keyboard.Listener(on_press=on_press) as listener:
        listener.join()

    (x1, y1), (x2, y2) = points
    left, right = sorted((x1, x2))
    top, bottom = sorted((y1, y2))
    width = right - left
    height = bottom - top

    if width <= 0 or height <= 0:
        print("Error: selected region has zero width or height. Run the tool again.")
        sys.exit(1)

    screen_img, offset_x, offset_y = matcher.capture_screen()
    crop_x0 = left - offset_x
    crop_y0 = top - offset_y
    crop = screen_img[crop_y0:crop_y0 + height, crop_x0:crop_x0 + width]

    cv2.imwrite(output_path, crop)
    print(f"Saved {width}x{height} image to {output_path}")


if __name__ == "__main__":
    main()
