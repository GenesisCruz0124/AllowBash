"""Config loading, defaults, and validation for Allow Bash."""

import json
import os
import sys

CONFIG_FILENAME = "config.json"

DEFAULT_CONFIG = {
    "button_template_path": "templates/button.png",
    "button_confidence_threshold": 0.85,
    "click_offset_x": 0,
    "click_offset_y": 0,
    "cooldown_seconds": 5.0,
    "poll_interval_seconds": 1.0,
    "pause_hotkey": "<ctrl>+<alt>+p",
    "quit_hotkey": "<ctrl>+<alt>+q",
    "restrict_to_monitor": None,
    "search_region": None,
    "log_clicks": True,
    "log_level": "INFO",
}


def get_base_path() -> str:
    """Directory containing the executable (frozen) or this script (normal run)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _config_path() -> str:
    return os.path.join(get_base_path(), CONFIG_FILENAME)


def load_config() -> dict:
    """Load config.json, merging over defaults. Writes defaults to disk if missing."""
    path = _config_path()
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        return dict(DEFAULT_CONFIG)

    with open(path, "r", encoding="utf-8") as f:
        loaded = json.load(f)

    merged = dict(DEFAULT_CONFIG)
    merged.update(loaded)
    return merged


def validate_config(cfg: dict) -> list[str]:
    """Return a list of human-readable problems with the config. Empty list = OK."""
    problems = []
    base = get_base_path()

    path = cfg.get("button_template_path")
    if not path:
        problems.append("'button_template_path' is not set")
    else:
        full = path if os.path.isabs(path) else os.path.join(base, path)
        if not os.path.exists(full):
            problems.append(f"'button_template_path' points to a missing file: {full}")

    val = cfg.get("button_confidence_threshold")
    if not isinstance(val, (int, float)) or not (0.0 <= val <= 1.0):
        problems.append(f"'button_confidence_threshold' must be a number between 0.0 and 1.0 (got {val!r})")

    for key in ("cooldown_seconds", "poll_interval_seconds"):
        val = cfg.get(key)
        if not isinstance(val, (int, float)) or val < 0:
            problems.append(f"'{key}' must be a non-negative number (got {val!r})")

    region = cfg.get("search_region")
    if region is not None:
        required = {"x", "y", "width", "height"}
        if not isinstance(region, dict) or not required.issubset(region):
            problems.append(
                "'search_region' must be null or an object with x, y, width, height"
            )

    monitor = cfg.get("restrict_to_monitor")
    if monitor is not None and (not isinstance(monitor, int) or monitor < 1):
        problems.append(f"'restrict_to_monitor' must be null or a positive integer (got {monitor!r})")

    return problems


def resolve_path(path: str) -> str:
    """Resolve a config path relative to the app's base directory."""
    if os.path.isabs(path):
        return path
    return os.path.join(get_base_path(), path)
