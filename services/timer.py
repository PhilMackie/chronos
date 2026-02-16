"""
Time entry logic - CSV read/write, start/stop timer.

CSV files stored as YYMM.csv (e.g., 2602.csv for February 2026).
Each row is a time entry with UUID, client, project, duration, etc.
"""

import csv
import uuid
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional
import config

TIME_DIR = config.DATA_DIR / "time"
TIME_DIR.mkdir(parents=True, exist_ok=True)

COLUMNS = [
    "id", "date", "client", "project", "notes",
    "start_time", "end_time", "duration_seconds", "status"
]


def _get_csv_path(date_str: str) -> Path:
    """Get CSV path for a date (YYYY-MM-DD format)."""
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    filename = dt.strftime("%y%m") + ".csv"
    return TIME_DIR / filename


def _get_csv_path_from_yymm(yymm: str) -> Path:
    """Get CSV path from YYMM string."""
    return TIME_DIR / f"{yymm}.csv"


def _ensure_csv(csv_path: Path) -> None:
    """Create CSV with headers if it doesn't exist."""
    if not csv_path.exists():
        with open(csv_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS)
            writer.writeheader()


def _read_csv(csv_path: Path) -> list[dict]:
    """Read all rows from a CSV file."""
    if not csv_path.exists():
        return []
    with open(csv_path, "r", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader)


def _write_csv(csv_path: Path, rows: list[dict]) -> None:
    """Write rows to CSV file."""
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def _generate_id() -> str:
    """Generate a short UUID."""
    return uuid.uuid4().hex[:8]


def start_timer(data: dict) -> dict:
    """
    Start a timer. Creates a partial entry with start_time.
    Returns the entry ID for the frontend to track.
    """
    entry_id = _generate_id()
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    csv_path = _get_csv_path(date_str)
    _ensure_csv(csv_path)

    row = {
        "id": entry_id,
        "date": date_str,
        "client": data["client"],
        "project": data["project"],
        "notes": data.get("notes", ""),
        "start_time": now.isoformat(timespec="seconds"),
        "end_time": "",
        "duration_seconds": "",
        "status": "running"
    }

    rows = _read_csv(csv_path)
    rows.append(row)
    _write_csv(csv_path, rows)

    return {"status": "started", "id": entry_id, "start_time": row["start_time"]}


def stop_timer(data: dict) -> dict:
    """
    Stop a running timer. Computes duration from start/end/pause.
    """
    entry_id = data["id"]
    end_time_str = data["end_time"]
    pause_seconds = int(data.get("pause_seconds", 0))

    end_time = datetime.fromisoformat(end_time_str)

    # Find the entry across recent CSVs
    entry, csv_path, row_idx = _find_entry(entry_id)
    if entry is None:
        return {"error": "Entry not found"}

    if entry["status"] != "running":
        return {"error": "Entry is not running"}

    start_time = datetime.fromisoformat(entry["start_time"])

    # Convert both to UTC-aware for correct subtraction, then compare.
    # Browser sends UTC (Z suffix), server stores local naive time.
    if end_time.tzinfo is not None and start_time.tzinfo is None:
        # Convert UTC end_time to local naive time
        end_time = end_time.astimezone(tz=None).replace(tzinfo=None)
    elif end_time.tzinfo is None and start_time.tzinfo is not None:
        start_time = start_time.astimezone(tz=None).replace(tzinfo=None)
    elif end_time.tzinfo is not None and start_time.tzinfo is not None:
        # Both aware - convert to local naive
        end_time = end_time.astimezone(tz=None).replace(tzinfo=None)
        start_time = start_time.astimezone(tz=None).replace(tzinfo=None)
    total_seconds = int((end_time - start_time).total_seconds())
    duration_seconds = max(0, total_seconds - pause_seconds)

    # Update the entry
    rows = _read_csv(csv_path)
    rows[row_idx]["end_time"] = end_time_str
    rows[row_idx]["duration_seconds"] = str(duration_seconds)
    rows[row_idx]["status"] = "completed"
    _write_csv(csv_path, rows)

    # Sync to sheets
    _sync_entry_to_sheets(rows[row_idx])

    return {
        "status": "stopped",
        "id": entry_id,
        "duration_seconds": duration_seconds
    }


def manual_entry(data: dict) -> dict:
    """Create a manual time entry."""
    entry_id = _generate_id()
    date_str = data["date"]
    duration_minutes = float(data["duration_minutes"])
    duration_seconds = int(duration_minutes * 60)

    csv_path = _get_csv_path(date_str)
    _ensure_csv(csv_path)

    row = {
        "id": entry_id,
        "date": date_str,
        "client": data["client"],
        "project": data["project"],
        "notes": data.get("notes", ""),
        "start_time": "",
        "end_time": "",
        "duration_seconds": str(duration_seconds),
        "status": "manual"
    }

    rows = _read_csv(csv_path)
    rows.append(row)
    _write_csv(csv_path, rows)

    _sync_entry_to_sheets(row)

    return {"status": "created", "id": entry_id, "duration_seconds": duration_seconds}


def get_recent_entries(limit: int = 10) -> list[dict]:
    """Get the most recent completed/manual entries across all CSVs."""
    all_entries = []

    # Get all CSV files, sorted by name (newest first)
    csv_files = sorted(TIME_DIR.glob("*.csv"), reverse=True)

    for csv_path in csv_files:
        rows = _read_csv(csv_path)
        for row in rows:
            if row["status"] in ("completed", "manual"):
                all_entries.append(row)

        if len(all_entries) >= limit:
            break

    # Sort by date descending, then by end_time or start_time
    all_entries.sort(key=lambda r: (r.get("date", ""), r.get("end_time", "") or r.get("start_time", "")), reverse=True)
    return all_entries[:limit]


def delete_entry(entry_id: str) -> dict:
    """Delete a time entry by ID."""
    entry, csv_path, row_idx = _find_entry(entry_id)
    if entry is None:
        return {"error": "Entry not found"}

    rows = _read_csv(csv_path)
    rows.pop(row_idx)
    _write_csv(csv_path, rows)

    # Re-sync the whole month to sheets
    _sync_month_to_sheets(csv_path)

    return {"status": "deleted", "id": entry_id}


def _find_entry(entry_id: str) -> tuple[Optional[dict], Optional[Path], Optional[int]]:
    """Find an entry by ID across all CSV files."""
    csv_files = sorted(TIME_DIR.glob("*.csv"), reverse=True)

    for csv_path in csv_files:
        rows = _read_csv(csv_path)
        for i, row in enumerate(rows):
            if row["id"] == entry_id:
                return row, csv_path, i

    return None, None, None


def _sync_entry_to_sheets(entry: dict):
    """Sync a single entry's month to Google Sheets."""
    if not config.GOOGLE_SHEETS_ENABLED or not config.GOOGLE_SHEETS_ID:
        return
    try:
        date_str = entry.get("date", "")
        if date_str:
            csv_path = _get_csv_path(date_str)
            from services.sheets import sync_time_entries
            sync_time_entries(csv_path)
    except Exception as e:
        print(f"Sheets sync failed (timer): {e}")


def _sync_month_to_sheets(csv_path: Path):
    """Sync a whole month's CSV to Google Sheets."""
    if not config.GOOGLE_SHEETS_ENABLED or not config.GOOGLE_SHEETS_ID:
        return
    try:
        from services.sheets import sync_time_entries
        sync_time_entries(csv_path)
    except Exception as e:
        print(f"Sheets sync failed (timer): {e}")
