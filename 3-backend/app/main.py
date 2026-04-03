from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.security import HTTPBearer
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import structlog
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from prometheus_client import make_asgi_app

from app.core.config import settings
from app.core.database import engine, Base
from app.core.logging import setup_logging
from app.core.metrics import setup_metrics
from app.api.v1.api import api_router
from app.core.auth import verify_token
from app.core.exceptions import setup_exception_handlers
from app.services.mqtt_service import MQTTService
from app.services.websocket_manager import WebSocketManager

# Setup logging
setup_logging()
logger = structlog.get_logger()

# Setup Sentry if enabled
if settings.SENTRY_DSN:
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        integrations=[FastApiIntegration()],
        traces_sample_rate=0.1,
        environment=settings.ENVIRONMENT,
    )

# Setup metrics
metrics_app = make_asgi_app()

# Global services
mqtt_service = MQTTService()
websocket_manager = WebSocketManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("Starting Smart Agriculture Backend")
    
    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Start MQTT service
    await mqtt_service.start()
    
    # Start WebSocket manager
    await websocket_manager.start()
    
    yield
    
    # Cleanup
    logger.info("Shutting down Smart Agriculture Backend")
    await mqtt_service.stop()
    await websocket_manager.stop()


# Create FastAPI application
app = FastAPI(
    title="Smart Agriculture IoT Platform",
    description="Production-ready IoT platform for smart agriculture with LoRa communication",
    version="2.0.0",
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
    lifespan=lifespan,
)

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_HOSTS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup trusted hosts
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS,
)

# Setup exception handlers
setup_exception_handlers(app)

# Mount metrics endpoint
app.mount("/metrics", metrics_app)

# Include API router
app.include_router(api_router, prefix="/api/v1")

# Security
security = HTTPBearer()


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Smart Agriculture IoT Platform",
        "version": "2.0.0",
        "status": "operational",
        "environment": settings.ENVIRONMENT,
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check database connection
        from app.core.database import get_db_session
        async with get_db_session() as session:
            await session.execute("SELECT 1")
        
        # Check Redis connection
        from app.core.redis import redis_client
        await redis_client.ping()
        
        # Check InfluxDB connection
        from app.core.influxdb import influx_client
        health = influx_client.health()
        
        # Check MQTT connection
        mqtt_status = await mqtt_service.get_status()
        
        return {
            "status": "healthy",
            "database": "connected",
            "redis": "connected",
            "influxdb": health.status,
            "mqtt": mqtt_status,
            "timestamp": structlog.get_timestamp(),
        }
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service unavailable"
        )


@app.get("/api/v1/status")
async def get_status():
    """Get system status"""
    return {
        "system": {
            "environment": settings.ENVIRONMENT,
            "version": "2.0.0",
            "uptime": "operational",
        },
        "services": {
            "mqtt": await mqtt_service.get_status(),
            "websocket": websocket_manager.get_status(),
            "database": "connected",
            "redis": "connected",
            "influxdb": "connected",
        },
        "metrics": {
            "active_connections": websocket_manager.get_connection_count(),
            "messages_processed": await mqtt_service.get_message_count(),
            "devices_online": await get_online_devices_count(),
        }
    }


async def get_online_devices_count():
    """Get count of online devices"""
    # This would typically query your database or cache
    from app.core.redis import redis_client
    try:
        count = await redis_client.scard("devices:online")
        return count
    except:
        return 0


# WebSocket endpoint
@app.websocket("/ws/{farm_id}")
async def websocket_endpoint(websocket, farm_id: str):
    """WebSocket endpoint for real-time updates"""
    await websocket_manager.connect(websocket, farm_id)


# MQTT webhook endpoint (for TTN integration)
@app.post("/webhook/mqtt")
async def mqtt_webhook(payload: dict):
    """Handle MQTT webhook from TTN"""
    try:
        await mqtt_service.process_webhook(payload)
        return {"status": "processed"}
    except Exception as e:
        logger.error("MQTT webhook processing failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process webhook"
        )


# Protected endpoint example
@app.get("/api/v1/protected")
async def protected_endpoint(token: str = Depends(security)):
    """Example protected endpoint"""
    try:
        payload = verify_token(token.credentials)
        return {"message": "Access granted", "user": payload}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.ENVIRONMENT == "development",
        log_level="info",
    )
