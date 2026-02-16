import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
CREDENTIALS_DIR = BASE_DIR / "credentials"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
(DATA_DIR / "time").mkdir(exist_ok=True)
CREDENTIALS_DIR.mkdir(exist_ok=True)

# Flask config
SECRET_KEY = os.getenv("SECRET_KEY", "dev-key-change-in-production")

# PIN Authentication
# To generate a new hash: python3 -c "from services.auth import hash_pin; print(hash_pin('YOUR_PIN'))"
PIN_HASH = os.getenv("PIN_HASH", "")

# Set to False to disable auth (not recommended)
AUTH_ENABLED = os.getenv("AUTH_ENABLED", "true").lower() == "true"

# Google Sheets Integration
GOOGLE_SHEETS_CREDENTIALS = CREDENTIALS_DIR / "google-sheets.json"
GOOGLE_SHEETS_ID = os.getenv("GOOGLE_SHEETS_ID", "")
GOOGLE_SHEETS_ENABLED = os.getenv("GOOGLE_SHEETS_ENABLED", "false").lower() == "true"
