"""
Flask Web Server for Real-Time Asthma Monitoring
=================================================

A web-based dashboard for monitoring asthma indicators in real-time.

Features:
- Real-time audio recording and analysis
- Live dashboard with charts
- Historical data tracking
- REST API endpoints
- WebSocket for live updates

Usage: python flask_server.py
Access: http://localhost:5000
"""

from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import serial
import numpy as np
import wave
import time
import os
import json
from datetime import datetime
from threading import Thread, Lock
from scipy import signal
from scipy.fft import fft, fftfreq
import io
import base64

# ============================================================================
# CONFIGURATION
# ============================================================================

app = Flask(__name__)
app.config['SECRET_KEY'] = 'asthma_monitor_secret_key'
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# Serial configuration
SERIAL_PORT = '/dev/tty.usbmodem101'
BAUD_RATE = 115200
SAMPLE_RATE = 8000
CHANNELS = 1
SAMPLE_WIDTH = 2

# Recording configuration
RECORDING_DURATION = 10
OUTPUT_DIR = "recordings"
HISTORY_FILE = "history.json"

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

# Global state
monitoring_active = False
serial_connection = None
analysis_history = []
current_status = {
    'status': 'idle',
    'message': 'System ready',
    'last_update': None
}
state_lock = Lock()

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def setup_directories():
    """Create necessary directories"""
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
    if not os.path.exists('static'):
        os.makedirs('static')
    if not os.path.exists('templates'):
        os.makedirs('templates')

def load_history():
    """Load analysis history from file"""
    global analysis_history
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r') as f:
                analysis_history = json.load(f)
        except:
            analysis_history = []
    else:
        analysis_history = []

def save_history():
    """Save analysis history to file"""
    try:
        with open(HISTORY_FILE, 'w') as f:
            json.dump(analysis_history[-100:], f)  # Keep last 100 entries
    except Exception as e:
        print(f"Error saving history: {e}")

def bandpass_filter(data, lowcut, highcut, sample_rate, order=4):
    """Apply bandpass filter"""
    nyquist = sample_rate / 2
    low = lowcut / nyquist
    high = highcut / nyquist
    b, a = signal.butter(order, [low, high], btype='band')
    return signal.filtfilt(b, a, data)

def save_audio(data, filename):
    """Save audio data to WAV file"""
    filepath = os.path.join(OUTPUT_DIR, filename)
    with wave.open(filepath, 'wb') as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(SAMPLE_WIDTH)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(data)
    return filepath

# ============================================================================
# AUDIO ANALYSIS FUNCTIONS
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

def detect_wheezing(audio_array, sample_rate, cough_mask):
    """Detect wheezing"""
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
    
    if len(wheeze_segments) == 0:
        wheeze_score = 0
    elif wheeze_percentage < 10:
        wheeze_score = 25
    elif wheeze_percentage < 30:
        wheeze_score = 60
    else:
        wheeze_score = 100
    
    return wheeze_score, len(wheeze_segments), wheeze_percentage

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
    """Analyze E/I ratio"""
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
    """Analyze breath intensity"""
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

def calculate_asthma_risk(wheeze_score, breath_score, ei_score, intensity_score):
    """Calculate overall risk"""
    total_score = (
        wheeze_score * WHEEZE_SCORE_WEIGHT / 100 +
        breath_score * BREATHING_RATE_WEIGHT / 100 +
        ei_score * EXPIRATION_RATIO_WEIGHT / 100 +
        intensity_score * INTENSITY_WEIGHT / 100
    )
    
    if total_score < 20:
        risk_level = "LOW"
    elif total_score < 40:
        risk_level = "MILD"
    elif total_score < 60:
        risk_level = "MODERATE"
    else:
        risk_level = "HIGH"
    
    return total_score, risk_level

def analyze_audio_chunk(audio_array, sample_rate):
    """Complete analysis of audio chunk"""
    timestamp = datetime.now().isoformat()
    
    # Save recording
    filename = f"recording_{datetime.now().strftime('%Y%m%d_%H%M%S')}.wav"
    filepath = save_audio(audio_array.astype(np.int16).tobytes(), filename)
    
    # Detect coughs
    cough_mask, cough_count = detect_coughs(audio_array, sample_rate)
    
    # Wheezing
    wheeze_score, wheeze_segments, wheeze_percentage = detect_wheezing(audio_array, sample_rate, cough_mask)
    
    # Breathing
    breath_score, breathing_rate, breath_peaks, envelope = analyze_breathing_rate(audio_array, sample_rate, cough_mask)
    
    # E/I ratio
    ei_score, ei_ratio = analyze_expiration_ratio(audio_array, sample_rate, breath_peaks, envelope)
    
    # Intensity
    intensity_score, intensity = analyze_breath_intensity(audio_array, sample_rate, cough_mask)
    
    # Risk
    total_score, risk_level = calculate_asthma_risk(wheeze_score, breath_score, ei_score, intensity_score)
    
    # Prepare breathing waveform data (downsample for web display)
    downsample_factor = 10  # Reduce data points for web
    breath_filtered = bandpass_filter(audio_array, 100, 2000, sample_rate)
    time_points = np.arange(0, len(breath_filtered), downsample_factor) / sample_rate
    waveform_data = breath_filtered[::downsample_factor].tolist()
    envelope_data = envelope[::downsample_factor].tolist()
    
    # Convert breath peaks to time
    breath_peak_times = (breath_peaks / sample_rate).tolist() if len(breath_peaks) > 0 else []
    breath_peak_values = envelope[breath_peaks].tolist() if len(breath_peaks) > 0 else []
    
    return {
        'timestamp': timestamp,
        'total_score': float(total_score),
        'risk_level': risk_level,
        'wheeze_score': float(wheeze_score),
        'wheeze_segments': int(wheeze_segments),
        'wheeze_percentage': float(wheeze_percentage),
        'breath_score': float(breath_score),
        'breathing_rate': float(breathing_rate) if breathing_rate else None,
        'breath_count': int(len(breath_peaks)),
        'ei_score': float(ei_score),
        'ei_ratio': float(ei_ratio) if ei_ratio else None,
        'intensity_score': float(intensity_score),
        'intensity': float(intensity),
        'cough_count': int(cough_count),
        'filename': filename,
        'breathing_waveform': {
            'time': time_points.tolist(),
            'filtered': waveform_data,
            'envelope': envelope_data,
            'peaks_time': breath_peak_times,
            'peaks_value': breath_peak_values
        }
    }

# ============================================================================
# MONITORING THREAD
# ============================================================================

def monitoring_thread():
    """Background thread for continuous monitoring"""
    global monitoring_active, serial_connection, current_status
    
    try:
        # Open serial connection
        serial_connection = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        
        with state_lock:
            current_status = {
                'status': 'connected',
                'message': 'Connected to ESP32',
                'last_update': datetime.now().isoformat()
            }
        
        socketio.emit('status_update', current_status)
        
        # Skip initial messages
        time.sleep(2)
        for _ in range(10):
            serial_connection.readline()
        
        cycle = 1
        
        while monitoring_active:
            try:
                # Update status
                with state_lock:
                    current_status = {
                        'status': 'recording',
                        'message': f'Recording cycle {cycle}...',
                        'last_update': datetime.now().isoformat()
                    }
                
                socketio.emit('status_update', current_status)
                
                # Record audio
                total_bytes = SAMPLE_RATE * SAMPLE_WIDTH * RECORDING_DURATION
                audio_data = bytearray()
                
                start_time = time.time()
                while len(audio_data) < total_bytes and monitoring_active:
                    chunk = serial_connection.read(min(1024, total_bytes - len(audio_data)))
                    if chunk:
                        audio_data.extend(chunk)
                    
                    # Timeout check
                    if time.time() - start_time > RECORDING_DURATION + 5:
                        break
                
                if not monitoring_active:
                    break
                
                # Convert to numpy
                audio_array = np.frombuffer(audio_data[:total_bytes], dtype=np.int16)
                
                # Update status
                with state_lock:
                    current_status = {
                        'status': 'analyzing',
                        'message': f'Analyzing cycle {cycle}...',
                        'last_update': datetime.now().isoformat()
                    }
                
                socketio.emit('status_update', current_status)
                
                # Analyze
                results = analyze_audio_chunk(audio_array, SAMPLE_RATE)
                results['cycle'] = cycle
                
                # Add to history
                with state_lock:
                    analysis_history.append(results)
                    if len(analysis_history) > 100:
                        analysis_history.pop(0)
                
                save_history()
                
                # Emit results
                socketio.emit('new_analysis', results)
                
                # Update status
                with state_lock:
                    current_status = {
                        'status': 'monitoring',
                        'message': f'Cycle {cycle} complete - Risk: {results["risk_level"]}',
                        'last_update': datetime.now().isoformat()
                    }
                
                socketio.emit('status_update', current_status)
                
                cycle += 1
                time.sleep(2)
                
            except Exception as e:
                print(f"Error in monitoring cycle: {e}")
                with state_lock:
                    current_status = {
                        'status': 'error',
                        'message': f'Error: {str(e)}',
                        'last_update': datetime.now().isoformat()
                    }
                socketio.emit('status_update', current_status)
                time.sleep(5)
        
    except Exception as e:
        print(f"Error in monitoring thread: {e}")
        with state_lock:
            current_status = {
                'status': 'error',
                'message': f'Connection error: {str(e)}',
                'last_update': datetime.now().isoformat()
            }
        socketio.emit('status_update', current_status)
    
    finally:
        if serial_connection:
            serial_connection.close()
        
        with state_lock:
            current_status = {
                'status': 'idle',
                'message': 'Monitoring stopped',
                'last_update': datetime.now().isoformat()
            }
        socketio.emit('status_update', current_status)

# ============================================================================
# FLASK ROUTES
# ============================================================================

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('dashboard.html')

@app.route('/api/status')
def get_status():
    """Get current system status"""
    with state_lock:
        return jsonify({
            'monitoring_active': monitoring_active,
            'current_status': current_status,
            'history_count': len(analysis_history)
        })

@app.route('/api/history')
def get_history():
    """Get analysis history"""
    limit = request.args.get('limit', 20, type=int)
    with state_lock:
        return jsonify(analysis_history[-limit:])

@app.route('/api/latest')
def get_latest():
    """Get latest analysis result"""
    with state_lock:
        if analysis_history:
            return jsonify(analysis_history[-1])
        else:
            return jsonify({'error': 'No data available'}), 404

@app.route('/api/start', methods=['POST'])
def start_monitoring():
    """Start monitoring"""
    global monitoring_active
    
    if monitoring_active:
        return jsonify({'error': 'Already monitoring'}), 400
    
    monitoring_active = True
    thread = Thread(target=monitoring_thread, daemon=True)
    thread.start()
    
    return jsonify({'message': 'Monitoring started'})

@app.route('/api/stop', methods=['POST'])
def stop_monitoring():
    """Stop monitoring"""
    global monitoring_active
    
    if not monitoring_active:
        return jsonify({'error': 'Not monitoring'}), 400
    
    monitoring_active = False
    
    return jsonify({'message': 'Monitoring stopped'})

@app.route('/api/config', methods=['GET', 'POST'])
def config():
    """Get or update configuration"""
    global SERIAL_PORT, RECORDING_DURATION
    
    if request.method == 'POST':
        data = request.json
        if 'serial_port' in data:
            SERIAL_PORT = data['serial_port']
        if 'recording_duration' in data:
            RECORDING_DURATION = int(data['recording_duration'])
        return jsonify({'message': 'Configuration updated'})
    else:
        return jsonify({
            'serial_port': SERIAL_PORT,
            'baud_rate': BAUD_RATE,
            'sample_rate': SAMPLE_RATE,
            'recording_duration': RECORDING_DURATION
        })

@app.route('/recordings/<path:filename>')
def download_recording(filename):
    """Download a recording file"""
    return send_from_directory(OUTPUT_DIR, filename)

# ============================================================================
# SOCKETIO EVENTS
# ============================================================================

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    print('Client connected')
    emit('status_update', current_status)

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    print('Client disconnected')

@socketio.on('request_history')
def handle_history_request(data):
    """Send history to client"""
    limit = data.get('limit', 20)
    with state_lock:
        emit('history_data', analysis_history[-limit:])

# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    setup_directories()
    load_history()
    
    print("\n" + "="*70)
    print("ASTHMA MONITORING WEB SERVER")
    print("="*70)
    print(f"\nServer starting...")
    print(f"Access dashboard at: http://localhost:5000")
    print(f"Serial port: {SERIAL_PORT}")
    print(f"Sample rate: {SAMPLE_RATE} Hz")
    print("="*70 + "\n")
    
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)
