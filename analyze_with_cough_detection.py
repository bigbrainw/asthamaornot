import wave
import numpy as np
import matplotlib.pyplot as plt
from scipy import signal
from scipy.fft import fft, fftfreq

def load_wav(filename):
    """Load WAV file and return audio data"""
    with wave.open(filename, 'rb') as wf:
        sample_rate = wf.getframerate()
        n_channels = wf.getnchannels()
        n_frames = wf.getnframes()
        audio_data = wf.readframes(n_frames)
        
    # Convert to numpy array
    audio_array = np.frombuffer(audio_data, dtype=np.int16)
    
    return audio_array, sample_rate

def detect_coughs(audio_array, sample_rate):
    """Detect and mark cough events"""
    print("\n" + "="*60)
    print("COUGH DETECTION")
    print("="*60)
    
    # Cough characteristics:
    # - Very high amplitude (sudden spike)
    # - Short duration (0.2-0.5 seconds)
    # - Broadband frequency content
    # - Sharp attack and decay
    
    # Calculate short-term energy
    window_size = int(sample_rate * 0.05)  # 50ms window
    hop_size = int(sample_rate * 0.01)     # 10ms hop
    
    energy = []
    for i in range(0, len(audio_array) - window_size, hop_size):
        window = audio_array[i:i+window_size]
        energy.append(np.sum(window ** 2))
    
    energy = np.array(energy)
    
    # Detect sudden energy spikes
    # Coughs have energy much higher than normal breathing
    energy_threshold = np.mean(energy) + 3.0 * np.std(energy)  # 3 sigma threshold
    
    # Find energy peaks
    peaks, properties = signal.find_peaks(energy, 
                                          height=energy_threshold,
                                          distance=int(sample_rate * 0.3 / hop_size))  # Min 300ms between coughs
    
    # Convert peak indices back to sample indices
    cough_samples = peaks * hop_size
    
    # Create cough mask (mark regions around coughs as invalid)
    cough_mask = np.zeros(len(audio_array), dtype=bool)
    cough_duration = int(sample_rate * 0.5)  # Mark 500ms around each cough
    
    cough_events = []
    for peak_sample in cough_samples:
        start = max(0, peak_sample - cough_duration // 2)
        end = min(len(audio_array), peak_sample + cough_duration // 2)
        cough_mask[start:end] = True
        cough_events.append((start / sample_rate, end / sample_rate))
    
    print(f"✓ Detected {len(cough_events)} cough events")
    if len(cough_events) > 0:
        print(f"  Cough times (seconds):")
        for i, (start, end) in enumerate(cough_events):
            print(f"    {i+1}. {start:.2f}s - {end:.2f}s")
        
        # Calculate percentage of recording affected by coughs
        cough_percentage = np.sum(cough_mask) / len(audio_array) * 100
        print(f"  {cough_percentage:.1f}% of recording affected by coughs")
    else:
        print("  No coughs detected in this recording")
    
    return cough_mask, cough_events, energy, hop_size

def remove_cough_artifacts(audio_array, cough_mask):
    """Remove or attenuate cough artifacts from audio"""
    # Create cleaned version by setting cough regions to zero or interpolating
    cleaned_audio = audio_array.copy()
    
    # Option 1: Zero out cough regions
    # cleaned_audio[cough_mask] = 0
    
    # Option 2: Attenuate cough regions (better for continuity)
    cleaned_audio[cough_mask] = cleaned_audio[cough_mask] * 0.1
    
    return cleaned_audio

def bandpass_filter(data, lowcut, highcut, sample_rate, order=4):
    """Apply bandpass filter to isolate frequency range"""
    nyquist = sample_rate / 2
    low = lowcut / nyquist
    high = highcut / nyquist
    b, a = signal.butter(order, [low, high], btype='band')
    filtered = signal.filtfilt(b, a, data)
    return filtered

def detect_heartbeats(audio_array, sample_rate, cough_mask=None):
    """Detect heartbeats from audio signal (excluding cough regions)"""
    print("\n" + "="*60)
    print("HEARTBEAT DETECTION")
    print("="*60)
    
    # Filter for heart sounds (20-200 Hz)
    heart_filtered = bandpass_filter(audio_array, 20, 200, sample_rate)
    
    # Calculate envelope (amplitude over time)
    analytic_signal = signal.hilbert(heart_filtered)
    envelope = np.abs(analytic_signal)
    
    # Smooth the envelope
    window_size = int(sample_rate * 0.05)  # 50ms window
    envelope_smooth = np.convolve(envelope, np.ones(window_size)/window_size, mode='same')
    
    # Find peaks (potential heartbeats)
    min_distance = int(sample_rate * 0.4)  # Minimum 0.4 seconds between beats (150 BPM max)
    threshold = np.mean(envelope_smooth) + 1.5 * np.std(envelope_smooth)
    
    peaks, properties = signal.find_peaks(envelope_smooth, 
                                          height=threshold,
                                          distance=min_distance)
    
    # Filter out peaks that occur during coughs
    if cough_mask is not None:
        valid_peaks = peaks[~cough_mask[peaks]]
        removed_peaks = len(peaks) - len(valid_peaks)
        if removed_peaks > 0:
            print(f"  Filtered out {removed_peaks} heartbeat detections during coughs")
        peaks = valid_peaks
    
    # Calculate heart rate
    if len(peaks) > 1:
        intervals = np.diff(peaks) / sample_rate  # Time between beats in seconds
        avg_interval = np.mean(intervals)
        heart_rate = 60 / avg_interval  # Convert to BPM
        
        print(f"✓ Detected {len(peaks)} heartbeats")
        print(f"✓ Average heart rate: {heart_rate:.1f} BPM")
        print(f"✓ Heart rate range: {60/np.max(intervals):.1f} - {60/np.min(intervals):.1f} BPM")
        print(f"✓ Average interval: {avg_interval:.3f} seconds")
        
        # Check if heart rate is in normal range
        if 60 <= heart_rate <= 100:
            print("✓ Heart rate is in normal range (60-100 BPM)")
        elif heart_rate < 60:
            print("⚠️  Heart rate is low (bradycardia)")
        else:
            print("⚠️  Heart rate is high (tachycardia)")
    else:
        print("✗ Could not detect clear heartbeat pattern")
        print("  Try recording with stethoscope on chest")
        heart_rate = None
        intervals = None
    
    return peaks, envelope_smooth, heart_filtered, heart_rate

def detect_breathing(audio_array, sample_rate, cough_mask=None):
    """Detect breathing sounds from audio signal (excluding cough regions)"""
    print("\n" + "="*60)
    print("BREATHING DETECTION (with cough filtering)")
    print("="*60)
    
    # Remove cough artifacts first
    if cough_mask is not None:
        cleaned_audio = remove_cough_artifacts(audio_array, cough_mask)
        print("✓ Cough artifacts removed from analysis")
    else:
        cleaned_audio = audio_array
    
    # Filter for breathing sounds (100-2000 Hz)
    breath_filtered = bandpass_filter(cleaned_audio, 100, 2000, sample_rate)
    
    # Calculate envelope
    analytic_signal = signal.hilbert(breath_filtered)
    envelope = np.abs(analytic_signal)
    
    # Smooth the envelope with larger window for breathing
    window_size = int(sample_rate * 0.2)  # 200ms window
    envelope_smooth = np.convolve(envelope, np.ones(window_size)/window_size, mode='same')
    
    # Find peaks (potential breaths)
    # Typical breathing rate: 12-20 breaths/min = 0.2-0.33 Hz = 3-5 seconds between breaths
    min_distance = int(sample_rate * 2.0)  # Minimum 2 seconds between breaths
    threshold = np.mean(envelope_smooth) + 1.0 * np.std(envelope_smooth)
    
    peaks, properties = signal.find_peaks(envelope_smooth,
                                          height=threshold,
                                          distance=min_distance)
    
    # Filter out peaks that occur during coughs
    if cough_mask is not None:
        valid_peaks = peaks[~cough_mask[peaks]]
        removed_peaks = len(peaks) - len(valid_peaks)
        if removed_peaks > 0:
            print(f"  Filtered out {removed_peaks} breath detections during coughs")
        peaks = valid_peaks
    
    # Calculate breathing rate
    if len(peaks) > 1:
        intervals = np.diff(peaks) / sample_rate
        avg_interval = np.mean(intervals)
        breathing_rate = 60 / avg_interval  # Breaths per minute
        
        print(f"✓ Detected {len(peaks)} breathing cycles")
        print(f"✓ Breathing rate: {breathing_rate:.1f} breaths/minute")
        print(f"✓ Average interval: {avg_interval:.2f} seconds")
        
        # Check if breathing rate is normal
        if 12 <= breathing_rate <= 20:
            print("✓ Breathing rate is in normal range (12-20 breaths/min)")
        elif breathing_rate < 12:
            print("⚠️  Breathing rate is low (bradypnea)")
        else:
            print("⚠️  Breathing rate is high (tachypnea)")
    else:
        print("✗ Could not detect clear breathing pattern")
        print("  Try recording with stethoscope on chest/back")
        breathing_rate = None
        intervals = None
    
    return peaks, envelope_smooth, breath_filtered, breathing_rate

def frequency_analysis(audio_array, sample_rate):
    """Perform frequency analysis"""
    print("\n" + "="*60)
    print("FREQUENCY ANALYSIS")
    print("="*60)
    
    # Compute FFT
    N = len(audio_array)
    yf = fft(audio_array)
    xf = fftfreq(N, 1/sample_rate)[:N//2]
    power = 2.0/N * np.abs(yf[0:N//2])
    
    # Find dominant frequencies
    peaks, _ = signal.find_peaks(power, height=np.max(power)*0.1)
    dominant_freqs = xf[peaks]
    dominant_powers = power[peaks]
    
    # Sort by power
    sorted_indices = np.argsort(dominant_powers)[::-1][:5]
    
    print("Top 5 dominant frequencies:")
    for i, idx in enumerate(sorted_indices):
        freq = dominant_freqs[idx]
        pwr = dominant_powers[idx]
        
        # Classify frequency
        if freq < 20:
            category = "Sub-audible"
        elif 20 <= freq <= 200:
            category = "Heart sounds"
        elif 200 <= freq <= 500:
            category = "Murmurs"
        elif 500 <= freq <= 2000:
            category = "Lung sounds"
        else:
            category = "High frequency"
        
        print(f"  {i+1}. {freq:.1f} Hz (power: {pwr:.1f}) - {category}")
    
    # Calculate energy in different bands
    heart_band = np.sum(power[(xf >= 20) & (xf <= 200)])
    murmur_band = np.sum(power[(xf >= 200) & (xf <= 500)])
    lung_band = np.sum(power[(xf >= 500) & (xf <= 2000)])
    total_energy = np.sum(power)
    
    print(f"\nEnergy distribution:")
    print(f"  Heart sounds (20-200 Hz): {heart_band/total_energy*100:.1f}%")
    print(f"  Murmurs (200-500 Hz): {murmur_band/total_energy*100:.1f}%")
    print(f"  Lung sounds (500-2000 Hz): {lung_band/total_energy*100:.1f}%")
    
    return xf, power

def plot_analysis(audio_array, sample_rate, heart_peaks, heart_envelope, heart_filtered,
                  breath_peaks, breath_envelope, breath_filtered, xf, power,
                  cough_mask, cough_events, energy, hop_size):
    """Create visualization of analysis with cough detection"""
    time = np.arange(len(audio_array)) / sample_rate
    energy_time = np.arange(len(energy)) * hop_size / sample_rate
    
    fig, axes = plt.subplots(5, 1, figsize=(14, 14))
    
    # Plot 1: Original audio with cough markers
    axes[0].plot(time, audio_array, linewidth=0.5, alpha=0.7)
    
    # Shade cough regions
    for start_time, end_time in cough_events:
        axes[0].axvspan(start_time, end_time, alpha=0.3, color='red', label='Cough' if start_time == cough_events[0][0] else '')
    
    axes[0].set_title('Original Audio Signal with Cough Detection', fontsize=12, fontweight='bold')
    axes[0].set_xlabel('Time (seconds)')
    axes[0].set_ylabel('Amplitude')
    if len(cough_events) > 0:
        axes[0].legend(loc='upper right')
    axes[0].grid(True, alpha=0.3)
    
    # Plot 2: Energy envelope for cough detection
    axes[1].plot(energy_time, energy, linewidth=1, color='purple', label='Short-term energy')
    energy_threshold = np.mean(energy) + 3.0 * np.std(energy)
    axes[1].axhline(energy_threshold, color='red', linestyle='--', linewidth=1, label='Cough threshold')
    
    # Mark detected coughs
    for start_time, end_time in cough_events:
        mid_time = (start_time + end_time) / 2
        axes[1].axvline(mid_time, color='red', alpha=0.5, linewidth=2)
    
    axes[1].set_title('Energy Envelope (Cough Detection)', fontsize=12, fontweight='bold')
    axes[1].set_xlabel('Time (seconds)')
    axes[1].set_ylabel('Energy')
    axes[1].legend(loc='upper right')
    axes[1].grid(True, alpha=0.3)
    
    # Plot 3: Heartbeat detection
    axes[2].plot(time, heart_filtered, linewidth=0.5, alpha=0.5, label='Filtered (20-200 Hz)')
    axes[2].plot(time, heart_envelope, linewidth=1.5, color='red', label='Envelope')
    if len(heart_peaks) > 0:
        axes[2].plot(time[heart_peaks], heart_envelope[heart_peaks], 'go', 
                     markersize=8, label=f'Heartbeats ({len(heart_peaks)})')
    
    # Shade cough regions
    for start_time, end_time in cough_events:
        axes[2].axvspan(start_time, end_time, alpha=0.2, color='red')
    
    axes[2].set_title('Heartbeat Detection (coughs excluded)', fontsize=12, fontweight='bold')
    axes[2].set_xlabel('Time (seconds)')
    axes[2].set_ylabel('Amplitude')
    axes[2].legend(loc='upper right')
    axes[2].grid(True, alpha=0.3)
    
    # Plot 4: Breathing detection
    axes[3].plot(time, breath_filtered, linewidth=0.5, alpha=0.5, label='Filtered (100-2000 Hz)')
    axes[3].plot(time, breath_envelope, linewidth=1.5, color='blue', label='Envelope')
    if len(breath_peaks) > 0:
        axes[3].plot(time[breath_peaks], breath_envelope[breath_peaks], 'mo',
                     markersize=8, label=f'Breaths ({len(breath_peaks)})')
    
    # Shade cough regions
    for start_time, end_time in cough_events:
        axes[3].axvspan(start_time, end_time, alpha=0.2, color='red')
    
    axes[3].set_title('Breathing Detection (coughs excluded)', fontsize=12, fontweight='bold')
    axes[3].set_xlabel('Time (seconds)')
    axes[3].set_ylabel('Amplitude')
    axes[3].legend(loc='upper right')
    axes[3].grid(True, alpha=0.3)
    
    # Plot 5: Frequency spectrum
    axes[4].plot(xf, power, linewidth=1)
    axes[4].axvspan(20, 200, alpha=0.2, color='red', label='Heart (20-200 Hz)')
    axes[4].axvspan(200, 500, alpha=0.2, color='orange', label='Murmurs (200-500 Hz)')
    axes[4].axvspan(500, 2000, alpha=0.2, color='blue', label='Lungs (500-2000 Hz)')
    axes[4].set_title('Frequency Spectrum', fontsize=12, fontweight='bold')
    axes[4].set_xlabel('Frequency (Hz)')
    axes[4].set_ylabel('Power')
    axes[4].set_xlim(0, 2500)
    axes[4].legend(loc='upper right')
    axes[4].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('stethoscope_analysis_with_cough.png', dpi=150, bbox_inches='tight')
    print("\n✓ Visualization saved as 'stethoscope_analysis_with_cough.png'")
    plt.show()

def analyze_stethoscope(filename):
    """Main analysis function with cough detection"""
    print("="*60)
    print(f"ANALYZING: {filename}")
    print("="*60)
    
    # Load audio
    audio_array, sample_rate = load_wav(filename)
    duration = len(audio_array) / sample_rate
    
    print(f"\nAudio info:")
    print(f"  Sample rate: {sample_rate} Hz")
    print(f"  Duration: {duration:.2f} seconds")
    print(f"  Samples: {len(audio_array)}")
    print(f"  Amplitude range: {audio_array.min()} to {audio_array.max()}")
    
    # Step 1: Detect coughs first
    cough_mask, cough_events, energy, hop_size = detect_coughs(audio_array, sample_rate)
    
    # Step 2: Detect heartbeats (excluding coughs)
    heart_peaks, heart_envelope, heart_filtered, heart_rate = detect_heartbeats(audio_array, sample_rate, cough_mask)
    
    # Step 3: Detect breathing (excluding coughs)
    breath_peaks, breath_envelope, breath_filtered, breath_rate = detect_breathing(audio_array, sample_rate, cough_mask)
    
    # Step 4: Frequency analysis
    xf, power = frequency_analysis(audio_array, sample_rate)
    
    # Step 5: Create visualization
    print("\n" + "="*60)
    print("CREATING VISUALIZATION")
    print("="*60)
    plot_analysis(audio_array, sample_rate, heart_peaks, heart_envelope, heart_filtered,
                  breath_peaks, breath_envelope, breath_filtered, xf, power,
                  cough_mask, cough_events, energy, hop_size)
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"🔴 Coughs detected: {len(cough_events)}")
    if heart_rate:
        print(f"♥️  Heart rate: {heart_rate:.1f} BPM")
    if breath_rate:
        print(f"🫁 Breathing rate: {breath_rate:.1f} breaths/minute")
    print("="*60)

if __name__ == "__main__":
    # Analyze the most recent stethoscope recording
    filename = "stethoscope_20251026_005353.wav"
    
    print("\nCough-Aware Stethoscope Analysis")
    print("This script detects and filters out coughs to improve")
    print("heartbeat and breathing detection accuracy.")
    print()
    
    analyze_stethoscope(filename)
