import serial
import numpy as np
import wave
import struct
from datetime import datetime

# Configuration
SERIAL_PORT = '/dev/tty.usbmodem101'  # Change to your port (e.g., '/dev/ttyUSB0' on Linux)
BAUD_RATE = 115200
SAMPLE_RATE = 8000
CHANNELS = 1
SAMPLE_WIDTH = 2  # 16-bit = 2 bytes

# Common sample rates to try:
# SAMPLE_RATE = 16000  # Default
# SAMPLE_RATE = 8000   # If audio is 2x too fast
# SAMPLE_RATE = 32000  # If audio is 2x too slow
# SAMPLE_RATE = 48000  # If audio is 3x too slow

def save_audio(data, filename):
    """Save audio data to WAV file"""
    with wave.open(filename, 'wb') as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(SAMPLE_WIDTH)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(data)
    print(f"Saved to {filename}")

def stream_audio(duration_seconds=10, save_file=True):
    """Stream audio from ESP32 via serial"""
    try:
        # Open serial connection
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"Connected to {SERIAL_PORT}")
        
        # Skip initial text messages
        for _ in range(5):
            line = ser.readline()
            if line:
                print(line.decode('utf-8', errors='ignore').strip())
        
        # Calculate total bytes to read
        total_bytes = SAMPLE_RATE * SAMPLE_WIDTH * duration_seconds
        audio_data = bytearray()
        
        print(f"\nRecording for {duration_seconds} seconds...")
        
        # Read audio data
        while len(audio_data) < total_bytes:
            chunk = ser.read(1024)
            if chunk:
                audio_data.extend(chunk)
                progress = (len(audio_data) / total_bytes) * 100
                print(f"\rProgress: {progress:.1f}%", end='', flush=True)
        
        print("\n\nRecording complete!")
        
        # Save to file if requested
        if save_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"audio_{timestamp}.wav"
            save_audio(bytes(audio_data[:total_bytes]), filename)
        
        # Convert to numpy array for analysis
        audio_array = np.frombuffer(audio_data[:total_bytes], dtype=np.int16)
        print(f"Audio stats - Min: {audio_array.min()}, Max: {audio_array.max()}, Mean: {audio_array.mean():.1f}")
        
        # Check for audio issues
        print(f"\nAudio analysis:")
        print(f"  - Sample rate used: {SAMPLE_RATE} Hz")
        print(f"  - Duration: {duration_seconds} seconds")
        print(f"  - Total samples: {len(audio_array)}")
        print(f"  - Expected samples: {SAMPLE_RATE * duration_seconds}")
        
        # Check if audio is mostly silent (indicates format issue)
        non_zero_samples = np.count_nonzero(audio_array)
        if non_zero_samples < len(audio_array) * 0.01:
            print("\n⚠️  WARNING: Audio data appears mostly silent!")
            print("   This suggests a format mismatch. Try a different SAMPLE_RATE.")
        
        ser.close()
        return audio_array
        
    except serial.SerialException as e:
        print(f"Serial error: {e}")
        print("Make sure the ESP32 is connected and the port is correct")
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        ser.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    # Record for 10 seconds
    stream_audio(duration_seconds=10, save_file=True)
    
    # For continuous streaming, use:
    # stream_audio(duration_seconds=60, save_file=True)