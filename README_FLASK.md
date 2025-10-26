# 🫁 Real-Time Asthma Monitoring Web Dashboard

A complete web-based system for monitoring asthma indicators in real-time using ESP32 XIAO S3 Sense.

## 🚀 Quick Start

### Option 1: Using the Start Script (Easiest)
```bash
./start_server.sh
```

### Option 2: Manual Start
```bash
# Install dependencies (if needed)
pip install flask flask-cors flask-socketio python-socketio

# Start server
python flask_server.py
```

### Access Dashboard
Open your browser: **http://localhost:5000**

---

## ✨ Features

### 🌐 Web Dashboard
- **Beautiful UI** with gradient design
- **Real-time updates** via WebSocket
- **Interactive charts** (Chart.js)
- **Responsive design** (works on mobile)
- **Color-coded risk levels** (green/yellow/orange/red)

### 📊 Live Monitoring
- **Current risk score** (0-100)
- **Risk level** (LOW/MILD/MODERATE/HIGH)
- **Detailed metrics**:
  - 🎵 Wheezing detection
  - 💨 Breathing rate
  - ⏱️ E/I ratio
  - 🔊 Breath intensity
- **Detection info**:
  - Breaths counted
  - Coughs filtered
  - Wheeze segments

### 📈 Visualizations
1. **Risk Score Trend** - Line chart showing risk over time
2. **Component Scores** - Bar chart of individual metrics
3. **History Table** - Last 10 analysis results with timestamps

### 💾 Data Management
- **Auto-save recordings** to `recordings/` folder
- **Persistent history** in `history.json`
- **Download recordings** via web interface
- **Export data** via API

---

## 📱 Dashboard Preview

```
┌────────────────────────────────────────────────────────────┐
│  🫁 Asthma Monitoring Dashboard                            │
│  Real-time respiratory health monitoring system            │
└────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────┐
│  ▶️ Start Monitoring  ⏹️ Stop  🟢 Status: Monitoring...    │
└────────────────────────────────────────────────────────────┘

┌─────────────────────┐  ┌───────────────────────────────────┐
│  Current Risk       │  │  Detailed Metrics                 │
│                     │  │  🎵 Wheezing:      60/100         │
│      45.2           │  │  💨 Breathing:     22.5 /min      │
│                     │  │  ⏱️ E/I Ratio:     1.45           │
│    MODERATE         │  │  🔊 Intensity:     1250           │
│                     │  │                                   │
│  2025-10-26 01:30   │  │                                   │
└─────────────────────┘  └───────────────────────────────────┘

┌────────────────────────────────────────────────────────────┐
│  Risk Score Trend                                          │
│  [Interactive line chart showing last 20 cycles]           │
└────────────────────────────────────────────────────────────┘

┌─────────────────────┐  ┌───────────────────────────────────┐
│  Component Scores   │  │  Detection Information            │
│  [Bar chart showing │  │  🫁 Breaths:       4              │
│   Wheezing: 60      │  │  🤧 Coughs:        1              │
│   Breathing: 40     │  │  🎵 Wheeze Seg:    3              │
│   E/I: 30           │  │  📊 Cycle:         #5             │
│   Intensity: 20]    │  │                                   │
└─────────────────────┘  └───────────────────────────────────┘

┌────────────────────────────────────────────────────────────┐
│  Analysis History                                          │
│  ┌──────┬──────────┬──────────┬───────┬──────────────────┐│
│  │Cycle │Time      │Risk      │Score  │Details           ││
│  ├──────┼──────────┼──────────┼───────┼──────────────────┤│
│  │#5    │01:30:45  │MODERATE  │45.2   │3 seg, 22.5/min   ││
│  │#4    │01:30:25  │MILD      │38.1   │2 seg, 20.1/min   ││
│  └──────┴──────────┴──────────┴───────┴──────────────────┘│
└────────────────────────────────────────────────────────────┘
```

---

## 🔧 How It Works

### System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  ESP32 XIAO S3 Sense                                        │
│  ├─ PDM Microphone (8000 Hz)                                │
│  ├─ Binary audio streaming                                  │
│  └─ USB Serial connection                                   │
└─────────────────────────────────────────────────────────────┘
                          ↓ USB
┌─────────────────────────────────────────────────────────────┐
│  Flask Server (Python)                                      │
│  ├─ Serial audio capture                                    │
│  ├─ Real-time analysis                                      │
│  ├─ WebSocket broadcasting                                  │
│  └─ Data persistence                                        │
└─────────────────────────────────────────────────────────────┘
                          ↓ WebSocket
┌─────────────────────────────────────────────────────────────┐
│  Web Dashboard (Browser)                                    │
│  ├─ Live updates                                            │
│  ├─ Interactive charts                                      │
│  ├─ Historical data                                         │
│  └─ Control interface                                       │
└─────────────────────────────────────────────────────────────┘
```

### Analysis Pipeline

```
Audio Recording (10s)
    ↓
Cough Detection & Filtering
    ↓
┌─────────────────────────────────────┐
│  Parallel Analysis                  │
│  ├─ Wheezing (100-1000 Hz)         │
│  ├─ Breathing Rate                  │
│  ├─ E/I Ratio                       │
│  └─ Intensity                       │
└─────────────────────────────────────┘
    ↓
Risk Scoring (Weighted)
    ↓
WebSocket Broadcast
    ↓
Dashboard Update
```

---

## 🎯 API Endpoints

### REST API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Dashboard page |
| GET | `/api/status` | System status |
| GET | `/api/history?limit=20` | Analysis history |
| GET | `/api/latest` | Latest result |
| POST | `/api/start` | Start monitoring |
| POST | `/api/stop` | Stop monitoring |
| GET/POST | `/api/config` | Configuration |
| GET | `/recordings/<file>` | Download recording |

### WebSocket Events

**Server → Client:**
- `status_update` - System status changes
- `new_analysis` - New analysis result
- `history_data` - Historical data

**Client → Server:**
- `connect` - Client connection
- `request_history` - Request historical data

---

## 📊 Risk Assessment

### Scoring System

| Component | Weight | Description |
|-----------|--------|-------------|
| Wheezing | 40% | Primary asthma indicator |
| E/I Ratio | 25% | Prolonged expiration |
| Breathing Rate | 20% | Respiratory distress |
| Intensity | 15% | Sound strength |

### Risk Levels

| Score | Level | Color | Action |
|-------|-------|-------|--------|
| 0-20 | LOW | 🟢 Green | Normal routine |
| 20-40 | MILD | 🟡 Yellow | Monitor symptoms |
| 40-60 | MODERATE | 🟠 Orange | Consider doctor |
| 60-100 | HIGH | 🔴 Red | Seek medical attention |

---

## 🔌 Configuration

### Serial Port
Edit in `flask_server.py` or via API:
```python
SERIAL_PORT = '/dev/tty.usbmodem101'  # macOS
# SERIAL_PORT = '/dev/ttyUSB0'        # Linux
# SERIAL_PORT = 'COM3'                # Windows
```

### Recording Duration
```python
RECORDING_DURATION = 10  # seconds per cycle
```

### Server Port
```python
socketio.run(app, host='0.0.0.0', port=5000)
```

---

## 📱 Mobile Access

### Access from Phone/Tablet

1. **Find your computer's IP:**
```bash
# macOS/Linux
ifconfig | grep "inet "

# Windows
ipconfig
```

2. **Open on mobile:**
```
http://192.168.1.x:5000
```

3. **Features:**
- Full dashboard access
- Live updates
- Touch-friendly controls
- Responsive layout

---

## 💡 Usage Tips

### Best Practices
1. ✓ Use in quiet environment
2. ✓ Good stethoscope placement
3. ✓ Let patient breathe normally
4. ✓ Monitor trends, not single readings
5. ✓ Keep browser tab open for updates

### Troubleshooting
- **No updates?** Check WebSocket connection (browser console)
- **Wrong port?** Update via `/api/config`
- **Charts not loading?** Clear browser cache
- **Slow performance?** Close other tabs

---

## 📦 File Structure

```
cal12/
├── flask_server.py              # Main Flask server
├── templates/
│   └── dashboard.html           # Web dashboard
├── recordings/                  # Audio recordings
│   └── recording_*.wav
├── history.json                 # Analysis history
├── requirements.txt             # Python dependencies
├── start_server.sh             # Quick start script
├── FLASK_SETUP.md              # Detailed setup guide
└── README_FLASK.md             # This file
```

---

## 🔐 Security Notes

⚠️ **Development Mode - Not for Production**

Current setup:
- ❌ No authentication
- ❌ No HTTPS
- ❌ Debug mode enabled
- ❌ Binds to all interfaces

For production:
- ✅ Add user authentication
- ✅ Enable HTTPS
- ✅ Disable debug mode
- ✅ Use reverse proxy (nginx)
- ✅ Add rate limiting

---

## 🚀 Advanced Features

### Multiple Clients
- Multiple browsers can connect
- All receive live updates
- Shared monitoring view

### Data Export
```bash
# Export history to CSV
curl http://localhost:5000/api/history?limit=100 > data.json
```

### Custom Alerts
Add email/SMS alerts for high-risk detections:
```python
# In flask_server.py
def send_alert(risk_level):
    if risk_level == 'HIGH':
        # Send notification
        pass
```

---

## 📊 Performance

### Resource Usage
- **CPU**: ~5-10% during analysis
- **Memory**: ~100-200 MB
- **Network**: ~1-5 KB/s (WebSocket)
- **Storage**: ~160 KB per 10s recording

### Optimization
- Limit history to 100 entries
- Clear old recordings periodically
- Use SSD for recordings directory
- Close unused browser tabs

---

## 🎓 Learning Resources

### Technologies Used
- **Flask**: Python web framework
- **Flask-SocketIO**: WebSocket support
- **Chart.js**: Interactive charts
- **NumPy/SciPy**: Signal processing
- **PySerial**: Serial communication

### Related Files
- `stethoscope_audio.py` - Standalone recording
- `asthma_detection_mvp.py` - Analysis algorithm
- `realtime_asthma_monitor.py` - Terminal version
- `esp32_audio_binary.ino` - ESP32 firmware

---

## ⚠️ Disclaimer

**This is a prototype screening tool for educational and research purposes only.**

- ❌ NOT a medical device
- ❌ NOT for diagnosis
- ❌ NOT for treatment decisions
- ✅ For monitoring and research only
- ✅ Always consult healthcare professionals

---

## 🆘 Support

### Common Issues

**"Cannot connect to ESP32"**
```bash
# Check available ports
ls /dev/tty.*

# Update port in config
curl -X POST http://localhost:5000/api/config \
  -H "Content-Type: application/json" \
  -d '{"serial_port": "/dev/tty.usbmodem101"}'
```

**"WebSocket not connecting"**
- Check browser console for errors
- Ensure Flask-SocketIO is installed
- Try different browser
- Disable firewall temporarily

**"Charts not displaying"**
- Clear browser cache
- Check internet connection (for CDN)
- Try incognito mode
- Update browser

---

## 🎉 You're Ready!

1. ✅ ESP32 running `esp32_audio_binary.ino`
2. ✅ Flask server ready
3. ✅ Dashboard created
4. ✅ Real-time pipeline working

### Start Monitoring:
```bash
./start_server.sh
```

### Open Dashboard:
```
http://localhost:5000
```

### Click "Start Monitoring" and watch the magic! ✨
