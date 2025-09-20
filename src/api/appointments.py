"""Appointment management endpoints"""

from typing import List, Optional, Dict, Any
from datetime import date, datetime
from fastapi import APIRouter, HTTPException, status, Depends, Request, Query

from src.lib.auth_middleware import get_current_user, require_any_role, UserContext
from src.services.appointment_service import AppointmentService
from src.models.appointment import (
    AppointmentCreate, AppointmentUpdate, Appointment, AppointmentResponse
)

router = APIRouter(prefix="/v1/appointments", tags=["appointments"])
appointment_service = AppointmentService()


@router.post(
    "",
    response_model=Appointment,
    status_code=status.HTTP_201_CREATED,
    summary="Create appointment",
    description="Create a new appointment. Validates for conflicts and business rules."
)
async def create_appointment(
    appointment_data: AppointmentCreate,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Create a new appointment"""
    try:
        appointment = await appointment_service.create_appointment(appointment_data, current_user.user_id)
        return appointment
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create appointment"
        )


@router.get(
    "",
    response_model=List[Appointment],
    summary="Get appointments",
    description="Get appointments for a date range, optionally filtered by salon, employee, or client."
)
async def get_appointments(
    salon_id: str = Query(..., description="Salon ID"),
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
    employee_id: Optional[str] = Query(None, description="Filter by employee"),
    client_id: Optional[str] = Query(None, description="Filter by client"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Get appointments by date range"""
    try:
        if end_date < start_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="End date must be after start date"
            )

        appointments = await appointment_service.get_appointments_by_date_range(
            salon_id, start_date, end_date, current_user.user_id, employee_id, client_id
        )
        return appointments
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve appointments"
        )


@router.get(
    "/{appointment_id}",
    response_model=Appointment,
    summary="Get appointment by ID",
    description="Get appointment details by ID."
)
async def get_appointment(
    appointment_id: str,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get appointment by ID"""
    try:
        appointment = await appointment_service.get_appointment_by_id(appointment_id, current_user.user_id)

        if not appointment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Appointment not found"
            )

        return appointment
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve appointment"
        )


@router.get(
    "/{appointment_id}/details",
    response_model=AppointmentResponse,
    summary="Get appointment with full details",
    description="Get appointment with client, employee, service, and salon information."
)
async def get_appointment_details(
    appointment_id: str,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get appointment with full details"""
    try:
        appointment = await appointment_service.get_appointment_with_details(appointment_id, current_user.user_id)

        if not appointment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Appointment not found"
            )

        return appointment
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve appointment details"
        )


@router.patch(
    "/{appointment_id}/status",
    response_model=Appointment,
    summary="Update appointment status",
    description="Update appointment status (confirmed, in_progress, completed, cancelled, no_show)."
)
@require_any_role(["salon_owner", "employee"])
async def update_appointment_status(
    appointment_id: str,
    status_data: AppointmentUpdate,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Update appointment status"""
    try:
        appointment = await appointment_service.update_appointment_status(
            appointment_id, status_data, current_user.user_id
        )

        if not appointment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Appointment not found"
            )

        return appointment
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update appointment status"
        )


@router.patch(
    "/{appointment_id}/reschedule",
    response_model=Appointment,
    summary="Reschedule appointment",
    description="Reschedule an appointment to a new time. Validates for conflicts."
)
async def reschedule_appointment(
    appointment_id: str,
    new_time: datetime,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Reschedule appointment"""
    try:
        appointment = await appointment_service.reschedule_appointment(
            appointment_id, new_time, current_user.user_id
        )

        if not appointment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Appointment not found"
            )

        return appointment
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reschedule appointment"
        )


@router.get(
    "/availability/slots",
    response_model=List[Dict[str, Any]],
    summary="Get available time slots",
    description="Get available time slots for booking an appointment."
)
async def get_available_slots(
    salon_id: str = Query(..., description="Salon ID"),
    employee_id: str = Query(..., description="Employee ID"),
    service_id: str = Query(..., description="Service ID"),
    target_date: date = Query(..., description="Target date (YYYY-MM-DD)"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Get available time slots"""
    try:
        slots = await appointment_service.get_available_time_slots(
            salon_id, employee_id, service_id, target_date, current_user.user_id
        )
        return slots
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve available slots"
        )


@router.post(
    "/conflicts/check",
    response_model=List[str],
    summary="Check appointment conflicts",
    description="Check for conflicts before creating an appointment."
)
async def check_appointment_conflicts(
    appointment_data: AppointmentCreate,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Check for appointment conflicts"""
    try:
        conflicts = await appointment_service.check_appointment_conflicts(appointment_data)
        return [conflict.value for conflict in conflicts]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to check conflicts"
        )


# Statistics and reporting endpoints
@router.get(
    "/stats/salon/{salon_id}",
    response_model=Dict[str, Any],
    summary="Get appointment statistics",
    description="Get appointment statistics for a salon within a date range. Admin access only."
)
@require_any_role(["salon_owner", "employee"])
async def get_appointment_stats(
    salon_id: str,
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Get appointment statistics"""
    try:
        if end_date < start_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="End date must be after start date"
            )

        stats = await appointment_service.get_appointment_stats(
            salon_id, start_date, end_date, current_user.user_id
        )
        return stats
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve appointment statistics"
        )