"""Main FastAPI application for Beauty Salon Management Backend

Production-ready FastAPI app with Supabase integration, authentication,
and comprehensive health monitoring. Follows TDD principles with
infrastructure-first approach.
"""

import logging
from contextlib import asynccontextmanager
from decimal import Decimal
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import uvicorn

from src.lib import (
    settings,
    initialize_database,
    get_database_health,
    auth_middleware,
    jwt_decoder,
    AuthMiddleware,
    AuthenticationError,
    AuthorizationError
)

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting Beauty Salon Management API...")

    try:
        # Initialize database connection
        db_initialized = await initialize_database()
        if not db_initialized:
            logger.error("Failed to initialize database connection")
            raise RuntimeError("Database initialization failed")

        logger.info("Database connection initialized successfully")

        # Perform initial health check
        health_status = await get_database_health()
        if health_status["status"] != "healthy":
            logger.warning(f"Database health check shows issues: {health_status}")

        logger.info("Application startup completed successfully")

    except Exception as e:
        logger.error(f"Application startup failed: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down Beauty Salon Management API...")


# Create FastAPI app with lifespan events and custom JSON encoders
app = FastAPI(
    title="Beauty Salon Management API",
    description="""
    Backend API for managing beauty salon operations with multi-tenant support.

    ## Features
    - **Multi-tenant Architecture**: Role-based access for salon owners, employees, and clients
    - **Appointment Management**: Real-time booking with conflict prevention
    - **Employee Management**: Self-registration, availability toggle, calendar access
    - **Multi-salon Support**: Clients can join multiple salons with unique codes
    - **Loyalty Program**: Event-sourced points system with automatic calculation
    - **Real-time Updates**: Live availability and appointment status changes

    ## Authentication
    All endpoints (except health checks) require Bearer token authentication.
    Users must register through Supabase Auth and have appropriate roles assigned.

    ## Rate Limiting
    API requests are limited to {rate_limit} requests per {window} seconds per user.
    """.format(
        rate_limit=settings.rate_limit_requests,
        window=settings.rate_limit_window
    ),
    version="1.0.0",
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
    lifespan=lifespan
)

# Custom JSON encoder for Decimal serialization
import json
from fastapi.responses import JSONResponse

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)

# Override default JSON response class to use custom encoder
class CustomJSONResponse(JSONResponse):
    def render(self, content) -> bytes:
        return json.dumps(
            content,
            cls=DecimalEncoder,
            ensure_ascii=False,
            allow_nan=False,
            indent=None,
            separators=(",", ":"),
        ).encode("utf-8")

# Set custom response class as default
app.router.default_response_class = CustomJSONResponse

# CORS middleware with production-ready configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080","http://192.168.100.31:8080"], # Asegúrate que tu origen esté aquí
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"], # Permite todos los headers, incluido Authorization
)

# Authentication middleware
app.add_middleware(AuthMiddleware, jwt_decoder=jwt_decoder)


# Exception handlers
@app.exception_handler(AuthenticationError)
async def authentication_exception_handler(request: Request, exc: AuthenticationError):
    """Handle authentication errors"""
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={
            "error": "authentication_failed",
            "message": str(exc),
            "type": "AuthenticationError"
        },
        headers={"WWW-Authenticate": "Bearer"}
    )


@app.exception_handler(AuthorizationError)
async def authorization_exception_handler(request: Request, exc: AuthorizationError):
    """Handle authorization errors"""
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content={
            "error": "authorization_failed",
            "message": str(exc),
            "type": "AuthorizationError"
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle request validation errors"""
    import json
    from decimal import Decimal

    def json_serializer(obj):
        """Custom JSON serializer to handle Decimal objects"""
        if isinstance(obj, Decimal):
            return float(obj)
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

    # Serialize and deserialize errors to handle Decimal objects
    errors = exc.errors()
    try:
        # Convert to JSON string then back to dict to handle Decimal objects
        serialized_errors = json.loads(json.dumps(errors, default=json_serializer))
    except Exception:
        # If serialization fails, use a simplified error format
        serialized_errors = [{"msg": "Validation error", "type": "value_error"}]

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": serialized_errors,
            "error": "validation_failed",
            "message": "Request validation failed",
            "type": "RequestValidationError"
        }
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with standard FastAPI format"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail
        },
        headers=getattr(exc, 'headers', None)
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected errors"""
    logger.error(f"Unexpected error in {request.url.path}: {exc}", exc_info=True)

    # Handle Decimal serialization errors specifically
    if "Object of type Decimal is not JSON serializable" in str(exc):
        logger.error("Decimal serialization error - using custom handler")
        from fastapi.encoders import jsonable_encoder

        # Try to serialize the response with custom Decimal encoder
        try:
            content = {
                "error": "serialization_error",
                "message": "Data serialization failed - Decimal values detected",
                "type": "DecimalSerializationError"
            }
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content=content
            )
        except Exception as serial_exc:
            logger.error(f"Failed to handle Decimal serialization: {serial_exc}")

    if settings.is_production:
        # Don't leak error details in production
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "internal_server_error",
                "message": "An unexpected error occurred",
                "type": "InternalServerError"
            }
        )
    else:
        # Show detailed errors in development
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "internal_server_error",
                "message": str(exc),
                "type": type(exc).__name__,
                "traceback": str(exc) if settings.debug else None
            }
        )


# Basic endpoints
@app.get(
    "/",
    summary="API Root",
    description="Basic API information and status"
)
async def root():
    """API root endpoint with basic information"""
    return {
        "name": "Beauty Salon Management API",
        "version": "1.0.0",
        "status": "running",
        "environment": settings.environment,
        "docs_url": "/docs" if not settings.is_production else "disabled",
        "features": [
            "multi_tenant_architecture",
            "real_time_booking",
            "conflict_prevention",
            "loyalty_program",
            "employee_management",
            "multi_salon_support"
        ]
    }


@app.get(
    "/health",
    summary="Health Check",
    description="Comprehensive health check including database connectivity"
)
async def health_check():
    """Detailed health check endpoint"""
    try:
        # Get database health
        db_health = await get_database_health()

        # Determine overall health
        overall_status = "healthy"
        if db_health.get("status") != "healthy":
            overall_status = "degraded"

        return {
            "status": overall_status,
            "timestamp": db_health.get("last_check"),
            "version": "1.0.0",
            "environment": settings.environment,
            "components": {
                "api": {
                    "status": "healthy",
                    "details": "FastAPI server running normally"
                },
                "database": {
                    "status": db_health.get("status", "unknown"),
                    "connected": db_health.get("connection", False),
                    "response_time_ms": db_health.get("check_duration_ms"),
                    "details": db_health
                },
                "authentication": {
                    "status": "healthy",
                    "details": "JWT middleware active"
                }
            }
        }

    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "error": str(e),
                "components": {
                    "api": {"status": "healthy"},
                    "database": {"status": "error", "error": str(e)},
                    "authentication": {"status": "unknown"}
                }
            }
        )


# Include API routers
from src.api.salons import router as salons_router
from src.api.clients import router as clients_router
from src.api.employees import router as employees_router
from src.api.appointments import router as appointments_router
from src.api.loyalty import router as loyalty_router
from src.api.services import router as services_router

# Register API routes
app.include_router(salons_router)
app.include_router(clients_router)
app.include_router(employees_router)
app.include_router(appointments_router)
app.include_router(loyalty_router)
app.include_router(services_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)