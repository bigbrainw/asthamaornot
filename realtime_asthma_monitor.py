"""
Real-Time Asthma Monitoring Pipeline
=====================================

This script creates a continuous monitoring system that:
1. Records audio from ESP32 in real-time
2. Analyzes each recording for asthma indicators
3. Displays live results and trends
4. Alerts on high-risk detections

Usage: python realtime_asthma_monitor.py
"""

import serial
import numpy as np
import wave
import time
from datetime import datetime
from scipy import signal
from scipy.fft import fft, fftfreq
import os
import threading
import queue

# ============================================================================
# CONFIGURATION
# ============================================================================

# Serial configuration
SERIAL_PORT = '/dev/tty.usbmodem101'
BAUD_RATE = 115200
SAMPLE_RATE = 8000
CHANNELS = 1
SAMPLE_WIDTH = 2

# Recording configuration
RECORDING_DURATION = 10  # seconds per analysis cycle
CONTINUOUS_MODE = True   # Keep monitoring continuously

# Asthma detection parameters
WHEEZE_FREQ_MIN = 100
WHEEZE_FREQ_MAX = 1000
WHEEZE_DURATION_MIN = 0.25
NORMAL_BREATH_RATE_MIN = 12
NORMAL_BREATH_RATE_MAX = 20
NORMAL_EI_RATIO = 1.2
ASTHMA_EI_RATIO = 2.0

# Scoring weights
WHEEZE_SCORE_WEIGHT = 40
BREATHING_RATE_WEIGHT = 20
EXPIRATION_RATIO_WEIGHT = 25
INTENSITY_WEIGHT = 15

# Alert thresholds
ALERT_THRESHOLD_MODERATE = 40
ALERT_THRESHOLD_HIGH = 60

# Storage
SAVE_RECORDINGS = True
OUTPUT_DIR = "recordings"

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def setup_output_directory():
    """Create output directory if it doesn't exist"""
    if SAVE_RECORDINGS and not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"✓ Created output directory: {OUTPUT_DIR}")

def save_audio(data, filename):
    """Save audio data to WAV file"""
    filepath = os.path.join(OUTPUT_DIR, filename) if SAVE_RECORDINGS else filename
    with wave.open(filepath, 'wb') as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(SAMPLE_WIDTH)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(data)
    return filepath

def bandpass_filter(data, lowcut, highcut, sample_rate, order=4):
    """Apply bandpass filter"""
    nyquist = sample_rate / 2
    low = lowcut / nyquist
    high = highcut / nyquist
    b, a = signal.butter(order, [low, high], btype='band')
    return signal.filtfilt(b, a, data)

# ============================================================================
# AUDIO RECORDING
# ============================================================================

def record_audio_chunk(ser, duration_seconds):
    """Record a chunk of audio from serial"""
    total_bytes = SAMPLE_RATE * SAMPLE_WIDTH * duration_seconds
    audio_data = bytearray()
    
    start_time = time.time()
    timeout_duration = duration_seconds + 5  # Add 5 second timeout buffer
    
    while len(audio_data) < total_bytes:
        # Check for timeout
        if time.time() - start_time > timeout_duration:
            print("⚠️  Recording timeout - may have connection issues")
            break
            
        chunk = ser.read(min(1024, total_bytes - len(audio_data)))
        if chunk:
            audio_data.extend(chunk)
    
    # Convert to numpy array
    audio_array = np.frombuffer(audio_data[:total_bytes], dtype=np.int16)
    return audio_array

# ============================================================================
# COUGH DETECTION
# ============================================================================

def detect_coughs(audio_array, sample_rate):
    """Detect and mask cough events"""
    window_size = int(sample_rate * 0.05)
    hop_size = int(sample_rate * 0.01)
    
    energy = []
    for i in range(0, len(audio_array) - window_size, hop_size):
        window = audio_array[i:i+window_size]
        energy.append(np.sum(window ** 2))
    
    energy = np.array(energy)
    if len(energy) == 0:
        return np.zeros(len(audio_array), dtype=bool), 0
    
    energy_threshold = np.mean(energy) + 3.0 * np.std(energy)
    
    peaks, _ = signal.find_peaks(energy, 
                                 height=energy_threshold,
                                 distance=int(sample_rate * 0.3 / hop_size))
    
    cough_mask = np.zeros(len(audio_array), dtype=bool)
    cough_duration = int(sample_rate * 0.5)
    
    for peak in peaks:
        peak_sample = peak * hop_size
        start = max(0, peak_sample - cough_duration // 2)
        end = min(len(audio_array), peak_sample + cough_duration // 2)
        cough_mask[start:end] = True
    
    return cough_mask, len(peaks)

# ============================================================================
# WHEEZING DETECTION
# ============================================================================

def detect_wheezing(audio_array, sample_rate, cough_mask):
    """Detect wheezing - primary asthma indicator"""
    wheeze_filtered = bandpass_filter(audio_array, WHEEZE_FREQ_MIN, WHEEZE_FREQ_MAX, sample_rate)
    
    window_size = int(sample_rate * 0.05)
    hop_size = int(sample_rate * 0.01)
    
    f, t, Sxx = signal.spectrogram(wheeze_filtered, sample_rate, 
                                    nperseg=window_size, 
                                    noverlap=window_size-hop_size)
    
    wheeze_freq_mask = (f >= WHEEZE_FREQ_MIN) & (f <= WHEEZE_FREQ_MAX)
    wheeze_power = np.sum(Sxx[wheeze_freq_mask, :], axis=0)
    
    wheeze_threshold = np.mean(wheeze_power) + 1.5 * np.std(wheeze_power)
    wheeze_detected = wheeze_power > wheeze_threshold
    
    # Count wheeze segments
    wheeze_segments = []
    in_wheeze = False
    start_idx = 0
    
    for i, is_wheeze in enumerate(wheeze_detected):
        if is_wheeze and not in_wheeze:
            start_idx = i
            in_wheeze = True
        elif not is_wheeze and in_wheeze:
            duration = (i - start_idx) * (t[1] - t[0]) if len(t) > 1 else 0
            if duration >= WHEEZE_DURATION_MIN:
                wheeze_segments.append(duration)
            in_wheeze = False
    
    total_wheeze_time = sum(wheeze_segments)
    recording_duration = len(audio_array) / sample_rate
    wheeze_percentage = (total_wheeze_time / recording_duration) * 100 if recording_duration > 0 else 0
    
    # Scoring
    if len(wheeze_segments) == 0:
        wheeze_score = 0
    elif wheeze_percentage < 10:
        wheeze_score = 25
    elif wheeze_percentage < 30:
        wheeze_score = 60
    else:
        wheeze_score = 100
    
    return wheeze_score, len(wheeze_segments), wheeze_percentage

# ============================================================================
# BREATHING ANALYSIS
# ============================================================================

def analyze_breathing_rate(audio_array, sample_rate, cough_mask):
    """Analyze breathing rate"""
    breath_filtered = bandpass_filter(audio_array, 100, 2000, sample_rate)
    
    cleaned_audio = breath_filtered.copy()
    cleaned_audio[cough_mask] = cleaned_audio[cough_mask] * 0.1
    
    analytic_signal = signal.hilbert(cleaned_audio)
    envelope = np.abs(analytic_signal)
    
    window_size = int(sample_rate * 0.2)
    envelope_smooth = np.convolve(envelope, np.ones(window_size)/window_size, mode='same')
    
    min_distance = int(sample_rate * 2.0)
    threshold = np.mean(envelope_smooth) + 1.0 * np.std(envelope_smooth)
    
    peaks, _ = signal.find_peaks(envelope_smooth,
                                 height=threshold,
                                 distance=min_distance)
    
    valid_peaks = peaks[~cough_mask[peaks]] if len(peaks) > 0 else np.array([])
    
    if len(valid_peaks) > 1:
        intervals = np.diff(valid_peaks) / sample_rate
        avg_interval = np.mean(intervals)
        breathing_rate = 60 / avg_interval
        
        if NORMAL_BREATH_RATE_MIN <= breathing_rate <= NORMAL_BREATH_RATE_MAX:
            breath_score = 0
        elif breathing_rate < NORMAL_BREATH_RATE_MIN:
            breath_score = 20
        elif breathing_rate <= 25:
            breath_score = 40
        elif breathing_rate <= 30:
            breath_score = 70
        else:
            breath_score = 100
    else:
        breathing_rate = None
        breath_score = 0
        valid_peaks = np.array([])
        envelope_smooth = envelope
    
    return breath_score, breathing_rate, valid_peaks, envelope_smooth

def analyze_expiration_ratio(audio_array, sample_rate, breath_peaks, envelope):
    """Analyze expiration/inspiration ratio"""
    if len(breath_peaks) < 2:
        return 0, None
    
    ei_ratios = []
    
    for i in range(len(breath_peaks) - 1):
        start = breath_peaks[i]
        end = breath_peaks[i + 1]
        breath_cycle = envelope[start:end]
        
        if len(breath_cycle) == 0:
            continue
            
        midpoint = start + np.argmax(breath_cycle)
        
        inspiration_duration = (midpoint - start) / sample_rate
        expiration_duration = (end - midpoint) / sample_rate
        
        if inspiration_duration > 0:
            ei_ratio = expiration_duration / inspiration_duration
            ei_ratios.append(ei_ratio)
    
    if len(ei_ratios) > 0:
        avg_ei_ratio = np.mean(ei_ratios)
        
        if avg_ei_ratio <= NORMAL_EI_RATIO:
            ei_score = 0
        elif avg_ei_ratio <= 1.5:
            ei_score = 30
        elif avg_ei_ratio <= ASTHMA_EI_RATIO:
            ei_score = 60
        else:
            ei_score = 100
    else:
        avg_ei_ratio = None
        ei_score = 0
    
    return ei_score, avg_ei_ratio

def analyze_breath_intensity(audio_array, sample_rate, cough_mask):
    """Analyze breath sound intensity"""
    lung_filtered = bandpass_filter(audio_array, 100, 2000, sample_rate)
    
    cleaned = lung_filtered.copy()
    cleaned[cough_mask] = 0
    
    rms_intensity = np.sqrt(np.mean(cleaned ** 2))
    max_possible = 32767
    intensity_percentage = (rms_intensity / max_possible) * 100
    
    if intensity_percentage < 0.5:
        intensity_score = 80
    elif intensity_percentage < 1.0:
        intensity_score = 40
    elif intensity_percentage < 5.0:
        intensity_score = 0
    else:
        intensity_score = 20
    
    return intensity_score, rms_intensity

# ============================================================================
# RISK CALCULATION
# ============================================================================

def calculate_asthma_risk(wheeze_score, breath_score, ei_score, intensity_score):
    """Calculate overall asthma risk score"""
    total_score = (
        wheeze_score * WHEEZE_SCORE_WEIGHT / 100 +
        breath_score * BREATHING_RATE_WEIGHT / 100 +
        ei_score * EXPIRATION_RATIO_WEIGHT / 100 +
        intensity_score * INTENSITY_WEIGHT / 100
    )
    
    if total_score < 20:
        risk_level = "LOW"
        color = "\033[92m"  # Green
    elif total_score < 40:
        risk_level = "MILD"
        color = "\033[93m"  # Yellow
    elif total_score < 60:
        risk_level = "MODERATE"
        color = "\033[33m"  # Orange
    else:
        risk_level = "HIGH"
        color = "\033[91m"  # Red
    
    reset_color = "\033[0m"
    
    return total_score, risk_level, color, reset_color

# ============================================================================
# REAL-TIME ANALYSIS PIPELINE
# ============================================================================

def analyze_audio_chunk(audio_array, sample_rate, cycle_number):
    """Analyze a single audio chunk"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Save recording
    if SAVE_RECORDINGS:
        filename = f"cycle_{cycle_number:03d}_{datetime.now().strftime('%H%M%S')}.wav"
        filepath = save_audio(audio_array.astype(np.int16).tobytes(), filename)
    
    # Detect coughs
    cough_mask, cough_count = detect_coughs(audio_array, sample_rate)
    
    # Wheezing detection
    wheeze_score, wheeze_segments, wheeze_percentage = detect_wheezing(audio_array, sample_rate, cough_mask)
    
    # Breathing analysis
    breath_score, breathing_rate, breath_peaks, envelope = analyze_breathing_rate(audio_array, sample_rate, cough_mask)
    
    # E/I ratio
    ei_score, ei_ratio = analyze_expiration_ratio(audio_array, sample_rate, breath_peaks, envelope)
    
    # Intensity
    intensity_score, intensity = analyze_breath_intensity(audio_array, sample_rate, cough_mask)
    
    # Calculate risk
    total_score, risk_level, color, reset = calculate_asthma_risk(wheeze_score, breath_score, ei_score, intensity_score)
    
    return {
        'timestamp': timestamp,
        'cycle': cycle_number,
        'total_score': total_score,
        'risk_level': risk_level,
        'color': color,
        'reset': reset,
        'wheeze_score': wheeze_score,
        'wheeze_segments': wheeze_segments,
        'wheeze_percentage': wheeze_percentage,
        'breath_score': breath_score,
        'breathing_rate': breathing_rate,
        'breath_count': len(breath_peaks),
        'ei_score': ei_score,
        'ei_ratio': ei_ratio,
        'intensity_score': intensity_score,
        'intensity': intensity,
        'cough_count': cough_count,
        'filename': filename if SAVE_RECORDINGS else None
    }

def display_results(results):
    """Display analysis results in a formatted way"""
    r = results
    
    print("\n" + "="*70)
    print(f"CYCLE #{r['cycle']} - {r['timestamp']}")
    print("="*70)
    
    # Risk level (colored)
    print(f"\n{r['color']}RISK LEVEL: {r['risk_level']} ({r['total_score']:.1f}/100){r['reset']}")
    
    # Detailed metrics
    print(f"\n📊 DETAILED METRICS:")
    print(f"  ├─ Wheezing:        {r['wheeze_score']:3.0f}/100  ({r['wheeze_segments']} segments, {r['wheeze_percentage']:.1f}%)")
    print(f"  ├─ Breathing Rate:  {r['breath_score']:3.0f}/100  ", end="")
    if r['breathing_rate']:
        print(f"({r['breathing_rate']:.1f} breaths/min)")
    else:
        print("(not detected)")
    
    print(f"  ├─ E/I Ratio:       {r['ei_score']:3.0f}/100  ", end="")
    if r['ei_ratio']:
        print(f"({r['ei_ratio']:.2f})")
    else:
        print("(not detected)")
    
    print(f"  └─ Intensity:       {r['intensity_score']:3.0f}/100  ({r['intensity']:.1f})")
    
    print(f"\n🔍 DETECTION INFO:")
    print(f"  ├─ Breaths detected: {r['breath_count']}")
    print(f"  └─ Coughs filtered:  {r['cough_count']}")
    
    if SAVE_RECORDINGS:
        print(f"\n💾 Saved: {r['filename']}")
    
    # Alert if needed
    if r['total_score'] >= ALERT_THRESHOLD_HIGH:
        print(f"\n{r['color']}🚨 HIGH RISK ALERT! Consider seeking medical attention.{r['reset']}")
    elif r['total_score'] >= ALERT_THRESHOLD_MODERATE:
        print(f"\n{r['color']}⚠️  MODERATE RISK - Monitor symptoms closely.{r['reset']}")
    
    print("="*70)

def display_trend(history):
    """Display trend analysis from history"""
    if len(history) < 2:
        return
    
    recent = history[-5:]  # Last 5 cycles
    scores = [r['total_score'] for r in recent]
    
    print(f"\n📈 TREND (last {len(recent)} cycles):")
    
    # Simple ASCII graph
    max_score = max(scores) if scores else 100
    for i, score in enumerate(scores):
        cycle_num = recent[i]['cycle']
        bar_length = int(score / 2)  # Scale to 50 chars max
        bar = "█" * bar_length
        
        # Color based on risk
        if score < 20:
            color = "\033[92m"
        elif score < 40:
            color = "\033[93m"
        elif score < 60:
            color = "\033[33m"
        else:
            color = "\033[91m"
        
        print(f"  #{cycle_num:3d} {color}{bar}\033[0m {score:.1f}")
    
    # Trend direction
    if len(scores) >= 2:
        trend = scores[-1] - scores[0]
        if trend > 10:
            print(f"  ⬆️  Increasing trend (+{trend:.1f})")
        elif trend < -10:
            print(f"  ⬇️  Decreasing trend ({trend:.1f})")
        else:
            print(f"  ➡️  Stable trend")

# ============================================================================
# MAIN MONITORING LOOP
# ============================================================================

def run_realtime_monitor():
    """Main real-time monitoring function"""
    print("\n" + "="*70)
    print("REAL-TIME ASTHMA MONITORING SYSTEM")
    print("="*70)
    print(f"\nConfiguration:")
    print(f"  Serial Port:      {SERIAL_PORT}")
    print(f"  Baud Rate:        {BAUD_RATE}")
    print(f"  Sample Rate:      {SAMPLE_RATE} Hz")
    print(f"  Recording Length: {RECORDING_DURATION} seconds")
    print(f"  Continuous Mode:  {CONTINUOUS_MODE}")
    print(f"  Save Recordings:  {SAVE_RECORDINGS}")
    
    if SAVE_RECORDINGS:
        setup_output_directory()
        print(f"  Output Directory: {OUTPUT_DIR}")
    
    print("\n" + "="*70)
    print("Starting monitoring... Press Ctrl+C to stop")
    print("="*70)
    
    try:
        # Open serial connection
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"✓ Connected to {SERIAL_PORT}")
        
        # Skip initial messages
        time.sleep(2)
        for _ in range(10):
            ser.readline()
        
        print("✓ Serial connection ready")
        print("\n🎤 Starting audio monitoring...\n")
        
        cycle_number = 1
        history = []
        
        while True:
            try:
                # Record audio chunk
                print(f"\n[Cycle #{cycle_number}] Recording {RECORDING_DURATION} seconds...")
                start_time = time.time()
                
                audio_array = record_audio_chunk(ser, RECORDING_DURATION)
                
                record_time = time.time() - start_time
                print(f"✓ Recorded {len(audio_array)} samples in {record_time:.1f}s")
                
                # Analyze
                print("🔍 Analyzing...")
                results = analyze_audio_chunk(audio_array, SAMPLE_RATE, cycle_number)
                
                # Display results
                display_results(results)
                
                # Add to history
                history.append(results)
                
                # Show trend
                if len(history) >= 2:
                    display_trend(history)
                
                cycle_number += 1
                
                # Check if continuous mode
                if not CONTINUOUS_MODE:
                    break
                
                # Small delay before next cycle
                print("\nWaiting for next cycle...")
                time.sleep(2)
                
            except KeyboardInterrupt:
                print("\n\n⏹️  Monitoring stopped by user")
                break
            except Exception as e:
                print(f"\n❌ Error in analysis cycle: {e}")
                import traceback
                traceback.print_exc()
                if not CONTINUOUS_MODE:
                    break
                print("Continuing to next cycle...")
                time.sleep(2)
        
        # Close serial
        ser.close()
        print("\n✓ Serial connection closed")
        
        # Final summary
        if len(history) > 0:
            print("\n" + "="*70)
            print("SESSION SUMMARY")
            print("="*70)
            print(f"Total cycles: {len(history)}")
            avg_score = np.mean([r['total_score'] for r in history])
            max_score = max([r['total_score'] for r in history])
            print(f"Average risk score: {avg_score:.1f}/100")
            print(f"Maximum risk score: {max_score:.1f}/100")
            
            high_risk_count = sum(1 for r in history if r['total_score'] >= ALERT_THRESHOLD_HIGH)
            if high_risk_count > 0:
                print(f"\n⚠️  {high_risk_count} high-risk detection(s)")
            
            print("="*70)
        
    except serial.SerialException as e:
        print(f"\n❌ Serial error: {e}")
        print("Make sure the ESP32 is connected and the port is correct")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    print("\n" + "="*70)
    print("ESP32 REAL-TIME ASTHMA MONITORING SYSTEM")
    print("="*70)
    print("\nThis system continuously monitors for asthma indicators:")
    print("  • Wheezing detection")
    print("  • Breathing rate monitoring")
    print("  • Expiration/inspiration ratio")
    print("  • Breath sound intensity")
    print("\nPress Ctrl+C to stop monitoring")
    print("="*70)
    
    input("\nPress Enter to start monitoring...")
    
    run_realtime_monitor()
