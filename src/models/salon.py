"""Salon Pydantic models with unique code and owner validation"""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, validator


class SalonBase(BaseModel):
    """Base salon model with common fields"""
    name: str = Field(..., min_length=1, max_length=255, description="Salon name")
    address: Optional[str] = Field(None, description="Salon address")
    phone: Optional[str] = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$", description="Phone number")
    email: Optional[EmailStr] = Field(None, description="Salon email")
    loyalty_point_rate: Decimal = Field(
        default=Decimal("1.0"),
        ge=Decimal("0.1"),
        le=Decimal("10.0"),
        description="Points earned per dollar spent"
    )
    loyalty_redemption_rate: Decimal = Field(
        default=Decimal("0.1"),
        ge=Decimal("0.01"),
        le=Decimal("1.0"),
        description="Dollar value per point redeemed"
    )


class SalonCreate(SalonBase):
    """Model for creating a new salon"""
    pass


class SalonUpdate(BaseModel):
    """Model for updating salon information"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    address: Optional[str] = None
    phone: Optional[str] = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$")
    email: Optional[EmailStr] = None
    loyalty_point_rate: Optional[Decimal] = Field(None, ge=Decimal("0.1"), le=Decimal("10.0"))
    loyalty_redemption_rate: Optional[Decimal] = Field(None, ge=Decimal("0.01"), le=Decimal("1.0"))


class Salon(SalonBase):
    """Complete salon model with database fields"""
    id: UUID = Field(..., description="Unique salon identifier")
    tenant_id: UUID = Field(..., description="Tenant ID for RLS isolation")
    unique_code: str = Field(
        ...,
        min_length=6,
        max_length=10,
        pattern=r"^[A-Z0-9]{6,10}$",
        description="Unique salon code for client registration"
    )
    owner_id: UUID = Field(..., description="ID of salon owner user")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        """Pydantic configuration"""
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v)
        }

    @validator("unique_code")
    def validate_unique_code(cls, v):
        """Validate unique code format"""
        if not v.isupper():
            raise ValueError("Unique code must be uppercase")
        if not v.isalnum():
            raise ValueError("Unique code must be alphanumeric")
        return v


class SalonResponse(Salon):
    """Salon response model for API endpoints"""
    pass


class SalonSummary(BaseModel):
    """Minimal salon information for lists"""
    id: UUID
    name: str
    unique_code: str
    created_at: datetime

    class Config:
        from_attributes = True