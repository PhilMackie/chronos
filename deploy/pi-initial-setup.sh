#!/bin/bash
# Initial setup for Chronos on Raspberry Pi
# Run this once on the Pi after first deploy

set -e

PI_DIR="/home/pi/chronos"

echo "Setting up Chronos..."

cd ${PI_DIR}

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create data directories
mkdir -p data/time
mkdir -p credentials

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    cat > .env << 'EOF'
SECRET_KEY=CHANGE_ME_TO_RANDOM_STRING
PIN_HASH=CHANGE_ME
AUTH_ENABLED=true
GOOGLE_SHEETS_ENABLED=false
GOOGLE_SHEETS_ID=
EOF
    echo "Created .env - edit it with your settings"
fi

# Install systemd service
sudo cp deploy/chronos.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable chronos
sudo systemctl start chronos

echo "Chronos setup complete!"
echo "Running at http://$(hostname -I | awk '{print $1}'):5001"
