#!/bin/bash

echo "=================================="
echo "Asthma Monitoring Flask Server"
echo "=================================="
echo ""

# Check if dependencies are installed
echo "Checking dependencies..."

python3 -c "import flask" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "⚠️  Flask not installed. Installing..."
    pip install flask flask-cors flask-socketio python-socketio
fi

echo "✓ Dependencies OK"
echo ""

# Check if ESP32 is connected
echo "Checking ESP32 connection..."
if [ -e "/dev/tty.usbmodem101" ]; then
    echo "✓ ESP32 detected at /dev/tty.usbmodem101"
else
    echo "⚠️  ESP32 not detected. Please connect your device."
    echo "   Available ports:"
    ls /dev/tty.* 2>/dev/null | head -5
fi

echo ""
echo "=================================="
echo "Starting Flask Server..."
echo "=================================="
echo ""
echo "Dashboard will be available at:"
echo "  http://localhost:5000"
echo ""
echo "Press Ctrl+C to stop the server"
echo "=================================="
echo ""

# Start the server
python3 flask_server.py
