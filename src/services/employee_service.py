"""Employee management service"""

import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, date, timedelta

from src.lib.supabase_client import supabase_client
from src.models.employee import (
    EmployeeCreate, EmployeeCreateByOwner, EmployeeUpdate, Employee, EmployeeResponse,
    EmployeeAvailabilityUpdate
)
from src.models.business_hours import EmployeeSchedule
from src.models.appointment import Appointment

logger = logging.getLogger(__name__)


class EmployeeService:
    """Service for managing employee operations"""

    def __init__(self):
        self.client = supabase_client

    async def add_employee_by_owner(self, employee_data: EmployeeCreateByOwner, salon_id: str, owner_id: str, tenant_id: str) -> Employee:
        """Add an employee to salon by owner (using existing user email)"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Verify salon exists and user is the owner
            salon_result = self.client.client.table("salons").select("id").eq("id", salon_id).eq("owner_id", owner_id).execute()
            if not salon_result.data:
                raise ValueError("Salon not found or access denied")

            # Find user by email using Supabase Auth Admin API
            # Use list_users to search for user with specific email
            try:
                users_list = self.client.client.auth.admin.list_users()
                user_found = None

                # Search through users for matching email
                if users_list:
                    for user in users_list:
                        if user.email == employee_data.user_email:
                            user_found = user
                            break

                if not user_found:
                    raise ValueError(f"No user found with email {employee_data.user_email}")

                user_id = user_found.id
                logger.info(f"Found user {user_id} with email {employee_data.user_email}")

            except Exception as auth_error:
                logger.error(f"Error finding user by email: {auth_error}")
                raise ValueError(f"No user found with email {employee_data.user_email}")

            # Check if user is already an employee of this salon
            existing_result = self.client.client.table("employees").select("id").eq("user_id", user_id).eq("salon_id", salon_id).execute()
            if existing_result.data:
                raise ValueError("User is already an employee of this salon")

            # Prepare employee data
            employee_dict = employee_data.model_dump(mode='json')
            # Set email field to the user's email (required by employees table)
            employee_dict['email'] = employee_data.user_email
            employee_dict.pop('user_email')  # Remove user_email as it's not a table field
            employee_dict.update({
                "salon_id": salon_id,
                "tenant_id": tenant_id,
                "user_id": user_id,
                "is_available": True,  # Default to available
                "is_active": True,
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            })

            # Insert employee
            result = self.client.client.table("employees").insert(employee_dict).execute()

            if not result.data:
                raise RuntimeError("Failed to add employee")

            employee_record = result.data[0]
            logger.info(f"Owner {owner_id} added employee {employee_record['id']} to salon {salon_id}")

            return Employee(**employee_record)

        except Exception as e:
            logger.error(f"Error adding employee by owner: {e}")
            raise

    async def register_employee(self, employee_data: EmployeeCreate, user_id: str) -> Employee:
        """Register a new employee (self-registration)"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Verify salon exists
            salon_result = self.client.client.table("salons").select("id").eq("id", employee_data.salon_id).execute()
            if not salon_result.data:
                raise ValueError(f"Salon {employee_data.salon_id} not found")

            # Check if user is already an employee of this salon
            existing_result = self.client.client.table("employees").select("id").eq("user_id", user_id).eq("salon_id", employee_data.salon_id).execute()
            if existing_result.data:
                raise ValueError("User is already an employee of this salon")

            # Prepare employee data
            employee_dict = employee_data.model_dump()
            employee_dict.update({
                "user_id": user_id,
                "is_available": True,  # Default to available
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            })

            # Insert employee
            result = self.client.client.table("employees").insert(employee_dict).execute()

            if not result.data:
                raise RuntimeError("Failed to register employee")

            employee_record = result.data[0]
            logger.info(f"Registered employee {employee_record['id']} for salon {employee_data.salon_id}")

            return Employee(**employee_record)

        except Exception as e:
            logger.error(f"Error registering employee: {e}")
            raise

    async def get_employee_by_user_id(self, user_id: str, salon_id: Optional[str] = None) -> Optional[Employee]:
        """Get employee record by user ID"""
        try:
            if not self.client.client:
                return None

            query = self.client.client.table("employees").select("*").eq("user_id", user_id)

            if salon_id:
                query = query.eq("salon_id", salon_id)

            result = query.execute()

            if not result.data:
                return None

            return Employee(**result.data[0])

        except Exception as e:
            logger.error(f"Error getting employee for user {user_id}: {e}")
            return None

    async def get_employee_with_salon(self, user_id: str, salon_id: str) -> Optional[EmployeeResponse]:
        """Get employee with salon information"""
        try:
            if not self.client.client:
                return None

            # Get employee with salon join
            result = self.client.client.table("employees").select(
                "*, salons(id, name, address, phone, email, unique_code)"
            ).eq("user_id", user_id).eq("salon_id", salon_id).execute()

            if not result.data:
                return None

            employee_data = result.data[0]
            salon_data = employee_data.pop("salons")

            return EmployeeResponse(
                **employee_data,
                salon=salon_data
            )

        except Exception as e:
            logger.error(f"Error getting employee with salon: {e}")
            return None

    async def update_availability(self, user_id: str, salon_id: str, availability_data: EmployeeAvailabilityUpdate) -> Optional[Employee]:
        """Update employee availability status"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Update availability
            update_dict = availability_data.model_dump(exclude_unset=True)
            update_dict["updated_at"] = datetime.utcnow().isoformat()

            result = self.client.client.table("employees").update(update_dict).eq("user_id", user_id).eq("salon_id", salon_id).execute()

            if not result.data:
                return None

            logger.info(f"Updated availability for employee {user_id} in salon {salon_id}")
            return Employee(**result.data[0])

        except Exception as e:
            logger.error(f"Error updating employee availability: {e}")
            raise

    async def update_availability_simple(self, user_id: str, availability_data: EmployeeAvailabilityUpdate) -> Optional[Employee]:
        """Update employee availability status for their primary salon"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Get employee's primary salon (first salon they're associated with)
            employee_result = self.client.client.table("employees").select("salon_id").eq("user_id", user_id).limit(1).execute()

            if not employee_result.data:
                return None

            salon_id = employee_result.data[0]["salon_id"]

            # Use existing update_availability method
            return await self.update_availability(user_id, salon_id, availability_data)

        except Exception as e:
            logger.error(f"Error updating employee availability (simple): {e}")
            raise

    async def get_employee_schedule(self, user_id: str, salon_id: str, start_date: date, end_date: date) -> EmployeeSchedule:
        """Get employee schedule with appointments"""
        try:
            if not self.client.client:
                return EmployeeSchedule(
                    employee_id="",
                    salon_id=salon_id,
                    start_date=start_date,
                    end_date=end_date,
                    appointments=[],
                    total_appointments=0,
                    total_hours=0.0
                )

            # Get employee record
            employee_result = self.client.client.table("employees").select("id").eq("user_id", user_id).eq("salon_id", salon_id).execute()

            if not employee_result.data:
                raise ValueError("Employee not found")

            employee_id = employee_result.data[0]["id"]

            # Get appointments in date range
            appointments_result = self.client.client.table("appointments").select(
                "*, clients(name, email), services(name, duration_minutes, price)"
            ).eq("employee_id", employee_id).gte("scheduled_at", start_date.isoformat()).lte("scheduled_at", (end_date + timedelta(days=1)).isoformat()).order("scheduled_at").execute()

            appointments = []
            total_hours = 0.0

            for apt_data in appointments_result.data:
                # Extract related data
                client_data = apt_data.pop("clients")
                service_data = apt_data.pop("services")

                # Parse appointment
                appointment = Appointment(**apt_data)
                appointments.append(appointment)

                # Calculate total hours
                if service_data and "duration_minutes" in service_data:
                    total_hours += service_data["duration_minutes"] / 60.0

            return EmployeeSchedule(
                employee_id=employee_id,
                salon_id=salon_id,
                start_date=start_date,
                end_date=end_date,
                appointments=appointments,
                total_appointments=len(appointments),
                total_hours=total_hours
            )

        except Exception as e:
            logger.error(f"Error getting employee schedule: {e}")
            raise

    async def get_salon_employees(self, salon_id: str, user_id: str, include_unavailable: bool = False) -> List[Employee]:
        """Get all employees for a salon"""
        try:
            if not self.client.client:
                return []

            query = self.client.client.table("employees").select("*").eq("salon_id", salon_id)

            if not include_unavailable:
                query = query.eq("is_available", True)

            result = query.order("created_at").execute()

            return [Employee(**emp) for emp in result.data]

        except Exception as e:
            logger.error(f"Error getting employees for salon {salon_id}: {e}")
            return []

    async def get_available_employees(self, salon_id: str, user_id: str, service_id: Optional[str] = None) -> List[Employee]:
        """Get available employees for a salon, optionally filtered by service"""
        try:
            if not self.client.client:
                return []

            # Base query for available employees
            query = self.client.client.table("employees").select("*").eq("salon_id", salon_id).eq("is_available", True)

            # If service_id is provided, filter by employees who can perform the service
            if service_id:
                # This would require a junction table for employee-service relationships
                # For now, return all available employees
                pass

            result = query.order("name").execute()

            return [Employee(**emp) for emp in result.data]

        except Exception as e:
            logger.error(f"Error getting available employees: {e}")
            return []

    async def update_employee_profile(self, user_id: str, salon_id: str, employee_data: EmployeeUpdate) -> Optional[Employee]:
        """Update employee profile information"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Prepare update data
            update_dict = employee_data.model_dump(exclude_unset=True)
            update_dict["updated_at"] = datetime.utcnow().isoformat()

            # Update employee
            result = self.client.client.table("employees").update(update_dict).eq("user_id", user_id).eq("salon_id", salon_id).execute()

            if not result.data:
                return None

            logger.info(f"Updated employee profile {user_id}")
            return Employee(**result.data[0])

        except Exception as e:
            logger.error(f"Error updating employee profile: {e}")
            raise

    async def get_employee_stats(self, user_id: str, salon_id: str, start_date: date, end_date: date) -> Dict[str, Any]:
        """Get employee performance statistics"""
        try:
            if not self.client.client:
                return {
                    "total_appointments": 0,
                    "completed_appointments": 0,
                    "cancelled_appointments": 0,
                    "total_revenue": 0.0,
                    "total_hours": 0.0,
                    "completion_rate": 0.0
                }

            # Get employee ID
            employee_result = self.client.client.table("employees").select("id").eq("user_id", user_id).eq("salon_id", salon_id).execute()

            if not employee_result.data:
                return {"error": "Employee not found"}

            employee_id = employee_result.data[0]["id"]

            # Get appointments in date range
            appointments_result = self.client.client.table("appointments").select(
                "status, services(price, duration_minutes)"
            ).eq("employee_id", employee_id).gte("scheduled_at", start_date.isoformat()).lte("scheduled_at", (end_date + timedelta(days=1)).isoformat()).execute()

            total_appointments = len(appointments_result.data)
            completed_appointments = 0
            cancelled_appointments = 0
            total_revenue = 0.0
            total_hours = 0.0

            for apt in appointments_result.data:
                status = apt.get("status")
                service = apt.get("services", {})

                if status == "completed":
                    completed_appointments += 1
                    if service:
                        total_revenue += service.get("price", 0.0)
                        total_hours += (service.get("duration_minutes", 0) / 60.0)
                elif status == "cancelled":
                    cancelled_appointments += 1

            completion_rate = (completed_appointments / total_appointments * 100) if total_appointments > 0 else 0.0

            return {
                "total_appointments": total_appointments,
                "completed_appointments": completed_appointments,
                "cancelled_appointments": cancelled_appointments,
                "total_revenue": total_revenue,
                "total_hours": total_hours,
                "completion_rate": completion_rate
            }

        except Exception as e:
            logger.error(f"Error getting employee stats: {e}")
            return {"error": str(e)}