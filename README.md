# SaveMyEye

SaveMyEye is a Windows desktop app built with Python and CustomTkinter to reduce eye strain with timed reminders, calm break screens, and lightweight usage stats.

## Features
- Focus and break intervals you can adjust to your routine
- English and Persian interface support
- Light, dark, and system theme modes
- Full-screen break overlay with companion visuals
- Built-in and custom companions
- Local 24-hour completed/skipped break stats

## Requirements
- Windows
- Python 3.11 or newer

## Run Locally
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python SaveMyEye.py
```

## Build the Executable
```bash
pyinstaller --noconfirm SaveMyEye.spec
```

The built executable will be created in `dist/`.

## Project Notes
- Runtime data such as `stats.json`, `savemyeye.sqlite3`, and `companion_images/` is generated locally and intentionally excluded from version control.
- `make_icon.py` can be used to regenerate `icon.ico` from `icon.png`.
