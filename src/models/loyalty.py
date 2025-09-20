"""Loyalty system Pydantic models for event sourcing pattern"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, Field, validator


class LoyaltyEventType(str, Enum):
    """Loyalty event type enumeration"""
    EARNED = "earned"
    REDEEMED = "redeemed"
    EXPIRED = "expired"
    REFUNDED = "refunded"


class LoyaltyReferenceType(str, Enum):
    """Reference type for loyalty events"""
    APPOINTMENT = "appointment"
    REDEMPTION = "redemption"
    MANUAL_ADJUSTMENT = "manual_adjustment"
    EXPIRATION = "expiration"


class LoyaltyEventBase(BaseModel):
    """Base loyalty event model"""
    event_type: LoyaltyEventType = Field(..., description="Type of loyalty event")
    points: int = Field(..., description="Points amount (positive for earned, negative for redeemed/expired)")
    reference_id: Optional[UUID] = Field(None, description="Reference to related entity (appointment, etc.)")
    reference_type: Optional[LoyaltyReferenceType] = Field(None, description="Type of referenced entity")
    description: Optional[str] = Field(None, max_length=500, description="Event description")
    expires_at: Optional[datetime] = Field(None, description="When earned points expire")

    @validator("points")
    def validate_points_not_zero(cls, v):
        """Ensure points is not zero"""
        if v == 0:
            raise ValueError("Points amount cannot be zero")
        return v

    @validator("expires_at")
    def validate_expires_at_for_earned(cls, v, values):
        """Validate that earned points have expiration date"""
        if values.get("event_type") == LoyaltyEventType.EARNED and v is None:
            raise ValueError("Earned points must have an expiration date")
        if values.get("event_type") != LoyaltyEventType.EARNED and v is not None:
            raise ValueError("Only earned points can have expiration dates")
        return v

    @validator("points")
    def validate_points_sign(cls, v, values):
        """Validate points sign based on event type"""
        event_type = values.get("event_type")
        if event_type == LoyaltyEventType.EARNED and v < 0:
            raise ValueError("Earned points must be positive")
        elif event_type in [LoyaltyEventType.REDEEMED, LoyaltyEventType.EXPIRED] and v > 0:
            raise ValueError("Redeemed and expired points must be negative")
        return v


class LoyaltyEventCreate(LoyaltyEventBase):
    """Model for creating loyalty events"""
    client_id: UUID = Field(..., description="Client receiving/losing points")
    salon_id: UUID = Field(..., description="Salon where event occurred")


class LoyaltyEvent(LoyaltyEventBase):
    """Complete loyalty event model with database fields"""
    id: UUID = Field(..., description="Unique event identifier")
    salon_id: UUID = Field(..., description="Associated salon ID")
    client_id: UUID = Field(..., description="Associated client ID")
    created_at: datetime = Field(..., description="Event timestamp")

    class Config:
        """Pydantic configuration"""
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class LoyaltyBalance(BaseModel):
    """Client loyalty balance model (materialized view)"""
    client_id: UUID = Field(..., description="Client ID")
    salon_id: UUID = Field(..., description="Salon ID")
    available_points: int = Field(..., description="Currently available points (not expired)")
    total_earned: int = Field(..., description="Total points ever earned")
    total_redeemed: int = Field(..., description="Total points ever redeemed")
    last_activity: datetime = Field(..., description="Last loyalty activity timestamp")

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class LoyaltyBalanceResponse(LoyaltyBalance):
    """API response for loyalty balance"""
    pass


class LoyaltyHistoryResponse(BaseModel):
    """Response model for loyalty transaction history"""
    events: list[LoyaltyEvent] = Field(..., description="List of loyalty events")
    total_count: int = Field(..., description="Total number of events")
    current_balance: int = Field(..., description="Current available points")


class LoyaltyTransactionSummary(BaseModel):
    """Summary of a loyalty transaction for history"""
    event_type: LoyaltyEventType
    points: int
    description: Optional[str]
    reference_type: Optional[LoyaltyReferenceType]
    created_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class PointsCalculationRequest(BaseModel):
    """Request model for calculating points from appointment"""
    appointment_total: float = Field(..., gt=0, description="Appointment total amount")
    salon_point_rate: float = Field(..., gt=0, description="Salon's points per dollar rate")


class PointsCalculationResponse(BaseModel):
    """Response model for points calculation"""
    points_earned: int = Field(..., description="Points to be awarded")
    calculation_details: dict = Field(..., description="Breakdown of calculation")


class LoyaltyRedemptionRequest(BaseModel):
    """Request model for redeeming loyalty points"""
    points_to_redeem: int = Field(..., gt=0, description="Number of points to redeem")
    benefit_id: Optional[UUID] = Field(None, description="Specific benefit being redeemed")
    description: Optional[str] = Field(None, description="Redemption description")


class LoyaltyRedemptionResponse(BaseModel):
    """Response model for loyalty redemption"""
    points_redeemed: int = Field(..., description="Points that were redeemed")
    discount_amount: float = Field(..., description="Dollar discount applied")
    new_balance: int = Field(..., description="Remaining point balance")
    transaction_id: UUID = Field(..., description="Loyalty event ID for this redemption")

    class Config:
        json_encoders = {
            UUID: str
        }