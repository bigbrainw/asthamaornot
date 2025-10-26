"""
Minimum Viable Product: Asthma Detection System
================================================

This MVP focuses on the most reliable asthma indicators:
1. Wheezing detection (primary indicator)
2. Breathing rate monitoring
3. Prolonged expiration detection
4. Breath sound intensity analysis

Target: Detect potential asthma symptoms with reasonable accuracy
"""

import wave
import numpy as np
import matplotlib.pyplot as plt
from scipy import signal
from scipy.fft import fft, fftfreq
from datetime import datetime

# ============================================================================
# ASTHMA DETECTION PARAMETERS
# ============================================================================

# Wheezing characteristics
WHEEZE_FREQ_MIN = 100   # Hz - Lower bound of wheezing
WHEEZE_FREQ_MAX = 1000  # Hz - Upper bound of wheezing
WHEEZE_DURATION_MIN = 0.25  # seconds - Minimum duration to be considered wheezing

# Normal breathing parameters
NORMAL_BREATH_RATE_MIN = 12  # breaths/minute
NORMAL_BREATH_RATE_MAX = 20  # breaths/minute

# Expiration/Inspiration ratio
NORMAL_EI_RATIO = 1.2  # Normal E/I ratio is around 1.0-1.2
ASTHMA_EI_RATIO = 2.0  # Asthma often shows E/I > 2.0

# Risk scoring thresholds
WHEEZE_SCORE_WEIGHT = 40      # Wheezing is most important
BREATHING_RATE_WEIGHT = 20    # Elevated breathing rate
EXPIRATION_RATIO_WEIGHT = 25  # Prolonged expiration
INTENSITY_WEIGHT = 15         # Abnormal intensity

# ============================================================================
# CORE FUNCTIONS
# ============================================================================

def load_wav(filename):
    """Load WAV file and return audio data"""
    with wave.open(filename, 'rb') as wf:
        sample_rate = wf.getframerate()
        audio_data = wf.readframes(wf.getnframes())
    audio_array = np.frombuffer(audio_data, dtype=np.int16)
    return audio_array, sample_rate

def bandpass_filter(data, lowcut, highcut, sample_rate, order=4):
    """Apply bandpass filter"""
    nyquist = sample_rate / 2
    low = lowcut / nyquist
    high = highcut / nyquist
    b, a = signal.butter(order, [low, high], btype='band')
    return signal.filtfilt(b, a, data)

def detect_coughs(audio_array, sample_rate):
    """Detect and mask cough events"""
    window_size = int(sample_rate * 0.05)
    hop_size = int(sample_rate * 0.01)
    
    energy = []
    for i in range(0, len(audio_array) - window_size, hop_size):
        window = audio_array[i:i+window_size]
        energy.append(np.sum(window ** 2))
    
    energy = np.array(energy)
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
# FEATURE 1: WHEEZING DETECTION (Most Important)
# ============================================================================

def detect_wheezing(audio_array, sample_rate, cough_mask):
    """
    Detect wheezing - the primary indicator of asthma
    
    Wheezing characteristics:
    - Continuous high-pitched musical sound (100-1000 Hz)
    - Duration > 250ms
    - Present during expiration (mainly)
    """
    print("\n" + "="*60)
    print("FEATURE 1: WHEEZING DETECTION")
    print("="*60)
    
    # Filter for wheezing frequencies
    wheeze_filtered = bandpass_filter(audio_array, WHEEZE_FREQ_MIN, WHEEZE_FREQ_MAX, sample_rate)
    
    # Calculate spectrogram for time-frequency analysis
    window_size = int(sample_rate * 0.05)  # 50ms windows
    hop_size = int(sample_rate * 0.01)     # 10ms hop
    
    # Compute short-time Fourier transform
    f, t, Sxx = signal.spectrogram(wheeze_filtered, sample_rate, 
                                    nperseg=window_size, 
                                    noverlap=window_size-hop_size)
    
    # Focus on wheezing frequency range
    wheeze_freq_mask = (f >= WHEEZE_FREQ_MIN) & (f <= WHEEZE_FREQ_MAX)
    wheeze_power = np.sum(Sxx[wheeze_freq_mask, :], axis=0)
    
    # Detect continuous wheezing (sustained high power)
    wheeze_threshold = np.mean(wheeze_power) + 1.5 * np.std(wheeze_power)
    wheeze_detected = wheeze_power > wheeze_threshold
    
    # Find continuous wheeze segments
    wheeze_segments = []
    in_wheeze = False
    start_idx = 0
    
    for i, is_wheeze in enumerate(wheeze_detected):
        if is_wheeze and not in_wheeze:
            start_idx = i
            in_wheeze = True
        elif not is_wheeze and in_wheeze:
            duration = (i - start_idx) * (t[1] - t[0])
            if duration >= WHEEZE_DURATION_MIN:
                wheeze_segments.append((t[start_idx], t[i], duration))
            in_wheeze = False
    
    # Calculate wheezing metrics
    total_wheeze_time = sum([seg[2] for seg in wheeze_segments])
    recording_duration = len(audio_array) / sample_rate
    wheeze_percentage = (total_wheeze_time / recording_duration) * 100
    
    # Scoring
    if len(wheeze_segments) == 0:
        wheeze_score = 0
        wheeze_risk = "None"
        print("✓ No wheezing detected")
    elif wheeze_percentage < 10:
        wheeze_score = 25
        wheeze_risk = "Mild"
        print(f"⚠️  Mild wheezing detected ({len(wheeze_segments)} segments)")
    elif wheeze_percentage < 30:
        wheeze_score = 60
        wheeze_risk = "Moderate"
        print(f"⚠️  Moderate wheezing detected ({len(wheeze_segments)} segments)")
    else:
        wheeze_score = 100
        wheeze_risk = "Severe"
        print(f"🚨 Severe wheezing detected ({len(wheeze_segments)} segments)")
    
    print(f"  Total wheeze time: {total_wheeze_time:.2f}s ({wheeze_percentage:.1f}% of recording)")
    print(f"  Wheeze segments: {len(wheeze_segments)}")
    print(f"  Risk level: {wheeze_risk}")
    print(f"  Score: {wheeze_score}/100")
    
    return wheeze_score, wheeze_segments, wheeze_power, t, wheeze_risk

# ============================================================================
# FEATURE 2: BREATHING RATE
# ============================================================================

def analyze_breathing_rate(audio_array, sample_rate, cough_mask):
    """
    Analyze breathing rate
    Elevated breathing rate (>20 breaths/min) suggests respiratory distress
    """
    print("\n" + "="*60)
    print("FEATURE 2: BREATHING RATE ANALYSIS")
    print("="*60)
    
    # Filter for breathing sounds
    breath_filtered = bandpass_filter(audio_array, 100, 2000, sample_rate)
    
    # Remove cough artifacts
    cleaned_audio = breath_filtered.copy()
    cleaned_audio[cough_mask] = cleaned_audio[cough_mask] * 0.1
    
    # Calculate envelope
    analytic_signal = signal.hilbert(cleaned_audio)
    envelope = np.abs(analytic_signal)
    
    # Smooth envelope
    window_size = int(sample_rate * 0.2)
    envelope_smooth = np.convolve(envelope, np.ones(window_size)/window_size, mode='same')
    
    # Find breath peaks
    min_distance = int(sample_rate * 2.0)
    threshold = np.mean(envelope_smooth) + 1.0 * np.std(envelope_smooth)
    
    peaks, _ = signal.find_peaks(envelope_smooth,
                                 height=threshold,
                                 distance=min_distance)
    
    # Filter out cough peaks
    valid_peaks = peaks[~cough_mask[peaks]]
    
    # Calculate breathing rate
    if len(valid_peaks) > 1:
        intervals = np.diff(valid_peaks) / sample_rate
        avg_interval = np.mean(intervals)
        breathing_rate = 60 / avg_interval
        
        print(f"✓ Detected {len(valid_peaks)} breaths")
        print(f"  Breathing rate: {breathing_rate:.1f} breaths/minute")
        
        # Scoring
        if NORMAL_BREATH_RATE_MIN <= breathing_rate <= NORMAL_BREATH_RATE_MAX:
            breath_score = 0
            breath_risk = "Normal"
            print(f"  ✓ Normal breathing rate")
        elif breathing_rate < NORMAL_BREATH_RATE_MIN:
            breath_score = 20
            breath_risk = "Low"
            print(f"  ⚠️  Low breathing rate (bradypnea)")
        elif breathing_rate <= 25:
            breath_score = 40
            breath_risk = "Mild elevation"
            print(f"  ⚠️  Mildly elevated breathing rate")
        elif breathing_rate <= 30:
            breath_score = 70
            breath_risk = "Moderate elevation"
            print(f"  ⚠️  Moderately elevated breathing rate")
        else:
            breath_score = 100
            breath_risk = "Severe elevation"
            print(f"  🚨 Severely elevated breathing rate")
        
        print(f"  Risk level: {breath_risk}")
        print(f"  Score: {breath_score}/100")
    else:
        breathing_rate = None
        breath_score = 0
        breath_risk = "Unknown"
        valid_peaks = np.array([])
        print("✗ Could not detect breathing pattern")
    
    return breath_score, breathing_rate, valid_peaks, envelope_smooth, breath_risk

# ============================================================================
# FEATURE 3: EXPIRATION/INSPIRATION RATIO
# ============================================================================

def analyze_expiration_ratio(audio_array, sample_rate, breath_peaks, envelope):
    """
    Analyze expiration/inspiration ratio
    Prolonged expiration (E/I > 2.0) is characteristic of asthma
    """
    print("\n" + "="*60)
    print("FEATURE 3: EXPIRATION/INSPIRATION RATIO")
    print("="*60)
    
    if len(breath_peaks) < 2:
        print("✗ Not enough breaths detected for E/I analysis")
        return 0, None, "Unknown"
    
    # Analyze each breath cycle
    ei_ratios = []
    
    for i in range(len(breath_peaks) - 1):
        start = breath_peaks[i]
        end = breath_peaks[i + 1]
        breath_cycle = envelope[start:end]
        
        # Find the midpoint (transition from inspiration to expiration)
        # Typically, inspiration is faster (steeper rise)
        midpoint = start + np.argmax(breath_cycle)
        
        inspiration_duration = (midpoint - start) / sample_rate
        expiration_duration = (end - midpoint) / sample_rate
        
        if inspiration_duration > 0:
            ei_ratio = expiration_duration / inspiration_duration
            ei_ratios.append(ei_ratio)
    
    if len(ei_ratios) > 0:
        avg_ei_ratio = np.mean(ei_ratios)
        
        print(f"✓ Analyzed {len(ei_ratios)} breath cycles")
        print(f"  Average E/I ratio: {avg_ei_ratio:.2f}")
        print(f"  E/I ratio range: {np.min(ei_ratios):.2f} - {np.max(ei_ratios):.2f}")
        
        # Scoring
        if avg_ei_ratio <= NORMAL_EI_RATIO:
            ei_score = 0
            ei_risk = "Normal"
            print(f"  ✓ Normal expiration time")
        elif avg_ei_ratio <= 1.5:
            ei_score = 30
            ei_risk = "Mild prolongation"
            print(f"  ⚠️  Mildly prolonged expiration")
        elif avg_ei_ratio <= ASTHMA_EI_RATIO:
            ei_score = 60
            ei_risk = "Moderate prolongation"
            print(f"  ⚠️  Moderately prolonged expiration")
        else:
            ei_score = 100
            ei_risk = "Severe prolongation"
            print(f"  🚨 Severely prolonged expiration (characteristic of asthma)")
        
        print(f"  Risk level: {ei_risk}")
        print(f"  Score: {ei_score}/100")
    else:
        avg_ei_ratio = None
        ei_score = 0
        ei_risk = "Unknown"
        print("✗ Could not calculate E/I ratio")
    
    return ei_score, avg_ei_ratio, ei_risk

# ============================================================================
# FEATURE 4: BREATH SOUND INTENSITY
# ============================================================================

def analyze_breath_intensity(audio_array, sample_rate, cough_mask):
    """
    Analyze breath sound intensity
    Decreased intensity may indicate severe obstruction
    """
    print("\n" + "="*60)
    print("FEATURE 4: BREATH SOUND INTENSITY")
    print("="*60)
    
    # Filter for lung sounds
    lung_filtered = bandpass_filter(audio_array, 100, 2000, sample_rate)
    
    # Remove coughs
    cleaned = lung_filtered.copy()
    cleaned[cough_mask] = 0
    
    # Calculate RMS intensity
    rms_intensity = np.sqrt(np.mean(cleaned ** 2))
    
    # Calculate intensity relative to full scale
    max_possible = 32767  # 16-bit audio
    intensity_percentage = (rms_intensity / max_possible) * 100
    
    print(f"  RMS intensity: {rms_intensity:.1f}")
    print(f"  Intensity: {intensity_percentage:.2f}% of full scale")
    
    # Scoring (this is simplified - would need calibration)
    if intensity_percentage < 0.5:
        intensity_score = 80
        intensity_risk = "Very low (severe obstruction?)"
        print(f"  🚨 Very low breath sounds - possible severe obstruction")
    elif intensity_percentage < 1.0:
        intensity_score = 40
        intensity_risk = "Low"
        print(f"  ⚠️  Low breath sounds")
    elif intensity_percentage < 5.0:
        intensity_score = 0
        intensity_risk = "Normal"
        print(f"  ✓ Normal breath sound intensity")
    else:
        intensity_score = 20
        intensity_risk = "High (possible inflammation)"
        print(f"  ⚠️  High breath sounds (possible airway inflammation)")
    
    print(f"  Risk level: {intensity_risk}")
    print(f"  Score: {intensity_score}/100")
    
    return intensity_score, rms_intensity, intensity_risk

# ============================================================================
# RISK ASSESSMENT & SCORING
# ============================================================================

def calculate_asthma_risk(wheeze_score, breath_score, ei_score, intensity_score):
    """Calculate overall asthma risk score"""
    print("\n" + "="*60)
    print("ASTHMA RISK ASSESSMENT")
    print("="*60)
    
    # Weighted scoring
    total_score = (
        wheeze_score * WHEEZE_SCORE_WEIGHT / 100 +
        breath_score * BREATHING_RATE_WEIGHT / 100 +
        ei_score * EXPIRATION_RATIO_WEIGHT / 100 +
        intensity_score * INTENSITY_WEIGHT / 100
    )
    
    print(f"\nWeighted scores:")
    print(f"  Wheezing:          {wheeze_score}/100 × {WHEEZE_SCORE_WEIGHT}% = {wheeze_score * WHEEZE_SCORE_WEIGHT / 100:.1f}")
    print(f"  Breathing rate:    {breath_score}/100 × {BREATHING_RATE_WEIGHT}% = {breath_score * BREATHING_RATE_WEIGHT / 100:.1f}")
    print(f"  E/I ratio:         {ei_score}/100 × {EXPIRATION_RATIO_WEIGHT}% = {ei_score * EXPIRATION_RATIO_WEIGHT / 100:.1f}")
    print(f"  Intensity:         {intensity_score}/100 × {INTENSITY_WEIGHT}% = {intensity_score * INTENSITY_WEIGHT / 100:.1f}")
    print(f"  " + "-"*50)
    print(f"  TOTAL RISK SCORE:  {total_score:.1f}/100")
    
    # Risk classification
    if total_score < 20:
        risk_level = "LOW"
        recommendation = "No significant asthma indicators detected"
        color = "green"
    elif total_score < 40:
        risk_level = "MILD"
        recommendation = "Mild asthma indicators - monitor symptoms"
        color = "yellow"
    elif total_score < 60:
        risk_level = "MODERATE"
        recommendation = "Moderate asthma indicators - consider medical consultation"
        color = "orange"
    else:
        risk_level = "HIGH"
        recommendation = "Significant asthma indicators - seek medical attention"
        color = "red"
    
    print(f"\n{'='*60}")
    print(f"RISK LEVEL: {risk_level}")
    print(f"{'='*60}")
    print(f"Recommendation: {recommendation}")
    print(f"{'='*60}")
    
    return total_score, risk_level, recommendation

# ============================================================================
# VISUALIZATION
# ============================================================================

def plot_asthma_analysis(audio_array, sample_rate, wheeze_power, wheeze_t,
                         breath_peaks, envelope, wheeze_segments, cough_count,
                         total_score, risk_level):
    """Create comprehensive visualization"""
    time = np.arange(len(audio_array)) / sample_rate
    
    fig = plt.figure(figsize=(16, 10))
    gs = fig.add_gridspec(4, 2, hspace=0.3, wspace=0.3)
    
    # Plot 1: Original audio
    ax1 = fig.add_subplot(gs[0, :])
    ax1.plot(time, audio_array, linewidth=0.5, alpha=0.7, color='blue')
    
    # Mark wheeze segments
    for start_t, end_t, duration in wheeze_segments:
        ax1.axvspan(start_t, end_t, alpha=0.3, color='red')
    
    ax1.set_title('Audio Signal with Wheezing Detection', fontsize=12, fontweight='bold')
    ax1.set_xlabel('Time (seconds)')
    ax1.set_ylabel('Amplitude')
    ax1.grid(True, alpha=0.3)
    
    # Plot 2: Wheezing power over time
    ax2 = fig.add_subplot(gs[1, :])
    ax2.plot(wheeze_t, wheeze_power, linewidth=1.5, color='red')
    wheeze_threshold = np.mean(wheeze_power) + 1.5 * np.std(wheeze_power)
    ax2.axhline(wheeze_threshold, color='orange', linestyle='--', label='Wheeze threshold')
    ax2.fill_between(wheeze_t, 0, wheeze_power, where=wheeze_power>wheeze_threshold, 
                     alpha=0.3, color='red', label='Wheezing detected')
    ax2.set_title('Wheezing Power (100-1000 Hz)', fontsize=12, fontweight='bold')
    ax2.set_xlabel('Time (seconds)')
    ax2.set_ylabel('Power')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # Plot 3: Breathing pattern
    ax3 = fig.add_subplot(gs[2, :])
    ax3.plot(time, envelope, linewidth=1, color='blue', label='Breath envelope')
    if len(breath_peaks) > 0:
        ax3.plot(time[breath_peaks], envelope[breath_peaks], 'go', 
                markersize=10, label=f'Breaths ({len(breath_peaks)})')
    ax3.set_title('Breathing Pattern Analysis', fontsize=12, fontweight='bold')
    ax3.set_xlabel('Time (seconds)')
    ax3.set_ylabel('Amplitude')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # Plot 4: Risk score gauge
    ax4 = fig.add_subplot(gs[3, 0])
    colors = ['green', 'yellow', 'orange', 'red']
    risk_colors = [colors[min(int(total_score/25), 3)]]
    ax4.barh([0], [total_score], color=risk_colors, height=0.5)
    ax4.set_xlim(0, 100)
    ax4.set_ylim(-0.5, 0.5)
    ax4.set_xlabel('Risk Score')
    ax4.set_title(f'Asthma Risk: {risk_level} ({total_score:.1f}/100)', 
                 fontsize=12, fontweight='bold')
    ax4.set_yticks([])
    ax4.axvline(20, color='gray', linestyle='--', alpha=0.5)
    ax4.axvline(40, color='gray', linestyle='--', alpha=0.5)
    ax4.axvline(60, color='gray', linestyle='--', alpha=0.5)
    ax4.text(10, 0, 'LOW', ha='center', va='center', fontsize=10)
    ax4.text(30, 0, 'MILD', ha='center', va='center', fontsize=10)
    ax4.text(50, 0, 'MOD', ha='center', va='center', fontsize=10)
    ax4.text(80, 0, 'HIGH', ha='center', va='center', fontsize=10)
    
    # Plot 5: Summary statistics
    ax5 = fig.add_subplot(gs[3, 1])
    ax5.axis('off')
    summary_text = f"""
    DETECTION SUMMARY
    ─────────────────────────
    Wheezing segments: {len(wheeze_segments)}
    Breaths detected: {len(breath_peaks)}
    Coughs filtered: {cough_count}
    
    Recording duration: {len(audio_array)/sample_rate:.1f}s
    Sample rate: {sample_rate} Hz
    
    Risk Level: {risk_level}
    Risk Score: {total_score:.1f}/100
    """
    ax5.text(0.1, 0.5, summary_text, fontsize=11, family='monospace',
            verticalalignment='center')
    
    plt.savefig('asthma_analysis.png', dpi=150, bbox_inches='tight')
    print("\n✓ Visualization saved as 'asthma_analysis.png'")
    plt.show()

# ============================================================================
# MAIN ANALYSIS
# ============================================================================

def analyze_for_asthma(filename):
    """Main asthma detection analysis"""
    print("="*60)
    print("ASTHMA DETECTION SYSTEM - MVP")
    print("="*60)
    print(f"Analyzing: {filename}")
    print("="*60)
    
    # Load audio
    audio_array, sample_rate = load_wav(filename)
    duration = len(audio_array) / sample_rate
    
    print(f"\nRecording info:")
    print(f"  Duration: {duration:.2f} seconds")
    print(f"  Sample rate: {sample_rate} Hz")
    
    # Step 1: Detect and remove coughs
    cough_mask, cough_count = detect_coughs(audio_array, sample_rate)
    print(f"\n✓ Detected {cough_count} coughs (will be filtered)")
    
    # Step 2: Wheezing detection (most important)
    wheeze_score, wheeze_segments, wheeze_power, wheeze_t, wheeze_risk = \
        detect_wheezing(audio_array, sample_rate, cough_mask)
    
    # Step 3: Breathing rate analysis
    breath_score, breathing_rate, breath_peaks, envelope, breath_risk = \
        analyze_breathing_rate(audio_array, sample_rate, cough_mask)
    
    # Step 4: E/I ratio analysis
    ei_score, ei_ratio, ei_risk = \
        analyze_expiration_ratio(audio_array, sample_rate, breath_peaks, envelope)
    
    # Step 5: Intensity analysis
    intensity_score, intensity, intensity_risk = \
        analyze_breath_intensity(audio_array, sample_rate, cough_mask)
    
    # Step 6: Calculate overall risk
    total_score, risk_level, recommendation = \
        calculate_asthma_risk(wheeze_score, breath_score, ei_score, intensity_score)
    
    # Step 7: Visualize
    print("\n" + "="*60)
    print("CREATING VISUALIZATION")
    print("="*60)
    plot_asthma_analysis(audio_array, sample_rate, wheeze_power, wheeze_t,
                        breath_peaks, envelope, wheeze_segments, cough_count,
                        total_score, risk_level)
    
    # Final summary
    print("\n" + "="*60)
    print("FINAL REPORT")
    print("="*60)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Recording: {filename}")
    print(f"\nFindings:")
    print(f"  • Wheezing: {wheeze_risk} (score: {wheeze_score}/100)")
    print(f"  • Breathing rate: {breath_risk} (score: {breath_score}/100)")
    print(f"  • Expiration ratio: {ei_risk} (score: {ei_score}/100)")
    print(f"  • Breath intensity: {intensity_risk} (score: {intensity_score}/100)")
    print(f"\nOVERALL RISK: {risk_level} ({total_score:.1f}/100)")
    print(f"Recommendation: {recommendation}")
    print("="*60)
    
    return {
        'total_score': total_score,
        'risk_level': risk_level,
        'wheeze_score': wheeze_score,
        'breath_score': breath_score,
        'ei_score': ei_score,
        'intensity_score': intensity_score,
        'breathing_rate': breathing_rate,
        'ei_ratio': ei_ratio,
        'wheeze_segments': len(wheeze_segments)
    }

if __name__ == "__main__":
    # Analyze recording
    filename = "stethoscope_20251026_012445.wav"
    
    print("\n" + "="*60)
    print("ASTHMA DETECTION - MINIMUM VIABLE PRODUCT")
    print("="*60)
    print("\nThis system detects:")
    print("  1. Wheezing (primary asthma indicator)")
    print("  2. Elevated breathing rate")
    print("  3. Prolonged expiration")
    print("  4. Abnormal breath sound intensity")
    print("\nNote: This is a screening tool, not a diagnostic device.")
    print("Always consult a healthcare professional for diagnosis.")
    print("="*60)
    
    results = analyze_for_asthma(filename)
