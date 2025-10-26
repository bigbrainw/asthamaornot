# Stethoscope Sample Rate Guide

## Quick Answer
**Use 8000 Hz for stethoscope applications** - it's the lowest rate that captures all medically relevant sounds.

## Why 8000 Hz?

### Medical Audio Frequency Ranges
- **Heart sounds (S1, S2)**: 20-200 Hz (main energy)
- **Heart murmurs**: 100-500 Hz
- **Lung sounds**: 100-2000 Hz
- **Abnormal sounds**: up to 2000 Hz

### Nyquist Theorem
To capture frequencies up to 2000 Hz, you need **at least 4000 Hz sampling rate** (2× the highest frequency).

**8000 Hz** provides:
- ✓ Captures all frequencies up to 4000 Hz
- ✓ More than enough for medical sounds (20-2000 Hz)
- ✓ Efficient data transmission
- ✓ Lower processing requirements
- ✓ Less storage space
- ✓ Faster real-time analysis

## Sample Rate Comparison

| Sample Rate | Max Frequency | Medical Use | Efficiency |
|-------------|---------------|-------------|------------|
| **8000 Hz** | 4000 Hz | ✓✓✓ Perfect | ✓✓✓ Best |
| 16000 Hz | 8000 Hz | ✓✓ Good (overkill) | ✓✓ Good |
| 32000 Hz | 16000 Hz | ✗ Unnecessary | ✗ Wasteful |
| 48000 Hz | 24000 Hz | ✗ Unnecessary | ✗ Very wasteful |

## Data Size Comparison (10 seconds of audio)

```
8000 Hz:  160 KB  ← Recommended
16000 Hz: 320 KB  (2× larger)
32000 Hz: 640 KB  (4× larger)
48000 Hz: 960 KB  (6× larger)
```

## Professional Medical Standards

- **Digital stethoscopes**: typically use 4000-8000 Hz
- **ECG monitors**: 500-1000 Hz (even lower!)
- **Medical ultrasound**: 2-15 MHz (different application)
- **Phonocardiography**: 20-1000 Hz

## Your Test Results

Based on your generated files:
- `audio_8000hz_*.wav` - **Use this one** ✓
- `audio_16000hz_*.wav` - Also works but 2× larger
- `audio_24000hz_*.wav` - Unnecessary for stethoscope
- `audio_32000hz_*.wav` - Unnecessary for stethoscope
- `audio_48000hz_*.wav` - Unnecessary for stethoscope

## Implementation

Update your `get_audio.py`:

```python
SAMPLE_RATE = 8000  # Optimal for stethoscope
```

Or use the dedicated `stethoscope_audio.py` script which includes:
- Optimized 8000 Hz sampling
- Automatic filtering
- Medical audio analysis
- Heart rate detection hints
- Signal quality checks

## Run the Stethoscope Script

```bash
python stethoscope_audio.py
```

This will:
1. Record at 8000 Hz (optimal rate)
2. Apply basic filtering
3. Analyze signal quality
4. Check for periodic patterns (heartbeat)
5. Save as WAV file

## Additional Benefits of 8000 Hz

1. **Real-time processing**: Lower latency
2. **Battery life**: Less power consumption
3. **Transmission**: Faster over Bluetooth/WiFi
4. **Storage**: More recordings fit on SD card
5. **Analysis**: Faster FFT and signal processing

## When to Use Higher Rates

Higher sample rates (16000+ Hz) are only needed for:
- High-fidelity music recording
- Ultrasonic applications
- Research requiring >2000 Hz analysis
- Voice recognition (16000 Hz standard)

For medical stethoscope applications, **8000 Hz is the sweet spot**.
