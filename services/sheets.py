"""
Google Sheets sync - mirrors CSV data and client list to a Google Spreadsheet.

Uses same service account credentials pattern as Quanta.
CSV is canonical - if Sheets sync fails, data is still saved locally.
"""

import json
from pathlib import Path
import config

# Google Sheets imports (optional)
try:
    import gspread
    from google.oauth2.service_account import Credentials
    GSPREAD_AVAILABLE = True
except ImportError:
    GSPREAD_AVAILABLE = False

TIME_COLUMNS = [
    "id", "date", "client", "project", "notes",
    "start_time", "end_time", "duration_seconds", "status"
]

CLIENT_COLUMNS = ["slug", "name", "projects", "created", "active"]


def _get_sheets_client():
    """Get authenticated Google Sheets client."""
    if not GSPREAD_AVAILABLE:
        raise RuntimeError("gspread not installed")

    creds_path = config.GOOGLE_SHEETS_CREDENTIALS
    if not creds_path.exists():
        raise FileNotFoundError(f"Credentials not found: {creds_path}")

    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = Credentials.from_service_account_file(str(creds_path), scopes=scopes)
    return gspread.authorize(creds)


def _get_or_create_worksheet(spreadsheet, sheet_name: str, columns: list[str]):
    """Get existing worksheet or create new one with headers."""
    try:
        worksheet = spreadsheet.worksheet(sheet_name)
    except gspread.WorksheetNotFound:
        worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=100, cols=len(columns))
        worksheet.update('A1', [columns])
    return worksheet


def sync_time_entries(csv_path: Path) -> None:
    """Sync a month's time entries CSV to Google Sheets."""
    if not config.GOOGLE_SHEETS_ID:
        return

    import csv as csv_mod
    if not csv_path.exists():
        return

    with open(csv_path, "r", newline="") as f:
        reader = csv_mod.DictReader(f)
        rows = list(reader)

    if not rows:
        return

    # Sheet name from CSV filename (e.g., "2602" from "2602.csv")
    sheet_name = csv_path.stem

    client = _get_sheets_client()
    spreadsheet = client.open_by_key(config.GOOGLE_SHEETS_ID)
    worksheet = _get_or_create_worksheet(spreadsheet, sheet_name, TIME_COLUMNS)

    # Convert rows to list format
    data = [[row.get(col, "") for col in TIME_COLUMNS] for row in rows]
    all_data = [TIME_COLUMNS] + data
    worksheet.update('A1', all_data)

    # Clear any extra rows from previous syncs
    current_rows = worksheet.row_count
    if current_rows > len(all_data):
        # Clear remaining rows
        clear_range = f"A{len(all_data) + 1}:{chr(64 + len(TIME_COLUMNS))}{current_rows}"
        worksheet.batch_clear([clear_range])


def sync_clients() -> None:
    """Sync clients.json to a 'Clients' worksheet in Google Sheets."""
    if not config.GOOGLE_SHEETS_ID:
        return

    clients_file = config.DATA_DIR / "clients.json"
    if not clients_file.exists():
        return

    with open(clients_file, "r") as f:
        data = json.load(f)

    clients = data.get("clients", [])
    if not clients:
        return

    client = _get_sheets_client()
    spreadsheet = client.open_by_key(config.GOOGLE_SHEETS_ID)
    worksheet = _get_or_create_worksheet(spreadsheet, "Clients", CLIENT_COLUMNS)

    # Convert clients to rows
    rows = []
    for c in clients:
        projects_str = ", ".join(p["name"] for p in c.get("projects", []))
        rows.append([
            c.get("slug", ""),
            c.get("name", ""),
            projects_str,
            c.get("created", ""),
            str(c.get("active", True))
        ])

    all_data = [CLIENT_COLUMNS] + rows
    worksheet.update('A1', all_data)
