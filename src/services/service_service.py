"""Service management service"""

import logging
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

from src.lib.supabase_client import supabase_client
from src.models.service import (
    ServiceCreate, ServiceUpdate, Service, ServiceResponse, ServiceSummary
)

logger = logging.getLogger(__name__)


class ServiceService:
    """Service for managing salon services operations"""

    def __init__(self):
        self.client = supabase_client

    def _convert_decimal_fields(self, data: dict) -> dict:
        """Convert Decimal fields to compatible types for JSON serialization"""
        if isinstance(data, dict):
            converted = data.copy()
            for key, value in converted.items():
                if isinstance(value, Decimal):
                    # Keep as Decimal - Pydantic models will handle the conversion
                    continue
                elif isinstance(value, dict):
                    converted[key] = self._convert_decimal_fields(value)
                elif isinstance(value, list):
                    converted[key] = [self._convert_decimal_fields(item) if isinstance(item, dict) else item for item in value]
            return converted
        return data

    async def create_service(self, service_data: ServiceCreate, salon_id: str, user_id: str, tenant_id: str) -> Service:
        """Create a new service for a salon"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Debug log to track tenant_id issue
            logger.info(f"Creating service - salon_id: {salon_id}, user_id: {user_id}, tenant_id: {tenant_id}")

            # Verify salon exists and user has access
            salon_result = self.client.client.table("salons").select("id, tenant_id").eq("id", salon_id).eq("owner_id", user_id).execute()
            if not salon_result.data:
                raise ValueError("Salon not found or access denied")

            # Use salon's tenant_id if the passed tenant_id is None
            salon_data = salon_result.data[0]
            effective_tenant_id = tenant_id or salon_data.get('tenant_id') or salon_id
            logger.info(f"Using effective_tenant_id: {effective_tenant_id}")

            # Prepare service data with proper serialization
            service_dict = service_data.model_dump(mode='json')  # Use JSON mode to serialize Decimals

            service_dict.update({
                "salon_id": salon_id,
                "tenant_id": effective_tenant_id,
                "is_active": True,
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            })

            # Debug: Check data types before sending to Supabase
            logger.debug(f"Service dict types before insert: {[(k, type(v)) for k, v in service_dict.items()]}")

            # Insert service
            result = self.client.client.table("services").insert(service_dict).execute()

            if not result.data:
                raise RuntimeError("Failed to create service")

            service_record = result.data[0]

            # Convert Decimal fields from Supabase response
            if 'price' in service_record and isinstance(service_record['price'], Decimal):
                service_record['price'] = service_record['price']  # Keep as Decimal for Pydantic

            # Log only the IDs to avoid Decimal serialization issues
            logger.info(f"Created service {service_record['id']} for salon {salon_id}")

            # Debug: Check what we're getting from Supabase
            logger.debug(f"Service record types: {[(k, type(v)) for k, v in service_record.items()]}")

            return Service(**service_record)

        except Exception as e:
            logger.error(f"Error creating service: {e}")
            raise

    async def get_salon_services(self, salon_id: str, user_id: str, include_inactive: bool = False) -> List[ServiceSummary]:
        """Get all services for a salon"""
        try:
            if not self.client.client:
                return []

            query = self.client.client.table("services").select("*").eq("salon_id", salon_id)

            if not include_inactive:
                query = query.eq("is_active", True)

            result = query.order("category", desc=False).order("name", desc=False).execute()

            return [ServiceSummary(**service) for service in result.data]

        except Exception as e:
            logger.error(f"Error getting services for salon {salon_id}: {e}")
            return []

    async def get_service_by_id(self, service_id: str, user_id: str) -> Optional[Service]:
        """Get service by ID with access control"""
        try:
            if not self.client.client:
                return None

            # Get service with salon owner check
            result = self.client.client.table("services").select(
                "*, salons!inner(owner_id)"
            ).eq("id", service_id).execute()

            if not result.data:
                return None

            service_data = result.data[0]
            salon_data = service_data.pop("salons")

            # Check access (salon owner or employee)
            if salon_data["owner_id"] != user_id:
                # Check if user is employee of this salon
                employee_result = self.client.client.table("employees").select("id").eq(
                    "user_id", user_id
                ).eq("salon_id", service_data["salon_id"]).execute()

                if not employee_result.data:
                    return None

            return Service(**service_data)

        except Exception as e:
            logger.error(f"Error getting service {service_id}: {e}")
            return None

    async def update_service(self, service_id: str, service_data: ServiceUpdate, user_id: str) -> Optional[Service]:
        """Update service information"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Verify service exists and user has access (salon owner only)
            service_result = self.client.client.table("services").select(
                "*, salons!inner(owner_id)"
            ).eq("id", service_id).execute()

            if not service_result.data:
                return None

            salon_data = service_result.data[0]["salons"]
            if salon_data["owner_id"] != user_id:
                raise ValueError("Access denied: Only salon owners can update services")

            # Prepare update data
            update_dict = service_data.model_dump(exclude_unset=True)
            if update_dict:  # Only update if there are changes
                update_dict["updated_at"] = datetime.utcnow().isoformat()

                # Update service
                result = self.client.client.table("services").update(update_dict).eq("id", service_id).execute()

                if not result.data:
                    return None

                logger.info(f"Updated service {service_id}")
                return Service(**result.data[0])

            # No changes to update
            return Service(**service_result.data[0])

        except Exception as e:
            logger.error(f"Error updating service {service_id}: {e}")
            raise

    async def delete_service(self, service_id: str, user_id: str) -> bool:
        """Soft delete service (mark as inactive)"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Verify service exists and user has access (salon owner only)
            service_result = self.client.client.table("services").select(
                "*, salons!inner(owner_id)"
            ).eq("id", service_id).execute()

            if not service_result.data:
                return False

            salon_data = service_result.data[0]["salons"]
            if salon_data["owner_id"] != user_id:
                raise ValueError("Access denied: Only salon owners can delete services")

            # Check if service has future appointments
            future_appointments = self.client.client.table("appointments").select("id").eq(
                "service_id", service_id
            ).gte("scheduled_at", datetime.utcnow().isoformat()).execute()

            if future_appointments.data:
                raise ValueError("Cannot delete service with future appointments")

            # Soft delete (mark as inactive)
            result = self.client.client.table("services").update({
                "is_active": False,
                "updated_at": datetime.utcnow().isoformat()
            }).eq("id", service_id).execute()

            if result.data:
                logger.info(f"Soft deleted service {service_id}")
                return True

            return False

        except Exception as e:
            logger.error(f"Error deleting service {service_id}: {e}")
            raise

    async def get_services_by_category(self, salon_id: str, category: str, user_id: str) -> List[ServiceSummary]:
        """Get services filtered by category"""
        try:
            if not self.client.client:
                return []

            result = self.client.client.table("services").select("*").eq(
                "salon_id", salon_id
            ).eq("category", category.lower()).eq("is_active", True).order("name").execute()

            return [ServiceSummary(**service) for service in result.data]

        except Exception as e:
            logger.error(f"Error getting services by category {category}: {e}")
            return []

    async def search_services(self, salon_id: str, search_term: str, user_id: str) -> List[ServiceSummary]:
        """Search services by name or description"""
        try:
            if not self.client.client:
                return []

            # Use ilike for case-insensitive search
            result = self.client.client.table("services").select("*").eq(
                "salon_id", salon_id
            ).eq("is_active", True).or_(
                f"name.ilike.%{search_term}%,description.ilike.%{search_term}%"
            ).order("name").execute()

            return [ServiceSummary(**service) for service in result.data]

        except Exception as e:
            logger.error(f"Error searching services with term '{search_term}': {e}")
            return []