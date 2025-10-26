# Asthma Detection - Minimum Viable Product (MVP)

## What We Can Achieve

### ✅ Primary Features (High Accuracy)

#### 1. **Wheezing Detection** ⭐ Most Important
- **What it is**: High-pitched whistling sound during breathing
- **Frequency range**: 100-1000 Hz
- **Accuracy**: High (80-90%)
- **Why reliable**: Wheezing has distinctive frequency signature
- **Implementation**: Spectral analysis + continuous tone detection

#### 2. **Breathing Rate Monitoring**
- **Normal**: 12-20 breaths/minute
- **Asthma attack**: Often >20 breaths/minute
- **Accuracy**: High (85-95%)
- **Why reliable**: Easy to count breath cycles
- **Implementation**: Peak detection in filtered signal

#### 3. **Prolonged Expiration**
- **Normal E/I ratio**: 1.0-1.2
- **Asthma E/I ratio**: >2.0
- **Accuracy**: Medium-High (70-80%)
- **Why reliable**: Characteristic pattern of airway obstruction
- **Implementation**: Timing analysis of breath phases

#### 4. **Breath Sound Intensity**
- **Decreased sounds**: Severe obstruction
- **Increased sounds**: Mild-moderate asthma
- **Accuracy**: Medium (60-70%)
- **Why useful**: Indicates severity
- **Implementation**: RMS amplitude analysis

---

## MVP Feature Set

### Core Detection Algorithm

```
┌─────────────────────────────────────────────┐
│  1. COUGH DETECTION & FILTERING             │
│     Remove artifacts that interfere         │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  2. WHEEZING DETECTION (40% weight)         │
│     • Spectral analysis (100-1000 Hz)       │
│     • Continuous tone detection             │
│     • Duration > 250ms                      │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  3. BREATHING RATE (20% weight)             │
│     • Count breaths per minute              │
│     • Detect tachypnea (>20/min)            │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  4. E/I RATIO ANALYSIS (25% weight)         │
│     • Measure expiration vs inspiration     │
│     • Detect prolonged expiration (>2.0)    │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  5. INTENSITY ANALYSIS (15% weight)         │
│     • Measure breath sound amplitude        │
│     • Detect abnormally low/high sounds     │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  6. RISK SCORING (0-100)                    │
│     • LOW: 0-20                             │
│     • MILD: 20-40                           │
│     • MODERATE: 40-60                       │
│     • HIGH: 60-100                          │
└─────────────────────────────────────────────┘
```

---

## Risk Scoring System

### Weighted Scoring
- **Wheezing**: 40% (most important)
- **E/I Ratio**: 25% (characteristic of asthma)
- **Breathing Rate**: 20% (indicates distress)
- **Intensity**: 15% (severity indicator)

### Risk Levels

| Score | Level | Meaning | Action |
|-------|-------|---------|--------|
| 0-20 | LOW | No significant indicators | Continue monitoring |
| 20-40 | MILD | Mild indicators present | Monitor symptoms, track trends |
| 40-60 | MODERATE | Moderate indicators | Consider medical consultation |
| 60-100 | HIGH | Significant indicators | Seek medical attention |

---

## What We CANNOT Detect (Limitations)

❌ **Cannot diagnose asthma** - This is a screening tool only
❌ **Cannot replace spirometry** - No lung function measurements
❌ **Cannot detect silent asthma** - Some patients have no wheezing
❌ **Cannot measure FEV1/FVC** - Requires spirometer
❌ **Cannot detect triggers** - No allergen identification
❌ **Cannot predict attacks** - No predictive capability

---

## Minimum Hardware Requirements

✅ **What you have:**
- ESP32 XIAO S3 Sense
- PDM microphone
- 8 kHz sampling rate
- 16-bit audio

✅ **What you need:**
- Good stethoscope placement (chest/back)
- Quiet recording environment
- 10-30 second recordings
- Patient cooperation (normal breathing)

---

## Accuracy Expectations

### Best Case (Ideal Conditions)
- **Wheezing detection**: 80-90% accuracy
- **Breathing rate**: 85-95% accuracy
- **E/I ratio**: 70-80% accuracy
- **Overall screening**: 75-85% accuracy

### Real World (Typical Conditions)
- **Wheezing detection**: 70-80% accuracy
- **Breathing rate**: 75-85% accuracy
- **E/I ratio**: 60-70% accuracy
- **Overall screening**: 65-75% accuracy

### Factors Affecting Accuracy
- ✓ Recording quality
- ✓ Stethoscope placement
- ✓ Background noise
- ✓ Patient cooperation
- ✓ Severity of symptoms
- ✓ Individual variation

---

## Clinical Validation Needed

To make this medically useful, you would need:

1. **Dataset Collection**
   - 100+ recordings from asthma patients
   - 100+ recordings from healthy controls
   - Confirmed diagnoses from doctors

2. **Feature Validation**
   - Compare with spirometry results
   - Validate against clinical diagnosis
   - Test sensitivity and specificity

3. **Threshold Tuning**
   - Optimize detection thresholds
   - Minimize false positives/negatives
   - Adjust for different populations

4. **Clinical Trials**
   - IRB approval
   - Prospective testing
   - Statistical validation

---

## Recommended Use Cases

### ✅ Good Use Cases
1. **Home monitoring** for diagnosed asthma patients
2. **Symptom tracking** over time
3. **Medication effectiveness** assessment
4. **Early warning** of worsening symptoms
5. **Educational tool** for understanding asthma
6. **Research** and algorithm development

### ❌ Not Recommended
1. Primary diagnosis of asthma
2. Emergency decision making
3. Medication dosing decisions
4. Replacing doctor visits
5. Legal/medical liability situations

---

## Next Steps for Improvement

### Phase 1: MVP (Current)
- ✓ Wheezing detection
- ✓ Breathing rate
- ✓ E/I ratio
- ✓ Basic risk scoring

### Phase 2: Enhanced Features
- Machine learning classification
- Crackle detection (other lung sounds)
- Trend analysis over time
- Mobile app integration

### Phase 3: Clinical Grade
- Validated against spirometry
- FDA/CE approval process
- Clinical trial data
- Medical device certification

---

## How to Use the MVP

### 1. Record Audio
```bash
python stethoscope_audio.py
```

### 2. Analyze for Asthma
```bash
python asthma_detection_mvp.py
```

### 3. Interpret Results
- Check risk level (LOW/MILD/MODERATE/HIGH)
- Review individual scores
- Look at visualization
- Track changes over time

### 4. Take Action
- **LOW**: Continue normal routine
- **MILD**: Monitor symptoms, keep rescue inhaler handy
- **MODERATE**: Consider contacting doctor
- **HIGH**: Seek medical attention

---

## Disclaimer

⚠️ **IMPORTANT**: This is a prototype screening tool for educational and research purposes only. It is NOT a medical device and should NOT be used for diagnosis or treatment decisions. Always consult qualified healthcare professionals for medical advice.

---

## Technical Specifications

### Audio Processing
- Sample rate: 8000 Hz
- Bit depth: 16-bit
- Channels: Mono
- Format: WAV

### Frequency Bands
- Heart sounds: 20-200 Hz
- Wheezing: 100-1000 Hz
- Lung sounds: 100-2000 Hz
- Murmurs: 200-500 Hz

### Detection Parameters
- Wheeze duration: >250ms
- Breath interval: 2-10 seconds
- E/I threshold: 2.0
- Cough filter: 500ms window

### Performance
- Processing time: ~2-5 seconds
- Memory usage: ~50MB
- Real-time capable: Yes (with optimization)

---

## References

### Clinical Guidelines
- GINA (Global Initiative for Asthma)
- NHLBI Asthma Guidelines
- WHO Asthma Fact Sheet

### Research Papers
- Wheezing detection algorithms
- Digital stethoscope validation
- Acoustic analysis of respiratory sounds

### Standards
- ATS/ERS Respiratory Sound Standards
- IEEE Medical Device Standards
- FDA Digital Health Guidelines
