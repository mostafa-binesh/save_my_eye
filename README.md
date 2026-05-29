# SaveMyEye

SaveMyEye is a Windows desktop app built with Python and CustomTkinter to reduce eye strain with timed reminders, calm break screens, and lightweight usage stats.

## Features
- Focus and break intervals you can adjust to your routine
- English and Persian interface support
- Light, dark, and system theme modes
- Full-screen break overlay with built-in and custom companions
- Persistent user settings between launches
- Local 24-hour completed and skipped break stats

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
- App data is stored in `%LOCALAPPDATA%\SaveMyEye` on Windows.
- `make_icon.py` regenerates `icon.ico` from `icon.png`.
- The runtime database, stats file, companion uploads, and settings are intentionally excluded from version control.
