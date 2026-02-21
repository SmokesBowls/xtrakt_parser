#!/bin/bash

# Xtrakt App Starter Script

# Get directory of the script
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

# Check if venv exists, create if not
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    ./venv/bin/pip install -r requirements.txt
fi

# Kill any existing app on port 5000
echo "Checking for existing app on port 5000..."
PIDS=$(fuser 5000/tcp 2>/dev/null | awk '{print $1}')
if [ ! -z "$PIDS" ]; then
    echo "Killing processes on port 5000: $PIDS"
    kill -9 $PIDS
fi

# Run the app
echo "Starting Xtrakt on http://127.0.0.1:5000"
./venv/bin/python app.py
