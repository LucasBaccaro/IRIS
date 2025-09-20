"""Employee Pydantic models with availability toggle"""

from datetime import datetime, date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, validator


class EmployeeBase(BaseModel):
    """Base employee model with common fields"""
    name: str = Field(..., min_length=1, max_length=255, description="Employee full name")
    email: EmailStr = Field(..., description="Employee email address")
    phone: Optional[str] = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$", description="Phone number")
    position: str = Field(
        ...,
        description="Employee position",
        example="stylist"
    )
    hire_date: Optional[date] = Field(None, description="Date when employee was hired")

    @validator("position")
    def validate_position(cls, v):
        """Validate employee position"""
        allowed_positions = {
            "stylist", "nail_tech", "esthetician", "massage_therapist",
            "manager", "receptionist", "other"
        }
        if v.lower() not in allowed_positions:
            # Allow any position but standardize common ones
            pass
        return v.lower()

    @validator("hire_date")
    def validate_hire_date(cls, v):
        """Validate hire date is not in the future"""
        if v and v > date.today():
            raise ValueError("Hire date cannot be in the future")
        return v


class EmployeeCreateByOwner(BaseModel):
    """Model for salon owner adding an employee by email"""
    name: str = Field(..., min_length=1, max_length=255, description="Employee full name")
    user_email: EmailStr = Field(..., description="Email of existing user account")
    phone: Optional[str] = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$", description="Phone number")
    position: str = Field(
        ...,
        description="Employee position",
        example="stylist"
    )
    hire_date: Optional[date] = Field(None, description="Date when employee was hired")

    @validator("position")
    def validate_position(cls, v):
        """Validate employee position"""
        allowed_positions = {
            "stylist", "nail_tech", "esthetician", "massage_therapist",
            "manager", "receptionist", "other"
        }
        if v.lower() not in allowed_positions:
            # Allow any position but standardize common ones
            pass
        return v.lower()

    @validator("hire_date")
    def validate_hire_date(cls, v):
        """Validate hire date is not in the future"""
        if v and v > date.today():
            raise ValueError("Hire date cannot be in the future")
        return v


class EmployeeCreate(EmployeeBase):
    """Model for creating a new employee (deprecated - use EmployeeCreateByOwner)"""
    user_email: EmailStr = Field(..., description="Email of registered employee user")


class EmployeeUpdate(BaseModel):
    """Model for updating employee information"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    phone: Optional[str] = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$")
    position: Optional[str] = None
    hire_date: Optional[date] = None
    is_active: Optional[bool] = None


class Employee(EmployeeBase):
    """Complete employee model with database fields"""
    id: UUID = Field(..., description="Unique employee identifier")
    tenant_id: UUID = Field(..., description="Tenant ID for RLS isolation")
    salon_id: UUID = Field(..., description="Associated salon ID")
    user_id: UUID = Field(..., description="Associated user account ID")
    is_available: bool = Field(default=True, description="Real-time availability toggle")
    is_active: bool = Field(default=True, description="Employee active status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        """Pydantic configuration"""
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }


class EmployeeResponse(Employee):
    """Employee response model for API endpoints"""
    pass


class EmployeeAvailabilityUpdate(BaseModel):
    """Model for toggling employee availability"""
    is_available: bool = Field(..., description="Employee availability status")


class EmployeeAvailabilityResponse(BaseModel):
    """Response for availability toggle"""
    is_available: bool = Field(..., description="Updated availability status")
    updated_at: datetime = Field(..., description="Update timestamp")

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class EmployeeSummary(BaseModel):
    """Minimal employee information for lists"""
    id: UUID
    name: str
    position: str
    is_available: bool
    is_active: bool

    class Config:
        from_attributes = True