"""
Export and filtering for time entries.
Supports period, client, project, search, and date range filters.
"""

import csv
import io
from datetime import datetime, timedelta
from pathlib import Path
import config

TIME_DIR = config.DATA_DIR / "time"
COLUMNS = [
    "id", "date", "client", "project", "notes",
    "start_time", "end_time", "duration_seconds", "status"
]


def _get_date_range(params: dict) -> tuple[str, str]:
    """
    Compute start/end date range from filter params.
    Returns (start_date, end_date) as YYYY-MM-DD strings.
    """
    # Custom range overrides period
    if params.get("start") and params.get("end"):
        return params["start"], params["end"]

    today = datetime.now()
    period = params.get("period", "month")

    if period == "day":
        date_str = today.strftime("%Y-%m-%d")
        return date_str, date_str

    elif period == "week":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    elif period == "month":
        start = today.replace(day=1)
        # Last day of month
        if today.month == 12:
            end = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            end = today.replace(month=today.month + 1, day=1) - timedelta(days=1)
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    elif period == "quarter":
        q_start_month = ((today.month - 1) // 3) * 3 + 1
        start = today.replace(month=q_start_month, day=1)
        q_end_month = q_start_month + 2
        if q_end_month == 12:
            end = today.replace(month=12, day=31)
        else:
            end = today.replace(month=q_end_month + 1, day=1) - timedelta(days=1)
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    elif period == "year":
        start = today.replace(month=1, day=1)
        end = today.replace(month=12, day=31)
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    # Default to current month
    start = today.replace(day=1)
    if today.month == 12:
        end = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        end = today.replace(month=today.month + 1, day=1) - timedelta(days=1)
    return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")


def _load_all_entries(start_date: str, end_date: str) -> list[dict]:
    """Load all entries from CSV files that might contain dates in the range."""
    entries = []

    if not TIME_DIR.exists():
        return entries

    csv_files = sorted(TIME_DIR.glob("*.csv"))
    for csv_path in csv_files:
        if not csv_path.stat().st_size:
            continue
        with open(csv_path, "r", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("status") in ("completed", "manual"):
                    if start_date <= row.get("date", "") <= end_date:
                        entries.append(row)

    entries.sort(key=lambda r: r.get("date", ""), reverse=True)
    return entries


def _apply_filters(entries: list[dict], params: dict) -> list[dict]:
    """Apply client, project, and search filters."""
    client_filter = params.get("client")
    project_filter = params.get("project")
    search = params.get("search", "").lower()

    filtered = entries

    if client_filter:
        filtered = [e for e in filtered if e.get("client") == client_filter]

    if project_filter:
        filtered = [e for e in filtered if e.get("project") == project_filter]

    if search:
        filtered = [e for e in filtered if search in (e.get("notes", "") or "").lower()]

    return filtered


def get_filtered_entries(params: dict) -> list[dict]:
    """Get entries matching filter criteria. Returns list of entry dicts."""
    start_date, end_date = _get_date_range(params)
    entries = _load_all_entries(start_date, end_date)
    return _apply_filters(entries, params)


def generate_export_csv(params: dict) -> tuple[str, str]:
    """
    Generate CSV content for filtered entries.
    Returns (csv_string, filename).
    """
    entries = get_filtered_entries(params)

    export_columns = ["date", "client", "project", "notes", "duration_seconds", "status"]

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=export_columns, extrasaction='ignore')
    writer.writeheader()
    writer.writerows(entries)

    # Generate filename
    start_date, end_date = _get_date_range(params)
    client = params.get("client", "all")
    filename = f"chronos-{client}-{start_date}-to-{end_date}.csv"

    return output.getvalue(), filename
