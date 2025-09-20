"""Service management endpoints"""

from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, HTTPException, status, Depends, Request, Query

from src.lib.auth_middleware import get_current_user, require_role, UserContext
from src.services.service_service import ServiceService
from src.models.service import (
    ServiceCreate, ServiceUpdate, Service, ServiceSummary
)

router = APIRouter(prefix="/v1/services", tags=["services"])
service_service = ServiceService()


@router.post(
    "/salon/{salon_id}",
    response_model=Service,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new service",
    description="Create a new service for a salon. Only salon owners can create services."
)
@require_role("salon_owner")
async def create_service(
    salon_id: str,
    service_data: ServiceCreate,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Create a new service for a salon"""
    try:
        service = await service_service.create_service(
            service_data, salon_id, current_user.user_id, current_user.tenant_id
        )
        return service
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create service"
        )


@router.get(
    "/salon/{salon_id}",
    response_model=List[ServiceSummary],
    summary="Get salon services",
    description="Get all services for a salon. Accessible by salon owners, employees, and clients."
)
async def get_salon_services(
    salon_id: str,
    include_inactive: bool = Query(False, description="Include inactive services"),
    category: Optional[str] = Query(None, description="Filter by category"),
    search: Optional[str] = Query(None, description="Search by name or description"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Get all services for a salon"""
    try:
        # If search term provided, use search
        if search:
            services = await service_service.search_services(salon_id, search, current_user.user_id)
        # If category filter provided, use category filter
        elif category:
            services = await service_service.get_services_by_category(salon_id, category, current_user.user_id)
        # Otherwise, get all services
        else:
            services = await service_service.get_salon_services(salon_id, current_user.user_id, include_inactive)

        return services
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve services"
        )


@router.get(
    "/{service_id}",
    response_model=Service,
    summary="Get service by ID",
    description="Get service information by ID. Accessible by salon owners and employees."
)
async def get_service(
    service_id: UUID,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get service by ID"""
    try:
        service = await service_service.get_service_by_id(str(service_id), current_user.user_id)

        if not service:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Service not found"
            )

        return service
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve service"
        )


@router.put(
    "/{service_id}",
    response_model=Service,
    summary="Update service",
    description="Update service information. Only salon owners can update services."
)
@require_role("salon_owner")
async def update_service(
    service_id: UUID,
    service_data: ServiceUpdate,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Update service information"""
    try:
        service = await service_service.update_service(str(service_id), service_data, current_user.user_id)

        if not service:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Service not found"
            )

        return service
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
            detail="Failed to update service"
        )


@router.delete(
    "/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete service",
    description="Soft delete service (mark as inactive). Only salon owners can delete services."
)
@require_role("salon_owner")
async def delete_service(
    service_id: UUID,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Soft delete service"""
    try:
        deleted = await service_service.delete_service(str(service_id), current_user.user_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Service not found"
            )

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
            detail="Failed to delete service"
        )


# Alternative endpoint for getting services by salon ID with different path structure
@router.get(
    "/salon/{salon_id}/categories",
    response_model=List[str],
    summary="Get service categories",
    description="Get list of service categories available in the salon."
)
async def get_service_categories(
    salon_id: str,
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Get available service categories for a salon"""
    try:
        services = await service_service.get_salon_services(salon_id, current_user.user_id, False)

        # Extract unique categories
        categories = list(set(service.category for service in services))
        categories.sort()

        return categories
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve service categories"
        )