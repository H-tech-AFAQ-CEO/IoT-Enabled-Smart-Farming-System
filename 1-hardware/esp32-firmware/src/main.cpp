#include <Arduino.h>
#include <WiFi.h>
#include <LoRa.h>
#include <ArduinoJson.h>
#include <DHT.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <esp_camera.h>
#include <driver/adc.h>
#include <esp_sleep.h>
#include <esp_wifi.h>
#include <esp_bt.h>
#include <NTPClient.h>
#include <WiFiUdp.h>
#include <HTTPClient.h>
#include <Preferences.h>

// Pin Definitions
#define LORA_CS      5
#define LORA_RST     14
#define LORA_IRQ     2
#define LORA_FREQ    868E6  // Europe, change to 915E6 for US

#define DHT_PIN      4
#define DHT_TYPE     DHT22

#define SOIL_MOISTURE_PIN    34
#define SOIL_NPK_PIN         35
#define SOIL_PH_PIN          32
#define LIGHT_SENSOR_PIN     33
#define BATTERY_PIN          36
#define SOLAR_PANEL_PIN      39

#define LED_PIN       13
#define BUTTON_PIN    0

#define SCREEN_WIDTH  128
#define SCREEN_HEIGHT 64
#define OLED_RESET    -1
#define SCREEN_ADDRESS 0x3C

// Camera pins (ESP32-CAM)
#define PWDN_GPIO_NUM     -1
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM     21
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27

#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       25
#define Y4_GPIO_NUM       23
#define Y3_GPIO_NUM       22
#define Y2_GPIO_NUM        1
#define VSYNC_GPIO_NUM    5
#define HREF_GPIO_NUM     4
#define PCLK_GPIO_NUM     15

// Configuration
#define DEEP_SLEEP_DURATION  300  // 5 minutes in seconds
#define WIFI_TIMEOUT         10000
#define LORA_RETRY_COUNT     3
#define BATTERY_LOW_THRESHOLD 3.3

// Global Objects
DHT dht(DHT_PIN, DHT_TYPE);
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);
WiFiUDP ntpUDP;
NTPClient timeClient(ntpUDP, "pool.ntp.org", 0, 60000);
Preferences preferences;

// Device Configuration
struct DeviceConfig {
  char deviceId[32];
  char farmId[16];
  char location[32];
  float latitude;
  float longitude;
  uint8_t nodeType;
  uint32_t sequenceNumber;
};

// Sensor Data Structure
struct SensorData {
  uint32_t timestamp;
  float temperature;
  float humidity;
  float soilMoisture;
  float soilNitrogen;
  float soilPhosphorus;
  float soilPotassium;
  float soilPh;
  float lightIntensity;
  float batteryVoltage;
  float solarVoltage;
  uint8_t batteryLevel;
  uint16_t errorCode;
};

// LoRa Packet Structure
struct LoRaPacket {
  uint8_t startByte = 0xAA;
  char deviceId[32];
  uint32_t timestamp;
  uint16_t sequenceNumber;
  SensorData data;
  uint8_t checksum;
  uint8_t endByte = 0x55;
};

DeviceConfig config;
SensorData sensorData;
LoRaPacket loraPacket;

// Function Prototypes
void setupHardware();
void setupLoRa();
void setupCamera();
void readSensors();
void createLoRaPacket();
bool transmitLoRaPacket();
void updateDisplay();
void enterDeepSleep();
void handleLowBattery();
uint8_t calculateChecksum(const uint8_t* data, size_t length);
void loadConfiguration();
void saveConfiguration();
void initializeDevice();
bool connectWiFi();
void syncTime();
void captureImage();
void processCameraImage();
void watchdogSetup();
void errorHandling(uint16_t errorCode);

void setup() {
  Serial.begin(115200);
  Serial.println("\n=== Smart Agriculture IoT Node Starting ===");
  
  watchdogSetup();
  initializeDevice();
  setupHardware();
  loadConfiguration();
  
  // Check for button press to force configuration mode
  if (digitalRead(BUTTON_PIN) == LOW) {
    Serial.println("Button pressed - entering configuration mode");
    // TODO: Add configuration mode via BLE or WiFi AP
  }
  
  setupLoRa();
  setupCamera();
  
  // Sync time if WiFi is available
  if (connectWiFi()) {
    syncTime();
    WiFi.disconnect(true);
    WiFi.mode(WIFI_OFF);
  }
  
  Serial.println("Setup completed successfully");
  digitalWrite(LED_PIN, HIGH);
  delay(1000);
  digitalWrite(LED_PIN, LOW);
}

void loop() {
  Serial.println("=== Main Loop Start ===");
  
  // Read all sensors
  readSensors();
  
  // Create and transmit LoRa packet
  createLoRaPacket();
  
  bool transmissionSuccess = false;
  for (int retry = 0; retry < LORA_RETRY_COUNT; retry++) {
    if (transmitLoRaPacket()) {
      transmissionSuccess = true;
      break;
    }
    delay(1000 * (retry + 1));  // Exponential backoff
  }
  
  if (!transmissionSuccess) {
    Serial.println("Failed to transmit after all retries");
    sensorData.errorCode |= 0x0001;  // Transmission error flag
  }
  
  // Capture and process camera image (every 6th cycle - every 30 minutes)
  static uint8_t cameraCounter = 0;
  if (++cameraCounter >= 6) {
    cameraCounter = 0;
    captureImage();
    processCameraImage();
  }
  
  // Update display
  updateDisplay();
  
  // Check battery level
  handleLowBattery();
  
  // Increment sequence number
  config.sequenceNumber++;
  saveConfiguration();
  
  Serial.printf("Loop completed. Going to sleep for %d seconds...\n", DEEP_SLEEP_DURATION);
  enterDeepSleep();
}

void setupHardware() {
  Serial.println("Setting up hardware...");
  
  // Initialize pins
  pinMode(LED_PIN, OUTPUT);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(SOIL_MOISTURE_PIN, INPUT);
  pinMode(SOIL_NPK_PIN, INPUT);
  pinMode(SOIL_PH_PIN, INPUT);
  pinMode(LIGHT_SENSOR_PIN, INPUT);
  pinMode(BATTERY_PIN, INPUT);
  pinMode(SOLAR_PANEL_PIN, INPUT);
  
  digitalWrite(LED_PIN, LOW);
  
  // Initialize I2C for OLED
  Wire.begin();
  Wire.setClock(400000);
  
  // Initialize display
  if (!display.begin(SSD1306_SWITCHCAPVCC, SCREEN_ADDRESS)) {
    Serial.println("SSD1306 allocation failed");
  } else {
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 0);
    display.println("Smart Agri IoT");
    display.display();
  }
  
  // Initialize DHT sensor
  dht.begin();
  
  // Configure ADC
  adc1_config_width(ADC_WIDTH_BIT_12);
  adc1_config_channel_atten(ADC1_CHANNEL_4, ADC_ATTEN_DB_11);  // Battery
  adc1_config_channel_atten(ADC1_CHANNEL_3, ADC_ATTEN_DB_11);  // Solar
  adc1_config_channel_atten(ADC1_CHANNEL_6, ADC_ATTEN_DB_11);  // Soil moisture
  adc1_config_channel_atten(ADC1_CHANNEL_7, ADC_ATTEN_DB_11);  // Soil NPK
  adc1_config_channel_atten(ADC1_CHANNEL_4, ADC_ATTEN_DB_11);  // Soil pH
  adc1_config_channel_atten(ADC1_CHANNEL_5, ADC_ATTEN_DB_11);  // Light
  
  Serial.println("Hardware setup completed");
}

void setupLoRa() {
  Serial.println("Setting up LoRa...");
  
  SPI.begin();
  LoRa.setPins(LORA_CS, LORA_RST, LORA_IRQ);
  
  if (!LoRa.begin(LORA_FREQ)) {
    Serial.println("Starting LoRa failed!");
    display.clearDisplay();
    display.setCursor(0, 0);
    display.println("LoRa Init Failed");
    display.display();
    while (1);
  }
  
  LoRa.setSpreadingFactor(7);    // SF7 for fastest transmission
  LoRa.setSignalBandwidth(125E3); // 125 kHz bandwidth
  LoRa.setCodingRate4(5);         // 4/5 coding rate
  LoRa.setPreambleLength(8);      // 8 symbols preamble
  LoRa.setSyncWord(0x34);         // Private sync word
  
  Serial.println("LoRa setup completed");
}

void setupCamera() {
  Serial.println("Setting up camera...");
  
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  
  // Frame settings
  config.frame_size = FRAMESIZE_SVGA;
  config.jpeg_quality = 12;
  config.fb_count = 2;
  
  // Initialize camera
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed with error 0x%x\n", err);
    sensorData.errorCode |= 0x0002;  // Camera error flag
  } else {
    Serial.println("Camera setup completed");
  }
}

void readSensors() {
  Serial.println("Reading sensors...");
  
  // Clear error flags
  sensorData.errorCode = 0;
  
  // Read DHT22 sensor
  sensorData.temperature = dht.readTemperature();
  sensorData.humidity = dht.readHumidity();
  
  if (isnan(sensorData.temperature) || isnan(sensorData.humidity)) {
    Serial.println("Failed to read from DHT sensor!");
    sensorData.errorCode |= 0x0004;  // DHT error flag
    sensorData.temperature = -999;
    sensorData.humidity = -999;
  }
  
  // Read analog sensors
  uint16_t rawMoisture = adc1_get_raw(ADC1_CHANNEL_6);
  uint16_t rawNPK = adc1_get_raw(ADC1_CHANNEL_7);
  uint16_t rawPH = adc1_get_raw(ADC1_CHANNEL_4);
  uint16_t rawLight = adc1_get_raw(ADC1_CHANNEL_5);
  uint16_t rawBattery = adc1_get_raw(ADC1_CHANNEL_4);
  uint16_t rawSolar = adc1_get_raw(ADC1_CHANNEL_3);
  
  // Convert raw ADC values to meaningful units
  sensorData.soilMoisture = map(rawMoisture, 0, 4095, 0, 100);  // Percentage
  sensorData.soilNitrogen = map(rawNPK, 0, 4095, 0, 200);      // mg/kg
  sensorData.soilPhosphorus = map(rawNPK, 0, 4095, 0, 200);   // mg/kg
  sensorData.soilPotassium = map(rawNPK, 0, 4095, 0, 200);    // mg/kg
  sensorData.soilPh = map(rawPH, 0, 4095, 0, 140) / 10.0;     // pH 0-14
  sensorData.lightIntensity = map(rawLight, 0, 4095, 0, 100000); // Lux
  sensorData.batteryVoltage = (rawBattery / 4095.0) * 3.3 * 2;  // Voltage divider
  sensorData.solarVoltage = (rawSolar / 4095.0) * 3.3 * 2;      // Voltage divider
  
  // Calculate battery level percentage
  if (sensorData.batteryVoltage >= 4.2) {
    sensorData.batteryLevel = 100;
  } else if (sensorData.batteryVoltage >= 3.7) {
    sensorData.batteryLevel = map(sensorData.batteryVoltage * 100, 370, 420, 20, 100);
  } else if (sensorData.batteryVoltage >= 3.3) {
    sensorData.batteryLevel = map(sensorData.batteryVoltage * 100, 330, 370, 5, 20);
  } else {
    sensorData.batteryLevel = 0;
  }
  
  // Get timestamp
  sensorData.timestamp = timeClient.getEpochTime();
  
  // Print sensor readings
  Serial.printf("Temperature: %.2f°C\n", sensorData.temperature);
  Serial.printf("Humidity: %.2f%%\n", sensorData.humidity);
  Serial.printf("Soil Moisture: %.2f%%\n", sensorData.soilMoisture);
  Serial.printf("Soil N: %.2f mg/kg\n", sensorData.soilNitrogen);
  Serial.printf("Soil P: %.2f mg/kg\n", sensorData.soilPhosphorus);
  Serial.printf("Soil K: %.2f mg/kg\n", sensorData.soilPotassium);
  Serial.printf("Soil pH: %.2f\n", sensorData.soilPh);
  Serial.printf("Light: %.2f lux\n", sensorData.lightIntensity);
  Serial.printf("Battery: %.2fV (%d%%)\n", sensorData.batteryVoltage, sensorData.batteryLevel);
  Serial.printf("Solar: %.2fV\n", sensorData.solarVoltage);
}

void createLoRaPacket() {
  Serial.println("Creating LoRa packet...");
  
  // Copy device ID
  strcpy(loraPacket.deviceId, config.deviceId);
  
  // Set timestamp and sequence
  loraPacket.timestamp = sensorData.timestamp;
  loraPacket.sequenceNumber = config.sequenceNumber;
  
  // Copy sensor data
  loraPacket.data = sensorData;
  
  // Calculate checksum
  loraPacket.checksum = calculateChecksum((uint8_t*)&loraPacket, sizeof(loraPacket) - 2);  // Exclude checksum and end byte
  
  Serial.printf("Packet created - Size: %d bytes\n", sizeof(loraPacket));
}

bool transmitLoRaPacket() {
  Serial.println("Transmitting LoRa packet...");
  
  digitalWrite(LED_PIN, HIGH);
  
  LoRa.beginPacket();
  LoRa.write((uint8_t*)&loraPacket, sizeof(loraPacket));
  LoRa.endPacket();
  
  digitalWrite(LED_PIN, LOW);
  
  Serial.println("LoRa packet transmitted");
  return true;
}

void updateDisplay() {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  
  // Header
  display.setCursor(0, 0);
  display.printf("ID: %s\n", config.deviceId);
  display.printf("Seq: %d\n", config.sequenceNumber);
  
  // Sensor readings
  display.setCursor(0, 20);
  display.printf("T:%.1fC H:%.0f%%\n", sensorData.temperature, sensorData.humidity);
  display.printf("M:%.0f%% pH:%.1f\n", sensorData.soilMoisture, sensorData.soilPh);
  display.printf("B:%.1fV S:%.1fV\n", sensorData.batteryVoltage, sensorData.solarVoltage);
  
  // Status
  display.setCursor(0, 50);
  if (sensorData.errorCode == 0) {
    display.print("OK");
  } else {
    display.printf("ERR:0x%04X", sensorData.errorCode);
  }
  
  display.display();
}

void enterDeepSleep() {
  Serial.println("Entering deep sleep...");
  
  // Configure wake up sources
  esp_sleep_enable_timer_wakeup(DEEP_SLEEP_DURATION * 1000000ULL);  // Convert to microseconds
  esp_sleep_enable_ext0_wakeup(GPIO_NUM_0, 0);  // Button press
  
  // Power down peripherals
  LoRa.sleep();
  display.clearDisplay();
  display.display();
  
  // Enter deep sleep
  esp_deep_sleep_start();
}

void handleLowBattery() {
  if (sensorData.batteryVoltage < BATTERY_LOW_THRESHOLD) {
    Serial.println("Low battery detected!");
    display.clearDisplay();
    display.setCursor(0, 0);
    display.println("LOW BATTERY");
    display.printf("V: %.2fV", sensorData.batteryVoltage);
    display.display();
    delay(2000);
    
    // Reduce transmission frequency for low battery
    esp_sleep_enable_timer_wakeup(600 * 1000000ULL);  // 10 minutes
    esp_deep_sleep_start();
  }
}

uint8_t calculateChecksum(const uint8_t* data, size_t length) {
  uint8_t checksum = 0;
  for (size_t i = 0; i < length; i++) {
    checksum ^= data[i];
  }
  return checksum;
}

void loadConfiguration() {
  preferences.begin("agri-iot", false);
  
  // Load device configuration
  strlcpy(config.deviceId, preferences.getString("deviceId", "AGRI-001").c_str(), sizeof(config.deviceId));
  strlcpy(config.farmId, preferences.getString("farmId", "FARM-001").c_str(), sizeof(config.farmId));
  strlcpy(config.location, preferences.getString("location", "Field-1").c_str(), sizeof(config.location));
  config.latitude = preferences.getFloat("latitude", 0.0);
  config.longitude = preferences.getFloat("longitude", 0.0);
  config.nodeType = preferences.getUChar("nodeType", 1);
  config.sequenceNumber = preferences.getUInt("sequenceNumber", 0);
  
  preferences.end();
  
  Serial.printf("Configuration loaded - Device: %s, Farm: %s\n", config.deviceId, config.farmId);
}

void saveConfiguration() {
  preferences.begin("agri-iot", false);
  
  preferences.putString("deviceId", config.deviceId);
  preferences.putString("farmId", config.farmId);
  preferences.putString("location", config.location);
  preferences.putFloat("latitude", config.latitude);
  preferences.putFloat("longitude", config.longitude);
  preferences.putUChar("nodeType", config.nodeType);
  preferences.putUInt("sequenceNumber", config.sequenceNumber);
  
  preferences.end();
}

void initializeDevice() {
  // Generate unique device ID based on MAC address
  uint64_t chipid = ESP.getEfuseMac();
  snprintf(config.deviceId, sizeof(config.deviceId), "AGRI-%04X%08X", 
           (uint16_t)(chipid >> 32), (uint32_t)chipid);
  
  Serial.printf("Device initialized with ID: %s\n", config.deviceId);
}

bool connectWiFi() {
  Serial.println("Attempting to connect to WiFi...");
  
  WiFi.mode(WIFI_STA);
  WiFi.begin();
  
  unsigned long startAttemptTime = millis();
  
  while (WiFi.status() != WL_CONNECTED && millis() - startAttemptTime < WIFI_TIMEOUT) {
    delay(500);
    Serial.print(".");
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWiFi connected!");
    Serial.printf("IP address: %s\n", WiFi.localIP().toString().c_str());
    return true;
  } else {
    Serial.println("\nWiFi connection failed");
    return false;
  }
}

void syncTime() {
  Serial.println("Syncing time...");
  timeClient.begin();
  
  if (timeClient.update()) {
    Serial.printf("Time synced: %s\n", timeClient.getFormattedTime().c_str());
  } else {
    Serial.println("Failed to sync time");
  }
  
  timeClient.end();
}

void captureImage() {
  Serial.println("Capturing image...");
  
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    Serial.println("Camera capture failed");
    sensorData.errorCode |= 0x0008;  // Camera capture error
    return;
  }
  
  // TODO: Process image (compress, analyze, or store)
  // For now, just get the image size
  Serial.printf("Image captured - Size: %d bytes\n", fb->len);
  
  esp_camera_fb_return(fb);
}

void processCameraImage() {
  Serial.println("Processing camera image...");
  
  // TODO: Implement image processing
  // - Pest detection using TensorFlow Lite
  // - Growth stage classification
  // - Image compression for transmission
  
  Serial.println("Image processing completed");
}

void watchdogSetup() {
  // Configure watchdog timer (5 seconds)
  esp_task_wdt_init(5, true);
  esp_task_wdt_add(NULL);
}

void errorHandling(uint16_t errorCode) {
  Serial.printf("Error occurred: 0x%04X\n", errorCode);
  
  // Log error to non-volatile memory
  preferences.begin("errors", true);
  uint32_t errorCount = preferences.getUInt("errorCount", 0);
  preferences.putUInt("errorCount", errorCount + 1);
  preferences.putUInt("lastError", errorCode);
  preferences.putUInt("lastErrorTime", millis());
  preferences.end();
  
  // Blink LED to indicate error
  for (int i = 0; i < errorCode & 0xF; i++) {
    digitalWrite(LED_PIN, HIGH);
    delay(200);
    digitalWrite(LED_PIN, LOW);
    delay(200);
  }
}
