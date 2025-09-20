"""Client management endpoints"""

from typing import List, Optional
from datetime import date
from fastapi import APIRouter, HTTPException, status, Depends, Request, Query

from src.lib.auth_middleware import get_current_user, require_any_role, UserContext
from src.services.client_service import ClientService
from src.services.loyalty_service import LoyaltyService
from src.models.client import (
    ClientJoinRequest, ClientUpdate, Client, ClientResponse
)
from src.models.appointment import Appointment
from src.models.loyalty import LoyaltyBalance

router = APIRouter(prefix="/v1/clients", tags=["clients"])
client_service = ClientService()
loyalty_service = LoyaltyService()


@router.post(
    "/join",
    response_model=Client,
    status_code=status.HTTP_201_CREATED,
    summary="Join a salon",
    description="Join a salon using the unique salon code. Creates a client record for the user."
)
async def join_salon(
    join_data: ClientJoinRequest,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Join a salon using unique code"""
    try:
        client = await client_service.join_salon(join_data, current_user.user_id)
        return client
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to join salon"
        )


@router.get(
    "/me",
    response_model=List[ClientResponse],
    summary="Get my salon memberships",
    description="Get all salons where the current user is a client."
)
async def get_my_salons(
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get all salons where user is a client"""
    try:
        client_salons = await client_service.get_client_salons(current_user.user_id)
        return client_salons
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve client salons"
        )


@router.get(
    "/me/salon/{salon_id}",
    response_model=Client,
    summary="Get my client profile for specific salon",
    description="Get client profile information for a specific salon."
)
async def get_my_client_profile(
    salon_id: str,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get client profile for specific salon"""
    try:
        client = await client_service.get_client_by_user_id(current_user.user_id, salon_id)

        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client profile not found for this salon"
            )

        return client
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve client profile"
        )


@router.put(
    "/me/salon/{salon_id}",
    response_model=Client,
    summary="Update my client profile",
    description="Update client profile information for a specific salon."
)
async def update_my_client_profile(
    salon_id: str,
    client_data: ClientUpdate,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Update client profile"""
    try:
        client = await client_service.update_client_profile(salon_id, current_user.user_id, client_data)

        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client profile not found"
            )

        return client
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
            detail="Failed to update client profile"
        )


@router.get(
    "/me/salon/{salon_id}/appointments",
    response_model=List[Appointment],
    summary="Get my appointments",
    description="Get appointments for a specific salon."
)
async def get_my_appointments(
    salon_id: str,
    request: Request,
    include_past: bool = Query(False, description="Include past appointments"),
    current_user: UserContext = Depends(get_current_user)
):
    """Get client appointments"""
    try:
        appointments = await client_service.get_client_appointments(
            current_user.user_id, salon_id, include_past
        )
        return appointments
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve appointments"
        )


@router.get(
    "/me/salon/{salon_id}/loyalty",
    response_model=LoyaltyBalance,
    summary="Get my loyalty balance",
    description="Get current loyalty points balance for a specific salon."
)
async def get_my_loyalty_balance(
    salon_id: str,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get loyalty balance"""
    try:
        balance = await client_service.get_client_loyalty_balance(current_user.user_id, salon_id)
        return balance
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve loyalty balance"
        )


# Admin endpoints for salon owners and employees
@router.get(
    "/salon/{salon_id}",
    response_model=List[Client],
    summary="Get salon clients",
    description="Get all clients for a salon. Admin access only."
)
@require_any_role(["salon_owner", "employee"])
async def get_salon_clients(
    salon_id: str,
    request: Request,
    limit: int = Query(100, ge=1, le=500, description="Number of clients to return"),
    offset: int = Query(0, ge=0, description="Number of clients to skip"),
    current_user: UserContext = Depends(get_current_user)
):
    """Get all clients for a salon"""
    try:
        clients = await client_service.get_salon_clients(salon_id, current_user.user_id, limit, offset)
        return clients
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve salon clients"
        )


@router.get(
    "/salon/{salon_id}/search",
    response_model=List[Client],
    summary="Search salon clients",
    description="Search clients by name, email, or phone. Admin access only."
)
@require_any_role(["salon_owner", "employee"])
async def search_salon_clients(
    salon_id: str,
    q: str = Query(..., min_length=2, description="Search term"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Search clients"""
    try:
        clients = await client_service.search_clients(salon_id, current_user.user_id, q)
        return clients
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search clients"
        )