"""Salon management endpoints"""

from typing import List
from uuid import UUID
from fastapi import APIRouter, HTTPException, status, Depends, Request
from fastapi.responses import JSONResponse

from src.lib.auth_middleware import get_current_user, require_role, UserContext
from src.services.salon_service import SalonService
from src.models.salon import (
    SalonCreate, SalonUpdate, Salon, SalonResponse
)
from src.models.business_hours import (
    BusinessHoursCreate, BusinessHours
)
from src.models.employee import (
    EmployeeCreateByOwner, Employee
)
from src.services.employee_service import EmployeeService

router = APIRouter(prefix="/v1/salons", tags=["salons"])
salon_service = SalonService()
employee_service = EmployeeService()


@router.post(
    "",
    response_model=Salon,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new salon",
    description="Create a new salon. Only salon owners can create salons."
)
@require_role("salon_owner")
async def create_salon_endpoint( # Cambié el nombre a create_salon_endpoint para evitar confusión
    salon_data: SalonCreate,
    request: Request, # Mantén esto si lo necesitas para algo más, pero no para el tenant_id aquí
    current_user: UserContext = Depends(get_current_user)
):
    """Create a new salon"""
    try:
        # ¡EL CAMBIO CLAVE ESTÁ AQUÍ!
        # Le pasamos current_user.user_id como el tenant_id al servicio
        salon = await salon_service.create_salon(
            salon_data,
            owner_id=current_user.user_id,
            tenant_id=current_user.user_id # <--- ¡Aquí está la modificación!
        )
        return salon
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        # Es buena idea loggear el error completo aquí también para depuración
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error in create_salon_endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create salon"
        )


@router.get(
    "/{salon_id}",
    response_model=Salon,
    summary="Get salon by ID",
    description="Get salon information by ID. Accessible by salon owners and employees."
)
async def get_salon(
    salon_id: UUID,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get salon by ID"""
    try:
        salon = await salon_service.get_salon_by_id(str(salon_id), current_user.user_id)

        if not salon:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Salon not found"
            )

        return salon
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve salon"
        )


@router.get(
    "/{salon_id}/details",
    response_model=SalonResponse,
    summary="Get salon with details",
    description="Get salon with business hours and statistics. Owner and employee access only."
)
async def get_salon_details(
    salon_id: str,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get salon with full details"""
    try:
        salon_details = await salon_service.get_salon_with_details(salon_id, current_user.user_id)

        if not salon_details:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Salon not found"
            )

        return salon_details
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve salon details"
        )


@router.put(
    "/{salon_id}",
    response_model=Salon,
    summary="Update salon",
    description="Update salon information. Only salon owners can update salons."
)
@require_role("salon_owner")
async def update_salon(
    salon_id: str,
    salon_data: SalonUpdate,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Update salon information"""
    try:
        salon = await salon_service.update_salon(salon_id, salon_data, current_user.user_id)

        if not salon:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Salon not found"
            )

        return salon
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
            detail="Failed to update salon"
        )


@router.get(
    "/code/{salon_code}",
    response_model=Salon,
    summary="Get salon by unique code",
    description="Get salon information using unique code. Used for client registration."
)
async def get_salon_by_code(
    salon_code: str,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get salon by unique code"""
    try:
        salon = await salon_service.get_salon_by_code(salon_code)

        if not salon:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No salon found with code '{salon_code}'"
            )

        return salon
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve salon"
        )


@router.post(
    "/{salon_id}/business-hours",
    response_model=List[BusinessHours],
    summary="Set business hours",
    description="Set or update business hours for a salon. Only salon owners can modify business hours."
)
@require_role("salon_owner")
async def set_business_hours(
    salon_id: str,
    business_hours: List[BusinessHoursCreate],
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Set business hours for a salon"""
    try:
        hours = await salon_service.set_business_hours(salon_id, business_hours, current_user.user_id)
        return hours
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to set business hours"
        )


@router.get(
    "/{salon_id}/business-hours",
    response_model=List[BusinessHours],
    summary="Get business hours",
    description="Get business hours for a salon."
)
async def get_business_hours(
    salon_id: str,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get business hours for a salon"""
    try:
        hours = await salon_service.get_business_hours(salon_id, current_user.user_id)
        return hours
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve business hours"
        )


@router.post(
    "/{salon_id}/employees",
    response_model=Employee,
    status_code=status.HTTP_201_CREATED,
    summary="Add employee to salon",
    description="Add an existing user as an employee to the salon using their email. Only salon owners can add employees."
)
@require_role("salon_owner")
async def add_employee_to_salon(
    salon_id: str,
    employee_data: EmployeeCreateByOwner,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Add an employee to the salon by owner"""
    try:
        # Use current_user.user_id as tenant_id or fallback to salon_id
        effective_tenant_id = current_user.tenant_id or current_user.user_id

        employee = await employee_service.add_employee_by_owner(
            employee_data, salon_id, current_user.user_id, effective_tenant_id
        )
        return employee
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error in add_employee_to_salon: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to add employee to salon"
        )