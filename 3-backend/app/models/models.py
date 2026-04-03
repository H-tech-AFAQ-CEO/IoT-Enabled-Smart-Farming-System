from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, JSON, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum

Base = declarative_base()


class UserRole(enum.Enum):
    """User roles"""
    ADMIN = "admin"
    FARM_MANAGER = "farm_manager"
    FIELD_WORKER = "field_worker"
    VIEWER = "viewer"


class DeviceType(enum.Enum):
    """Device types"""
    SENSOR_NODE = "sensor_node"
    CAMERA_NODE = "camera_node"
    ACTUATOR = "actuator"
    GATEWAY = "gateway"


class AlertSeverity(enum.Enum):
    """Alert severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertType(enum.Enum):
    """Alert types"""
    PEST_DETECTED = "pest_detected"
    DISEASE_DETECTED = "disease_detected"
    LOW_BATTERY = "low_battery"
    DEVICE_OFFLINE = "device_offline"
    SENSOR_ERROR = "sensor_error"
    IRRIGATION_NEEDED = "irrigation_needed"
    FERTILIZER_NEEDED = "fertilizer_needed"
    WEATHER_ALERT = "weather_alert"


class User(Base):
    """User model"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    full_name = Column(String(255))
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.VIEWER)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    phone = Column(String(20))
    avatar_url = Column(String(500))
    preferences = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True))
    
    # Relationships
    farms = relationship("Farm", secondary="user_farms", back_populates="users")
    alerts = relationship("Alert", back_populates="user")


class Farm(Base):
    """Farm model"""
    __tablename__ = "farms"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    location_name = Column(String(255))
    latitude = Column(Float)
    longitude = Column(Float)
    altitude = Column(Float)
    area_hectares = Column(Float)
    soil_type = Column(String(100))
    climate_zone = Column(String(100))
    owner_id = Column(Integer, ForeignKey("users.id"))
    is_active = Column(Boolean, default=True)
    settings = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    devices = relationship("Device", back_populates="farm")
    fields = relationship("Field", back_populates="farm")
    alerts = relationship("Alert", back_populates="farm")
    users = relationship("User", secondary="user_farms", back_populates="farms")


class UserFarm(Base):
    """Many-to-many relationship between users and farms"""
    __tablename__ = "user_farms"
    
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), primary_key=True)
    role = Column(Enum(UserRole), default=UserRole.VIEWER)
    permissions = Column(JSON, default=[])
    assigned_at = Column(DateTime(timezone=True), server_default=func.now())


class Field(Base):
    """Field model"""
    __tablename__ = "fields"
    
    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    field_type = Column(String(100))  # crop, pasture, orchard, etc.
    area_hectares = Column(Float)
    crop_type = Column(String(100))
    planting_date = Column(DateTime(timezone=True))
    expected_harvest = Column(DateTime(timezone=True))
    coordinates = Column(JSON)  # GeoJSON polygon
    soil_data = Column(JSON)
    irrigation_system = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    devices = relationship("Device", back_populates="field")
    alerts = relationship("Alert", back_populates="field")


class Device(Base):
    """Device model"""
    __tablename__ = "devices"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(100), unique=True, index=True, nullable=False)
    farm_id = Column(Integer, ForeignKey("farms.id"))
    field_id = Column(Integer, ForeignKey("fields.id"))
    name = Column(String(255), nullable=False)
    device_type = Column(Enum(DeviceType), nullable=False)
    manufacturer = Column(String(100))
    model = Column(String(100))
    firmware_version = Column(String(50))
    hardware_version = Column(String(50))
    latitude = Column(Float)
    longitude = Column(Float)
    altitude = Column(Float)
    installation_date = Column(DateTime(timezone=True))
    last_seen = Column(DateTime(timezone=True))
    is_online = Column(Boolean, default=False)
    battery_level = Column(Integer)
    signal_strength = Column(Integer)
    configuration = Column(JSON, default={})
    calibration_data = Column(JSON, default={})
    maintenance_schedule = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    farm = relationship("Farm", back_populates="devices")
    field = relationship("Field", back_populates="devices")
    sensor_data = relationship("SensorData", back_populates="device")
    camera_images = relationship("CameraImage", back_populates="device")
    alerts = relationship("Alert", back_populates="device")


class SensorData(Base):
    """Sensor data model"""
    __tablename__ = "sensor_data"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(100), ForeignKey("devices.device_id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    sequence_number = Column(Integer)
    temperature = Column(Float)
    humidity = Column(Float)
    soil_moisture = Column(Float)
    soil_nitrogen = Column(Float)
    soil_phosphorus = Column(Float)
    soil_potassium = Column(Float)
    soil_ph = Column(Float)
    light_intensity = Column(Float)
    battery_voltage = Column(Float)
    battery_level = Column(Integer)
    solar_voltage = Column(Float)
    error_code = Column(Integer)
    rssi = Column(Integer)
    snr = Column(Float)
    data_rate = Column(String(20))
    gateway_count = Column(Integer)
    raw_payload = Column(JSON)
    processed_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    device = relationship("Device", back_populates="sensor_data")


class CameraImage(Base):
    """Camera image model"""
    __tablename__ = "camera_images"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(100), ForeignKey("devices.device_id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    image_url = Column(String(500))
    thumbnail_url = Column(String(500))
    image_format = Column(String(10))
    image_size = Column(Integer)
    resolution_width = Column(Integer)
    resolution_height = Column(Integer)
    compression_quality = Column(Integer)
    file_path = Column(String(500))
    analysis_results = Column(JSON)
    detections = Column(JSON)
    growth_stage = Column(String(50))
    health_score = Column(Float)
    confidence_score = Column(Float)
    processed = Column(Boolean, default=False)
    processed_at = Column(DateTime(timezone=True))
    
    # Relationships
    device = relationship("Device", back_populates="camera_images")


class Alert(Base):
    """Alert model"""
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(String(100), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"))
    farm_id = Column(Integer, ForeignKey("farms.id"))
    field_id = Column(Integer, ForeignKey("fields.id"))
    device_id = Column(String(100), ForeignKey("devices.device_id"))
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    alert_type = Column(Enum(AlertType), nullable=False)
    severity = Column(Enum(AlertSeverity), nullable=False)
    is_active = Column(Boolean, default=True)
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_by = Column(Integer, ForeignKey("users.id"))
    acknowledged_at = Column(DateTime(timezone=True))
    resolved_at = Column(DateTime(timezone=True))
    metadata = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], back_populates="alerts")
    farm = relationship("Farm", back_populates="alerts")
    field = relationship("Field", back_populates="alerts")
    device = relationship("Device", back_populates="alerts")


class IrrigationSchedule(Base):
    """Irrigation schedule model"""
    __tablename__ = "irrigation_schedules"
    
    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    field_id = Column(Integer, ForeignKey("fields.id"))
    device_id = Column(String(100), ForeignKey("devices.device_id"))
    schedule_name = Column(String(255), nullable=False)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True))
    duration_minutes = Column(Integer)
    water_amount_liters = Column(Float)
    frequency = Column(String(50))  # daily, weekly, custom
    days_of_week = Column(JSON)  # [1, 3, 5] for Mon, Wed, Fri
    is_active = Column(Boolean, default=True)
    auto_adjust = Column(Boolean, default=False)
    weather_dependent = Column(Boolean, default=False)
    soil_moisture_threshold = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class FertilizerPlan(Base):
    """Fertilizer plan model"""
    __tablename__ = "fertilizer_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    field_id = Column(Integer, ForeignKey("fields.id"))
    plan_name = Column(String(255), nullable=False)
    fertilizer_type = Column(String(100))
    nitrogen_amount = Column(Float)
    phosphorus_amount = Column(Float)
    potassium_amount = Column(Float)
    application_date = Column(DateTime(timezone=True))
    next_application = Column(DateTime(timezone=True))
    frequency_days = Column(Integer)
    is_active = Column(Boolean, default=True)
    soil_based = Column(Boolean, default=True)
    crop_stage_based = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class WeatherData(Base):
    """Weather data model"""
    __tablename__ = "weather_data"
    
    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    temperature = Column(Float)
    humidity = Column(Float)
    pressure = Column(Float)
    wind_speed = Column(Float)
    wind_direction = Column(Float)
    rainfall = Column(Float)
    uv_index = Column(Float)
    cloud_cover = Column(Float)
    weather_condition = Column(String(100))
    forecast_hours = Column(Integer)
    data_source = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class MaintenanceLog(Base):
    """Maintenance log model"""
    __tablename__ = "maintenance_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(100), ForeignKey("devices.device_id"), nullable=False)
    maintenance_type = Column(String(100), nullable=False)  # cleaning, calibration, repair, replacement
    description = Column(Text)
    performed_by = Column(Integer, ForeignKey("users.id"))
    performed_at = Column(DateTime(timezone=True), nullable=False)
    next_maintenance = Column(DateTime(timezone=True))
    cost = Column(Float)
    parts_replaced = Column(JSON)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SystemLog(Base):
    """System log model"""
    __tablename__ = "system_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    level = Column(String(20), nullable=False, index=True)  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    message = Column(Text, nullable=False)
    module = Column(String(100))
    function = Column(String(100))
    line_number = Column(Integer)
    user_id = Column(Integer, ForeignKey("users.id"))
    device_id = Column(String(100), ForeignKey("devices.device_id"))
    farm_id = Column(Integer, ForeignKey("farms.id"))
    metadata = Column(JSON)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
