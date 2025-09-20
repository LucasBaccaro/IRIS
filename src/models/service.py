"""Service Pydantic models with duration and pricing validation"""

from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field, validator


class ServiceBase(BaseModel):
    """Base service model with common fields"""
    name: str = Field(..., min_length=1, max_length=255, description="Service name")
    description: Optional[str] = Field(None, description="Service description")
    category: str = Field(..., description="Service category")
    duration_minutes: int = Field(
        ...,
        ge=15,
        le=480,
        description="Service duration in minutes (15 min to 8 hours)"
    )
    price: Decimal = Field(
        ...,
        gt=0,
        max_digits=10,
        decimal_places=2,
        description="Service price"
    )
    buffer_time_minutes: int = Field(
        default=5,
        ge=0,
        le=60,
        description="Buffer time between appointments"
    )

    @validator("category")
    def validate_category(cls, v):
        """Validate and normalize service category"""
        allowed_categories = {
            "hair", "nails", "facial", "massage", "waxing", "eyebrows",
            "makeup", "skincare", "spa", "other"
        }
        normalized = v.lower().strip()
        if normalized in allowed_categories:
            return normalized
        return "other"  # Default for unrecognized categories

    @validator("price")
    def validate_price_precision(cls, v):
        """Ensure price has max 2 decimal places"""
        if v.as_tuple().exponent < -2:
            raise ValueError("Price cannot have more than 2 decimal places")
        return v


class ServiceCreate(ServiceBase):
    """Model for creating a new service"""
    pass


class ServiceUpdate(BaseModel):
    """Model for updating service information"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    category: Optional[str] = None
    duration_minutes: Optional[int] = Field(None, ge=15, le=480)
    price: Optional[Decimal] = Field(None, gt=0, max_digits=10, decimal_places=2)
    buffer_time_minutes: Optional[int] = Field(None, ge=0, le=60)
    is_active: Optional[bool] = None


class Service(ServiceBase):
    """Complete service model with database fields"""
    id: UUID = Field(..., description="Unique service identifier")
    tenant_id: UUID = Field(..., description="Tenant ID for RLS isolation")
    salon_id: UUID = Field(..., description="Associated salon ID")
    is_active: bool = Field(default=True, description="Service active status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        """Pydantic configuration"""
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v)
        }


class ServiceResponse(Service):
    """Service response model with employee information"""
    available_employees: Optional[List['EmployeeSummary']] = Field(
        default=None,
        description="Employees who can perform this service"
    )


class ServiceSummary(BaseModel):
    """Minimal service information for lists"""
    id: UUID
    name: str
    category: str
    duration_minutes: int
    price: Decimal
    is_active: bool

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class ServiceWithAvailability(ServiceSummary):
    """Service with real-time availability information"""
    next_available_slot: Optional[datetime] = Field(
        None,
        description="Next available appointment slot"
    )
    available_employees_count: int = Field(
        default=0,
        description="Number of available employees for this service"
    )


# Forward reference resolution
from .employee import EmployeeSummary
ServiceResponse.model_rebuild()