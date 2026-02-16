# Chronos

## Quick Context
- **Project:** Chronos
- **Purpose:** Time tracking app for logging billable hours against clients/projects
- **Stack:** Flask + Gunicorn + Jinja2 + gspread, dark-themed mobile-first PWA
- **Port:** 5001 (alongside Quanta on 5000)
- **Status:** Active

**Phil's Notes:** `/home/phil/Documents/philVault/Projects/Chronos/phils_notes.md`

## Key Resources
- **Vault:** `/home/phil/Documents/philVault/Projects/Chronos/`

## Quick Start
```bash
project_chronos
python3 app.py          # runs on port 5001
```

## Project Structure
```
app.py                  # Flask app, all routes + API endpoints
config.py               # Paths, env vars, secrets
services/
  auth.py               # PIN-based auth (copied from Quanta)
  clients.py            # Client/project CRUD (JSON storage)
  timer.py              # Time entry logic (CSV read/write)
  sheets.py             # Google Sheets sync (gspread)
  export.py             # Filter + CSV export
  validators.py         # Input validation
templates/              # Jinja2 templates (base, login, home, clients, export)
static/
  css/style.css         # Dark theme, cyan accent (#00d4ff)
  js/app.js             # PWA registration
  js/timer.js           # Timer state machine + localStorage persistence
data/                   # gitignored - clients.json + time/YYMM.csv
credentials/            # gitignored - google-sheets.json
deploy/                 # systemd, gunicorn, rsync deploy scripts
```

## Key Patterns
- CSV is canonical, Google Sheets sync is best-effort
- Timer state persisted in localStorage (survives page refresh)
- Timer modes: Stopwatch (count up) and Countdown (with audible alarm)
- Timer state machine: IDLE -> RUNNING -> PAUSED -> RUNNING -> IDLE
- Monthly CSV files: `data/time/YYMM.csv`
- Client data: `data/clients.json`
- PIN auth same as Quanta (hash in .env)

## Session Log

### 2026-02-16
**Focus:** Project scaffolding + full implementation
**Completed:**
- Created vault folder with template files (phils_notes.md, todo.md, paths.md, cmd.md)
- Created repo with CLAUDE.md
- Added zsh alias
- Implemented all 6 phases: skeleton/auth, client management, timer, sheets sync, export, deployment
- Deployed to Pi via Tailscale on port 5001
- Connected Google Sheets sync
- Added countdown mode with audible alarm (Web Audio API)
- Renamed from Hermes to Chronos
**Next:**
-

### Template
```
### YYYY-MM-DD
**Focus:**
**Completed:**
-
**Next:**
-
```
