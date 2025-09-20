"""Data models for Beauty Salon Management Backend

All Pydantic models for entities, requests, and responses.
Models include comprehensive validation and proper type hints.
"""

# Core entity models
from .salon import (
    Salon,
    SalonCreate,
    SalonUpdate,
    SalonResponse,
    SalonSummary
)

from .employee import (
    Employee,
    EmployeeCreate,
    EmployeeUpdate,
    EmployeeResponse,
    EmployeeAvailabilityUpdate,
    EmployeeAvailabilityResponse,
    EmployeeSummary
)

from .client import (
    Client,
    ClientJoinRequest,
    ClientUpdate,
    ClientResponse,
    ClientMultiSalonResponse,
    ClientSummary
)

from .service import (
    Service,
    ServiceCreate,
    ServiceUpdate,
    ServiceResponse,
    ServiceSummary,
    ServiceWithAvailability
)

from .appointment import (
    Appointment,
    AppointmentCreate,
    AppointmentUpdate,
    AppointmentResponse,
    AppointmentStatus,
    AppointmentConflictError,
    ConflictDetails,
    TimeSlot,
    AppointmentSummary,
    DailySchedule
)

from .loyalty import (
    LoyaltyEvent,
    LoyaltyEventCreate,
    LoyaltyEventType,
    LoyaltyBalance,
    LoyaltyBalanceResponse,
    LoyaltyHistoryResponse,
    LoyaltyTransactionSummary,
    PointsCalculationRequest,
    PointsCalculationResponse,
    LoyaltyRedemptionRequest,
    LoyaltyRedemptionResponse
)

from .business_hours import (
    BusinessHours,
    BusinessHoursCreate,
    BusinessHoursUpdate,
    EmployeeSchedule,
    EmployeeScheduleCreate,
    EmployeeScheduleUpdate,
    WeeklySchedule,
    ScheduleConflictError,
    DayScheduleSummary
)

__all__ = [
    # Salon models
    "Salon", "SalonCreate", "SalonUpdate", "SalonResponse", "SalonSummary",

    # Employee models
    "Employee", "EmployeeCreate", "EmployeeUpdate", "EmployeeResponse",
    "EmployeeAvailabilityUpdate", "EmployeeAvailabilityResponse", "EmployeeSummary",

    # Client models
    "Client", "ClientJoinRequest", "ClientUpdate", "ClientResponse",
    "ClientMultiSalonResponse", "ClientSummary",

    # Service models
    "Service", "ServiceCreate", "ServiceUpdate", "ServiceResponse",
    "ServiceSummary", "ServiceWithAvailability",

    # Appointment models
    "Appointment", "AppointmentCreate", "AppointmentUpdate", "AppointmentResponse",
    "AppointmentStatus", "AppointmentConflictError", "ConflictDetails",
    "TimeSlot", "AppointmentSummary", "DailySchedule",

    # Loyalty models
    "LoyaltyEvent", "LoyaltyEventCreate", "LoyaltyEventType",
    "LoyaltyBalance", "LoyaltyBalanceResponse", "LoyaltyHistoryResponse",
    "LoyaltyTransactionSummary", "PointsCalculationRequest", "PointsCalculationResponse",
    "LoyaltyRedemptionRequest", "LoyaltyRedemptionResponse",

    # Schedule models
    "BusinessHours", "BusinessHoursCreate", "BusinessHoursUpdate",
    "EmployeeSchedule", "EmployeeScheduleCreate", "EmployeeScheduleUpdate",
    "WeeklySchedule", "ScheduleConflictError", "DayScheduleSummary"
]