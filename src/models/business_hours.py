"""Business hours and schedule Pydantic models"""

from datetime import datetime, time, date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, validator


class BusinessHoursBase(BaseModel):
    """Base business hours model"""
    day_of_week: int = Field(..., ge=0, le=6, description="Day of week (0=Sunday, 6=Saturday)")
    open_time: Optional[time] = Field(None, description="Opening time")
    close_time: Optional[time] = Field(None, description="Closing time")
    is_closed: bool = Field(default=False, description="Whether salon is closed this day")

    @validator("close_time")
    def validate_close_after_open(cls, v, values):
        """Validate close time is after open time"""
        if not values.get("is_closed") and values.get("open_time") and v:
            if v <= values["open_time"]:
                raise ValueError("Close time must be after open time")
        return v

    @validator("open_time")
    def validate_open_time_when_not_closed(cls, v, values):
        """Validate open time is provided when not closed"""
        if not values.get("is_closed") and v is None:
            raise ValueError("Open time is required when salon is not closed")
        return v


class BusinessHoursCreate(BusinessHoursBase):
    """Model for creating business hours"""
    pass


class BusinessHoursUpdate(BaseModel):
    """Model for updating business hours"""
    open_time: Optional[time] = None
    close_time: Optional[time] = None
    is_closed: Optional[bool] = None


class BusinessHours(BusinessHoursBase):
    """Complete business hours model with database fields"""
    id: UUID = Field(..., description="Unique business hours identifier")
    tenant_id: UUID = Field(..., description="Tenant ID for RLS isolation")
    salon_id: UUID = Field(..., description="Associated salon ID")
    created_at: datetime = Field(..., description="Creation timestamp")

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            time: lambda v: v.strftime("%H:%M")
        }


class EmployeeScheduleBase(BaseModel):
    """Base employee schedule model"""
    day_of_week: int = Field(..., ge=0, le=6, description="Day of week (0=Sunday, 6=Saturday)")
    start_time: Optional[time] = Field(None, description="Work start time")
    end_time: Optional[time] = Field(None, description="Work end time")
    is_available: bool = Field(default=True, description="Available to work this day")
    effective_date: date = Field(default_factory=date.today, description="When this schedule takes effect")

    @validator("end_time")
    def validate_end_after_start(cls, v, values):
        """Validate end time is after start time"""
        if values.get("is_available") and values.get("start_time") and v:
            if v <= values["start_time"]:
                raise ValueError("End time must be after start time")
        return v

    @validator("start_time")
    def validate_start_time_when_available(cls, v, values):
        """Validate start time is provided when available"""
        if values.get("is_available") and v is None:
            raise ValueError("Start time is required when employee is available")
        return v


class EmployeeScheduleCreate(EmployeeScheduleBase):
    """Model for creating employee schedule"""
    pass


class EmployeeScheduleUpdate(BaseModel):
    """Model for updating employee schedule"""
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    is_available: Optional[bool] = None
    effective_date: Optional[date] = None


class EmployeeSchedule(EmployeeScheduleBase):
    """Complete employee schedule model with database fields"""
    id: UUID = Field(..., description="Unique schedule identifier")
    tenant_id: UUID = Field(..., description="Tenant ID for RLS isolation")
    employee_id: UUID = Field(..., description="Associated employee ID")
    created_at: datetime = Field(..., description="Creation timestamp")

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            time: lambda v: v.strftime("%H:%M"),
            date: lambda v: v.isoformat()
        }


class WeeklySchedule(BaseModel):
    """Complete weekly schedule for salon or employee"""
    monday: Optional[BusinessHours] = None
    tuesday: Optional[BusinessHours] = None
    wednesday: Optional[BusinessHours] = None
    thursday: Optional[BusinessHours] = None
    friday: Optional[BusinessHours] = None
    saturday: Optional[BusinessHours] = None
    sunday: Optional[BusinessHours] = None

    class Config:
        from_attributes = True


class ScheduleConflictError(BaseModel):
    """Model for schedule conflict errors"""
    error: str = Field(default="schedule_conflict", description="Error type")
    message: str = Field(..., description="Error message")
    conflicting_schedules: list = Field(default_factory=list, description="Conflicting schedule entries")


class DayScheduleSummary(BaseModel):
    """Summary of a single day's schedule"""
    day_of_week: int
    is_available: bool
    start_time: Optional[time]
    end_time: Optional[time]
    total_hours: Optional[float] = None

    class Config:
        json_encoders = {
            time: lambda v: v.strftime("%H:%M")
        }

    @validator("total_hours", always=True)
    def calculate_total_hours(cls, v, values):
        """Calculate total working hours for the day"""
        if values.get("is_available") and values.get("start_time") and values.get("end_time"):
            start = values["start_time"]
            end = values["end_time"]
            delta = datetime.combine(date.today(), end) - datetime.combine(date.today(), start)
            return delta.total_seconds() / 3600
        return 0