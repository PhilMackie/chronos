"""
Input validation for all API endpoints.
"""

import re
from datetime import datetime


def validate_client_name(name: str) -> str | None:
    """Validate client name. Returns error message or None."""
    if not name:
        return "Client name is required"
    if len(name) > 100:
        return "Client name too long (max 100 characters)"
    return None


def validate_project_name(name: str) -> str | None:
    """Validate project name. Returns error message or None."""
    if not name:
        return "Project name is required"
    if len(name) > 100:
        return "Project name too long (max 100 characters)"
    return None


def validate_timer_start(data: dict) -> str | None:
    """Validate timer start request."""
    if not data:
        return "Request body is required"
    if not data.get("client"):
        return "Client is required"
    if not data.get("project"):
        return "Project is required"
    return None


def validate_timer_stop(data: dict) -> str | None:
    """Validate timer stop request."""
    if not data:
        return "Request body is required"
    if not data.get("id"):
        return "Entry ID is required"
    if not data.get("end_time"):
        return "End time is required"
    # Validate end_time is a valid ISO datetime
    try:
        datetime.fromisoformat(data["end_time"])
    except (ValueError, TypeError):
        return "Invalid end_time format"
    pause_seconds = data.get("pause_seconds", 0)
    if not isinstance(pause_seconds, (int, float)) or pause_seconds < 0:
        return "pause_seconds must be a non-negative number"
    return None


def validate_manual_entry(data: dict) -> str | None:
    """Validate manual time entry."""
    if not data:
        return "Request body is required"
    if not data.get("date"):
        return "Date is required"
    # Validate date format
    try:
        datetime.strptime(data["date"], "%Y-%m-%d")
    except (ValueError, TypeError):
        return "Invalid date format (expected YYYY-MM-DD)"
    if not data.get("client"):
        return "Client is required"
    if not data.get("project"):
        return "Project is required"
    duration = data.get("duration_minutes")
    if not duration or not isinstance(duration, (int, float)) or duration <= 0:
        return "Duration must be a positive number"
    return None
