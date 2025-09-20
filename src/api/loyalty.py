"""Loyalty program endpoints"""

from typing import List, Dict, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, status, Depends, Request, Query

from src.lib.auth_middleware import get_current_user, require_any_role, UserContext
from src.services.loyalty_service import LoyaltyService
from src.models.loyalty import (
    LoyaltyBalance, LoyaltyHistoryResponse, LoyaltyRedemptionRequest,
    LoyaltyEvent
)

router = APIRouter(prefix="/v1/loyalty", tags=["loyalty"])
loyalty_service = LoyaltyService()


@router.get(
    "/balance/salon/{salon_id}",
    response_model=LoyaltyBalance,
    summary="Get loyalty balance",
    description="Get current loyalty points balance for a salon."
)
async def get_loyalty_balance(
    salon_id: str,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get loyalty points balance"""
    try:
        # Get client ID first (this should be abstracted in the future)
        from src.services.client_service import ClientService
        client_service = ClientService()

        client = await client_service.get_client_by_user_id(current_user.user_id, salon_id)
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client profile not found for this salon"
            )

        balance = await loyalty_service.get_loyalty_balance(client.id, salon_id, current_user.user_id)
        return balance
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve loyalty balance"
        )


@router.get(
    "/history/salon/{salon_id}",
    response_model=LoyaltyHistoryResponse,
    summary="Get loyalty history",
    description="Get loyalty points transaction history for a salon."
)
async def get_loyalty_history(
    salon_id: str,
    limit: int = Query(50, ge=1, le=200, description="Number of events to return"),
    offset: int = Query(0, ge=0, description="Number of events to skip"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Get loyalty points history"""
    try:
        # Get client ID first
        from src.services.client_service import ClientService
        client_service = ClientService()

        client = await client_service.get_client_by_user_id(current_user.user_id, salon_id)
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client profile not found for this salon"
            )

        history = await loyalty_service.get_loyalty_history(
            client.id, salon_id, current_user.user_id, limit, offset
        )
        return history
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve loyalty history"
        )


@router.post(
    "/redeem/salon/{salon_id}",
    response_model=LoyaltyEvent,
    status_code=status.HTTP_201_CREATED,
    summary="Redeem loyalty points",
    description="Redeem loyalty points for rewards or discounts."
)
async def redeem_loyalty_points(
    salon_id: str,
    redemption_data: LoyaltyRedemptionRequest,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Redeem loyalty points"""
    try:
        # Get client ID first
        from src.services.client_service import ClientService
        client_service = ClientService()

        client = await client_service.get_client_by_user_id(current_user.user_id, salon_id)
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client profile not found for this salon"
            )

        # Update redemption data with client and salon IDs
        redemption_data.client_id = client.id
        redemption_data.salon_id = salon_id

        redemption_event = await loyalty_service.redeem_points(redemption_data, current_user.user_id)
        return redemption_event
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
            detail="Failed to redeem points"
        )


# Admin endpoints for salon owners and employees
@router.get(
    "/stats/salon/{salon_id}",
    response_model=Dict[str, Any],
    summary="Get loyalty program statistics",
    description="Get loyalty program statistics for a salon. Admin access only."
)
@require_any_role(["salon_owner", "employee"])
async def get_loyalty_stats(
    salon_id: str,
    start_date: datetime = Query(..., description="Start date (ISO format)"),
    end_date: datetime = Query(..., description="End date (ISO format)"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Get loyalty program statistics"""
    try:
        if end_date < start_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="End date must be after start date"
            )

        stats = await loyalty_service.get_salon_loyalty_stats(
            salon_id, current_user.user_id, start_date, end_date
        )
        return stats
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve loyalty statistics"
        )


@router.post(
    "/admin/salon/{salon_id}/client/{client_id}/adjust",
    response_model=LoyaltyEvent,
    status_code=status.HTTP_201_CREATED,
    summary="Adjust client points (Admin)",
    description="Manually adjust client loyalty points. Admin access only."
)
@require_any_role(["salon_owner"])
async def adjust_client_points(
    salon_id: str,
    client_id: str,
    points: int = Query(..., description="Points to adjust (positive or negative)"),
    reason: str = Query(..., description="Reason for adjustment"),
    reference_id: str = Query(None, description="Reference ID for the adjustment"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Manually adjust client loyalty points"""
    try:
        if points == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Points adjustment cannot be zero"
            )

        adjustment_event = await loyalty_service.adjust_points(
            client_id, salon_id, points, reason, current_user.user_id, reference_id
        )
        return adjustment_event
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
            detail="Failed to adjust points"
        )


@router.post(
    "/admin/salon/{salon_id}/expire-points",
    response_model=Dict[str, int],
    summary="Expire old points (Admin)",
    description="Expire loyalty points older than specified months. Admin access only."
)
@require_any_role(["salon_owner"])
async def expire_old_points(
    salon_id: str,
    expiration_months: int = Query(12, ge=1, le=60, description="Months after which points expire"),
    request: Request = None,
    current_user: UserContext = Depends(get_current_user)
):
    """Expire old loyalty points"""
    try:
        expired_count = await loyalty_service.expire_old_points(salon_id, expiration_months)
        return {"expired_batches": expired_count}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to expire points"
        )


@router.get(
    "/admin/salon/{salon_id}/client/{client_id}/balance",
    response_model=LoyaltyBalance,
    summary="Get client loyalty balance (Admin)",
    description="Get loyalty balance for any client. Admin access only."
)
@require_any_role(["salon_owner", "employee"])
async def get_client_loyalty_balance(
    salon_id: str,
    client_id: str,
    request: Request,
    current_user: UserContext = Depends(get_current_user)
):
    """Get client loyalty balance (admin view)"""
    try:
        balance = await loyalty_service.get_loyalty_balance(client_id, salon_id, current_user.user_id)
        return balance
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve client loyalty balance"
        )