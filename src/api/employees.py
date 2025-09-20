"""Employee management endpoints"""

from typing import List, Optional
from datetime import date
from fastapi import APIRouter, HTTPException, status, Depends, Request, Query

from src.lib.auth_middleware import get_current_user, require_any_role, UserContext
from src.services.employee_service import EmployeeService
from src.models.employee import (
    EmployeeCreate, EmployeeUpdate, Employee, EmployeeResponse,
    EmployeeAvailabilityUpdate
)
from src.models.business_hours import EmployeeSchedule

router = APIRouter(prefix="/v1/employees", tags=["employees"])
employee_service = EmployeeService()


# EMPLOYEE FLOW OVERVIEW:
# 1. Users create accounts independently (via Supabase Auth)
# 2. Salon owners add employees using POST /v1/salons/{salon_id}/employees with employee email
# 3. Employees can only: view calendar, toggle availability, accept/cancel appointments
# 4. No self-registration endpoints - all managed by salon owners


# CORE EMPLOYEE ENDPOINTS (employees use these)

@router.get(
    "/me",
    response_model=Employee,
    summary="Get my employee profile",
    description="Get employee profile for the current user."
)
@require_any_role(["employee"])
async def get_my_employee_profile(
    salon_id: Optional[str] = Query(None, description="Salon ID filter"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Get employee profile"""
    try:
        employee = await employee_service.get_employee_by_user_id(current_user.user_id, salon_id)

        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Employee profile not found"
            )

        return employee
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve employee profile"
        )


@router.get(
    "/me/salon/{salon_id}",
    response_model=EmployeeResponse,
    summary="Get my employee profile with salon info",
    description="Get employee profile with salon information."
)
@require_any_role(["employee"])
async def get_my_employee_with_salon(
    salon_id: str,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get employee profile with salon information"""
    try:
        employee = await employee_service.get_employee_with_salon(current_user.user_id, salon_id)

        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Employee profile not found for this salon"
            )

        return employee
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve employee profile"
        )


@router.patch(
    "/me/availability",
    response_model=Employee,
    summary="Toggle my availability status (CORE EMPLOYEE FEATURE)",
    description="Toggle availability status for the employee's primary salon. This is the real-time availability feature that employees use."
)
async def toggle_my_availability(
    availability_data: EmployeeAvailabilityUpdate,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Toggle employee availability for primary salon"""
    try:
        # Check if user is an employee - return 404 if not (security by obscurity)
        if not current_user.has_role("employee"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Not found"
            )

        employee = await employee_service.update_availability_simple(
            current_user.user_id, availability_data
        )

        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Employee profile not found"
            )

        return employee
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
            detail="Failed to update availability"
        )


@router.patch(
    "/me/salon/{salon_id}/availability",
    response_model=Employee,
    summary="Update my availability for specific salon",
    description="Toggle availability status for a specific salon. Use when employee works at multiple salons."
)
@require_any_role(["employee"])
async def update_my_availability_for_salon(
    salon_id: str,
    availability_data: EmployeeAvailabilityUpdate,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Update employee availability"""
    try:
        employee = await employee_service.update_availability(
            current_user.user_id, salon_id, availability_data
        )

        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Employee profile not found"
            )

        return employee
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
            detail="Failed to update availability"
        )


@router.put(
    "/me/salon/{salon_id}",
    response_model=Employee,
    summary="Update my employee profile",
    description="Update employee profile information."
)
@require_any_role(["employee"])
async def update_my_employee_profile(
    salon_id: str,
    employee_data: EmployeeUpdate,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Update employee profile"""
    try:
        employee = await employee_service.update_employee_profile(
            current_user.user_id, salon_id, employee_data
        )

        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Employee profile not found"
            )

        return employee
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
            detail="Failed to update employee profile"
        )


@router.get(
    "/me/salon/{salon_id}/schedule",
    response_model=EmployeeSchedule,
    summary="Get my schedule (CORE EMPLOYEE FEATURE)",
    description="Get employee schedule with appointments for a date range. This is how employees view their calendar."
)
@require_any_role(["employee"])
async def get_my_schedule(
    salon_id: str,
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Get employee schedule"""
    try:
        if end_date < start_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="End date must be after start date"
            )

        schedule = await employee_service.get_employee_schedule(
            current_user.user_id, salon_id, start_date, end_date
        )
        return schedule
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
            detail="Failed to retrieve schedule"
        )


# ADMIN ENDPOINTS FOR SALON OWNERS (owners use these)

@router.get(
    "/salon/{salon_id}",
    response_model=List[Employee],
    summary="Get salon employees (OWNER FEATURE)",
    description="Get all employees for a salon. Salon owner access only."
)
@require_any_role(["salon_owner"])
async def get_salon_employees(
    salon_id: str,
    include_unavailable: bool = Query(False, description="Include unavailable employees"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Get all employees for a salon"""
    try:
        employees = await employee_service.get_salon_employees(
            salon_id, current_user.user_id, include_unavailable
        )
        return employees
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve salon employees"
        )


@router.get(
    "/salon/{salon_id}/available",
    response_model=List[Employee],
    summary="Get available employees",
    description="Get currently available employees for a salon."
)
async def get_available_employees(
    salon_id: str,
    service_id: Optional[str] = Query(None, description="Filter by service"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Get available employees"""
    try:
        employees = await employee_service.get_available_employees(
            salon_id, current_user.user_id, service_id
        )
        return employees
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve available employees"
        )