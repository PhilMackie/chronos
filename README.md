# Chronos

Time tracking app for logging billable hours against clients and projects. Dark-themed mobile-first PWA that runs on a Raspberry Pi alongside [Quanta](https://github.com/philmackie/duo-brain).

## Features

- **Timer** with play/pause/stop (stopwatch mode) or countdown with audible alarm
- **Client & project management** with simple CRUD
- **Time entries** saved to monthly CSV files
- **Google Sheets sync** mirrors data automatically
- **Filtered export** by period, client, project, or keyword search
- **PIN-based auth** with rate limiting
- **PWA** installable, works offline for static assets

## Stack

Flask + Gunicorn + Jinja2 + gspread. Cyan accent (`#00d4ff`) to distinguish from Quanta's green.

## Quick Start

```bash
# Local development
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 app.py  # http://localhost:5001
```

## Deploy to Pi

```bash
# First time (run on Pi)
./deploy/pi-initial-setup.sh

# Subsequent deploys (run locally)
./deploy/deploy-to-pi.sh
```

Runs on port **5001**, accessible via Tailscale.

## Configuration

Environment variables in `.env`:

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Flask session secret |
| `PIN_HASH` | SHA-256 hash of login PIN |
| `AUTH_ENABLED` | `true`/`false` |
| `GOOGLE_SHEETS_ENABLED` | `true`/`false` |
| `GOOGLE_SHEETS_ID` | Spreadsheet ID from URL |

Generate a PIN hash:
```bash
python3 -c "from services.auth import hash_pin; print(hash_pin('YOUR_PIN'))"
```
