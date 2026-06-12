"""Allow Bash - watches the screen for a known button image and clicks it."""

import logging
import os
import threading
import time

from pynput import keyboard

import config as config_module
import matcher
import mouse_control
import tray


class AppState:
    def __init__(self):
        self.paused = threading.Event()
        self.quit_requested = threading.Event()
        self.error = threading.Event()
        self.error_message = ""


def setup_logging(cfg: dict) -> None:
    base = config_module.get_base_path()
    logs_dir = os.path.join(base, "logs")
    os.makedirs(logs_dir, exist_ok=True)
    log_path = os.path.join(logs_dir, "app.log")

    level = getattr(logging, str(cfg.get("log_level", "INFO")).upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def main_loop(state: AppState, cfg: dict, button_template) -> None:
    log = logging.getLogger("loop")
    last_click_time = 0.0

    while not state.quit_requested.is_set():
        if state.paused.is_set():
            time.sleep(cfg["poll_interval_seconds"])
            continue

        now = time.time()
        if (now - last_click_time) < cfg["cooldown_seconds"]:
            time.sleep(cfg["poll_interval_seconds"])
            continue

        try:
            screen_img, offset_x, offset_y = matcher.capture_screen(
                monitor_index=cfg.get("restrict_to_monitor"),
                region=cfg.get("search_region"),
            )
            screen_gray = matcher.to_grayscale(screen_img)

            match = matcher.find_template(
                screen_gray, button_template, cfg["button_confidence_threshold"]
            )
            if match is None:
                log.debug("button not found")
                time.sleep(cfg["poll_interval_seconds"])
                continue

            center_x, center_y = match.center
            click_x = offset_x + center_x + cfg["click_offset_x"]
            click_y = offset_y + center_y + cfg["click_offset_y"]

            screen_bounds = matcher.get_virtual_screen_bounds()
            clicked = mouse_control.click_at(click_x, click_y, screen_bounds)

            if clicked:
                last_click_time = time.time()
                if cfg.get("log_clicks", True):
                    log.info(
                        "clicked at (%d, %d) confidence=%.3f",
                        click_x,
                        click_y,
                        match.confidence,
                    )
            else:
                log.warning(
                    "computed click (%d, %d) is outside screen bounds %s; skipping",
                    click_x,
                    click_y,
                    screen_bounds,
                )

        except Exception:
            log.exception("error during detection cycle")

        time.sleep(cfg["poll_interval_seconds"])


def start_hotkey_listeners(state: AppState, icon, cfg: dict, log: logging.Logger) -> list:
    listeners = []

    def on_pause():
        tray.toggle_pause(icon, state)

    def on_quit():
        tray.request_quit(icon, state)

    bindings = (
        (cfg.get("pause_hotkey"), on_pause, "pause_hotkey"),
        (cfg.get("quit_hotkey"), on_quit, "quit_hotkey"),
    )

    for hotkey, callback, name in bindings:
        if not hotkey:
            continue
        try:
            listener = keyboard.GlobalHotKeys({hotkey: callback})
            listener.start()
            listeners.append(listener)
        except Exception:
            log.exception("failed to register %s (%r)", name, hotkey)

    return listeners


def main() -> None:
    mouse_control.setup_dpi_awareness()

    cfg = config_module.load_config()
    setup_logging(cfg)
    log = logging.getLogger("main")

    state = AppState()

    for i, mon in enumerate(matcher.list_monitors()):
        log.info("monitor[%d]: %s", i, mon)

    problems = config_module.validate_config(cfg)

    button_template = None
    if problems:
        for p in problems:
            log.error("config problem: %s", p)
        state.error.set()
        state.error_message = "; ".join(problems)
    else:
        try:
            button_template = matcher.load_template(config_module.resolve_path(cfg["button_template_path"]))
        except FileNotFoundError as exc:
            log.error("%s", exc)
            state.error.set()
            state.error_message = str(exc)

    icon = tray.build_icon(state)

    hotkey_listeners = start_hotkey_listeners(state, icon, cfg, log)

    loop_thread = None
    if not state.error.is_set():
        loop_thread = threading.Thread(
            target=main_loop, args=(state, cfg, button_template), daemon=True
        )
        loop_thread.start()
        log.info("detection loop started")
    else:
        log.warning("detection disabled due to config/template errors; fix and restart")

    try:
        icon.run()
    finally:
        state.quit_requested.set()
        for listener in hotkey_listeners:
            listener.stop()
        if loop_thread is not None:
            loop_thread.join(timeout=cfg["poll_interval_seconds"] + 1)
        log.info("shutdown complete")


if __name__ == "__main__":
    main()
