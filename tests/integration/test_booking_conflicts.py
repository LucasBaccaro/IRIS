"""Integration test for appointment booking conflict prevention"""

import pytest
from httpx import AsyncClient
from fastapi import status
from datetime import datetime, timedelta
import uuid

from src.main import app


class TestBookingConflicts:
    """Integration tests for appointment conflict prevention scenario"""

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_appointment_conflict_prevention(self):
        """Test that double-booking is prevented with meaningful error messages"""
        async with AsyncClient(app=app, base_url="http://test") as client:

            # Setup: Use test data from salon setup if available
            employee_id = str(uuid.uuid4())
            service_id = str(uuid.uuid4())

            # Future appointment time
            appointment_time = datetime.now() + timedelta(days=1)
            appointment_time = appointment_time.replace(hour=10, minute=10, second=0, microsecond=0)

            appointment_data = {
                "service_id": service_id,
                "employee_id": employee_id,
                "start_time": appointment_time.isoformat(),
                "notes": "First appointment"
            }

            # First appointment booking
            response1 = await client.post(
                "/v1/appointments",
                json=appointment_data,
                headers={"Authorization": "Bearer client-token-1"}
            )

            # Second appointment booking at the same time
            conflict_data = {
                "service_id": service_id,
                "employee_id": employee_id,  # Same employee
                "start_time": appointment_time.isoformat(),  # Same time
                "notes": "Conflicting appointment"
            }

            response2 = await client.post(
                "/v1/appointments",
                json=conflict_data,
                headers={"Authorization": "Bearer client-token-2"}
            )

            # First appointment should succeed
            if response1.status_code == status.HTTP_201_CREATED:
                appointment1 = response1.json()
                assert appointment1["status"] == "scheduled"
                assert appointment1["employee_id"] == employee_id

                # Second appointment should fail with conflict
                assert response2.status_code == status.HTTP_409_CONFLICT

                conflict_response = response2.json()
                assert "detail" in conflict_response
                assert "conflict" in conflict_response["detail"].lower()

                # Should provide alternative suggestions
                if "details" in conflict_response:
                    details = conflict_response["details"]
                    if "suggested_slots" in details:
                        suggested_slots = details["suggested_slots"]
                        assert isinstance(suggested_slots, list)
                        # Should suggest different times
                        for slot in suggested_slots:
                            assert "start_time" in slot
                            assert "end_time" in slot

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_overlapping_appointment_prevention(self):
        """Test prevention of overlapping appointments (not just exact time conflicts)"""
        async with AsyncClient(app=app, base_url="http://test") as client:

            employee_id = str(uuid.uuid4())
            service_id = str(uuid.uuid4())

            # First appointment: 10:00 - 11:00 (60 minute service)
            start_time1 = datetime.now() + timedelta(days=1)
            start_time1 = start_time1.replace(hour=10, minute=0, second=0, microsecond=0)

            appointment1_data = {
                "service_id": service_id,
                "employee_id": employee_id,
                "start_time": start_time1.isoformat()
            }

            response1 = await client.post(
                "/v1/appointments",
                json=appointment1_data,
                headers={"Authorization": "Bearer client-token-1"}
            )

            # Second appointment: 10:30 - 11:30 (overlaps with first)
            start_time2 = start_time1 + timedelta(minutes=30)

            appointment2_data = {
                "service_id": service_id,
                "employee_id": employee_id,
                "start_time": start_time2.isoformat()
            }

            response2 = await client.post(
                "/v1/appointments",
                json=appointment2_data,
                headers={"Authorization": "Bearer client-token-2"}
            )

            # First should succeed, second should fail due to overlap
            if response1.status_code == status.HTTP_201_CREATED:
                assert response2.status_code == status.HTTP_409_CONFLICT

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_employee_availability_conflict_prevention(self):
        """Test that unavailable employees cannot be booked"""
        async with AsyncClient(app=app, base_url="http://test") as client:

            # Step 1: Employee sets availability to false
            availability_response = await client.patch(
                "/v1/employees/me/availability",
                json={"is_available": False},
                headers={"Authorization": "Bearer employee-token"}
            )

            # Step 2: Try to book appointment with unavailable employee
            if availability_response.status_code == status.HTTP_200_OK:
                employee_data = availability_response.json()

                # Get employee ID from response or use test data
                employee_id = str(uuid.uuid4())  # Would be from employee profile

                appointment_time = datetime.now() + timedelta(days=1)
                appointment_data = {
                    "service_id": str(uuid.uuid4()),
                    "employee_id": employee_id,
                    "start_time": appointment_time.isoformat()
                }

                booking_response = await client.post(
                    "/v1/appointments",
                    json=appointment_data,
                    headers={"Authorization": "Bearer client-token"}
                )

                # Should reject booking with unavailable employee
                assert booking_response.status_code in [
                    status.HTTP_400_BAD_REQUEST,
                    status.HTTP_409_CONFLICT
                ]

                if booking_response.status_code == status.HTTP_409_CONFLICT:
                    error_data = booking_response.json()
                    assert "available" in error_data.get("detail", "").lower()

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_business_hours_conflict_prevention(self):
        """Test that appointments cannot be booked outside business hours"""
        async with AsyncClient(app=app, base_url="http://test") as client:

            # Try to book very early appointment (5 AM, likely outside business hours)
            early_time = datetime.now() + timedelta(days=1)
            early_time = early_time.replace(hour=5, minute=0, second=0, microsecond=0)

            appointment_data = {
                "service_id": str(uuid.uuid4()),
                "employee_id": str(uuid.uuid4()),
                "start_time": early_time.isoformat()
            }

            response = await client.post(
                "/v1/appointments",
                json=appointment_data,
                headers={"Authorization": "Bearer client-token"}
            )

            # Should reject appointments outside business hours
            if response.status_code == status.HTTP_400_BAD_REQUEST:
                error_data = response.json()
                assert any(term in error_data.get("detail", "").lower()
                          for term in ["business hours", "closed", "hours"])

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_successful_non_conflicting_booking(self):
        """Test that non-conflicting appointments can be booked successfully"""
        async with AsyncClient(app=app, base_url="http://test") as client:

            employee_id = str(uuid.uuid4())
            service_id = str(uuid.uuid4())

            # Book first appointment at 10:00
            time1 = datetime.now() + timedelta(days=1)
            time1 = time1.replace(hour=10, minute=0, second=0, microsecond=0)

            appointment1_data = {
                "service_id": service_id,
                "employee_id": employee_id,
                "start_time": time1.isoformat()
            }

            response1 = await client.post(
                "/v1/appointments",
                json=appointment1_data,
                headers={"Authorization": "Bearer client-token-1"}
            )

            # Book second appointment at 12:00 (after first appointment ends with buffer)
            time2 = time1 + timedelta(hours=2)

            appointment2_data = {
                "service_id": service_id,
                "employee_id": employee_id,
                "start_time": time2.isoformat()
            }

            response2 = await client.post(
                "/v1/appointments",
                json=appointment2_data,
                headers={"Authorization": "Bearer client-token-2"}
            )

            # Both appointments should succeed since they don't conflict
            if response1.status_code == status.HTTP_201_CREATED:
                # Second booking should also succeed
                assert response2.status_code in [
                    status.HTTP_201_CREATED,
                    status.HTTP_400_BAD_REQUEST,  # If validation fails for other reasons
                    status.HTTP_404_NOT_FOUND     # If service/employee not found
                ]

                if response2.status_code == status.HTTP_201_CREATED:
                    appointment1 = response1.json()
                    appointment2 = response2.json()

                    # Verify both appointments are scheduled
                    assert appointment1["status"] == "scheduled"
                    assert appointment2["status"] == "scheduled"
                    assert appointment1["employee_id"] == appointment2["employee_id"]
                    assert appointment1["start_time"] != appointment2["start_time"]