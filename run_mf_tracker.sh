#!/bin/bash
# Daily MF Tracker Script
# Run this script daily to track mutual fund stock movements
#
# Setup cron for daily run at 9 PM:
#   crontab -e
#   0 21 * * * /path/to/run_mf_tracker.sh >> /path/to/mf_tracker.log 2>&1

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "============================================"
echo "MF Tracker - $(date)"
echo "============================================"

# Check if virtual environment exists, create if not
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# Run the tracker
python mf_tracker.py "$@"

echo ""
echo "Completed at $(date)"
