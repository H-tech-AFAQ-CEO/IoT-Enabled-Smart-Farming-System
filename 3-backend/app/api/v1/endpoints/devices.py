from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from typing import List, Optional
from datetime import datetime, timedelta
import structlog
import io
import csv

from app.core.database import get_db_session
from app.core.auth import get_current_user, require_role
from app.models.models import Device, SensorData, CameraImage, User, Farm, Field, DeviceType
from app.schemas.device import (
    DeviceCreate, DeviceUpdate, DeviceResponse, DeviceListResponse,
    SensorDataResponse, SensorDataListResponse, CameraImageResponse
)
from app.services.device_service import DeviceService
from app.services.influxdb_service import InfluxDBService
from app.services.ai_service import AIService
from app.core.exceptions import NotFoundError, ValidationError

logger = structlog.get_logger()
router = APIRouter()


@router.get("/", response_model=DeviceListResponse)
async def get_devices(
    farm_id: Optional[int] = Query(None),
    field_id: Optional[int] = Query(None),
    device_type: Optional[DeviceType] = Query(None),
    is_online: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Get list of devices with filtering and pagination"""
    device_service = DeviceService(db)
    
    # Build filters
    filters = {}
    if farm_id:
        filters["farm_id"] = farm_id
    if field_id:
        filters["field_id"] = field_id
    if device_type:
        filters["device_type"] = device_type
    if is_online is not None:
        filters["is_online"] = is_online
    
    # Get user's accessible farms
    user_farms = await device_service.get_user_farms(current_user.id)
    
    devices, total = await device_service.get_devices(
        filters=filters,
        user_farms=user_farms,
        page=page,
        size=size
    )
    
    return DeviceListResponse(
        devices=devices,
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size
    )


@router.post("/", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
async def create_device(
    device: DeviceCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_role(["admin", "farm_manager"])),
    db: AsyncSession = Depends(get_db_session)
):
    """Create a new device"""
    device_service = DeviceService(db)
    
    # Validate farm access
    await device_service.validate_farm_access(device.farm_id, current_user.id)
    
    # Create device
    new_device = await device_service.create_device(device)
    
    # Send notification
    background_tasks.add_task(
        device_service.send_device_created_notification,
        new_device,
        current_user
    )
    
    logger.info("Device created", device_id=new_device.device_id, user_id=current_user.id)
    
    return DeviceResponse.from_orm(new_device)


@router.get("/{device_id}", response_model=DeviceResponse)
async def get_device(
    device_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Get device details"""
    device_service = DeviceService(db)
    
    device = await device_service.get_device_by_id(device_id)
    if not device:
        raise NotFoundError(f"Device {device_id} not found")
    
    # Check access permissions
    await device_service.validate_device_access(device, current_user.id)
    
    return DeviceResponse.from_orm(device)


@router.put("/{device_id}", response_model=DeviceResponse)
async def update_device(
    device_id: str,
    device_update: DeviceUpdate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_role(["admin", "farm_manager"])),
    db: AsyncSession = Depends(get_db_session)
):
    """Update device"""
    device_service = DeviceService(db)
    
    device = await device_service.get_device_by_id(device_id)
    if not device:
        raise NotFoundError(f"Device {device_id} not found")
    
    # Check access permissions
    await device_service.validate_device_access(device, current_user.id)
    
    # Update device
    updated_device = await device_service.update_device(device, device_update)
    
    # Send notification
    background_tasks.add_task(
        device_service.send_device_updated_notification,
        updated_device,
        current_user
    )
    
    logger.info("Device updated", device_id=device_id, user_id=current_user.id)
    
    return DeviceResponse.from_orm(updated_device)


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_device(
    device_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_role(["admin"])),
    db: AsyncSession = Depends(get_db_session)
):
    """Delete device"""
    device_service = DeviceService(db)
    
    device = await device_service.get_device_by_id(device_id)
    if not device:
        raise NotFoundError(f"Device {device_id} not found")
    
    # Delete device
    await device_service.delete_device(device)
    
    # Send notification
    background_tasks.add_task(
        device_service.send_device_deleted_notification,
        device_id,
        current_user
    )
    
    logger.info("Device deleted", device_id=device_id, user_id=current_user.id)


@router.get("/{device_id}/data", response_model=SensorDataListResponse)
async def get_sensor_data(
    device_id: str,
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Get sensor data for a device"""
    device_service = DeviceService(db)
    influx_service = InfluxDBService()
    
    # Validate device access
    device = await device_service.get_device_by_id(device_id)
    if not device:
        raise NotFoundError(f"Device {device_id} not found")
    
    await device_service.validate_device_access(device, current_user.id)
    
    # Default to last 24 hours if no date range provided
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=1)
    if not end_date:
        end_date = datetime.utcnow()
    
    # Get sensor data from InfluxDB
    sensor_data, total = await influx_service.get_sensor_data(
        device_id=device_id,
        start_date=start_date,
        end_date=end_date,
        page=page,
        size=size
    )
    
    return SensorDataListResponse(
        data=sensor_data,
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size
    )


@router.get("/{device_id}/data/latest", response_model=SensorDataResponse)
async def get_latest_sensor_data(
    device_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Get latest sensor data for a device"""
    device_service = DeviceService(db)
    influx_service = InfluxDBService()
    
    # Validate device access
    device = await device_service.get_device_by_id(device_id)
    if not device:
        raise NotFoundError(f"Device {device_id} not found")
    
    await device_service.validate_device_access(device, current_user.id)
    
    # Get latest sensor data
    latest_data = await influx_service.get_latest_sensor_data(device_id)
    if not latest_data:
        raise NotFoundError(f"No sensor data found for device {device_id}")
    
    return SensorDataResponse.from_orm(latest_data)


@router.get("/{device_id}/images", response_model=List[CameraImageResponse])
async def get_camera_images(
    device_id: str,
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Get camera images for a device"""
    device_service = DeviceService(db)
    
    # Validate device access
    device = await device_service.get_device_by_id(device_id)
    if not device:
        raise NotFoundError(f"Device {device_id} not found")
    
    await device_service.validate_device_access(device, current_user.id)
    
    # Default to last 7 days if no date range provided
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=7)
    if not end_date:
        end_date = datetime.utcnow()
    
    # Get camera images
    images = await device_service.get_camera_images(
        device_id=device_id,
        start_date=start_date,
        end_date=end_date,
        limit=limit
    )
    
    return [CameraImageResponse.from_orm(img) for img in images]


@router.get("/{device_id}/images/{image_id}/download")
async def download_camera_image(
    device_id: str,
    image_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Download camera image"""
    device_service = DeviceService(db)
    
    # Validate device access
    device = await device_service.get_device_by_id(device_id)
    if not device:
        raise NotFoundError(f"Device {device_id} not found")
    
    await device_service.validate_device_access(device, current_user.id)
    
    # Get image
    image = await device_service.get_camera_image(image_id)
    if not image or image.device_id != device_id:
        raise NotFoundError(f"Image {image_id} not found")
    
    # Stream image file
    return StreamingResponse(
        io.BytesIO(image.image_data),
        media_type=f"image/{image.image_format}",
        headers={"Content-Disposition": f"attachment; filename={image.filename}"}
    )


@router.post("/{device_id}/images/{image_id}/analyze")
async def analyze_camera_image(
    device_id: str,
    image_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Analyze camera image with AI"""
    device_service = DeviceService(db)
    ai_service = AIService()
    
    # Validate device access
    device = await device_service.get_device_by_id(device_id)
    if not device:
        raise NotFoundError(f"Device {device_id} not found")
    
    await device_service.validate_device_access(device, current_user.id)
    
    # Get image
    image = await device_service.get_camera_image(image_id)
    if not image or image.device_id != device_id:
        raise NotFoundError(f"Image {image_id} not found")
    
    # Start AI analysis in background
    background_tasks.add_task(
        ai_service.analyze_image,
        image_id,
        device_id
    )
    
    return {"message": "Image analysis started", "status": "processing"}


@router.get("/{device_id}/statistics")
async def get_device_statistics(
    device_id: str,
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Get device statistics"""
    device_service = DeviceService(db)
    influx_service = InfluxDBService()
    
    # Validate device access
    device = await device_service.get_device_by_id(device_id)
    if not device:
        raise NotFoundError(f"Device {device_id} not found")
    
    await device_service.validate_device_access(device, current_user.id)
    
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Get statistics
    stats = await influx_service.get_device_statistics(
        device_id=device_id,
        start_date=start_date,
        end_date=end_date
    )
    
    return stats


@router.get("/{device_id}/export")
async def export_device_data(
    device_id: str,
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    format: str = Query("csv", regex="^(csv|json)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Export device data"""
    device_service = DeviceService(db)
    influx_service = InfluxDBService()
    
    # Validate device access
    device = await device_service.get_device_by_id(device_id)
    if not device:
        raise NotFoundError(f"Device {device_id} not found")
    
    await device_service.validate_device_access(device, current_user.id)
    
    # Default to last 30 days if no date range provided
    if not start_date:
        start_date = datetime.utcnow() - timedelta(days=30)
    if not end_date:
        end_date = datetime.utcnow()
    
    # Get data
    data = await influx_service.export_sensor_data(
        device_id=device_id,
        start_date=start_date,
        end_date=end_date
    )
    
    if format == "csv":
        # Generate CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            "timestamp", "temperature", "humidity", "soil_moisture",
            "soil_nitrogen", "soil_phosphorus", "soil_potassium",
            "soil_ph", "light_intensity", "battery_voltage", "battery_level"
        ])
        
        # Write data
        for row in data:
            writer.writerow([
                row["timestamp"],
                row.get("temperature", ""),
                row.get("humidity", ""),
                row.get("soil_moisture", ""),
                row.get("soil_nitrogen", ""),
                row.get("soil_phosphorus", ""),
                row.get("soil_potassium", ""),
                row.get("soil_ph", ""),
                row.get("light_intensity", ""),
                row.get("battery_voltage", ""),
                row.get("battery_level", "")
            ])
        
        output.seek(0)
        
        return StreamingResponse(
            io.BytesIO(output.getvalue().encode()),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename={device_id}_data.csv"
            }
        )
    else:
        # Return JSON
        return {
            "device_id": device_id,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "data": data
        }


@router.post("/{device_id}/command")
async def send_device_command(
    device_id: str,
    command: dict,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_role(["admin", "farm_manager"])),
    db: AsyncSession = Depends(get_db_session)
):
    """Send command to device"""
    device_service = DeviceService(db)
    
    # Validate device access
    device = await device_service.get_device_by_id(device_id)
    if not device:
        raise NotFoundError(f"Device {device_id} not found")
    
    await device_service.validate_device_access(device, current_user.id)
    
    # Validate command
    if not command.get("type"):
        raise ValidationError("Command type is required")
    
    # Send command via MQTT
    await device_service.send_command(device_id, command)
    
    logger.info("Command sent to device", device_id=device_id, command=command, user_id=current_user.id)
    
    return {"message": "Command sent successfully", "command_id": command.get("id")}


@router.get("/{device_id}/health")
async def get_device_health(
    device_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Get device health status"""
    device_service = DeviceService(db)
    
    # Validate device access
    device = await device_service.get_device_by_id(device_id)
    if not device:
        raise NotFoundError(f"Device {device_id} not found")
    
    await device_service.validate_device_access(device, current_user.id)
    
    # Get health status
    health = await device_service.get_device_health(device_id)
    
    return health
