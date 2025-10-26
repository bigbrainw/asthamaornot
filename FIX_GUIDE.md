# Fix for High-Pitched Beeping Sound

## The Problem

Your original ESP32 code sends **ASCII text** instead of **binary audio data**:

```cpp
// ❌ WRONG - Sends text like "1234\n"
Serial.println(sample);
```

When Python reads ASCII characters as audio samples, it creates random noise/beeping.

## The Solution

Send **raw binary data** instead:

```cpp
// ✓ CORRECT - Sends raw 16-bit audio bytes
Serial.write((uint8_t*)audioBuffer, BUFFER_SIZE * sizeof(int16_t));
```

## Step-by-Step Fix

### 1. Upload New ESP32 Code

**For stethoscope (recommended):**
- Upload `esp32_audio_binary.ino` (8 kHz)
- Uses `SAMPLE_RATE = 8000`

**For higher quality:**
- Upload `esp32_audio_16khz.ino` (16 kHz)
- Uses `SAMPLE_RATE = 16000`

### 2. Update Python Script

Make sure your Python script matches the ESP32 sample rate:

**For 8 kHz (stethoscope):**
```python
SAMPLE_RATE = 8000
```

**For 16 kHz:**
```python
SAMPLE_RATE = 16000
```

### 3. Test the Recording

```bash
# For stethoscope (8 kHz)
python stethoscope_audio.py

# Or general recording
python get_audio.py
```

## Key Differences

### Old Code (Text Mode - WRONG)
```cpp
void loop() {
  int sample = I2S.read();
  if (sample && sample != -1 && sample != 1) {
    Serial.println(sample);  // ❌ Sends ASCII text
  }
}
```

**Problems:**
- Sends ASCII characters (e.g., "1234\n" = 5 bytes)
- Variable length per sample
- Python interprets ASCII as random audio
- Results in high-pitched beeping/noise

### New Code (Binary Mode - CORRECT)
```cpp
void loop() {
  // Fill buffer
  for (int i = 0; i < BUFFER_SIZE; i++) {
    audioBuffer[i] = (int16_t)I2S.read();
  }
  
  // Send binary data
  Serial.write((uint8_t*)audioBuffer, BUFFER_SIZE * sizeof(int16_t));
  Serial.flush();
}
```

**Benefits:**
- Sends raw binary bytes
- Fixed 2 bytes per sample (16-bit)
- Python reads correct audio data
- Results in clear, normal-sounding audio

## Verification

After uploading the new code, you should see:

1. **Serial Monitor** (Arduino IDE):
   - Initial text messages
   - Then binary data (looks like gibberish - this is correct!)

2. **Python output**:
   - "Recording for X seconds..."
   - Progress bar
   - "Audio stats - Min: -XXXX, Max: XXXX"
   - Audio level should be reasonable (not near 0)

3. **WAV file**:
   - Should sound like actual audio
   - No high-pitched beeping
   - Clear heart/lung sounds (if using stethoscope)

## Troubleshooting

### Still sounds wrong?
1. Check sample rate matches between ESP32 and Python
2. Try different sample rates (8000, 16000)
3. Check serial port is correct
4. Ensure good microphone connection

### No sound at all?
1. Check microphone is enabled
2. Verify PDM pins (42, 41) are correct
3. Test with louder sound source
4. Check I2S initialization succeeded

### Choppy audio?
1. Increase `BUFFER_SIZE` (try 1024)
2. Ensure stable USB connection
3. Close other serial programs
4. Try higher `BAUD_RATE` (230400 or 460800)

## Sample Rate Recommendations

| Application | Sample Rate | ESP32 File | Python Setting |
|-------------|-------------|------------|----------------|
| Stethoscope | 8000 Hz | `esp32_audio_binary.ino` | `SAMPLE_RATE = 8000` |
| Voice | 16000 Hz | `esp32_audio_16khz.ino` | `SAMPLE_RATE = 16000` |
| Music | 32000+ Hz | Modify code | `SAMPLE_RATE = 32000` |

For medical stethoscope applications, **use 8000 Hz** - it's optimal and efficient.
