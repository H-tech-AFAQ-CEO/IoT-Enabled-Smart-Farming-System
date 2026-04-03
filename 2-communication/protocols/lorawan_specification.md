# LoRaWAN Communication Specification

## 📡 LoRaWAN Protocol Configuration

### Regional Parameters
- **Region**: EU868 (Europe) / US915 (North America) / AU915 (Australia)
- **Uplink Frequencies**: 868.1-868.5 MHz (EU) / 902-928 MHz (US)
- **Downlink Frequencies**: 869.525 MHz (EU) / 923.3 MHz (US)
- **Channel Plan**: Dynamic Channel Selection (DCS)

### Device Classes
```
Class A: Bidirectional communication (default)
Class B: Scheduled receive windows (optional)
Class C: Continuous receive (gateway only)
```

### Data Rates & Spreading Factors

| Data Rate | Spreading Factor | Bandwidth | Bit Rate |
|-----------|------------------|-----------|----------|
| DR0 | SF12 | 125 kHz | 250 bps |
| DR1 | SF11 | 125 kHz | 440 bps |
| DR2 | SF10 | 125 kHz | 980 bps |
| DR3 | SF9 | 125 kHz | 1.76 kbps |
| DR4 | SF8 | 125 kHz | 3.125 kbps |
| DR5 | SF7 | 125 kHz | 5.47 kbps |
| DR6 | SF7 | 250 kHz | 11 kbps |
| DR7 | FSK | 50 kHz | 50 kbps |

## 📦 Message Structure

### Uplink Message Format
```
[PHYPayload] = [MHDR] + [MACPayload] + [MIC]

MHDR (1 byte):
- Bits 7-5: Major version (0)
- Bits 4-2: MType (Join Request, Data Up, etc.)
- Bits 1-0: RFU

MACPayload:
- FHDR (Device Address + Frame Counter + FOpts)
- FPort (1 byte)
- FRMPayload (Encrypted sensor data)

MIC (4 bytes): Message Integrity Code
```

### Sensor Data Payload Structure
```json
{
  "deviceId": "AGRI-001",
  "timestamp": 1640995200,
  "sequence": 12345,
  "data": {
    "temperature": 23.5,
    "humidity": 65.2,
    "soilMoisture": 45.8,
    "soilNitrogen": 120.3,
    "soilPhosphorus": 85.7,
    "soilPotassium": 95.2,
    "soilPh": 6.8,
    "lightIntensity": 45000,
    "batteryVoltage": 3.85,
    "batteryLevel": 75,
    "errorCode": 0
  }
}
```

### Camera Image Payload
```json
{
  "deviceId": "AGRI-001",
  "timestamp": 1640995200,
  "sequence": 12346,
  "type": "camera",
  "data": {
    "imageFormat": "jpeg",
    "imageSize": 24576,
    "compression": 80,
    "resolution": "800x600",
    "detections": [
      {
        "type": "pest",
        "confidence": 0.92,
        "bbox": [100, 150, 200, 250]
      }
    ]
  }
}
```

## 🔐 Security & Encryption

### Application Layer Security
- **Encryption**: AES-128 (ECB mode for application payload)
- **Authentication**: Network Session Key (NwkSKey)
- **Integrity**: Message Integrity Code (MIC)

### Key Management
```
AppKey: 256-bit application key (OTAA)
NwkSKey: 128-bit network session key
AppSKey: 128-bit application session key
DevAddr: 32-bit device address
```

### Encryption Process
1. **Join Procedure**: Derive session keys from AppKey
2. **Payload Encryption**: AES-128 encryption of FRMPayload
3. **MIC Calculation**: CMAC calculation over entire message

## 📶 Adaptive Data Rate (ADR)

### ADR Algorithm
```python
def calculate_adr(rssi, snr, current_dr):
    # Calculate link budget
    link_margin = rssi + snr - sensitivity[current_dr]
    
    # Adjust data rate based on link margin
    if link_margin > 10:
        return min(current_dr + 1, max_dr)
    elif link_margin < 0:
        return max(current_dr - 1, min_dr)
    else:
        return current_dr
```

### ADR Parameters
- **Target SNR**: 5 dB
- **Margin Threshold**: 10 dB
- **Minimum DR**: DR0 (SF12)
- **Maximum DR**: DR5 (SF7)

## 🔄 MAC Commands

### Common MAC Commands
```
LinkCheckReq: Request link quality check
LinkADRAns: Response to ADR request
DevStatusAns: Device status response
DeviceTimeAns: Time synchronization
```

### Link Quality Check
```json
{
  "command": "LinkCheckAns",
  "margin": 15,
  "gatewayCount": 3,
  "rssi": -85,
  "snr": 8.5
}
```

## 📊 Performance Metrics

### Link Budget Calculation
```
Path Loss = TX Power + TX Antenna Gain + RX Antenna Gain - RX Sensitivity
Link Margin = Path Loss - Expected Path Loss
```

### Range Estimation
- **Urban**: 2-5 km (SF7-SF12)
- **Suburban**: 5-10 km (SF7-SF12)
- **Rural**: 10-15 km (SF7-SF12)
- **Line of Sight**: 20+ km (SF12)

### Battery Life Estimation
```
Daily Current = (TX Current * TX Time + RX Current * RX Time * 2) * Messages per day
Battery Life = Battery Capacity / Daily Current
```

## 🛠️ Configuration Examples

### The Things Network (TTN) Setup
```yaml
# device-profile.yaml
lorawan:
  region: EU868
  mac-version: "1.0.3"
  revision: "a"
  supports-otaa: true
  supports-class-b: false
  supports-class-c: false
  
  class-a:
    uplink-interval: 300s
    rx1-delay: 1s
    rx2-delay: 2s
    rx2-frequency: 869.525MHz
    
  adr:
    margin: 10
    min-dr: 0
    max-dr: 5
```

### ChirpStack Configuration
```json
{
  "deviceProfile": {
    "name": "Smart Agriculture Node",
    "region": "EU868",
    "macVersion": "1.0.3",
    "regParamsRevision": "a",
    "supportsClassB": false,
    "classA": {
      "rx1Delay": 1,
      "rx2Delay": 2,
      "rx2DataRate": 0,
      "rx2Frequency": 869525000
    },
    "adr": {
      "margin": 10,
      "ignoreAFCntDown": false,
      "minDR": 0,
      "maxDR": 5
    }
  }
}
```

## 📈 Troubleshooting Guide

### Common Issues
1. **Join Failures**
   - Check EUIs are correctly formatted
   - Verify AppKey matches network
   - Ensure device is in coverage area

2. **Uplink Failures**
   - Verify SF and bandwidth match gateway
   - Check transmit power limits
   - Monitor RSSI/SNR levels

3. **Downlink Issues**
   - Ensure Class A receive windows are open
   - Check gateway downlink capability
   - Verify timing synchronization

### Debug Commands
```bash
# Monitor LoRa traffic
sudo tcpdump -i lo0 -n -X port 1700

# Check gateway status
curl -s http://localhost:8080/api/v1/gateways | jq

# Device statistics
ttnctl device info agri-001
```

## 📋 Compliance & Certification

### Regulatory Requirements
- **Europe**: ETSI EN 300 220
- **USA**: FCC Part 15.247
- **Australia**: ACMA LIPD
- **Duty Cycle**: 1% (EU), 100% (US)

### Certification Testing
- **RF Performance**: Power, spurious emissions, frequency stability
- **Coexistence**: Interference resistance, channel occupancy
- **Safety**: SAR, electrical safety

---

*This specification ensures reliable, secure, and compliant LoRaWAN communication for agricultural IoT deployments.*
