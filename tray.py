"""System tray icon: status display, pause/resume, and quit."""

import pystray
from PIL import Image, ImageDraw

ICON_COLORS = {
    "active": (40, 180, 40),
    "paused": (210, 180, 40),
    "error": (200, 50, 50),
}


def current_status(state) -> str:
    if state.error.is_set():
        return "error"
    if state.paused.is_set():
        return "paused"
    return "active"


def make_icon_image(status: str) -> Image.Image:
    color = ICON_COLORS.get(status, (128, 128, 128))
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    margin = 4
    draw.ellipse((margin, margin, size - margin, size - margin), fill=color, outline=(20, 20, 20, 255), width=2)
    return img


def refresh_icon(icon: pystray.Icon, state) -> None:
    status = current_status(state)
    icon.icon = make_icon_image(status)
    if status == "error":
        icon.title = f"Allow Bash - Error: {state.error_message}"
    else:
        icon.title = f"Allow Bash - {status.capitalize()}"


def toggle_pause(icon: pystray.Icon, state) -> None:
    if state.paused.is_set():
        state.paused.clear()
    else:
        state.paused.set()
    refresh_icon(icon, state)


def request_quit(icon: pystray.Icon, state) -> None:
    state.quit_requested.set()
    icon.stop()


def build_icon(state) -> pystray.Icon:
    menu = pystray.Menu(
        pystray.MenuItem(
            "Pause detection",
            lambda icon, item: toggle_pause(icon, state),
            checked=lambda item: state.paused.is_set(),
        ),
        pystray.MenuItem("Quit", lambda icon, item: request_quit(icon, state)),
    )

    status = current_status(state)
    icon = pystray.Icon("allow_bash", make_icon_image(status), "Allow Bash", menu)
    icon.title = f"Allow Bash - {status.capitalize()}"
    return icon
