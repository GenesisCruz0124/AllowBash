# Allow Bash

A background Windows app that watches the screen for a known button image
(e.g. a "Yes" button) and clicks it when found, using template-image matching.

> **Safety note**: this tool clicks whatever matches your `button.png` template,
> with no awareness of *what* the dialog/command actually is. Don't point it at
> confirmation dialogs for actions you wouldn't want auto-approved (e.g. Claude
> Code's "Allow this bash command?" prompt) unless you're fine with every
> matching prompt being approved unattended. For Claude Code specifically, the
> safer way to stop repeat prompts for known-safe commands is to add allow
> rules to `.claude/settings.json`.

## Setup

1. Install Python 3.10+ (for the `X | None` type hints used here).
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

## 1. Capture the template image

You need one image: `templates/button.png` — a tight crop of just the button
you want auto-clicked.

Capture it with the included helper:

```
python capture_template_tool.py templates/button.png
```

Trigger the popup so the button is visible, move your mouse to the
**top-left** corner of the button and press **F8**, then move to the
**bottom-right** corner and press **F8** again. The crop is saved as a PNG.

(Manual alternative: use Snipping Tool/Paint to crop and save a PNG to the
same path — but the F8 tool avoids any DPI/coordinate mismatch between the
saved image and what the app captures at runtime.)

## 2. Run

```
python main.py
```

On first run this generates `config.json` with defaults (see below) and
`logs/app.log`. A tray icon appears:

- **Green** = active and watching
- **Yellow** = paused
- **Red** = error (check `logs/app.log` — usually a missing/invalid template)

Right-click the tray icon for **Pause detection** and **Quit**.

### Hotkeys (configurable, defaults shown)

- `Ctrl+Alt+P` — toggle pause/resume
- `Ctrl+Alt+Q` — quit

## Config reference (`config.json`)

| Field | Default | Meaning |
|---|---|---|
| `button_template_path` | `templates/button.png` | Image of the button to detect and click. |
| `button_confidence_threshold` | `0.85` | Min match score (0-1). Lower if it's not detecting; raise if it triggers on the wrong thing. |
| `click_offset_x` / `click_offset_y` | `0` | Pixel offset applied to the click point, relative to the matched button's center. |
| `cooldown_seconds` | `5.0` | Wait time after a click before detecting again (avoids rapid repeat-clicks). |
| `poll_interval_seconds` | `1.0` | How often to capture and check the screen. |
| `pause_hotkey` / `quit_hotkey` | `<ctrl>+<alt>+p` / `<ctrl>+<alt>+q` | Global hotkeys ([pynput format](https://pynput.readthedocs.io/en/latest/keyboard.html#global-hotkeys)). |
| `restrict_to_monitor` | `null` | Set to a 1-based monitor index (see `logs/app.log` at startup for the list) to only watch one monitor. |
| `search_region` | `null` | `{"x":0,"y":0,"width":800,"height":600}` (virtual-screen pixel coords) to restrict the search to a fixed area. Takes precedence over `restrict_to_monitor`. |
| `log_clicks` | `true` | Log every auto-click with coordinates and confidence. |
| `log_level` | `INFO` | `DEBUG` for verbose per-cycle logging. |

Edit `config.json` and restart `main.py` to apply changes.

## Troubleshooting

- **Clicks land in the wrong place**: usually a display-scaling issue. The app
  sets itself DPI-aware on startup, which should make capture and click
  coordinates match. If it's still off, try `click_offset_x`/`click_offset_y`
  to nudge it.
- **Button never detected**: lower `button_confidence_threshold` slightly
  (e.g. `0.80`), and set `log_level` to `DEBUG` to see match attempts in
  `logs/app.log`.
- **Wrong monitor**: check `logs/app.log` at startup for the monitor list,
  then set `restrict_to_monitor` to the correct 1-based index.
- **Hotkey doesn't work**: another app may already be using that combo. Check
  `logs/app.log` for a registration error and pick a different combo.

## Packaging to a standalone .exe (optional)

```
pyinstaller --onefile --windowed --add-data "templates;templates" --add-data "config.json;." main.py
```

`--windowed` hides the console (this is a tray-resident app). The app reads
`config.json` and `templates/` next to the executable, so you can still edit
them after building. If the built exe fails to start, try adding
`--hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32`.
Windows Defender/SmartScreen may flag automation exes that hook input — allow
it manually if you trust the source.
