"""Client Pydantic models with multi-salon support"""

from datetime import datetime, date
from typing import Optional, Any, Dict
from uuid import UUID

from pydantic import BaseModel, Field, validator
import json


class ClientBase(BaseModel):
    """Base client model with common fields"""
    first_name: str = Field(..., min_length=1, max_length=255, description="Client first name")
    last_name: str = Field(..., min_length=1, max_length=255, description="Client last name")
    phone: Optional[str] = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$", description="Phone number")
    date_of_birth: Optional[date] = Field(None, description="Client date of birth")
    preferences: Optional[Dict[str, Any]] = Field(
        None,
        description="Client preferences (allergies, notes, etc.)"
    )

    @validator("date_of_birth")
    def validate_date_of_birth(cls, v):
        """Validate reasonable age range"""
        if v:
            today = date.today()
            age = today.year - v.year - ((today.month, today.day) < (v.month, v.day))
            if age < 13 or age > 120:
                raise ValueError("Age must be between 13 and 120 years")
        return v

    @validator("preferences")
    def validate_preferences(cls, v):
        """Validate preferences is valid JSON-serializable dict"""
        if v is not None:
            try:
                # Test JSON serialization
                json.dumps(v)
            except (TypeError, ValueError):
                raise ValueError("Preferences must be JSON-serializable")
        return v


class ClientJoinRequest(ClientBase):
    """Model for client joining a salon"""
    salon_code: str = Field(
        ...,
        min_length=6,
        max_length=10,
        pattern=r"^[A-Za-z0-9]{6,10}$",
        description="Salon unique code"
    )

    @validator("salon_code")
    def normalize_salon_code(cls, v):
        """Normalize salon code to uppercase"""
        return v.upper()


class ClientUpdate(BaseModel):
    """Model for updating client information"""
    first_name: Optional[str] = Field(None, min_length=1, max_length=255)
    last_name: Optional[str] = Field(None, min_length=1, max_length=255)
    phone: Optional[str] = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$")
    date_of_birth: Optional[date] = None
    preferences: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class Client(ClientBase):
    """Complete client model with database fields"""
    id: UUID = Field(..., description="Unique client identifier")
    salon_id: UUID = Field(..., description="Associated salon ID")
    user_id: UUID = Field(..., description="Associated user account ID")
    is_active: bool = Field(default=True, description="Client active status")
    joined_at: datetime = Field(..., description="Date joined salon")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        """Pydantic configuration"""
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }


class ClientResponse(Client):
    """Client response model for API endpoints"""
    salon_name: Optional[str] = Field(None, description="Name of associated salon")
    loyalty_balance: int = Field(default=0, description="Current loyalty point balance")


class ClientMultiSalonResponse(BaseModel):
    """Response model for multi-salon client memberships"""
    id: UUID = Field(..., description="Client record ID")
    salon_id: UUID = Field(..., description="Salon ID")
    salon_name: str = Field(..., description="Salon name")
    unique_code: str = Field(..., description="Salon unique code")
    first_name: str = Field(..., description="Client first name")
    last_name: str = Field(..., description="Client last name")
    loyalty_balance: int = Field(default=0, description="Loyalty points for this salon")
    joined_at: datetime = Field(..., description="Date joined this salon")
    is_active: bool = Field(..., description="Active status for this salon")

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ClientSummary(BaseModel):
    """Minimal client information for lists"""
    id: UUID
    first_name: str
    last_name: str
    phone: Optional[str]
    joined_at: datetime
    is_active: bool

    class Config:
        from_attributes = True

    @property
    def full_name(self) -> str:
        """Full name property"""
        return f"{self.first_name} {self.last_name}"