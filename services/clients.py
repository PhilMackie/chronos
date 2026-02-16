"""
Client and project management - JSON storage.
"""

import json
import re
from pathlib import Path
from datetime import datetime
import config

CLIENTS_FILE = config.DATA_DIR / "clients.json"


def _slugify(name: str) -> str:
    """Convert name to URL-friendly slug."""
    slug = name.lower().strip()
    slug = re.sub(r'[^\w\s-]', '', slug)
    slug = re.sub(r'[\s_]+', '-', slug)
    slug = re.sub(r'-+', '-', slug)
    return slug.strip('-')


def _load_clients() -> dict:
    """Load clients from JSON file."""
    if not CLIENTS_FILE.exists():
        return {"clients": []}
    with open(CLIENTS_FILE, "r") as f:
        return json.load(f)


def _save_clients(data: dict) -> None:
    """Save clients to JSON file."""
    with open(CLIENTS_FILE, "w") as f:
        json.dump(data, f, indent=2)


def get_clients() -> list[dict]:
    """Get all active clients with their projects."""
    data = _load_clients()
    return [c for c in data["clients"] if c.get("active", True)]


def get_all_clients() -> list[dict]:
    """Get all clients including inactive."""
    data = _load_clients()
    return data["clients"]


def create_client(name: str) -> dict:
    """Create a new client. Returns the created client or error."""
    data = _load_clients()
    slug = _slugify(name)

    # Check for duplicate slug
    for client in data["clients"]:
        if client["slug"] == slug:
            if not client.get("active", True):
                # Reactivate
                client["active"] = True
                client["name"] = name
                _save_clients(data)
                _sync_clients_to_sheets()
                return {"status": "reactivated", "client": client}
            return {"error": f"Client '{name}' already exists"}

    client = {
        "slug": slug,
        "name": name,
        "projects": [],
        "created": datetime.now().isoformat(timespec="seconds"),
        "active": True
    }
    data["clients"].append(client)
    _save_clients(data)
    _sync_clients_to_sheets()
    return {"status": "created", "client": client}


def add_project(client_slug: str, project_name: str) -> dict:
    """Add a project to a client."""
    data = _load_clients()
    project_slug = _slugify(project_name)

    for client in data["clients"]:
        if client["slug"] == client_slug and client.get("active", True):
            # Check for duplicate
            for proj in client["projects"]:
                if proj["slug"] == project_slug:
                    return {"error": f"Project '{project_name}' already exists"}

            project = {"slug": project_slug, "name": project_name}
            client["projects"].append(project)
            _save_clients(data)
            _sync_clients_to_sheets()
            return {"status": "created", "project": project}

    return {"error": "Client not found"}


def deactivate_client(client_slug: str) -> dict:
    """Deactivate a client (soft delete)."""
    data = _load_clients()

    for client in data["clients"]:
        if client["slug"] == client_slug:
            client["active"] = False
            _save_clients(data)
            _sync_clients_to_sheets()
            return {"status": "deactivated", "slug": client_slug}

    return {"error": "Client not found"}


def _sync_clients_to_sheets():
    """Sync clients to Google Sheets if enabled."""
    if not config.GOOGLE_SHEETS_ENABLED or not config.GOOGLE_SHEETS_ID:
        return
    try:
        from services.sheets import sync_clients
        sync_clients()
    except Exception as e:
        print(f"Sheets sync failed (clients): {e}")
