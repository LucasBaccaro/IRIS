"""Salon management service"""

import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, time
import secrets
import string

from src.lib.supabase_client import supabase_client
from src.models.salon import (
    SalonCreate, SalonUpdate, Salon, SalonResponse
)
from src.models.business_hours import (
    BusinessHoursCreate, BusinessHoursUpdate, BusinessHours
)

logger = logging.getLogger(__name__)


class SalonService:
    """Service for managing salon operations"""

    def __init__(self):
        self.client = supabase_client

    def generate_unique_code(self, length: int = 6) -> str:
        """Generate a unique salon code"""
        characters = string.ascii_uppercase + string.digits
        # Exclude confusing characters
        characters = characters.replace('0', '').replace('O', '').replace('I', '').replace('1', '')

        while True:
            code = ''.join(secrets.choice(characters) for _ in range(length))
            # Check if code already exists
            if not self._code_exists(code):
                return code

    def _code_exists(self, code: str) -> bool:
        """Check if salon code already exists"""
        try:
            if not self.client.client:
                return False

            result = self.client.client.table("salons").select("id").eq("unique_code", code).execute()
            return len(result.data) > 0
        except Exception as e:
            logger.warning(f"Error checking code existence: {e}")
            return False

    async def create_salon(self, salon_data: SalonCreate, owner_id: str, tenant_id: str) -> Salon:
        """Create a new salon"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Generate unique code
            unique_code = self.generate_unique_code()

            # Prepare salon data
            salon_dict = salon_data.model_dump()

            # Convert Decimal fields to float for JSON serialization
            if 'loyalty_point_rate' in salon_dict and salon_dict['loyalty_point_rate'] is not None:
                salon_dict['loyalty_point_rate'] = float(salon_dict['loyalty_point_rate'])
            if 'loyalty_redemption_rate' in salon_dict and salon_dict['loyalty_redemption_rate'] is not None:
                salon_dict['loyalty_redemption_rate'] = float(salon_dict['loyalty_redemption_rate'])

            salon_dict.update({
                "owner_id": owner_id,
                "tenant_id": tenant_id,
                "unique_code": unique_code,
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            })

            # Insert salon
            result = self.client.client.table("salons").insert(salon_dict).execute()

            if not result.data:
                raise RuntimeError("Failed to create salon")

            salon_record = result.data[0]
            logger.info(f"Created salon {salon_record['id']} with code {unique_code}")

            return Salon(**salon_record)

        except Exception as e:
            logger.error(f"Error creating salon: {e}")
            raise

    async def get_salon_by_id(self, salon_id: str, user_id: str) -> Optional[Salon]:
        """Get salon by ID with RLS validation"""
        try:
            if not self.client.client:
                return None

            result = self.client.client.table("salons").select("*").eq("id", salon_id).execute()

            if not result.data:
                return None

            return Salon(**result.data[0])

        except Exception as e:
            logger.error(f"Error getting salon {salon_id}: {e}")
            return None

    async def get_salon_by_code(self, unique_code: str) -> Optional[Salon]:
        """Get salon by unique code (for client registration)"""
        try:
            if not self.client.client:
                return None

            result = self.client.client.table("salons").select("*").eq("unique_code", unique_code.upper()).execute()

            if not result.data:
                return None

            return Salon(**result.data[0])

        except Exception as e:
            logger.error(f"Error getting salon by code {unique_code}: {e}")
            return None

    async def update_salon(self, salon_id: str, salon_data: SalonUpdate, user_id: str) -> Optional[Salon]:
        """Update salon information"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Prepare update data
            update_dict = salon_data.model_dump(exclude_unset=True)
            update_dict["updated_at"] = datetime.utcnow().isoformat()

            # Update salon
            result = self.client.client.table("salons").update(update_dict).eq("id", salon_id).execute()

            if not result.data:
                return None

            logger.info(f"Updated salon {salon_id}")
            return Salon(**result.data[0])

        except Exception as e:
            logger.error(f"Error updating salon {salon_id}: {e}")
            raise

    async def get_salon_with_details(self, salon_id: str, user_id: str) -> Optional[SalonResponse]:
        """Get salon with business hours and statistics"""
        try:
            if not self.client.client:
                return None

            # Get salon basic info
            salon_result = self.client.client.table("salons").select("*").eq("id", salon_id).execute()

            if not salon_result.data:
                return None

            salon_data = salon_result.data[0]

            # Get business hours
            hours_result = self.client.client.table("business_hours").select("*").eq("salon_id", salon_id).execute()
            business_hours = [BusinessHours(**h) for h in hours_result.data]

            # Get employee count
            employees_result = self.client.client.table("employees").select("id", count="exact").eq("salon_id", salon_id).execute()
            employee_count = employees_result.count or 0

            # Get client count
            clients_result = self.client.client.table("clients").select("id", count="exact").eq("salon_id", salon_id).execute()
            client_count = clients_result.count or 0

            # Get service count
            services_result = self.client.client.table("services").select("id", count="exact").eq("salon_id", salon_id).execute()
            service_count = services_result.count or 0

            return SalonResponse(
                **salon_data,
                business_hours=business_hours,
                employee_count=employee_count,
                client_count=client_count,
                service_count=service_count
            )

        except Exception as e:
            logger.error(f"Error getting salon details {salon_id}: {e}")
            return None

    async def set_business_hours(self, salon_id: str, business_hours: List[BusinessHoursCreate], user_id: str) -> List[BusinessHours]:
        """Set or update business hours for a salon"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Delete existing business hours
            self.client.client.table("business_hours").delete().eq("salon_id", salon_id).execute()

            # Insert new business hours
            hours_data = []
            for hours in business_hours:
                hours_dict = hours.model_dump()
                hours_dict.update({
                    "salon_id": salon_id,
                    "created_at": datetime.utcnow().isoformat(),
                    "updated_at": datetime.utcnow().isoformat()
                })
                hours_data.append(hours_dict)

            if hours_data:
                result = self.client.client.table("business_hours").insert(hours_data).execute()
                return [BusinessHours(**h) for h in result.data]

            return []

        except Exception as e:
            logger.error(f"Error setting business hours for salon {salon_id}: {e}")
            raise

    async def get_business_hours(self, salon_id: str, user_id: str) -> List[BusinessHours]:
        """Get business hours for a salon"""
        try:
            if not self.client.client:
                return []

            result = self.client.client.table("business_hours").select("*").eq("salon_id", salon_id).order("day_of_week").execute()

            return [BusinessHours(**h) for h in result.data]

        except Exception as e:
            logger.error(f"Error getting business hours for salon {salon_id}: {e}")
            return []

    async def is_salon_open(self, salon_id: str, check_time: datetime) -> bool:
        """Check if salon is open at a specific time"""
        try:
            business_hours = await self.get_business_hours(salon_id, "system")

            if not business_hours:
                return False

            weekday = check_time.weekday()  # 0 = Monday, 6 = Sunday
            check_time_only = check_time.time()

            for hours in business_hours:
                if hours.day_of_week == weekday and hours.is_open:
                    if hours.open_time <= check_time_only <= hours.close_time:
                        return True

            return False

        except Exception as e:
            logger.error(f"Error checking if salon {salon_id} is open: {e}")
            return False