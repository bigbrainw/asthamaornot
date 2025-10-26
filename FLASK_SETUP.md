# Flask Web Server Setup Guide

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Upload ESP32 Code
Make sure `esp32_audio_binary.ino` is running on your ESP32 XIAO S3 Sense.

### 3. Start the Server
```bash
python flask_server.py
```

### 4. Open Dashboard
Open your browser and go to: **http://localhost:5000**

---

## Features

### 🌐 Web Dashboard
- **Real-time monitoring** with live updates
- **Interactive charts** showing trends
- **Risk assessment** with color-coded alerts
- **Historical data** tracking
- **Start/Stop controls** from web interface

### 📊 Live Updates
- WebSocket connection for instant updates
- No page refresh needed
- Real-time risk score display
- Live trend charts

### 📈 Visualizations
- **Risk Score Trend**: Line chart showing risk over time
- **Component Scores**: Bar chart of individual metrics
- **History Table**: Last 10 analysis results
- **Live Metrics**: Current breathing rate, wheezing, etc.

### 💾 Data Management
- Automatic saving of all recordings
- JSON history file for persistence
- Download recordings via web interface
- Keeps last 100 analysis results

---

## Dashboard Layout

```
┌─────────────────────────────────────────────────────────┐
│  🫁 Asthma Monitoring Dashboard                         │
│  Real-time respiratory health monitoring system         │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│  ▶️ Start    ⏹️ Stop    🟢 Status: Monitoring...        │
└─────────────────────────────────────────────────────────┘

┌──────────────────────┐  ┌──────────────────────────────┐
│  Current Risk        │  │  Detailed Metrics            │
│                      │  │  🎵 Wheezing:      60/100    │
│      45.2            │  │  💨 Breathing:     22.5/min  │
│                      │  │  ⏱️ E/I Ratio:     1.45      │
│    MODERATE          │  │  🔊 Intensity:     1250      │
└──────────────────────┘  └──────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│  Risk Score Trend                                       │
│  [Line chart showing last 20 cycles]                    │
└─────────────────────────────────────────────────────────┘

┌──────────────────────┐  ┌──────────────────────────────┐
│  Component Scores    │  │  Detection Information       │
│  [Bar chart]         │  │  🫁 Breaths:       4         │
│                      │  │  🤧 Coughs:        1         │
└──────────────────────┘  └──────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│  Analysis History                                       │
│  [Table of last 10 results]                             │
└─────────────────────────────────────────────────────────┘
```

---

## API Endpoints

### GET `/api/status`
Get current system status

**Response:**
```json
{
  "monitoring_active": true,
  "current_status": {
    "status": "monitoring",
    "message": "Cycle 5 complete",
    "last_update": "2025-10-26T01:30:45"
  },
  "history_count": 5
}
```

### GET `/api/history?limit=20`
Get analysis history

**Response:**
```json
[
  {
    "timestamp": "2025-10-26T01:30:45",
    "cycle": 5,
    "total_score": 45.2,
    "risk_level": "MODERATE",
    "wheeze_score": 60,
    "breathing_rate": 22.5,
    ...
  }
]
```

### GET `/api/latest`
Get latest analysis result

### POST `/api/start`
Start monitoring

### POST `/api/stop`
Stop monitoring

### GET/POST `/api/config`
Get or update configuration

### GET `/recordings/<filename>`
Download a recording file

---

## WebSocket Events

### Client → Server

**`connect`**
- Client connects to server
- Server sends current status

**`request_history`**
```javascript
socket.emit('request_history', { limit: 20 });
```

### Server → Client

**`status_update`**
```javascript
{
  "status": "monitoring",
  "message": "Recording cycle 5...",
  "last_update": "2025-10-26T01:30:45"
}
```

**`new_analysis`**
```javascript
{
  "timestamp": "2025-10-26T01:30:45",
  "total_score": 45.2,
  "risk_level": "MODERATE",
  ...
}
```

**`history_data`**
```javascript
[/* array of analysis results */]
```

---

## Configuration

Edit these variables in `flask_server.py`:

### Serial Configuration
```python
SERIAL_PORT = '/dev/tty.usbmodem101'
BAUD_RATE = 115200
SAMPLE_RATE = 8000
```

### Server Configuration
```python
RECORDING_DURATION = 10  # seconds
OUTPUT_DIR = "recordings"
HISTORY_FILE = "history.json"
```

### Or use the API
```bash
curl -X POST http://localhost:5000/api/config \
  -H "Content-Type: application/json" \
  -d '{"serial_port": "/dev/ttyUSB0", "recording_duration": 15}'
```

---

## Usage Scenarios

### Scenario 1: Home Monitoring
1. Open dashboard in browser
2. Click "Start Monitoring"
3. Leave browser open
4. System continuously monitors and displays results
5. Check dashboard anytime for current status

### Scenario 2: Remote Monitoring
1. Start server on local network
2. Access from any device: `http://192.168.1.x:5000`
3. Multiple users can view same dashboard
4. All see live updates simultaneously

### Scenario 3: Data Collection
1. Start monitoring
2. Let it run for hours/days
3. All data saved to `history.json`
4. All recordings saved to `recordings/` folder
5. Export data for analysis

---

## Advanced Features

### Multiple Clients
- Multiple browsers can connect simultaneously
- All receive live updates via WebSocket
- Shared view of monitoring data

### Data Persistence
- History saved to `history.json`
- Survives server restarts
- Keeps last 100 analyses

### Recording Management
- All audio saved as WAV files
- Timestamped filenames
- Downloadable via web interface
- Located in `recordings/` directory

---

## Troubleshooting

### Port Already in Use
```bash
# Change port in flask_server.py
socketio.run(app, host='0.0.0.0', port=5001)
```

### Can't Connect to ESP32
1. Check serial port in browser console
2. Update via API:
```bash
curl -X POST http://localhost:5000/api/config \
  -H "Content-Type: application/json" \
  -d '{"serial_port": "/dev/tty.usbmodem101"}'
```

### WebSocket Not Connecting
1. Check browser console for errors
2. Ensure Flask-SocketIO is installed
3. Try disabling firewall temporarily
4. Check CORS settings

### Charts Not Displaying
1. Check browser console for errors
2. Ensure Chart.js is loading
3. Clear browser cache
4. Try different browser

---

## Browser Compatibility

✅ **Supported:**
- Chrome/Edge (recommended)
- Firefox
- Safari
- Opera

❌ **Not Supported:**
- Internet Explorer

---

## Mobile Access

The dashboard is responsive and works on mobile devices:

1. **Find your computer's IP address:**
```bash
# macOS/Linux
ifconfig | grep "inet "

# Windows
ipconfig
```

2. **Access from mobile:**
```
http://192.168.1.x:5000
```

3. **Features on mobile:**
- Full dashboard access
- Live updates
- Start/stop controls
- View history
- Responsive layout

---

## Security Notes

⚠️ **Important:**

1. **Local Network Only**: By default, server binds to `0.0.0.0` (all interfaces)
2. **No Authentication**: Anyone on network can access
3. **No HTTPS**: Data transmitted unencrypted
4. **Development Mode**: Debug mode enabled

### For Production:
```python
# Add authentication
# Add HTTPS
# Disable debug mode
socketio.run(app, host='127.0.0.1', port=5000, debug=False)
```

---

## Performance Tips

### Optimize for Long-Running Sessions
1. Limit history to 100 entries (already implemented)
2. Clear old recordings periodically
3. Use SSD for recordings directory
4. Close unused browser tabs

### Reduce Network Usage
1. Decrease update frequency
2. Reduce chart data points
3. Compress recordings before download

---

## Integration Examples

### Export Data to CSV
```python
import json
import csv

with open('history.json', 'r') as f:
    data = json.load(f)

with open('export.csv', 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=data[0].keys())
    writer.writeheader()
    writer.writerows(data)
```

### Send Email Alerts
```python
# Add to flask_server.py
import smtplib

def send_alert(risk_level, score):
    if risk_level == 'HIGH':
        # Send email alert
        pass
```

### Log to Database
```python
# Add SQLite logging
import sqlite3

def log_to_db(results):
    conn = sqlite3.connect('asthma_data.db')
    # Insert results
    conn.close()
```

---

## Deployment

### Run as Background Service

**Linux (systemd):**
```bash
# Create service file: /etc/systemd/system/asthma-monitor.service
[Unit]
Description=Asthma Monitoring Server
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/cal12
ExecStart=/usr/bin/python3 flask_server.py
Restart=always

[Install]
WantedBy=multi-user.target

# Enable and start
sudo systemctl enable asthma-monitor
sudo systemctl start asthma-monitor
```

**macOS (launchd):**
```bash
# Create plist file
# Load with: launchctl load ~/Library/LaunchAgents/com.asthma.monitor.plist
```

---

## Support

### Common Issues

1. **"Module not found"**: Run `pip install -r requirements.txt`
2. **"Port in use"**: Change port or kill existing process
3. **"Serial error"**: Check ESP32 connection and port
4. **"No data"**: Click "Start Monitoring" button

### Debug Mode

Enable verbose logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

---

## Next Steps

1. ✅ Basic web dashboard
2. ✅ Real-time updates
3. ✅ Historical tracking
4. 🔄 Add user authentication
5. 🔄 Add data export features
6. 🔄 Add email/SMS alerts
7. 🔄 Mobile app integration
8. 🔄 Cloud storage option
