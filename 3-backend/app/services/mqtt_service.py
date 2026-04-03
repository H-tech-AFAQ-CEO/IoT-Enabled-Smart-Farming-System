import asyncio
import json
import structlog
from typing import Dict, Any, Optional
from datetime import datetime
import paho.mqtt.client as mqtt
from ssl import create_default_context, Purpose
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import get_db_session
from app.models.models import Device, SensorData, CameraImage, Farm, User
from app.services.device_service import DeviceService
from app.services.influxdb_service import InfluxDBService
from app.services.ai_service import AIService
from app.services.notification_service import NotificationService
from app.services.websocket_manager import WebSocketManager
from app.core.exceptions import ValidationError

logger = structlog.get_logger()


class MQTTService:
    """MQTT service for handling IoT device communication"""
    
    def __init__(self):
        self.client: Optional[mqtt.Client] = None
        self.connected = False
        self.message_count = 0
        self.device_service = None
        self.influx_service = None
        self.ai_service = None
        self.notification_service = None
        self.websocket_manager = None
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5
        
    async def start(self):
        """Start MQTT service"""
        logger.info("Starting MQTT service")
        
        # Initialize services
        self.device_service = DeviceService()
        self.influx_service = InfluxDBService()
        self.ai_service = AIService()
        self.notification_service = NotificationService()
        self.websocket_manager = WebSocketManager()
        
        # Setup MQTT client
        await self._setup_client()
        
        # Connect to broker
        await self._connect()
        
        logger.info("MQTT service started successfully")
    
    async def stop(self):
        """Stop MQTT service"""
        logger.info("Stopping MQTT service")
        
        if self.client and self.connected:
            self.client.disconnect()
            self.client.loop_stop()
        
        self.connected = False
        logger.info("MQTT service stopped")
    
    async def _setup_client(self):
        """Setup MQTT client"""
        self.client = mqtt.Client(
            client_id="agri-platform-backend",
            clean_session=True,
            protocol=mqtt.MQTTv311
        )
        
        # Setup callbacks
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        self.client.on_publish = self._on_publish
        self.client.on_subscribe = self._on_subscribe
        
        # Setup TLS if enabled
        if settings.MQTT_TLS:
            context = create_default_context(Purpose.SERVER_AUTH)
            
            if settings.MQTT_CA_CERT:
                context.load_verify_locations(settings.MQTT_CA_CERT)
            
            if settings.MQTT_CLIENT_CERT and settings.MQTT_CLIENT_KEY:
                context.load_cert_chain(
                    settings.MQTT_CLIENT_CERT,
                    settings.MQTT_CLIENT_KEY
                )
            
            self.client.tls_set_context(context)
        
        # Set authentication
        if settings.MQTT_USERNAME and settings.MQTT_PASSWORD:
            self.client.username_pw_set(
                settings.MQTT_USERNAME,
                settings.MQTT_PASSWORD
            )
        
        # Set last will
        self.client.will_set(
            "agri/system/status",
            payload=json.dumps({
                "service": "backend",
                "status": "offline",
                "timestamp": datetime.utcnow().isoformat()
            }),
            qos=1,
            retain=True
        )
    
    async def _connect(self):
        """Connect to MQTT broker"""
        try:
            self.client.connect(
                settings.MQTT_BROKER_HOST,
                settings.MQTT_BROKER_PORT,
                60
            )
            
            self.client.loop_start()
            
            # Wait for connection
            for _ in range(10):
                if self.connected:
                    break
                await asyncio.sleep(0.5)
            
            if not self.connected:
                raise ConnectionError("Failed to connect to MQTT broker")
            
        except Exception as e:
            logger.error("MQTT connection failed", error=str(e))
            raise
    
    def _on_connect(self, client, userdata, flags, rc):
        """MQTT connect callback"""
        if rc == 0:
            self.connected = True
            self.reconnect_attempts = 0
            logger.info("Connected to MQTT broker")
            
            # Subscribe to topics
            self._subscribe_to_topics()
            
            # Publish online status
            client.publish(
                "agri/system/status",
                payload=json.dumps({
                    "service": "backend",
                    "status": "online",
                    "timestamp": datetime.utcnow().isoformat()
                }),
                qos=1,
                retain=True
            )
        else:
            logger.error("MQTT connection failed", return_code=rc)
            self.connected = False
    
    def _on_disconnect(self, client, userdata, rc):
        """MQTT disconnect callback"""
        self.connected = False
        logger.warning("Disconnected from MQTT broker", return_code=rc)
        
        # Attempt to reconnect
        if rc != 0 and self.reconnect_attempts < self.max_reconnect_attempts:
            self.reconnect_attempts += 1
            logger.info(f"Attempting to reconnect ({self.reconnect_attempts}/{self.max_reconnect_attempts})")
            asyncio.create_task(self._reconnect())
    
    async def _reconnect(self):
        """Reconnect to MQTT broker"""
        await asyncio.sleep(5)  # Wait before reconnecting
        try:
            await self._connect()
        except Exception as e:
            logger.error("Reconnection failed", error=str(e))
    
    def _subscribe_to_topics(self):
        """Subscribe to MQTT topics"""
        topics = [
            ("agri/+/+/sensor/+/data", 0),
            ("agri/+/+/camera/+/image", 1),
            ("agri/+/+/sensor/+/status", 1),
            ("agri/+/+/alert/+", 2),
            ("agri/system/health", 1),
        ]
        
        for topic, qos in topics:
            self.client.subscribe(topic, qos)
            logger.info("Subscribed to topic", topic=topic, qos=qos)
    
    def _on_message(self, client, userdata, msg):
        """MQTT message callback"""
        try:
            self.message_count += 1
            
            # Parse topic
            topic_parts = msg.topic.split('/')
            if len(topic_parts) < 6:
                logger.warning("Invalid topic format", topic=msg.topic)
                return
            
            region = topic_parts[1]
            farm_id = topic_parts[2]
            device_type = topic_parts[3]
            device_id = topic_parts[4]
            message_type = topic_parts[5]
            
            # Parse payload
            try:
                payload = json.loads(msg.payload.decode())
            except json.JSONDecodeError as e:
                logger.error("Failed to parse JSON payload", error=str(e), topic=msg.topic)
                return
            
            # Route message based on type
            asyncio.create_task(
                self._process_message(
                    region, farm_id, device_type, device_id, message_type, payload
                )
            )
            
        except Exception as e:
            logger.error("Error processing MQTT message", error=str(e), topic=msg.topic)
    
    async def _process_message(self, region: str, farm_id: str, device_type: str, 
                             device_id: str, message_type: str, payload: Dict[str, Any]):
        """Process incoming MQTT message"""
        try:
            if message_type == "data":
                await self._process_sensor_data(farm_id, device_id, payload)
            elif message_type == "image":
                await self._process_camera_image(farm_id, device_id, payload)
            elif message_type == "status":
                await self._process_device_status(farm_id, device_id, payload)
            elif message_type == "alert":
                await self._process_alert(farm_id, device_id, payload)
            else:
                logger.warning("Unknown message type", message_type=message_type)
                
        except Exception as e:
            logger.error("Error processing message", error=str(e), device_id=device_id)
    
    async def _process_sensor_data(self, farm_id: str, device_id: str, payload: Dict[str, Any]):
        """Process sensor data message"""
        try:
            # Validate device exists
            device = await self.device_service.get_device_by_id(device_id)
            if not device:
                logger.warning("Unknown device", device_id=device_id)
                return
            
            # Update device status
            await self.device_service.update_device_status(device, payload)
            
            # Store sensor data in InfluxDB
            await self.influx_service.store_sensor_data(device_id, payload)
            
            # Store in PostgreSQL for queries
            async with get_db_session() as db:
                sensor_data = SensorData(
                    device_id=device_id,
                    timestamp=datetime.fromisoformat(payload["timestamp"].replace("Z", "+00:00")),
                    sequence_number=payload.get("metadata", {}).get("sequenceNumber"),
                    temperature=payload.get("data", {}).get("temperature"),
                    humidity=payload.get("data", {}).get("humidity"),
                    soil_moisture=payload.get("data", {}).get("soilMoisture"),
                    soil_nitrogen=payload.get("data", {}).get("soilNutrients", {}).get("nitrogen"),
                    soil_phosphorus=payload.get("data", {}).get("soilNutrients", {}).get("phosphorus"),
                    soil_potassium=payload.get("data", {}).get("soilNutrients", {}).get("potassium"),
                    soil_ph=payload.get("data", {}).get("soilPh"),
                    light_intensity=payload.get("data", {}).get("lightIntensity"),
                    battery_voltage=payload.get("data", {}).get("battery", {}).get("voltage"),
                    battery_level=payload.get("data", {}).get("battery", {}).get("level"),
                    rssi=payload.get("metadata", {}).get("rssi"),
                    snr=payload.get("metadata", {}).get("snr"),
                    data_rate=payload.get("metadata", {}).get("dataRate"),
                    gateway_count=payload.get("metadata", {}).get("gatewayCount"),
                    raw_payload=payload
                )
                db.add(sensor_data)
                await db.commit()
            
            # Check for alerts
            await self._check_sensor_alerts(device_id, payload)
            
            # Send WebSocket update
            await self.websocket_manager.broadcast_to_farm(
                farm_id,
                {
                    "type": "sensor_data",
                    "device_id": device_id,
                    "data": payload
                }
            )
            
            logger.debug("Sensor data processed", device_id=device_id)
            
        except Exception as e:
            logger.error("Error processing sensor data", error=str(e), device_id=device_id)
    
    async def _process_camera_image(self, farm_id: str, device_id: str, payload: Dict[str, Any]):
        """Process camera image message"""
        try:
            # Validate device exists
            device = await self.device_service.get_device_by_id(device_id)
            if not device:
                logger.warning("Unknown device", device_id=device_id)
                return
            
            # Store image
            async with get_db_session() as db:
                camera_image = CameraImage(
                    device_id=device_id,
                    timestamp=datetime.fromisoformat(payload["timestamp"].replace("Z", "+00:00")),
                    image_format=payload.get("image", {}).get("format"),
                    image_size=payload.get("image", {}).get("size"),
                    resolution_width=payload.get("image", {}).get("resolution", {}).get("width"),
                    resolution_height=payload.get("image", {}).get("resolution", {}).get("height"),
                    analysis_results=payload.get("analysis"),
                    detections=payload.get("analysis", {}).get("detections"),
                    growth_stage=payload.get("analysis", {}).get("growthStage"),
                    health_score=payload.get("analysis", {}).get("health", {}).get("status"),
                    confidence_score=payload.get("analysis", {}).get("health", {}).get("stress"),
                    processed=True,
                    processed_at=datetime.utcnow()
                )
                db.add(camera_image)
                await db.commit()
                
                # Trigger AI analysis if not already processed
                if not payload.get("analysis"):
                    await self.ai_service.analyze_image(camera_image.id, device_id)
            
            # Check for alerts
            await self._check_image_alerts(device_id, payload)
            
            # Send WebSocket update
            await self.websocket_manager.broadcast_to_farm(
                farm_id,
                {
                    "type": "camera_image",
                    "device_id": device_id,
                    "data": payload
                }
            )
            
            logger.debug("Camera image processed", device_id=device_id)
            
        except Exception as e:
            logger.error("Error processing camera image", error=str(e), device_id=device_id)
    
    async def _process_device_status(self, farm_id: str, device_id: str, payload: Dict[str, Any]):
        """Process device status message"""
        try:
            # Update device status
            device = await self.device_service.get_device_by_id(device_id)
            if device:
                await self.device_service.update_device_status(device, payload)
            
            # Send WebSocket update
            await self.websocket_manager.broadcast_to_farm(
                farm_id,
                {
                    "type": "device_status",
                    "device_id": device_id,
                    "data": payload
                }
            )
            
            logger.debug("Device status processed", device_id=device_id)
            
        except Exception as e:
            logger.error("Error processing device status", error=str(e), device_id=device_id)
    
    async def _process_alert(self, farm_id: str, device_id: str, payload: Dict[str, Any]):
        """Process alert message"""
        try:
            # Store alert in database
            # TODO: Implement alert storage
            
            # Send notifications
            await self.notification_service.send_alert_notification(farm_id, payload)
            
            # Send WebSocket update
            await self.websocket_manager.broadcast_to_farm(
                farm_id,
                {
                    "type": "alert",
                    "device_id": device_id,
                    "data": payload
                }
            )
            
            logger.info("Alert processed", device_id=device_id, alert_type=payload.get("type"))
            
        except Exception as e:
            logger.error("Error processing alert", error=str(e), device_id=device_id)
    
    async def _check_sensor_alerts(self, device_id: str, payload: Dict[str, Any]):
        """Check sensor data for alerts"""
        try:
            alerts = []
            data = payload.get("data", {})
            
            # Check battery level
            battery_level = data.get("battery", {}).get("level", 100)
            if battery_level < 20:
                alerts.append({
                    "type": "low_battery",
                    "severity": "high" if battery_level < 10 else "medium",
                    "message": f"Device battery level is {battery_level}%"
                })
            
            # Check soil moisture
            soil_moisture = data.get("soilMoisture")
            if soil_moisture is not None and soil_moisture < 20:
                alerts.append({
                    "type": "irrigation_needed",
                    "severity": "medium",
                    "message": f"Soil moisture is low at {soil_moisture}%"
                })
            
            # Check temperature
            temperature = data.get("temperature")
            if temperature is not None:
                if temperature > 40:
                    alerts.append({
                        "type": "high_temperature",
                        "severity": "high",
                        "message": f"High temperature detected: {temperature}°C"
                    })
                elif temperature < 0:
                    alerts.append({
                        "type": "low_temperature",
                        "severity": "medium",
                        "message": f"Low temperature detected: {temperature}°C"
                    })
            
            # Send alerts
            for alert in alerts:
                await self.notification_service.send_alert_notification(
                    payload.get("farmId", "unknown"),
                    alert
                )
                
        except Exception as e:
            logger.error("Error checking sensor alerts", error=str(e), device_id=device_id)
    
    async def _check_image_alerts(self, device_id: str, payload: Dict[str, Any]):
        """Check camera image for alerts"""
        try:
            analysis = payload.get("analysis", {})
            detections = analysis.get("detections", [])
            
            # Check for pests
            pest_detections = [d for d in detections if d.get("type") == "pest"]
            if pest_detections:
                total_pests = sum(d.get("count", 0) for d in pest_detections)
                if total_pests > 10:  # Threshold
                    await self.notification_service.send_alert_notification(
                        payload.get("farmId", "unknown"),
                        {
                            "type": "pest_detected",
                            "severity": "high",
                            "message": f"Pest outbreak detected: {total_pests} pests found"
                        }
                    )
            
            # Check health score
            health_score = analysis.get("health", {}).get("stress", 0)
            if health_score > 0.7:
                await self.notification_service.send_alert_notification(
                    payload.get("farmId", "unknown"),
                    {
                        "type": "plant_stress",
                        "severity": "medium",
                        "message": f"High plant stress detected: {health_score:.2f}"
                    }
                )
                
        except Exception as e:
            logger.error("Error checking image alerts", error=str(e), device_id=device_id)
    
    def _on_publish(self, client, userdata, mid):
        """MQTT publish callback"""
        logger.debug("Message published", message_id=mid)
    
    def _on_subscribe(self, client, userdata, mid, granted_qos):
        """MQTT subscribe callback"""
        logger.debug("Subscribed", message_id=mid, qos=granted_qos)
    
    async def publish(self, topic: str, payload: Dict[str, Any], qos: int = 0, retain: bool = False):
        """Publish message to MQTT topic"""
        if not self.connected:
            logger.warning("MQTT not connected, cannot publish", topic=topic)
            return False
        
        try:
            result = self.client.publish(
                topic,
                payload=json.dumps(payload),
                qos=qos,
                retain=retain
            )
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.debug("Message published", topic=topic, qos=qos)
                return True
            else:
                logger.error("Failed to publish message", topic=topic, result=result.rc)
                return False
                
        except Exception as e:
            logger.error("Error publishing message", error=str(e), topic=topic)
            return False
    
    async def send_command(self, device_id: str, command: Dict[str, Any]):
        """Send command to device"""
        topic = f"agri/eu/+/sensor/{device_id}/command"
        return await self.publish(topic, command, qos=1)
    
    async def get_status(self) -> Dict[str, Any]:
        """Get MQTT service status"""
        return {
            "connected": self.connected,
            "message_count": self.message_count,
            "reconnect_attempts": self.reconnect_attempts,
            "broker": f"{settings.MQTT_BROKER_HOST}:{settings.MQTT_BROKER_PORT}"
        }
    
    async def get_message_count(self) -> int:
        """Get total message count"""
        return self.message_count
    
    async def process_webhook(self, payload: Dict[str, Any]):
        """Process webhook from external systems (e.g., TTN)"""
        try:
            # Convert webhook to MQTT message format
            device_id = payload.get("end_device_ids", {}).get("device_id")
            if not device_id:
                raise ValidationError("Missing device_id in webhook payload")
            
            # Convert TTN format to internal format
            converted_payload = await self._convert_ttn_payload(payload)
            
            # Process as regular message
            await self._process_sensor_data(
                converted_payload.get("farmId", "unknown"),
                device_id,
                converted_payload
            )
            
        except Exception as e:
            logger.error("Error processing webhook", error=str(e))
            raise
    
    async def _convert_ttn_payload(self, ttn_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Convert TTN webhook payload to internal format"""
        # Extract device ID to determine farm
        device_id = ttn_payload["end_device_ids"]["device_id"]
        farm_id = device_id.split("-")[0] if "-" in device_id else "unknown"
        
        # Convert sensor data
        decoded_payload = ttn_payload.get("uplink_message", {}).get("decoded_payload", {})
        
        return {
            "deviceId": device_id,
            "farmId": farm_id,
            "timestamp": ttn_payload.get("received_at"),
            "data": decoded_payload,
            "metadata": {
                "rssi": ttn_payload.get("uplink_message", {}).get("rx_metadata", [{}])[0].get("rssi"),
                "snr": ttn_payload.get("uplink_message", {}).get("rx_metadata", [{}])[0].get("snr"),
                "dataRate": ttn_payload.get("uplink_message", {}).get("settings", {}).get("data_rate"),
                "gatewayCount": len(ttn_payload.get("uplink_message", {}).get("rx_metadata", []))
            }
        }


# Global MQTT service instance
mqtt_service = MQTTService()
