/*
  ESP32 XIAO S3 Sense - Binary Audio Streaming
  Sends audio data as raw binary (not text) for proper recording
  
  This code:
  1. Reads audio from PDM microphone at 8000 Hz (optimal for stethoscope)
  2. Sends raw binary data via Serial
  3. Compatible with get_audio.py and stethoscope_audio.py
*/

#include <ESP_I2S.h>
I2SClass I2S;

// Configuration - MUST MATCH Python script
const int SAMPLE_RATE = 8000;  // 8 kHz for stethoscope (change to 16000 if needed)
const int BUFFER_SIZE = 512;   // Samples per transmission

int16_t audioBuffer[BUFFER_SIZE];

void setup() {
  // Initialize serial at high baud rate
  Serial.begin(115200);
  while (!Serial) {
    ; // Wait for serial port to connect
  }
  
  // Send startup message (will be filtered by Python)
  Serial.println("ESP32 Audio Streaming Starting...");
  Serial.print("Sample Rate: ");
  Serial.println(SAMPLE_RATE);
  Serial.println("Sending binary audio data...");
  Serial.flush();
  
  // Small delay to let Python skip initial messages
  delay(1000);
  
  // Setup PDM pins (42 = clock, 41 = data)
  I2S.setPinsPdmRx(42, 41);
  
  // Start I2S with specified sample rate
  if (!I2S.begin(I2S_MODE_PDM_RX, SAMPLE_RATE, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO)) {
    Serial.println("Failed to initialize I2S!");
    while (1); // Stop if initialization fails
  }
  
  Serial.println("I2S initialized successfully");
  Serial.flush();
  delay(500);
}

void loop() {
  // Fill buffer with audio samples
  for (int i = 0; i < BUFFER_SIZE; i++) {
    // Read sample from I2S (blocking)
    int sample = I2S.read();
    
    // Store as 16-bit signed integer
    audioBuffer[i] = (int16_t)sample;
  }
  
  // Send entire buffer as binary data
  // This sends raw bytes, not ASCII text
  Serial.write((uint8_t*)audioBuffer, BUFFER_SIZE * sizeof(int16_t));
  
  // Optional: flush to ensure immediate transmission
  Serial.flush();
}
