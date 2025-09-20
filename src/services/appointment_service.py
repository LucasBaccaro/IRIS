"""Appointment management service"""

import logging
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date, timedelta
from enum import Enum

from src.lib.supabase_client import supabase_client
from src.models.appointment import (
    AppointmentCreate, AppointmentUpdate, Appointment, AppointmentResponse,
    AppointmentStatus
)

logger = logging.getLogger(__name__)


class AppointmentConflictReason(Enum):
    """Reasons for appointment conflicts"""
    EMPLOYEE_NOT_AVAILABLE = "employee_not_available"
    TIME_SLOT_TAKEN = "time_slot_taken"
    SALON_CLOSED = "outside business hours"
    INSUFFICIENT_TIME = "insufficient_time"
    DOUBLE_BOOKING = "double_booking"
    PAST_TIME = "past_time"


class AppointmentService:
    """Service for managing appointment operations"""

    def __init__(self):
        self.client = supabase_client

    async def create_appointment(self, appointment_data: AppointmentCreate, user_id: str) -> Appointment:
        """Create a new appointment with conflict validation"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Validate appointment can be scheduled
            conflicts = await self.check_appointment_conflicts(appointment_data)
            if conflicts:
                conflict_messages = [f"{conflict.value}" for conflict in conflicts]
                raise ValueError(f"Appointment conflicts: {', '.join(conflict_messages)}")

            # Get service duration for end time calculation
            service_result = self.client.client.table("services").select("duration_minutes").eq("id", appointment_data.service_id).execute()

            if not service_result.data:
                raise ValueError("Service not found")

            duration_minutes = service_result.data[0]["duration_minutes"]
            scheduled_at = appointment_data.start_time
            ends_at = scheduled_at + timedelta(minutes=duration_minutes)

            # Prepare appointment data
            appointment_dict = appointment_data.model_dump()
            # Convert start_time to scheduled_at for database
            appointment_dict["scheduled_at"] = appointment_dict.pop("start_time").isoformat()
            appointment_dict.update({
                "ends_at": ends_at.isoformat(),
                "status": AppointmentStatus.CONFIRMED.value,
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            })

            # Insert appointment
            result = self.client.client.table("appointments").insert(appointment_dict).execute()

            if not result.data:
                raise RuntimeError("Failed to create appointment")

            appointment_record = result.data[0]
            logger.info(f"Created appointment {appointment_record['id']}")

            return Appointment(**appointment_record)

        except Exception as e:
            logger.error(f"Error creating appointment: {e}")
            raise

    async def check_appointment_conflicts(self, appointment_data: AppointmentCreate) -> List[AppointmentConflictReason]:
        """Check for appointment scheduling conflicts"""
        conflicts = []

        try:
            if not self.client.client:
                return [AppointmentConflictReason.EMPLOYEE_NOT_AVAILABLE]

            scheduled_at = appointment_data.start_time

            # Check if appointment is in the past
            now = datetime.now()
            if scheduled_at <= now:
                conflicts.append(AppointmentConflictReason.PAST_TIME)

            # Check salon business hours (check this early)
            hour = scheduled_at.hour
            if hour < 8 or hour > 20:  # Assuming 8 AM to 8 PM
                conflicts.append(AppointmentConflictReason.SALON_CLOSED)

            # Get service duration
            service_result = self.client.client.table("services").select("duration_minutes").eq("id", appointment_data.service_id).execute()

            if not service_result.data:
                conflicts.append(AppointmentConflictReason.INSUFFICIENT_TIME)
                # Return early if we already have conflicts and can't proceed with detailed validation
                if conflicts:
                    return conflicts
                return [AppointmentConflictReason.INSUFFICIENT_TIME]

            duration_minutes = service_result.data[0]["duration_minutes"]
            ends_at = scheduled_at + timedelta(minutes=duration_minutes)

            # Check if employee is available
            employee_result = self.client.client.table("employees").select("is_available").eq("id", appointment_data.employee_id).execute()

            if not employee_result.data or not employee_result.data[0]["is_available"]:
                conflicts.append(AppointmentConflictReason.EMPLOYEE_NOT_AVAILABLE)

            # Check for time slot conflicts (existing appointments)
            existing_appointments = self.client.client.table("appointments").select("scheduled_at, ends_at").eq("employee_id", appointment_data.employee_id).in_("status", ["confirmed", "in_progress"]).execute()

            for existing in existing_appointments.data:
                existing_start = datetime.fromisoformat(existing["scheduled_at"])
                existing_end = datetime.fromisoformat(existing["ends_at"])

                # Check for overlap
                if (scheduled_at < existing_end and ends_at > existing_start):
                    conflicts.append(AppointmentConflictReason.TIME_SLOT_TAKEN)
                    break


            return conflicts

        except Exception as e:
            logger.error(f"Error checking appointment conflicts: {e}")
            return [AppointmentConflictReason.EMPLOYEE_NOT_AVAILABLE]

    async def get_appointment_by_id(self, appointment_id: str, user_id: str) -> Optional[Appointment]:
        """Get appointment by ID"""
        try:
            if not self.client.client:
                return None

            result = self.client.client.table("appointments").select("*").eq("id", appointment_id).execute()

            if not result.data:
                return None

            return Appointment(**result.data[0])

        except Exception as e:
            logger.error(f"Error getting appointment {appointment_id}: {e}")
            return None

    async def get_appointment_with_details(self, appointment_id: str, user_id: str) -> Optional[AppointmentResponse]:
        """Get appointment with full details"""
        try:
            if not self.client.client:
                return None

            # Get appointment with related data
            result = self.client.client.table("appointments").select(
                "*, clients(name, email, phone), employees(name, phone), services(name, duration_minutes, price), salons(name, address)"
            ).eq("id", appointment_id).execute()

            if not result.data:
                return None

            apt_data = result.data[0]

            # Extract related data
            client_data = apt_data.pop("clients")
            employee_data = apt_data.pop("employees")
            service_data = apt_data.pop("services")
            salon_data = apt_data.pop("salons")

            return AppointmentResponse(
                **apt_data,
                client=client_data,
                employee=employee_data,
                service=service_data,
                salon=salon_data
            )

        except Exception as e:
            logger.error(f"Error getting appointment details: {e}")
            return None

    async def update_appointment_status(self, appointment_id: str, status_data: AppointmentUpdate, user_id: str) -> Optional[Appointment]:
        """Update appointment status"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Prepare update data
            update_dict = {
                "status": status_data.status.value,
                "updated_at": datetime.utcnow().isoformat()
            }

            if status_data.notes:
                update_dict["notes"] = status_data.notes

            # Update appointment
            result = self.client.client.table("appointments").update(update_dict).eq("id", appointment_id).execute()

            if not result.data:
                return None

            appointment = Appointment(**result.data[0])

            # Handle status-specific logic
            if status_data.status == AppointmentStatus.COMPLETED:
                await self._handle_appointment_completion(appointment)
            elif status_data.status == AppointmentStatus.CANCELLED:
                await self._handle_appointment_cancellation(appointment)

            logger.info(f"Updated appointment {appointment_id} status to {status_data.status.value}")
            return appointment

        except Exception as e:
            logger.error(f"Error updating appointment status: {e}")
            raise

    async def _handle_appointment_completion(self, appointment: Appointment):
        """Handle appointment completion logic (loyalty points, etc.)"""
        try:
            # This would typically award loyalty points
            # Implementation would depend on loyalty service
            logger.info(f"Handling completion for appointment {appointment.id}")

        except Exception as e:
            logger.error(f"Error handling appointment completion: {e}")

    async def _handle_appointment_cancellation(self, appointment: Appointment):
        """Handle appointment cancellation logic"""
        try:
            # This might involve cancellation policies, notifications, etc.
            logger.info(f"Handling cancellation for appointment {appointment.id}")

        except Exception as e:
            logger.error(f"Error handling appointment cancellation: {e}")

    async def reschedule_appointment(self, appointment_id: str, new_time: datetime, user_id: str) -> Optional[Appointment]:
        """Reschedule an appointment to a new time"""
        try:
            if not self.client.client:
                raise RuntimeError("Database connection not available")

            # Get current appointment
            current_apt = await self.get_appointment_by_id(appointment_id, user_id)
            if not current_apt:
                raise ValueError("Appointment not found")

            # Create appointment data for conflict checking
            reschedule_data = AppointmentCreate(
                client_id=current_apt.client_id,
                employee_id=current_apt.employee_id,
                service_id=current_apt.service_id,
                salon_id=current_apt.salon_id,
                scheduled_at=new_time.isoformat(),
                notes=current_apt.notes
            )

            # Check for conflicts at new time
            conflicts = await self.check_appointment_conflicts(reschedule_data)
            if conflicts:
                conflict_messages = [f"{conflict.value}" for conflict in conflicts]
                raise ValueError(f"Cannot reschedule - conflicts: {', '.join(conflict_messages)}")

            # Get service duration for end time
            service_result = self.client.client.table("services").select("duration_minutes").eq("id", current_apt.service_id).execute()

            duration_minutes = service_result.data[0]["duration_minutes"] if service_result.data else 60
            ends_at = new_time + timedelta(minutes=duration_minutes)

            # Update appointment
            update_dict = {
                "scheduled_at": new_time.isoformat(),
                "ends_at": ends_at.isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            }

            result = self.client.client.table("appointments").update(update_dict).eq("id", appointment_id).execute()

            if not result.data:
                return None

            logger.info(f"Rescheduled appointment {appointment_id}")
            return Appointment(**result.data[0])

        except Exception as e:
            logger.error(f"Error rescheduling appointment: {e}")
            raise

    async def get_appointments_by_date_range(self, salon_id: str, start_date: date, end_date: date, user_id: str, employee_id: Optional[str] = None, client_id: Optional[str] = None) -> List[Appointment]:
        """Get appointments within a date range"""
        try:
            if not self.client.client:
                return []

            query = self.client.client.table("appointments").select("*").eq("salon_id", salon_id).gte("scheduled_at", start_date.isoformat()).lte("scheduled_at", (end_date + timedelta(days=1)).isoformat())

            if employee_id:
                query = query.eq("employee_id", employee_id)

            if client_id:
                query = query.eq("client_id", client_id)

            result = query.order("scheduled_at").execute()

            return [Appointment(**apt) for apt in result.data]

        except Exception as e:
            logger.error(f"Error getting appointments by date range: {e}")
            return []

    async def get_available_time_slots(self, salon_id: str, employee_id: str, service_id: str, target_date: date, user_id: str) -> List[Dict[str, Any]]:
        """Get available time slots for booking"""
        try:
            if not self.client.client:
                return []

            # Get service duration
            service_result = self.client.client.table("services").select("duration_minutes").eq("id", service_id).execute()

            if not service_result.data:
                return []

            duration_minutes = service_result.data[0]["duration_minutes"]

            # Get existing appointments for the day
            start_of_day = datetime.combine(target_date, datetime.min.time())
            end_of_day = datetime.combine(target_date, datetime.max.time())

            existing_appointments = self.client.client.table("appointments").select("scheduled_at, ends_at").eq("employee_id", employee_id).gte("scheduled_at", start_of_day.isoformat()).lte("scheduled_at", end_of_day.isoformat()).in_("status", ["confirmed", "in_progress"]).execute()

            # Generate potential time slots (every 30 minutes from 9 AM to 6 PM)
            available_slots = []
            current_time = datetime.combine(target_date, datetime.strptime("09:00", "%H:%M").time())
            end_time = datetime.combine(target_date, datetime.strptime("18:00", "%H:%M").time())

            while current_time + timedelta(minutes=duration_minutes) <= end_time:
                slot_end = current_time + timedelta(minutes=duration_minutes)

                # Check if slot conflicts with existing appointments
                is_available = True
                for apt in existing_appointments.data:
                    apt_start = datetime.fromisoformat(apt["scheduled_at"])
                    apt_end = datetime.fromisoformat(apt["ends_at"])

                    if (current_time < apt_end and slot_end > apt_start):
                        is_available = False
                        break

                if is_available:
                    available_slots.append({
                        "start_time": current_time.strftime("%H:%M"),
                        "end_time": slot_end.strftime("%H:%M"),
                        "datetime": current_time.isoformat(),
                        "duration_minutes": duration_minutes
                    })

                current_time += timedelta(minutes=30)

            return available_slots

        except Exception as e:
            logger.error(f"Error getting available time slots: {e}")
            return []

    async def get_appointment_stats(self, salon_id: str, start_date: date, end_date: date, user_id: str) -> Dict[str, Any]:
        """Get appointment statistics for a period"""
        try:
            if not self.client.client:
                return {
                    "total_appointments": 0,
                    "completed_appointments": 0,
                    "cancelled_appointments": 0,
                    "no_show_appointments": 0,
                    "total_revenue": 0.0,
                    "completion_rate": 0.0
                }

            # Get appointments in date range
            appointments_result = self.client.client.table("appointments").select(
                "status, services(price)"
            ).eq("salon_id", salon_id).gte("scheduled_at", start_date.isoformat()).lte("scheduled_at", (end_date + timedelta(days=1)).isoformat()).execute()

            total_appointments = len(appointments_result.data)
            completed_appointments = 0
            cancelled_appointments = 0
            no_show_appointments = 0
            total_revenue = 0.0

            for apt in appointments_result.data:
                status = apt.get("status")
                service = apt.get("services", {})

                if status == "completed":
                    completed_appointments += 1
                    if service:
                        total_revenue += service.get("price", 0.0)
                elif status == "cancelled":
                    cancelled_appointments += 1
                elif status == "no_show":
                    no_show_appointments += 1

            completion_rate = (completed_appointments / total_appointments * 100) if total_appointments > 0 else 0.0

            return {
                "total_appointments": total_appointments,
                "completed_appointments": completed_appointments,
                "cancelled_appointments": cancelled_appointments,
                "no_show_appointments": no_show_appointments,
                "total_revenue": total_revenue,
                "completion_rate": completion_rate
            }

        except Exception as e:
            logger.error(f"Error getting appointment stats: {e}")
            return {"error": str(e)}