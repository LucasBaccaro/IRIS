"""Business logic services for Beauty Salon Management System

This package contains all business logic services that handle:
- Data validation and business rules
- Database operations through Supabase
- Complex business workflows
- Multi-tenant data isolation
"""

from .salon_service import SalonService
from .employee_service import EmployeeService
from .client_service import ClientService
from .appointment_service import AppointmentService
from .loyalty_service import LoyaltyService

__all__ = [
    "SalonService",
    "EmployeeService",
    "ClientService",
    "AppointmentService",
    "LoyaltyService",
]