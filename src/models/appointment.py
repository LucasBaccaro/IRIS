"""Appointment Pydantic models with conflict constraints"""

from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, Field, validator


class AppointmentStatus(str, Enum):
    """Appointment status enumeration"""
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


class AppointmentBase(BaseModel):
    """Base appointment model with common fields"""
    start_time: datetime = Field(..., description="Appointment start time")
    notes: Optional[str] = Field(None, max_length=1000, description="Appointment notes")



class AppointmentCreate(AppointmentBase):
    """Model for creating a new appointment"""
    service_id: UUID = Field(..., description="Service to be performed")
    employee_id: UUID = Field(..., description="Employee performing the service")


class AppointmentUpdate(BaseModel):
    """Model for updating appointment information"""
    start_time: Optional[datetime] = None
    status: Optional[AppointmentStatus] = None
    notes: Optional[str] = Field(None, max_length=1000)
    version: int = Field(..., description="Version for optimistic locking")


class Appointment(AppointmentBase):
    """Complete appointment model with database fields"""
    id: UUID = Field(..., description="Unique appointment identifier")
    tenant_id: UUID = Field(..., description="Tenant ID for RLS isolation")
    salon_id: UUID = Field(..., description="Associated salon ID")
    client_id: UUID = Field(..., description="Client booking the appointment")
    employee_id: UUID = Field(..., description="Employee performing the service")
    service_id: UUID = Field(..., description="Service being performed")
    end_time: datetime = Field(..., description="Appointment end time")
    status: AppointmentStatus = Field(default=AppointmentStatus.SCHEDULED, description="Appointment status")
    total_price: Decimal = Field(
        ...,
        ge=0,
        max_digits=10,
        decimal_places=2,
        description="Total appointment cost"
    )
    loyalty_points_awarded: int = Field(
        default=0,
        ge=0,
        description="Loyalty points awarded for this appointment"
    )
    version: int = Field(default=1, description="Version for optimistic locking")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        """Pydantic configuration"""
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v)
        }

    @validator("end_time")
    def validate_end_time_after_start(cls, v, values):
        """Validate end time is after start time"""
        if "start_time" in values and v <= values["start_time"]:
            raise ValueError("End time must be after start time")
        return v


class AppointmentResponse(Appointment):
    """Appointment response model with expanded information"""
    client: Optional['ClientSummary'] = Field(None, description="Client information")
    employee: Optional['EmployeeSummary'] = Field(None, description="Employee information")
    service: Optional['ServiceSummary'] = Field(None, description="Service information")


class AppointmentConflictError(BaseModel):
    """Model for appointment conflict error responses"""
    error: str = Field(default="conflict", description="Error type")
    message: str = Field(..., description="Error message")
    details: dict = Field(..., description="Conflict details")


class ConflictDetails(BaseModel):
    """Detailed conflict information"""
    conflicting_appointment_id: Optional[UUID] = Field(
        None,
        description="ID of conflicting appointment"
    )
    suggested_slots: List['TimeSlot'] = Field(
        default_factory=list,
        description="Alternative available time slots"
    )


class TimeSlot(BaseModel):
    """Available time slot model"""
    start_time: datetime = Field(..., description="Slot start time")
    end_time: datetime = Field(..., description="Slot end time")
    employee_id: UUID = Field(..., description="Available employee ID")
    employee_name: str = Field(..., description="Employee name")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AppointmentSummary(BaseModel):
    """Minimal appointment information for lists"""
    id: UUID
    start_time: datetime
    end_time: datetime
    status: AppointmentStatus
    client_name: Optional[str] = None
    service_name: Optional[str] = None
    total_price: Decimal

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v)
        }


class DailySchedule(BaseModel):
    """Employee daily schedule with appointments"""
    date: str = Field(..., description="Schedule date (YYYY-MM-DD)")
    work_schedule: dict = Field(..., description="Employee work hours for the day")
    appointments: List[AppointmentSummary] = Field(
        default_factory=list,
        description="Scheduled appointments"
    )


# Forward reference resolution
from .client import ClientSummary
from .employee import EmployeeSummary
from .service import ServiceSummary

AppointmentResponse.model_rebuild()
ConflictDetails.model_rebuild()