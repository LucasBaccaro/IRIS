"""Client management service"""

import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, date, timedelta

from src.lib.supabase_client import supabase_client
from src.models.client import (
    ClientJoinRequest, ClientUpdate, Client, ClientResponse
)
from src.models.appointment import Appointment
from src.models.loyalty import LoyaltyBalance

logger = logging.getLogger(__name__)


class ClientService:
    """Service for managing client operations"""

    def __init__(self):
        self.client = supabase_client

    async def join_salon(self, join_data: ClientJoinRequest, user_id: str) -> Client:
        """Join a salon using unique code"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Find salon by unique code
            salon_result = self.client.client.table("salons").select("id, name").eq("unique_code", join_data.salon_code.upper()).execute()

            if not salon_result.data:
                raise ValueError(f"Salon with code '{join_data.salon_code}' not found")

            salon_id = salon_result.data[0]["id"]
            salon_name = salon_result.data[0]["name"]

            # Check if user is already a client of this salon
            existing_result = self.client.client.table("clients").select("id").eq("user_id", user_id).eq("salon_id", salon_id).execute()

            if existing_result.data:
                raise ValueError(f"You are already a client of {salon_name}")

            # Prepare client data
            client_dict = {
                "user_id": user_id,
                "salon_id": salon_id,
                "name": join_data.name,
                "phone": join_data.phone,
                "email": join_data.email,
                "preferences": join_data.preferences or {},
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            }

            # Insert client
            result = self.client.client.table("clients").insert(client_dict).execute()

            if not result.data:
                raise RuntimeError("Failed to join salon")

            client_record = result.data[0]
            logger.info(f"Client {user_id} joined salon {salon_id}")

            return Client(**client_record)

        except Exception as e:
            logger.error(f"Error joining salon: {e}")
            raise

    async def get_client_by_user_id(self, user_id: str, salon_id: Optional[str] = None) -> Optional[Client]:
        """Get client record by user ID"""
        try:
            if not self.client.client:
                return None

            query = self.client.client.table("clients").select("*").eq("user_id", user_id)

            if salon_id:
                query = query.eq("salon_id", salon_id)

            result = query.execute()

            if not result.data:
                return None

            return Client(**result.data[0])

        except Exception as e:
            logger.error(f"Error getting client for user {user_id}: {e}")
            return None

    async def get_client_salons(self, user_id: str) -> List[ClientResponse]:
        """Get all salons where user is a client"""
        try:
            if not self.client.client:
                return []

            # Get clients with salon information
            result = self.client.client.table("clients").select(
                "*, salons(id, name, address, phone, email, unique_code)"
            ).eq("user_id", user_id).execute()

            clients_with_salons = []
            for client_data in result.data:
                salon_data = client_data.pop("salons")
                client_with_salon = ClientResponse(
                    **client_data,
                    salon=salon_data
                )
                clients_with_salons.append(client_with_salon)

            return clients_with_salons

        except Exception as e:
            logger.error(f"Error getting client salons: {e}")
            return []

    async def update_client_profile(self, user_id: str, salon_id: str, client_data: ClientUpdate) -> Optional[Client]:
        """Update client profile information"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Prepare update data
            update_dict = client_data.model_dump(exclude_unset=True)
            update_dict["updated_at"] = datetime.utcnow().isoformat()

            # Update client
            result = self.client.client.table("clients").update(update_dict).eq("user_id", user_id).eq("salon_id", salon_id).execute()

            if not result.data:
                return None

            logger.info(f"Updated client profile {user_id} in salon {salon_id}")
            return Client(**result.data[0])

        except Exception as e:
            logger.error(f"Error updating client profile: {e}")
            raise

    async def get_client_appointments(self, user_id: str, salon_id: str, include_past: bool = False) -> List[Appointment]:
        """Get client appointments"""
        try:
            if not self.client.client:
                return []

            # Get client ID
            client_result = self.client.client.table("clients").select("id").eq("user_id", user_id).eq("salon_id", salon_id).execute()

            if not client_result.data:
                return []

            client_id = client_result.data[0]["id"]

            # Build query
            query = self.client.client.table("appointments").select(
                "*, employees(name, phone), services(name, duration_minutes, price)"
            ).eq("client_id", client_id)

            if not include_past:
                query = query.gte("scheduled_at", datetime.utcnow().isoformat())

            result = query.order("scheduled_at").execute()

            appointments = []
            for apt_data in result.data:
                # Extract related data
                employee_data = apt_data.pop("employees", {})
                service_data = apt_data.pop("services", {})

                # Parse appointment
                appointment = Appointment(**apt_data)
                appointments.append(appointment)

            return appointments

        except Exception as e:
            logger.error(f"Error getting client appointments: {e}")
            return []

    async def get_client_loyalty_balance(self, user_id: str, salon_id: str) -> LoyaltyBalance:
        """Get client loyalty points balance"""
        try:
            if not self.client.client:
                return LoyaltyBalance(
                    client_id="",
                    salon_id=salon_id,
                    current_balance=0,
                    total_earned=0,
                    total_redeemed=0,
                    last_activity=None
                )

            # Get client ID
            client_result = self.client.client.table("clients").select("id").eq("user_id", user_id).eq("salon_id", salon_id).execute()

            if not client_result.data:
                raise ValueError("Client not found")

            client_id = client_result.data[0]["id"]

            # Get loyalty events
            events_result = self.client.client.table("loyalty_events").select("*").eq("client_id", client_id).order("created_at", desc=False).execute()

            total_earned = 0
            total_redeemed = 0
            last_activity = None

            for event in events_result.data:
                if event["event_type"] == "earned":
                    total_earned += event["points"]
                elif event["event_type"] == "redeemed":
                    total_redeemed += event["points"]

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

    async def get_salon_clients(self, salon_id: str, user_id: str, limit: int = 100, offset: int = 0) -> List[Client]:
        """Get all clients for a salon (admin only)"""
        try:
            if not self.client.client:
                return []

            result = self.client.client.table("clients").select("*").eq("salon_id", salon_id).order("created_at", desc=True).limit(limit).offset(offset).execute()

            return [Client(**client) for client in result.data]

        except Exception as e:
            logger.error(f"Error getting salon clients: {e}")
            return []

    async def search_clients(self, salon_id: str, user_id: str, search_term: str) -> List[Client]:
        """Search clients by name, email, or phone"""
        try:
            if not self.client.client:
                return []

            # Search in name, email, and phone fields
            result = self.client.client.table("clients").select("*").eq("salon_id", salon_id).or_(
                f"name.ilike.%{search_term}%,email.ilike.%{search_term}%,phone.ilike.%{search_term}%"
            ).order("name").execute()

            return [Client(**client) for client in result.data]

        except Exception as e:
            logger.error(f"Error searching clients: {e}")
            return []

    async def get_client_history(self, user_id: str, salon_id: str, start_date: date, end_date: date) -> Dict[str, Any]:
        """Get client appointment and loyalty history"""
        try:
            if not self.client.client:
                return {
                    "appointments": [],
                    "loyalty_events": [],
                    "summary": {
                        "total_appointments": 0,
                        "total_spent": 0.0,
                        "points_earned": 0,
                        "points_redeemed": 0
                    }
                }

            # Get client ID
            client_result = self.client.client.table("clients").select("id").eq("user_id", user_id).eq("salon_id", salon_id).execute()

            if not client_result.data:
                return {"error": "Client not found"}

            client_id = client_result.data[0]["id"]

            # Get appointments in date range
            appointments_result = self.client.client.table("appointments").select(
                "*, employees(name), services(name, price, duration_minutes)"
            ).eq("client_id", client_id).gte("scheduled_at", start_date.isoformat()).lte("scheduled_at", (end_date + timedelta(days=1)).isoformat()).order("scheduled_at", desc=True).execute()

            # Get loyalty events in date range
            loyalty_result = self.client.client.table("loyalty_events").select("*").eq("client_id", client_id).gte("created_at", start_date.isoformat()).lte("created_at", (end_date + timedelta(days=1)).isoformat()).order("created_at", desc=True).execute()

            # Calculate summary
            total_appointments = len(appointments_result.data)
            total_spent = 0.0
            points_earned = 0
            points_redeemed = 0

            for apt in appointments_result.data:
                if apt.get("status") == "completed" and apt.get("services"):
                    total_spent += apt["services"].get("price", 0.0)

            for event in loyalty_result.data:
                if event["event_type"] == "earned":
                    points_earned += event["points"]
                elif event["event_type"] == "redeemed":
                    points_redeemed += event["points"]

            return {
                "appointments": appointments_result.data,
                "loyalty_events": loyalty_result.data,
                "summary": {
                    "total_appointments": total_appointments,
                    "total_spent": total_spent,
                    "points_earned": points_earned,
                    "points_redeemed": points_redeemed
                }
            }

        except Exception as e:
            logger.error(f"Error getting client history: {e}")
            return {"error": str(e)}