# MQTT Communication Specification

## 🌐 MQTT Protocol Configuration

### Broker Configuration
```yaml
broker:
  host: mqtt.agriplatform.com
  port: 8883
  protocol: mqttv3.1.1
  transport: tls
  keepalive: 60
  clean_session: true
  
security:
  tls_version: tlsv1.2
  ca_cert: /etc/ssl/certs/ca-certificates.crt
  client_cert: /etc/ssl/certs/client.crt
  client_key: /etc/ssl/certs/client.key
  
auth:
  method: certificate
  username: ${MQTT_USERNAME}
  password: ${MQTT_PASSWORD}
```

### Quality of Service (QoS) Levels
```
QoS 0: At most once delivery (sensor data)
QoS 1: At least once delivery (commands)
QoS 2: Exactly once delivery (critical alerts)
```

## 📡 Topic Structure

### Topic Hierarchy
```
agri/{region}/{farm_id}/{device_type}/{device_id}/{message_type}
```

### Topic Definitions

#### Sensor Data Topics
```
agri/eu/farm001/sensor/agri001/data
agri/eu/farm001/sensor/agri002/data
agri/us/farm002/sensor/agri003/data
```

#### Camera Topics
```
agri/eu/farm001/camera/agri001/image
agri/eu/farm001/camera/agri001/detection
```

#### Control Topics
```
agri/eu/farm001/actuator/irrigation001/command
agri/eu/farm001/actuator/fertilizer001/command
```

#### Status Topics
```
agri/eu/farm001/sensor/agri001/status
agri/eu/farm001/sensor/agri001/health
```

#### Alert Topics
```
agri/eu/farm001/alert/pest_detected
agri/eu/farm001/alert/low_battery
agri/eu/farm001/alert/system_error
```

## 📦 Message Payloads

### Sensor Data Message
```json
{
  "messageId": "msg_123456789",
  "deviceId": "agri-001",
  "farmId": "farm-001",
  "timestamp": "2024-01-15T10:30:00Z",
  "location": {
    "latitude": 52.5200,
    "longitude": 13.4050,
    "altitude": 34.0
  },
  "data": {
    "temperature": {
      "value": 23.5,
      "unit": "celsius",
      "accuracy": 0.1
    },
    "humidity": {
      "value": 65.2,
      "unit": "percent",
      "accuracy": 2.0
    },
    "soilMoisture": {
      "value": 45.8,
      "unit": "percent",
      "depth": 10
    },
    "soilNutrients": {
      "nitrogen": {
        "value": 120.3,
        "unit": "mg/kg"
      },
      "phosphorus": {
        "value": 85.7,
        "unit": "mg/kg"
      },
      "potassium": {
        "value": 95.2,
        "unit": "mg/kg"
      }
    },
    "soilPh": {
      "value": 6.8,
      "unit": "ph",
      "accuracy": 0.1
    },
    "lightIntensity": {
      "value": 45000,
      "unit": "lux",
      "spectrum": "full"
    },
    "battery": {
      "voltage": 3.85,
      "level": 75,
      "charging": false
    }
  },
  "metadata": {
    "sequenceNumber": 12345,
    "dataRate": "SF7",
    "rssi": -85,
    "snr": 8.5,
    "gatewayCount": 3
  }
}
```

### Camera Image Message
```json
{
  "messageId": "msg_123456790",
  "deviceId": "agri-001",
  "farmId": "farm-001",
  "timestamp": "2024-01-15T10:35:00Z",
  "location": {
    "latitude": 52.5200,
    "longitude": 13.4050,
    "altitude": 34.0
  },
  "image": {
    "format": "jpeg",
    "size": 24576,
    "encoding": "base64",
    "compression": 80,
    "resolution": {
      "width": 800,
      "height": 600
    },
    "data": "/9j/4AAQSkZJRgABAQAAAQ..."
  },
  "analysis": {
    "detections": [
      {
        "type": "pest",
        "species": "aphid",
        "confidence": 0.92,
        "bbox": {
          "x": 100,
          "y": 150,
          "width": 100,
          "height": 100
        },
        "count": 15
      }
    ],
    "growthStage": {
      "stage": "vegetative",
      "confidence": 0.87,
      "daysSincePlanting": 45
    },
    "health": {
      "status": "healthy",
      "stress": 0.12,
      "diseaseRisk": 0.05
    }
  },
  "metadata": {
    "sequenceNumber": 12346,
    "exposure": "auto",
    "whiteBalance": "auto",
    "iso": 100
  }
}
```

### Device Status Message
```json
{
  "messageId": "msg_123456791",
  "deviceId": "agri-001",
  "farmId": "farm-001",
  "timestamp": "2024-01-15T10:40:00Z",
  "status": {
    "online": true,
    "lastSeen": "2024-01-15T10:35:00Z",
    "uptime": 86400,
    "batteryLevel": 75,
    "signalStrength": {
      "rssi": -85,
      "snr": 8.5,
      "dataRate": "SF7"
    },
    "errors": [],
    "warnings": [
      "Battery voltage below optimal range"
    ]
  },
  "configuration": {
    "firmwareVersion": "1.2.3",
    "hardwareVersion": "2.1",
    "reportingInterval": 300,
    "sleepMode": "deep",
    "gpsEnabled": false
  }
}
```

### Alert Message
```json
{
  "messageId": "msg_123456792",
  "alertId": "alert_001",
  "deviceId": "agri-001",
  "farmId": "farm-001",
  "timestamp": "2024-01-15T10:45:00Z",
  "severity": "high",
  "type": "pest_detected",
  "title": "Pest Outbreak Detected",
  "message": "High concentration of aphids detected in sector A1",
  "data": {
    "pestType": "aphid",
    "count": 50,
    "threshold": 10,
    "location": {
      "sector": "A1",
      "coordinates": [52.5200, 13.4050]
    },
    "confidence": 0.92
  },
  "actions": [
    {
      "type": "inspect",
      "priority": "immediate",
      "description": "Visual inspection required"
    },
    {
      "type": "treatment",
      "priority": "high",
      "description": "Consider organic pesticide application"
    }
  ],
  "metadata": {
    "source": "ai_model",
    "modelVersion": "2.1.0",
    "confidence": 0.92
  }
}
```

## 🔐 Security & Authentication

### TLS Configuration
```yaml
tls:
  version: 1.2
  ciphers:
    - TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384
    - TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256
    - TLS_ECDHE_RSA_WITH_AES_256_CBC_SHA384
    - TLS_ECDHE_RSA_WITH_AES_128_CBC_SHA256
  
  certificates:
    ca: /etc/mqtt/ca.crt
    cert: /etc/mqtt/client.crt
    key: /etc/mqtt/client.key
    
  verification:
    verify_peer: true
    verify_hostname: true
    verify_date: true
```

### Access Control
```yaml
acl:
  - user: "sensor_*"
    topics:
      - "agri/+/+/sensor/+/data"
      - "agri/+/+/sensor/+/status"
    permissions: "write"
    
  - user: "camera_*"
    topics:
      - "agri/+/+/camera/+/image"
      - "agri/+/+/camera/+/detection"
    permissions: "write"
    
  - user: "backend"
    topics:
      - "agri/#"
    permissions: "read"
    
  - user: "mobile_app"
    topics:
      - "agri/+/+/+/+/data"
      - "agri/+/+/+/+/status"
      - "agri/+/+/alert/#"
    permissions: "read"
```

## 📊 Message Queuing & Retention

### Broker Configuration
```yaml
queue:
  max_length: 1000
  max_qos: 2
  max_payload_size: 268435456  # 256MB
  
retention:
  sensor_data: 7d
  camera_images: 30d
  alerts: 90d
  status: 30d
```

### Message Persistence
```yaml
persistence:
  enabled: true
  location: /var/lib/mosquitto/
  client_expiration: 1h
  message_expiration: 24h
```

## 🔄 Message Processing Pipeline

### Ingestion Pipeline
```
LoRa Gateway → TTN → MQTT Bridge → Message Router → Data Processor
```

### Message Router Logic
```python
def route_message(topic, payload):
    if topic.endswith("/data"):
        process_sensor_data(payload)
    elif topic.endswith("/image"):
        process_camera_image(payload)
    elif topic.endswith("/status"):
        process_device_status(payload)
    elif topic.startswith("/alert"):
        process_alert(payload)
    else:
        log_unknown_message(topic, payload)
```

### Data Validation
```python
def validate_sensor_data(payload):
    required_fields = ["deviceId", "timestamp", "data"]
    
    for field in required_fields:
        if field not in payload:
            raise ValidationError(f"Missing required field: {field}")
    
    # Validate sensor ranges
    if payload["data"]["temperature"] < -40 or payload["data"]["temperature"] > 80:
        raise ValidationError("Temperature out of range")
    
    return True
```

## 📈 Performance Monitoring

### Metrics Collection
```yaml
metrics:
  message_rate:
    sensor_data: 1/min
    camera_images: 1/hour
    alerts: as_needed
    
  latency:
    target: <100ms
    warning: >500ms
    critical: >2000ms
    
  throughput:
    target: 1000 msg/sec
    peak: 5000 msg/sec
```

### Health Checks
```python
def mqtt_health_check():
    try:
        client.publish("health/check", "ping", qos=1)
        return True
    except Exception as e:
        logger.error(f"MQTT health check failed: {e}")
        return False
```

## 🛠️ Client Implementation Examples

### Python Client
```python
import paho.mqtt.client as mqtt
import json
import ssl

class AgriMQTTClient:
    def __init__(self, config):
        self.client = mqtt.Client()
        self.config = config
        self.setup_client()
    
    def setup_client(self):
        # TLS setup
        context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
        context.load_verify_locations(self.config['ca_cert'])
        context.load_cert_chain(self.config['client_cert'], self.config['client_key'])
        
        self.client.tls_set_context(context)
        
        # Authentication
        self.client.username_pw_set(
            self.config['username'], 
            self.config['password']
        )
        
        # Callbacks
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
    
    def publish_sensor_data(self, device_id, data):
        topic = f"agri/eu/farm001/sensor/{device_id}/data"
        payload = json.dumps(data)
        self.client.publish(topic, payload, qos=0)
    
    def subscribe_alerts(self, farm_id):
        topic = f"agri/eu/{farm_id}/alert/#"
        self.client.subscribe(topic, qos=2)
```

### JavaScript Client
```javascript
const mqtt = require('mqtt');

class AgriMQTTClient {
    constructor(config) {
        this.config = config;
        this.client = null;
    }
    
    async connect() {
        const options = {
            host: this.config.host,
            port: this.config.port,
            protocol: 'mqtts',
            key: fs.readFileSync(this.config.clientKey),
            cert: fs.readFileSync(this.config.clientCert),
            ca: fs.readFileSync(this.config.caCert),
            rejectUnauthorized: true
        };
        
        this.client = mqtt.connect(options);
        
        return new Promise((resolve, reject) => {
            this.client.on('connect', () => resolve());
            this.client.on('error', reject);
        });
    }
    
    publishSensorData(deviceId, data) {
        const topic = `agri/eu/farm001/sensor/${deviceId}/data`;
        const payload = JSON.stringify(data);
        this.client.publish(topic, payload, { qos: 0 });
    }
}
```

## 📋 Troubleshooting Guide

### Common Issues
1. **Connection Failures**
   - Check TLS certificates
   - Verify broker connectivity
   - Validate credentials

2. **Message Loss**
   - Check QoS settings
   - Verify network stability
   - Monitor broker capacity

3. **Performance Issues**
   - Monitor message rates
   - Check broker resources
   - Optimize payload size

### Debug Commands
```bash
# Monitor MQTT traffic
mosquitto_sub -h mqtt.agriplatform.com -p 8883 -t "agri/#" -v --cafile ca.crt --cert client.crt --key client.key

# Test connection
mosquitto_pub -h mqtt.agriplatform.com -p 8883 -t "test/topic" -m "test message" --cafile ca.crt --cert client.crt --key client.key

# Broker statistics
mosquitto_ctrl stats broker
```

---

*This MQTT specification ensures secure, reliable, and scalable communication for the Smart Agriculture IoT platform.*
