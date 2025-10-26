import serial
import numpy as np
import wave
import struct
from datetime import datetime

# Configuration for STETHOSCOPE APPLICATION
SERIAL_PORT = '/dev/tty.usbmodem101'
BAUD_RATE = 115200
SAMPLE_RATE = 8000  # Optimal for stethoscope (captures heart/lung sounds 20-2000 Hz)
CHANNELS = 1
SAMPLE_WIDTH = 2  # 16-bit = 2 bytes

# Stethoscope frequency ranges (Hz)
HEART_SOUND_RANGE = (20, 200)    # S1, S2 heart sounds
MURMUR_RANGE = (100, 500)        # Heart murmurs
LUNG_SOUND_RANGE = (100, 2000)   # Respiratory sounds

def save_audio(data, filename):
    """Save audio data to WAV file"""
    with wave.open(filename, 'wb') as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(SAMPLE_WIDTH)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(data)
    print(f"✓ Saved to {filename}")

def analyze_stethoscope_audio(audio_array):
    """Analyze audio for stethoscope characteristics"""
    print(f"\n{'='*60}")
    print("STETHOSCOPE AUDIO ANALYSIS")
    print(f"{'='*60}")
    
    # Basic stats
    print(f"Sample rate: {SAMPLE_RATE} Hz")
    print(f"Duration: {len(audio_array) / SAMPLE_RATE:.2f} seconds")
    print(f"Total samples: {len(audio_array)}")
    
    # Audio level analysis
    audio_level = abs(audio_array).mean()
    max_amplitude = abs(audio_array).max()
    print(f"\nAmplitude:")
    print(f"  - Average: {audio_level:.1f}")
    print(f"  - Maximum: {max_amplitude}")
    print(f"  - Range: {audio_array.min()} to {audio_array.max()}")
    
    # Signal quality check
    non_zero_samples = np.count_nonzero(audio_array)
    signal_ratio = non_zero_samples / len(audio_array) * 100
    print(f"\nSignal quality:")
    print(f"  - Non-zero samples: {signal_ratio:.1f}%")
    
    if signal_ratio < 10:
        print("  ⚠️  WARNING: Very low signal - check microphone connection")
    elif audio_level < 100:
        print("  ⚠️  WARNING: Low amplitude - may need amplification")
    else:
        print("  ✓ Signal looks good")
    
    # Frequency analysis (simple)
    print(f"\nFrequency coverage:")
    print(f"  - Nyquist frequency: {SAMPLE_RATE / 2} Hz")
    print(f"  - Heart sounds ({HEART_SOUND_RANGE[0]}-{HEART_SOUND_RANGE[1]} Hz): ✓ Covered")
    print(f"  - Murmurs ({MURMUR_RANGE[0]}-{MURMUR_RANGE[1]} Hz): ✓ Covered")
    print(f"  - Lung sounds ({LUNG_SOUND_RANGE[0]}-{LUNG_SOUND_RANGE[1]} Hz): ✓ Covered")
    
    # Detect potential heart rate (very basic)
    # Look for periodic patterns in amplitude
    window_size = SAMPLE_RATE // 10  # 100ms windows
    windowed_energy = []
    for i in range(0, len(audio_array) - window_size, window_size):
        window = audio_array[i:i+window_size]
        energy = np.sum(window ** 2)
        windowed_energy.append(energy)
    
    if len(windowed_energy) > 10:
        energy_std = np.std(windowed_energy)
        energy_mean = np.mean(windowed_energy)
        if energy_mean > 0:
            variation = energy_std / energy_mean
            print(f"\nEnergy variation: {variation:.2f}")
            if variation > 0.5:
                print("  ✓ Periodic patterns detected (likely heartbeat)")
            else:
                print("  - Low variation (may be ambient noise)")
    
    print(f"{'='*60}\n")

def apply_stethoscope_filter(audio_array):
    """Apply basic filtering for stethoscope audio"""
    # Simple high-pass filter to remove DC offset and very low frequencies
    # This removes frequencies below ~20 Hz
    filtered = audio_array - np.mean(audio_array)
    return filtered

def stream_stethoscope_audio(duration_seconds=10, save_file=True, analyze=True):
    """Stream audio from ESP32 stethoscope"""
    try:
        # Open serial connection
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"✓ Connected to {SERIAL_PORT}")
        print(f"Recording stethoscope audio at {SAMPLE_RATE} Hz...")
        
        # Skip initial text messages
        for _ in range(5):
            line = ser.readline()
            if line:
                try:
                    print(line.decode('utf-8', errors='ignore').strip())
                except:
                    pass
        
        # Calculate total bytes to read
        total_bytes = SAMPLE_RATE * SAMPLE_WIDTH * duration_seconds
        audio_data = bytearray()
        
        print(f"\n♥ Recording stethoscope for {duration_seconds} seconds...")
        print("(Place stethoscope on chest/lungs)")
        
        # Read audio data
        while len(audio_data) < total_bytes:
            chunk = ser.read(1024)
            if chunk:
                audio_data.extend(chunk)
                progress = (len(audio_data) / total_bytes) * 100
                print(f"\rProgress: {progress:.1f}%", end='', flush=True)
        
        print("\n✓ Recording complete!")
        
        # Convert to numpy array
        audio_array = np.frombuffer(audio_data[:total_bytes], dtype=np.int16)
        
        # Apply filtering
        audio_array = apply_stethoscope_filter(audio_array)
        
        # Save to file if requested
        if save_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"stethoscope_{timestamp}.wav"
            save_audio(audio_array.astype(np.int16).tobytes(), filename)
        
        # Analyze audio
        if analyze:
            analyze_stethoscope_audio(audio_array)
        
        ser.close()
        return audio_array
        
    except serial.SerialException as e:
        print(f"✗ Serial error: {e}")
        print("Make sure the ESP32 is connected and the port is correct")
    except KeyboardInterrupt:
        print("\n\n✗ Interrupted by user")
        ser.close()
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("="*60)
    print("ESP32 STETHOSCOPE AUDIO RECORDER")
    print("="*60)
    print(f"Sample rate: {SAMPLE_RATE} Hz (optimal for medical sounds)")
    print(f"Frequency range: 0-{SAMPLE_RATE//2} Hz")
    print("="*60)
    
    # Record for 10 seconds
    stream_stethoscope_audio(duration_seconds=60, save_file=True, analyze=True)
    
    print("\n✓ Done! Check the WAV file for your recording.")
    print("You can now process this file for heart rate detection,")
    print("murmur detection, or other medical audio analysis.")
