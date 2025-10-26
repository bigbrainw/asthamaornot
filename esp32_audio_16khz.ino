/*
  ESP32 XIAO S3 Sense - Binary Audio Streaming (16 kHz)
  Alternative version with 16 kHz sampling
  
  Use this if 8 kHz sounds too low quality
  Remember to set SAMPLE_RATE = 16000 in your Python script
*/

#include <ESP_I2S.h>
I2SClass I2S;

// Configuration
const int SAMPLE_RATE = 16000;  // 16 kHz
const int BUFFER_SIZE = 512;    // Samples per transmission

int16_t audioBuffer[BUFFER_SIZE];

void setup() {
  // Initialize serial at high baud rate
  Serial.begin(115200);
  while (!Serial) {
    ; // Wait for serial port to connect
  }
  
  // Send startup message
  Serial.println("ESP32 Audio Streaming - 16 kHz");
  Serial.println("Binary mode enabled");
  Serial.flush();
  delay(1000);
  
  // Setup PDM pins (42 = clock, 41 = data)
  I2S.setPinsPdmRx(42, 41);
  
  // Start I2S at 16 kHz
  if (!I2S.begin(I2S_MODE_PDM_RX, SAMPLE_RATE, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO)) {
    Serial.println("Failed to initialize I2S!");
    while (1);
  }
  
  Serial.println("Ready - streaming audio...");
  Serial.flush();
  delay(500);
}

void loop() {
  // Fill buffer with audio samples
  for (int i = 0; i < BUFFER_SIZE; i++) {
    int sample = I2S.read();
    audioBuffer[i] = (int16_t)sample;
  }
  
  // Send as binary data
  Serial.write((uint8_t*)audioBuffer, BUFFER_SIZE * sizeof(int16_t));
  Serial.flush();
}
