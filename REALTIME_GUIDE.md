# Real-Time Asthma Monitoring Guide

## Quick Start

### 1. Upload ESP32 Code
```bash
# Upload esp32_audio_binary.ino to your ESP32 XIAO S3 Sense
# Make sure it's configured for 8000 Hz
```

### 2. Run Real-Time Monitor
```bash
python realtime_asthma_monitor.py
```

That's it! The system will now continuously monitor for asthma indicators.

---

## How It Works

### Pipeline Flow

```
┌─────────────────────────────────────────────────────────┐
│  ESP32 XIAO S3 Sense                                    │
│  ├─ PDM Microphone captures audio                       │
│  ├─ Samples at 8000 Hz                                  │
│  └─ Sends binary data via USB serial                    │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│  Python Real-Time Monitor                               │
│  ├─ Records 10-second audio chunks                      │
│  ├─ Saves to WAV files (optional)                       │
│  └─ Queues for analysis                                 │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│  Asthma Detection Pipeline                              │
│  ├─ 1. Cough detection & filtering                      │
│  ├─ 2. Wheezing detection (100-1000 Hz)                 │
│  ├─ 3. Breathing rate analysis                          │
│  ├─ 4. E/I ratio calculation                            │
│  ├─ 5. Intensity measurement                            │
│  └─ 6. Risk scoring (0-100)                             │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│  Real-Time Display                                      │
│  ├─ Live risk level (LOW/MILD/MODERATE/HIGH)            │
│  ├─ Detailed metrics breakdown                          │
│  ├─ Trend analysis (last 5 cycles)                      │
│  └─ Alerts for high-risk detections                     │
└─────────────────────────────────────────────────────────┘
```

---

## Configuration

Edit these variables in `realtime_asthma_monitor.py`:

### Serial Configuration
```python
SERIAL_PORT = '/dev/tty.usbmodem101'  # Your ESP32 port
BAUD_RATE = 115200                     # Must match ESP32
SAMPLE_RATE = 8000                     # Must match ESP32
```

### Recording Configuration
```python
RECORDING_DURATION = 10    # Seconds per analysis cycle
CONTINUOUS_MODE = True     # Keep monitoring (False = single cycle)
SAVE_RECORDINGS = True     # Save WAV files
OUTPUT_DIR = "recordings"  # Where to save recordings
```

### Alert Thresholds
```python
ALERT_THRESHOLD_MODERATE = 40  # Moderate risk alert
ALERT_THRESHOLD_HIGH = 60      # High risk alert
```

---

## Output Display

### Real-Time Display Format

```
======================================================================
CYCLE #5 - 2025-10-26 01:30:45
======================================================================

RISK LEVEL: MODERATE (45.2/100)

📊 DETAILED METRICS:
  ├─ Wheezing:        60/100  (3 segments, 15.2%)
  ├─ Breathing Rate:  40/100  (22.5 breaths/min)
  ├─ E/I Ratio:       30/100  (1.45)
  └─ Intensity:       20/100  (1250.5)

🔍 DETECTION INFO:
  ├─ Breaths detected: 4
  └─ Coughs filtered:  1

💾 Saved: cycle_005_013045.wav

⚠️  MODERATE RISK - Monitor symptoms closely.
======================================================================

📈 TREND (last 5 cycles):
  #  1 ████████████████ 32.1
  #  2 ██████████████████ 36.5
  #  3 ████████████████████ 40.2
  #  4 ██████████████████████ 44.8
  #  5 ██████████████████████ 45.2
  ⬆️  Increasing trend (+13.1)
```

---

## Features

### ✅ Real-Time Monitoring
- Continuous audio recording and analysis
- Live risk assessment every 10 seconds
- No manual intervention needed

### ✅ Automatic Cough Filtering
- Detects and filters out coughs
- Prevents false positives in breathing detection
- Shows cough count in results

### ✅ Comprehensive Analysis
- **Wheezing**: Primary asthma indicator
- **Breathing Rate**: Detects tachypnea
- **E/I Ratio**: Prolonged expiration detection
- **Intensity**: Breath sound strength

### ✅ Trend Tracking
- Displays last 5 cycles
- Shows trend direction (increasing/decreasing/stable)
- Helps identify worsening symptoms

### ✅ Smart Alerts
- **MODERATE** (40-60): Yellow warning
- **HIGH** (60+): Red alert
- Visual and text notifications

### ✅ Data Recording
- Saves all audio chunks as WAV files
- Organized in `recordings/` directory
- Timestamped filenames for easy tracking

---

## Usage Scenarios

### Scenario 1: Continuous Home Monitoring
```python
RECORDING_DURATION = 10
CONTINUOUS_MODE = True
SAVE_RECORDINGS = True
```
- Monitors continuously
- Saves all recordings
- Good for overnight monitoring

### Scenario 2: Quick Check
```python
RECORDING_DURATION = 10
CONTINUOUS_MODE = False
SAVE_RECORDINGS = False
```
- Single 10-second analysis
- No file saving
- Quick symptom check

### Scenario 3: Exercise Monitoring
```python
RECORDING_DURATION = 5
CONTINUOUS_MODE = True
SAVE_RECORDINGS = True
```
- Shorter cycles for active monitoring
- Tracks symptoms during exercise
- Saves data for review

---

## Interpreting Results

### Risk Levels

| Score | Level | Color | Meaning | Action |
|-------|-------|-------|---------|--------|
| 0-20 | LOW | 🟢 Green | No significant indicators | Continue normal routine |
| 20-40 | MILD | 🟡 Yellow | Mild indicators present | Monitor symptoms |
| 40-60 | MODERATE | 🟠 Orange | Moderate indicators | Consider contacting doctor |
| 60-100 | HIGH | 🔴 Red | Significant indicators | Seek medical attention |

### Wheezing Score
- **0**: No wheezing detected
- **25**: Mild wheezing (<10% of recording)
- **60**: Moderate wheezing (10-30%)
- **100**: Severe wheezing (>30%)

### Breathing Rate
- **Normal**: 12-20 breaths/minute
- **Mild elevation**: 20-25 breaths/minute
- **Moderate elevation**: 25-30 breaths/minute
- **Severe elevation**: >30 breaths/minute

### E/I Ratio
- **Normal**: 1.0-1.2
- **Mild prolongation**: 1.2-1.5
- **Moderate prolongation**: 1.5-2.0
- **Severe prolongation**: >2.0

---

## Troubleshooting

### No Audio Detected
```
Problem: "Could not detect breathing pattern"
Solution:
  1. Check stethoscope placement (chest/back)
  2. Ensure good contact with skin
  3. Record in quiet environment
  4. Try longer recording duration (15-20s)
```

### High Cough Count
```
Problem: Too many coughs detected
Solution:
  1. Record during calm breathing
  2. Avoid talking during recording
  3. Coughs are automatically filtered
  4. Check if threshold is too sensitive
```

### Connection Issues
```
Problem: "Serial error" or timeout
Solution:
  1. Check USB cable connection
  2. Verify correct COM port
  3. Restart ESP32
  4. Check ESP32 is running binary audio code
```

### Inconsistent Results
```
Problem: Risk scores vary widely
Solution:
  1. Use consistent stethoscope placement
  2. Record at same time of day
  3. Ensure patient is calm
  4. Look at trends, not individual readings
```

---

## Data Management

### Recorded Files
- Location: `recordings/` directory
- Format: `cycle_XXX_HHMMSS.wav`
- Each file is 10 seconds at 8000 Hz
- ~160 KB per file

### Storage Requirements
- 1 hour continuous: ~360 files, ~58 MB
- 1 day continuous: ~8,640 files, ~1.4 GB
- 1 week continuous: ~60,480 files, ~9.7 GB

### Cleanup
```bash
# Delete old recordings (older than 7 days)
find recordings/ -name "*.wav" -mtime +7 -delete

# Keep only high-risk recordings
# (manually review and delete low-risk files)
```

---

## Safety & Disclaimers

### ⚠️ Important Warnings

1. **Not a Medical Device**: This is a prototype screening tool
2. **Not for Diagnosis**: Cannot diagnose asthma
3. **Not for Emergencies**: Do not use during acute attacks
4. **Consult Doctors**: Always seek professional medical advice
5. **No Treatment Decisions**: Do not adjust medications based on results

### Recommended Use
- ✓ Home symptom monitoring
- ✓ Tracking trends over time
- ✓ Educational purposes
- ✓ Research and development
- ✗ Medical diagnosis
- ✗ Emergency situations
- ✗ Medication decisions

---

## Advanced Tips

### Optimize for Your Environment
1. **Calibrate thresholds** based on your recordings
2. **Adjust recording duration** for your needs
3. **Customize alert levels** based on your symptoms
4. **Track patterns** over days/weeks

### Integration Ideas
- Export data to CSV for analysis
- Send alerts via email/SMS
- Log to database for long-term tracking
- Create daily/weekly reports
- Integrate with health apps

### Performance Optimization
- Reduce `RECORDING_DURATION` for faster cycles
- Disable `SAVE_RECORDINGS` to save storage
- Use SSD for faster file I/O
- Close other programs for better real-time performance

---

## Support

For issues or questions:
1. Check ESP32 is running `esp32_audio_binary.ino`
2. Verify sample rate matches (8000 Hz)
3. Test with `stethoscope_audio.py` first
4. Check serial port permissions
5. Review error messages carefully
