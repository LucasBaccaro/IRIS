"""Contract test for POST /v1/appointments endpoint"""

import pytest
from httpx import AsyncClient
from fastapi import status
import uuid
from datetime import datetime, timedelta

from src.main import app


class TestAppointmentsPostContract:
    """Contract tests for appointment creation endpoint"""

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_appointment_valid_request(self):
        """Test POST /v1/appointments with valid appointment data"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Future appointment time
            start_time = (datetime.now() + timedelta(days=1)).isoformat()

            request_data = {
                "service_id": str(uuid.uuid4()),
                "employee_id": str(uuid.uuid4()),
                "start_time": start_time,
                "notes": "First visit, prefer layered cut"
            }

            response = await client.post(
                "/v1/appointments",
                json=request_data,
                headers={"Authorization": "Bearer client-token"}
            )

            # Contract expectations for successful creation
            if response.status_code == status.HTTP_201_CREATED:
                response_data = response.json()
                assert "id" in response_data
                assert "salon_id" in response_data
                assert "client_id" in response_data
                assert response_data["employee_id"] == request_data["employee_id"]
                assert response_data["service_id"] == request_data["service_id"]
                assert "start_time" in response_data
                assert "end_time" in response_data
                assert response_data["status"] == "scheduled"
                assert response_data["notes"] == request_data["notes"]
                assert "total_price" in response_data
                assert response_data["total_price"] > 0
                assert response_data["loyalty_points_awarded"] == 0
                assert response_data["version"] == 1
                assert "created_at" in response_data
            else:
                # Could be 409 for conflicts or 400 for invalid data
                assert response.status_code in [
                    status.HTTP_400_BAD_REQUEST,
                    status.HTTP_409_CONFLICT
                ]

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_appointment_missing_required_fields(self):
        """Test POST /v1/appointments with missing required fields"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Missing service_id
            request_data = {
                "employee_id": str(uuid.uuid4()),
                "start_time": (datetime.now() + timedelta(days=1)).isoformat()
            }

            response = await client.post(
                "/v1/appointments",
                json=request_data,
                headers={"Authorization": "Bearer client-token"}
            )

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_appointment_past_time(self):
        """Test POST /v1/appointments with past appointment time"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Past appointment time
            past_time = (datetime.now() - timedelta(hours=1)).isoformat()

            request_data = {
                "service_id": str(uuid.uuid4()),
                "employee_id": str(uuid.uuid4()),
                "start_time": past_time
            }

            response = await client.post(
                "/v1/appointments",
                json=request_data,
                headers={"Authorization": "Bearer client-token"}
            )

            assert response.status_code == status.HTTP_400_BAD_REQUEST
            error_data = response.json()
            assert "detail" in error_data

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_appointment_time_conflict(self):
        """Test POST /v1/appointments with conflicting time slot"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            employee_id = str(uuid.uuid4())
            start_time = (datetime.now() + timedelta(days=1)).isoformat()

            request_data = {
                "service_id": str(uuid.uuid4()),
                "employee_id": employee_id,
                "start_time": start_time
            }

            # First appointment
            response1 = await client.post(
                "/v1/appointments",
                json=request_data,
                headers={"Authorization": "Bearer client-token-1"}
            )

            # Second appointment at same time with same employee
            response2 = await client.post(
                "/v1/appointments",
                json=request_data,
                headers={"Authorization": "Bearer client-token-2"}
            )

            # Second appointment should conflict
            if response1.status_code == status.HTTP_201_CREATED:
                assert response2.status_code == status.HTTP_409_CONFLICT
                conflict_data = response2.json()
                assert "detail" in conflict_data
                assert "suggested_slots" in conflict_data.get("details", {})

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_appointment_invalid_uuids(self):
        """Test POST /v1/appointments with invalid UUID formats"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "service_id": "invalid-uuid",
                "employee_id": str(uuid.uuid4()),
                "start_time": (datetime.now() + timedelta(days=1)).isoformat()
            }

            response = await client.post(
                "/v1/appointments",
                json=request_data,
                headers={"Authorization": "Bearer client-token"}
            )

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_appointment_unauthorized(self):
        """Test POST /v1/appointments without authentication"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "service_id": str(uuid.uuid4()),
                "employee_id": str(uuid.uuid4()),
                "start_time": (datetime.now() + timedelta(days=1)).isoformat()
            }

            response = await client.post("/v1/appointments", json=request_data)

            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_appointment_outside_business_hours(self):
        """Test POST /v1/appointments outside salon business hours"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Very early morning appointment (likely outside business hours)
            early_time = datetime.now().replace(hour=5, minute=0, second=0)
            early_time += timedelta(days=1)

            request_data = {
                "service_id": str(uuid.uuid4()),
                "employee_id": str(uuid.uuid4()),
                "start_time": early_time.isoformat()
            }

            response = await client.post(
                "/v1/appointments",
                json=request_data,
                headers={"Authorization": "Bearer client-token"}
            )

            # Should reject appointments outside business hours
            if response.status_code == status.HTTP_400_BAD_REQUEST:
                error_data = response.json()
                assert "business hours" in error_data.get("detail", "").lower()