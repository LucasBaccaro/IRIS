"""Loyalty points management service"""

import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from decimal import Decimal

from src.lib.supabase_client import supabase_client
from src.models.loyalty import (
    LoyaltyEventCreate, LoyaltyEvent, LoyaltyBalance,
    LoyaltyEventType, LoyaltyHistoryResponse, LoyaltyRedemptionRequest
)

logger = logging.getLogger(__name__)


class LoyaltyService:
    """Service for managing loyalty points using event sourcing"""

    def __init__(self):
        self.client = supabase_client
        # Standard points calculation: 1 point per $1 spent
        self.points_per_dollar = 1
        # Standard redemption rate: 100 points = $10
        self.redemption_rate = 0.10

    async def award_points_for_appointment(self, appointment_id: str, client_id: str, salon_id: str, amount_spent: float, user_id: str) -> LoyaltyEvent:
        """Award loyalty points for a completed appointment"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Calculate points earned
            points_earned = int(amount_spent * self.points_per_dollar)

            # Create loyalty event
            event_data = LoyaltyEventCreate(
                client_id=client_id,
                salon_id=salon_id,
                event_type=LoyaltyEventType.EARNED,
                points=points_earned,
                description=f"Points earned for appointment",
                reference_id=appointment_id,
                reference_type="appointment"
            )

            return await self.create_loyalty_event(event_data, user_id)

        except Exception as e:
            logger.error(f"Error awarding points for appointment: {e}")
            raise

    async def redeem_points(self, redemption_data: LoyaltyRedemptionRequest, user_id: str) -> LoyaltyEvent:
        """Redeem loyalty points"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Check current balance
            balance = await self.get_loyalty_balance(redemption_data.client_id, redemption_data.salon_id, user_id)

            if balance.current_balance < redemption_data.points_to_redeem:
                raise ValueError(f"Insufficient points. Current balance: {balance.current_balance}, requested: {redemption_data.points_to_redeem}")

            # Calculate redemption value
            redemption_value = redemption_data.points_to_redeem * self.redemption_rate

            # Create redemption event
            event_data = LoyaltyEventCreate(
                client_id=redemption_data.client_id,
                salon_id=redemption_data.salon_id,
                event_type=LoyaltyEventType.REDEEMED,
                points=redemption_data.points_to_redeem,
                description=f"Points redeemed for ${redemption_value:.2f}",
                reference_id=redemption_data.reference_id,
                reference_type=redemption_data.reference_type or "manual_redemption"
            )

            return await self.create_loyalty_event(event_data, user_id)

        except Exception as e:
            logger.error(f"Error redeeming points: {e}")
            raise

    async def create_loyalty_event(self, event_data: LoyaltyEventCreate, user_id: str) -> LoyaltyEvent:
        """Create a new loyalty event (low-level function)"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Prepare event data
            event_dict = event_data.model_dump()
            event_dict.update({
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            })

            # Insert loyalty event
            result = self.client.client.table("loyalty_events").insert(event_dict).execute()

            if not result.data:
                raise RuntimeError("Failed to create loyalty event")

            event_record = result.data[0]
            logger.info(f"Created loyalty event {event_record['id']} - {event_data.event_type.value} {event_data.points} points")

            return LoyaltyEvent(**event_record)

        except Exception as e:
            logger.error(f"Error creating loyalty event: {e}")
            raise

    async def get_loyalty_balance(self, client_id: str, salon_id: str, user_id: str) -> LoyaltyBalance:
        """Get current loyalty points balance using event sourcing"""
        try:
            if not self.client.client:
                return LoyaltyBalance(
                    client_id=client_id,
                    salon_id=salon_id,
                    current_balance=0,
                    total_earned=0,
                    total_redeemed=0,
                    last_activity=None
                )

            # Get all loyalty events for client in salon
            events_result = self.client.client.table("loyalty_events").select("*").eq("client_id", client_id).eq("salon_id", salon_id).order("created_at", desc=False).execute()

            total_earned = 0
            total_redeemed = 0
            last_activity = None

            for event in events_result.data:
                if event["event_type"] == LoyaltyEventType.EARNED.value:
                    total_earned += event["points"]
                elif event["event_type"] == LoyaltyEventType.REDEEMED.value:
                    total_redeemed += event["points"]
                elif event["event_type"] == LoyaltyEventType.EXPIRED.value:
                    # Handle expired points (subtract from earned)
                    total_earned -= event["points"]

                # Update last activity
                event_date = datetime.fromisoformat(event["created_at"])
                if not last_activity or event_date > last_activity:
                    last_activity = event_date

            current_balance = total_earned - total_redeemed

            return LoyaltyBalance(
                client_id=client_id,
                salon_id=salon_id,
                current_balance=current_balance,
                total_earned=total_earned,
                total_redeemed=total_redeemed,
                last_activity=last_activity
            )

        except Exception as e:
            logger.error(f"Error getting loyalty balance: {e}")
            raise

    async def get_loyalty_history(self, client_id: str, salon_id: str, user_id: str, limit: int = 50, offset: int = 0) -> LoyaltyHistoryResponse:
        """Get loyalty points history"""
        try:
            if not self.client.client:
                return LoyaltyHistoryResponse(
                    client_id=client_id,
                    salon_id=salon_id,
                    events=[],
                    total_events=0,
                    current_balance=0
                )

            # Get loyalty events with pagination
            events_result = self.client.client.table("loyalty_events").select("*").eq("client_id", client_id).eq("salon_id", salon_id).order("created_at", desc=True).limit(limit).offset(offset).execute()

            # Get total count
            count_result = self.client.client.table("loyalty_events").select("id", count="exact").eq("client_id", client_id).eq("salon_id", salon_id).execute()

            events = [LoyaltyEvent(**event) for event in events_result.data]
            total_events = count_result.count or 0

            # Get current balance
            balance = await self.get_loyalty_balance(client_id, salon_id, user_id)

            return LoyaltyHistoryResponse(
                client_id=client_id,
                salon_id=salon_id,
                events=events,
                total_events=total_events,
                current_balance=balance.current_balance
            )

        except Exception as e:
            logger.error(f"Error getting loyalty history: {e}")
            raise

    async def expire_old_points(self, salon_id: str, expiration_months: int = 12) -> int:
        """Expire points that are older than specified months"""
        try:
            if not self.client.client:
                return 0

            # Calculate expiration date
            expiration_date = datetime.utcnow() - timedelta(days=expiration_months * 30)

            # Find earned points that are eligible for expiration
            old_events_result = self.client.client.table("loyalty_events").select("*").eq("salon_id", salon_id).eq("event_type", LoyaltyEventType.EARNED.value).lt("created_at", expiration_date.isoformat()).execute()

            expired_count = 0

            for old_event in old_events_result.data:
                client_id = old_event["client_id"]
                points_to_expire = old_event["points"]

                # Check if these points have already been redeemed or expired
                subsequent_events = self.client.client.table("loyalty_events").select("*").eq("client_id", client_id).eq("salon_id", salon_id).gt("created_at", old_event["created_at"]).order("created_at").execute()

                # Calculate if points are still available
                points_remaining = points_to_expire
                for subsequent in subsequent_events.data:
                    if subsequent["event_type"] == LoyaltyEventType.REDEEMED.value:
                        points_remaining -= subsequent["points"]
                    elif subsequent["event_type"] == LoyaltyEventType.EXPIRED.value:
                        points_remaining -= subsequent["points"]

                # If points remain, expire them
                if points_remaining > 0:
                    expiration_event = LoyaltyEventCreate(
                        client_id=client_id,
                        salon_id=salon_id,
                        event_type=LoyaltyEventType.EXPIRED,
                        points=points_remaining,
                        description=f"Points expired after {expiration_months} months",
                        reference_id=old_event["id"],
                        reference_type="expiration"
                    )

                    await self.create_loyalty_event(expiration_event, "system")
                    expired_count += 1

            logger.info(f"Expired {expired_count} point batches in salon {salon_id}")
            return expired_count

        except Exception as e:
            logger.error(f"Error expiring old points: {e}")
            return 0

    async def get_salon_loyalty_stats(self, salon_id: str, user_id: str, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Get loyalty program statistics for a salon"""
        try:
            if not self.client.client:
                return {
                    "total_points_awarded": 0,
                    "total_points_redeemed": 0,
                    "total_points_expired": 0,
                    "active_clients": 0,
                    "average_balance": 0.0,
                    "redemption_rate": 0.0
                }

            # Get events in date range
            events_result = self.client.client.table("loyalty_events").select("*").eq("salon_id", salon_id).gte("created_at", start_date.isoformat()).lte("created_at", end_date.isoformat()).execute()

            total_points_awarded = 0
            total_points_redeemed = 0
            total_points_expired = 0
            active_clients = set()

            for event in events_result.data:
                active_clients.add(event["client_id"])

                if event["event_type"] == LoyaltyEventType.EARNED.value:
                    total_points_awarded += event["points"]
                elif event["event_type"] == LoyaltyEventType.REDEEMED.value:
                    total_points_redeemed += event["points"]
                elif event["event_type"] == LoyaltyEventType.EXPIRED.value:
                    total_points_expired += event["points"]

            # Calculate redemption rate
            redemption_rate = (total_points_redeemed / total_points_awarded * 100) if total_points_awarded > 0 else 0.0

            # Get current balances for average calculation
            total_balance = 0
            client_count = len(active_clients)

            for client_id in active_clients:
                balance = await self.get_loyalty_balance(client_id, salon_id, user_id)
                total_balance += balance.current_balance

            average_balance = total_balance / client_count if client_count > 0 else 0.0

            return {
                "total_points_awarded": total_points_awarded,
                "total_points_redeemed": total_points_redeemed,
                "total_points_expired": total_points_expired,
                "active_clients": client_count,
                "average_balance": average_balance,
                "redemption_rate": redemption_rate
            }

        except Exception as e:
            logger.error(f"Error getting salon loyalty stats: {e}")
            return {"error": str(e)}

    async def adjust_points(self, client_id: str, salon_id: str, points: int, reason: str, user_id: str, reference_id: Optional[str] = None) -> LoyaltyEvent:
        """Manual points adjustment (admin function)"""
        try:
            event_type = LoyaltyEventType.EARNED if points > 0 else LoyaltyEventType.ADJUSTMENT

            event_data = LoyaltyEventCreate(
                client_id=client_id,
                salon_id=salon_id,
                event_type=event_type,
                points=abs(points),
                description=f"Manual adjustment: {reason}",
                reference_id=reference_id,
                reference_type="manual_adjustment"
            )

            return await self.create_loyalty_event(event_data, user_id)

        except Exception as e:
            logger.error(f"Error adjusting points: {e}")
            raise