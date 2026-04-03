#ifndef POWER_MANAGER_H
#define POWER_MANAGER_H

#include <Arduino.h>
#include <esp_sleep.h>
#include <esp_wifi.h>
#include <esp_bt.h>
#include <driver/adc.h>

class PowerManager {
private:
    // Power configuration
    float batteryLowThreshold = 3.3;
    float batteryCriticalThreshold = 3.0;
    float batteryFullVoltage = 4.2;
    
    // Sleep configuration
    uint32_t normalSleepDuration = 300;      // 5 minutes
    uint32_t lowPowerSleepDuration = 900;     // 15 minutes
    uint32_t criticalSleepDuration = 1800;   // 30 minutes
    
    // Power monitoring
    uint32_t lastBatteryCheck = 0;
    uint32_t batteryCheckInterval = 30000;    // 30 seconds
    float currentBatteryVoltage = 0.0;
    uint8_t currentBatteryLevel = 0;
    
    // Power statistics
    uint32_t totalWakeups = 0;
    uint32_t lowBatteryEvents = 0;
    uint32_t criticalBatteryEvents = 0;
    float averageBatteryVoltage = 0.0;
    
    // Solar charging
    bool solarChargingEnabled = true;
    float solarPanelVoltage = 0.0;
    float solarCurrent = 0.0;
    bool isCharging = false;
    
    // Power saving modes
    enum PowerMode {
        NORMAL = 0,
        LOW_POWER = 1,
        CRITICAL_POWER = 2,
        SOLAR_CHARGING = 3
    };
    
    PowerMode currentPowerMode = NORMAL;
    
public:
    struct PowerStatus {
        float batteryVoltage;
        uint8_t batteryLevel;
        float solarPanelVoltage;
        bool isCharging;
        PowerMode powerMode;
        uint32_t estimatedRuntime;
        uint32_t timeToFullCharge;
        bool needsAttention;
    };
    
    PowerManager();
    
    bool initialize();
    void updatePowerStatus();
    PowerStatus getPowerStatus();
    
    // Sleep management
    void enterDeepSleep(uint32_t durationSeconds);
    void enterLightSleep(uint32_t durationMs);
    void configureWakeUpSources();
    void handleWakeUp();
    
    // Battery management
    float readBatteryVoltage();
    uint8_t calculateBatteryLevel(float voltage);
    bool isBatteryLow();
    bool isBatteryCritical();
    uint32_t estimateRuntime();
    uint32_t estimateTimeToFullCharge();
    
    // Solar charging
    float readSolarPanelVoltage();
    float readSolarCurrent();
    bool isSolarCharging();
    void enableSolarCharging(bool enable);
    
    // Power optimization
    void optimizePowerConsumption();
    void disablePeripherals();
    void enablePeripherals();
    void setPowerMode(PowerMode mode);
    PowerMode getPowerMode();
    
    // Wake-up sources
    void enableTimerWakeUp(uint32_t durationSeconds);
    void enableExternalWakeUp(gpio_num_t gpioPin, int level);
    void enableTouchWakeUp(uint8_t touchPin);
    void disableAllWakeUpSources();
    
    // Power statistics
    void resetStatistics();
    uint32_t getTotalWakeups();
    uint32_t getLowBatteryEvents();
    float getAverageBatteryVoltage();
    void logPowerEvent(const char* event);
    
    // Advanced power management
    void adaptivePowerManagement();
    void configurePowerSavingMode();
    void handlePowerFailure();
    void emergencyShutdown();
    
    // Energy harvesting
    bool initializeSolarCharging();
    void optimizeSolarCharging();
    float calculateSolarEfficiency();
    
private:
    // Internal methods
    void updateBatteryStatistics();
    void checkSolarChargingStatus();
    void adjustSleepDuration();
    void handleLowBattery();
    void handleCriticalBattery();
    
    // ADC configuration
    void configureADC();
    uint16_t readADC(adc1_channel_t channel);
    float convertADCToVoltage(uint16_t adcValue);
    
    // Wake-up handling
    esp_sleep_wakeup_cause_t getWakeUpCause();
    void handleTimerWakeUp();
    void handleExternalWakeUp();
    void handleTouchWakeUp();
    
    // Power calculations
    float calculatePowerConsumption();
    float calculateAvailableEnergy();
    uint32_t calculateOptimalSleepDuration();
};

#endif // POWER_MANAGER_H
