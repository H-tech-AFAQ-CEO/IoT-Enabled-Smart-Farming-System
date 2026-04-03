#ifndef SENSORS_H
#define SENSORS_H

#include <Arduino.h>
#include <DHT.h>

class SensorManager {
private:
    DHT* dhtSensor;
    bool dhtInitialized = false;
    
    // Calibration values
    float soilMoistureOffset = 0.0;
    float soilPhOffset = 0.0;
    float lightSensorOffset = 0.0;
    
    // Error tracking
    uint32_t consecutiveErrors = 0;
    uint32_t totalReadings = 0;
    uint32_t successfulReadings = 0;
    
public:
    struct SensorReadings {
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
        bool isValid;
        uint16_t errorCode;
    };
    
    SensorManager(int dhtPin, int dhtType);
    
    bool initialize();
    SensorReadings readAllSensors();
    bool calibrateSensors();
    void resetErrorCounters();
    float getReliability();
    
    // Individual sensor methods
    float readTemperature();
    float readHumidity();
    float readSoilMoisture();
    float readSoilNPK();
    float readSoilPh();
    float readLightIntensity();
    float readBatteryVoltage();
    float readSolarVoltage();
    uint8_t calculateBatteryLevel(float voltage);
    
    // Calibration methods
    void setSoilMoistureOffset(float offset);
    void setSoilPhOffset(float offset);
    void setLightSensorOffset(float offset);
    
    // Error handling
    bool isSensorHealthy();
    uint16_t getLastError();
    void clearErrors();
};

#endif // SENSORS_H
