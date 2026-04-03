#ifndef LORAWAN_H
#define LORAWAN_H

#include <Arduino.h>
#include <LoRa.h>
#include <ArduinoJson.h>

class LoRaWANManager {
private:
    // LoRa configuration
    long frequency;
    int spreadingFactor;
    long signalBandwidth;
    int codingRate4;
    int preambleLength;
    byte syncWord;
    int txPower;
    
    // Device configuration
    char deviceEUI[17];
    char appEUI[17];
    char appKey[33];
    char devAddr[9];
    char nwkSKey[33];
    char appSKey[33];
    
    // Session management
    uint32_t devNonce = 0;
    uint32_t uplinkCounter = 0;
    uint32_t downlinkCounter = 0;
    bool joined = false;
    
    // Message buffers
    static const int MAX_PAYLOAD_SIZE = 51;
    uint8_t txBuffer[MAX_PAYLOAD_SIZE];
    uint8_t rxBuffer[MAX_PAYLOAD_SIZE];
    
    // Timing
    unsigned long lastTxTime = 0;
    unsigned long rxWindow1Start = 0;
    unsigned long rxWindow2Start = 0;
    
public:
    enum MessageType {
        JOIN_REQUEST = 0x00,
        JOIN_ACCEPT = 0x01,
        UNCONFIRMED_DATA_UP = 0x02,
        UNCONFIRMED_DATA_DOWN = 0x03,
        CONFIRMED_DATA_UP = 0x04,
        CONFIRMED_DATA_DOWN = 0x05
    };
    
    enum DataRate {
        DR0 = 0,  // SF12, 125 kHz
        DR1 = 1,  // SF11, 125 kHz
        DR2 = 2,  // SF10, 125 kHz
        DR3 = 3,  // SF9, 125 kHz
        DR4 = 4,  // SF8, 125 kHz
        DR5 = 5,  // SF7, 125 kHz
        DR6 = 6,  // SF7, 250 kHz
        DR7 = 7   // FSK, 50 kbps
    };
    
    LoRaWANManager(long freq = 868E6);
    
    bool initialize();
    bool joinOTAA();
    bool joinABP();
    bool sendData(const uint8_t* data, size_t length, bool confirmed = false);
    bool receiveData(uint8_t* data, size_t& length, int timeout = 3000);
    
    // Configuration methods
    void setCredentials(const char* devEUI, const char* appEUI, const char* appKey);
    void setABPCredentials(const char* devAddr, const char* nwkSKey, const char* appSKey);
    void setDataRate(DataRate dr);
    void setTxPower(int power);
    void setFrequency(long freq);
    
    // Utility methods
    bool isJoined();
    uint32_t getUplinkCounter();
    uint32_t getDownlinkCounter();
    int getRSSI();
    float getSNR();
    
    // Message formatting
    size_t formatSensorData(const char* deviceId, float temperature, float humidity, 
                           float soilMoisture, float soilPh, float lightIntensity,
                           uint8_t batteryLevel, uint8_t* buffer);
    
    size_t formatCameraData(const char* deviceId, const uint8_t* imageData, 
                           size_t imageSize, uint8_t* buffer);
    
    size_t formatStatusData(const char* deviceId, uint16_t errorCode, 
                           float batteryVoltage, uint8_t* buffer);
    
    // Encryption methods
    void encryptPayload(uint8_t* data, size_t length, const uint8_t* key);
    void decryptPayload(uint8_t* data, size_t length, const uint8_t* key);
    
    // MAC commands
    void processMACCommands(const uint8_t* macPayload, size_t length);
    void handleLinkCheckAns(uint8_t margin, uint8_t gwCnt);
    void handleLinkADRAns(uint8_t powerAck, uint8_t dataRateAck, uint8_t channelMaskAck);
    void handleDevStatusAns(uint8_t battery, uint8_t margin);
    
private:
    // LoRaWAN protocol methods
    void generateJoinRequest();
    bool processJoinAccept();
    void calculateMIC(uint8_t* data, size_t length, const uint8_t* key, uint8_t* mic);
    void encryptJoinRequest();
    void decryptJoinAccept();
    
    // Timing windows
    void openRxWindow1();
    void openRxWindow2();
    void closeRxWindows();
    
    // Utility functions
    void reverseBytes(uint8_t* data, size_t length);
    uint32_t getCurrentTime();
    void delayMicroseconds(unsigned int us);
};

#endif // LORAWAN_H
