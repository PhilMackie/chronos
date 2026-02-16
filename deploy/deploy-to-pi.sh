#!/bin/bash
# Deploy Chronos to Raspberry Pi
# Usage: ./deploy/deploy-to-pi.sh

set -e

PI_HOST="${CHRONOS_PI_HOST:?Set CHRONOS_PI_HOST to your Pi's Tailscale IP}"
PI_USER="pi"
PI_DIR="/home/pi/chronos"

echo "Deploying Chronos to Pi..."

# Sync files (exclude dev/local stuff)
rsync -avz --delete \
    --exclude '__pycache__' \
    --exclude '*.pyc' \
    --exclude 'data/' \
    --exclude 'credentials/' \
    --exclude '.env' \
    --exclude 'venv/' \
    --exclude '.git/' \
    --exclude '.claude/' \
    ./ ${PI_USER}@${PI_HOST}:${PI_DIR}/

echo "Restarting service..."
ssh ${PI_USER}@${PI_HOST} "sudo systemctl restart chronos"

echo "Done. Chronos running at http://${PI_HOST}:5001"
