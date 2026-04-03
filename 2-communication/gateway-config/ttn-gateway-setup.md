# The Things Network (TTN) Gateway Setup

## 🌐 TTN Gateway Configuration

### Gateway Registration
```bash
# Register new gateway
ttnctl gateways create agri-gateway-001 \
  --id eu868 \
  --frequency-plan EU_863_870 \
  --gps-enabled true \
  --location "52.5200,13.4050" \
  --altitude 34 \
  --antenna-gain 3
```

### Gateway Configuration File
```yaml
# gateway-config.yml
gateway:
  id: agri-gateway-001
  description: "Smart Agriculture Gateway - Berlin"
  location:
    latitude: 52.5200
    longitude: 13.4050
    altitude: 34
  frequency_plan: EU_863_870
  antennas:
    - type: "868MHz 3dBi"
      gain: 3
      placement: "rooftop"
  
forwarding:
  enabled: true
  servers:
    - host: "eu1.cloud.thethings.network"
      port: 1883
      tls: true
      client_cert: "/etc/ttn/gateway.crt"
      client_key: "/etc/ttn/gateway.key"
      ca_cert: "/etc/ttn/ca.crt"

channels:
  multi_sf:
    frequencies:
      - 868100000
      - 868300000
      - 868500000
    data_rates:
      - SF12BW125
      - SF11BW125
      - SF10BW125
      - SF9BW125
      - SF8BW125
      - SF7BW125
      - SF7BW250
  
  lora_std:
    frequency: 869525000
    data_rate: SF9BW125
    rx2_frequency: 869525000
    rx2_data_rate: SF9BW125

gps:
  enabled: true
  time_source: "gps"
  fix_required: false

beacon:
  enabled: false
  frequency: 869525000
  data_rate: SF9BW125
  period: 1280000
```

## 📡 Hardware Gateway Setup

### Raspberry Pi Gateway
```bash
# Install TTN gateway software
curl -L https://github.com/TheThingsNetwork/gateway-os/releases/latest/download/install.sh | sudo bash

# Configure gateway
sudo ttn-gateway-config

# Start gateway service
sudo systemctl start ttn-gateway
sudo systemctl enable ttn-gateway
```

### SX1301 Concentrator Configuration
```json
{
  "sx1301_conf": {
    "lorawan_public": true,
    "clksrc": 1,
    "antenna_gain": 3,
    "full_duplex": false,
    "clksrc": 1,
    "radio_0": {
      "enable": true,
      "type": "SX1257",
      "freq": 868000000,
      "rssi_offset": -166.0,
      "tx_enable": true,
      "tx_freq_min": 863000000,
      "tx_freq_max": 870000000
    },
    "radio_1": {
      "enable": true,
      "type": "SX1257",
      "freq": 868500000,
      "rssi_offset": -166.0,
      "tx_enable": false
    },
    "chan_multiSF_0": {
      "enable": true,
      "radio": 0,
      "if": 400000,
      "freq": 868100000,
      "bandwidth": 125000,
      "spreading_factor": [7, 8, 9, 10, 11, 12]
    },
    "chan_multiSF_1": {
      "enable": true,
      "radio": 1,
      "if": -200000,
      "freq": 868300000,
      "bandwidth": 125000,
      "spreading_factor": [7, 8, 9, 10, 11, 12]
    },
    "chan_multiSF_2": {
      "enable": true,
      "radio": 0,
      "if": 800000,
      "freq": 868500000,
      "bandwidth": 125000,
      "spreading_factor": [7, 8, 9, 10, 11, 12]
    },
    "chan_multiSF_3": {
      "enable": true,
      "radio": 1,
      "if": 200000,
      "freq": 868700000,
      "bandwidth": 125000,
      "spreading_factor": [7, 8, 9, 10, 11, 12]
    },
    "chan_multiSF_4": {
      "enable": true,
      "radio": 0,
      "if": 1200000,
      "freq": 868900000,
      "bandwidth": 125000,
      "spreading_factor": [7, 8, 9, 10, 11, 12]
    },
    "chan_multiSF_5": {
      "enable": true,
      "radio": 1,
      "if": 600000,
      "freq": 869100000,
      "bandwidth": 125000,
      "spreading_factor": [7, 8, 9, 10, 11, 12]
    },
    "chan_multiSF_6": {
      "enable": true,
      "radio": 0,
      "if": 1600000,
      "freq": 869300000,
      "bandwidth": 125000,
      "spreading_factor": [7, 8, 9, 10, 11, 12]
    },
    "chan_multiSF_7": {
      "enable": true,
      "radio": 1,
      "if": 1000000,
      "freq": 869500000,
      "bandwidth": 125000,
      "spreading_factor": [7, 8, 9, 10, 11, 12]
    },
    "chan_Lora_std": {
      "enable": true,
      "radio": 0,
      "if": 2000000,
      "freq": 869525000,
      "bandwidth": 125000,
      "spreading_factor": 9
    },
    "chan_FSK": {
      "enable": true,
      "radio": 1,
      "if": 1400000,
      "freq": 868800000,
      "bandwidth": 125000,
      "datarate": 50000
    }
  }
}
```

## 🔗 MQTT Bridge Configuration

### TTN MQTT Bridge
```yaml
# mqtt-bridge.yml
bridge:
  name: "ttn-mqtt-bridge"
  description: "TTN to MQTT Bridge for Smart Agriculture"
  
  upstream:
    host: "eu1.cloud.thethings.network"
    port: 8883
    client_id: "ttn-bridge"
    username: "agri-platform@app"
    password: "${TTN_API_KEY}"
    tls:
      enabled: true
      ca_cert: "/etc/ttn/ca.crt"
  
  downstream:
    host: "mqtt.agriplatform.com"
    port: 8883
    client_id: "ttn-bridge"
    username: "ttn-bridge"
    password: "${MQTT_PASSWORD}"
    tls:
      enabled: true
      ca_cert: "/etc/mqtt/ca.crt"
      client_cert: "/etc/mqtt/bridge.crt"
      client_key: "/etc/mqtt/bridge.key"

mappings:
  - upstream: "v3/agri-platform/devices/+/up"
    downstream: "agri/eu/+/sensor/+/data"
    transform: "sensor_data_transform"
    
  - upstream: "v3/agri-platform/devices/+/down/push"
    downstream: "agri/eu/+/sensor/+/command"
    transform: "command_transform"
    
  - upstream: "v3/agri-platform/devices/+/events/join"
    downstream: "agri/eu/+/sensor/+/join"
    transform: "join_transform"

transforms:
  sensor_data_transform: |
    function transform(upstream_payload) {
      const payload = JSON.parse(upstream_payload);
      const device_id = payload.end_device_ids.device_id;
      const farm_id = device_id.split('-')[0];
      
      return {
        deviceId: device_id,
        farmId: farm_id,
        timestamp: payload.received_at,
        data: payload.uplink_message.decoded_payload,
        metadata: {
          rssi: payload.uplink_message.rx_metadata[0].rssi,
          snr: payload.uplink_message.rx_metadata[0].snr,
          dataRate: payload.uplink_message.settings.data_rate,
          gatewayCount: payload.uplink_message.rx_metadata.length
        }
      };
    }
```

## 📊 Gateway Monitoring

### Monitoring Configuration
```yaml
# monitoring.yml
monitoring:
  prometheus:
    enabled: true
    port: 9090
    metrics:
      - gateway_uptime
      - packets_received
      - packets_sent
      - rssi_avg
      - snr_avg
      - channel_utilization
  
  grafana:
    enabled: true
    dashboard: "ttn-gateway-dashboard"
    alerts:
      - gateway_offline
      - high_packet_loss
      - low_rssi
  
  health_checks:
    - name: "gateway_connectivity"
      interval: 30s
      timeout: 5s
      endpoint: "/health"
    
    - name: "mqtt_bridge"
      interval: 60s
      timeout: 10s
      endpoint: "/mqtt/health"
```

### Prometheus Metrics
```yaml
# prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'ttn-gateway'
    static_configs:
      - targets: ['localhost:9090']
    metrics_path: '/metrics'
    scrape_interval: 10s
    
  - job_name: 'mqtt-bridge'
    static_configs:
      - targets: ['localhost:9091']
    metrics_path: '/metrics'
    scrape_interval: 10s
```

## 🔧 Troubleshooting

### Common Issues
1. **Gateway Not Connecting**
   ```bash
   # Check gateway status
   sudo systemctl status ttn-gateway
   
   # Check logs
   sudo journalctl -u ttn-gateway -f
   
   # Verify configuration
   sudo ttn-gateway-config --check
   ```

2. **No Packets Received**
   ```bash
   # Check concentrator status
   sudo ttn-gateway-util --status
   
   # Test antenna
   sudo ttn-gateway-util --test-antenna
   
   # Check frequency plan
   sudo ttn-gateway-util --freq-plan
   ```

3. **MQTT Bridge Issues**
   ```bash
   # Check bridge status
   sudo systemctl status ttn-mqtt-bridge
   
   # Test MQTT connection
   mosquitto_pub -h localhost -t "test" -m "test"
   
   # Check logs
   sudo journalctl -u ttn-mqtt-bridge -f
   ```

### Performance Optimization
```bash
# Optimize gateway settings
sudo ttn-gateway-config --optimize

# Update firmware
sudo ttn-gateway-update

# Calibrate GPS
sudo ttn-gateway-util --gps-calibrate
```

## 📋 Maintenance Schedule

### Daily Checks
- Gateway uptime status
- Packet loss statistics
- RSSI/SNR averages
- MQTT bridge connectivity

### Weekly Tasks
- Log rotation and cleanup
- Performance metrics review
- Firmware update check
- Backup configuration

### Monthly Tasks
- Hardware inspection
- Antenna performance test
- GPS calibration
- Security audit

### Quarterly Tasks
- Firmware updates
- Configuration review
- Performance optimization
- Capacity planning

---

*This setup ensures reliable LoRaWAN connectivity for the Smart Agriculture IoT platform with comprehensive monitoring and maintenance procedures.*
