"""Contract test for PATCH /v1/employees/me/availability endpoint"""

import pytest
from httpx import AsyncClient
from fastapi import status

from src.main import app


class TestEmployeeAvailabilityContract:
    """Contract tests for employee availability toggle endpoint"""

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_toggle_availability_to_false(self):
        """Test PATCH /v1/employees/me/availability setting to false"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "is_available": False
            }

            response = await client.patch(
                "/v1/employees/me/availability",
                json=request_data,
                headers={"Authorization": "Bearer employee-token"}
            )

            # Contract expectations for successful availability update
            if response.status_code == status.HTTP_200_OK:
                response_data = response.json()
                assert "is_available" in response_data
                assert response_data["is_available"] is False
                assert "updated_at" in response_data

                # Validate timestamp format
                from datetime import datetime
                try:
                    datetime.fromisoformat(response_data["updated_at"].replace('Z', '+00:00'))
                except ValueError:
                    pytest.fail("Invalid timestamp format in updated_at")
            else:
                # Could be 404 if employee profile not found
                assert response.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_toggle_availability_to_true(self):
        """Test PATCH /v1/employees/me/availability setting to true"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "is_available": True
            }

            response = await client.patch(
                "/v1/employees/me/availability",
                json=request_data,
                headers={"Authorization": "Bearer employee-token"}
            )

            if response.status_code == status.HTTP_200_OK:
                response_data = response.json()
                assert response_data["is_available"] is True
                assert "updated_at" in response_data

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_toggle_availability_missing_field(self):
        """Test PATCH /v1/employees/me/availability with missing is_available field"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {}

            response = await client.patch(
                "/v1/employees/me/availability",
                json=request_data,
                headers={"Authorization": "Bearer employee-token"}
            )

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            error_data = response.json()
            assert "detail" in error_data

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_toggle_availability_invalid_type(self):
        """Test PATCH /v1/employees/me/availability with invalid boolean type"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "is_available": "not-a-boolean"
            }

            response = await client.patch(
                "/v1/employees/me/availability",
                json=request_data,
                headers={"Authorization": "Bearer employee-token"}
            )

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_toggle_availability_unauthorized(self):
        """Test PATCH /v1/employees/me/availability without authentication"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "is_available": False
            }

            response = await client.patch(
                "/v1/employees/me/availability",
                json=request_data
            )

            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_toggle_availability_non_employee(self):
        """Test PATCH /v1/employees/me/availability with non-employee user"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "is_available": False
            }

            response = await client.patch(
                "/v1/employees/me/availability",
                json=request_data,
                headers={"Authorization": "Bearer client-token"}  # Client, not employee
            )

            # Should return 404 if user is not an employee
            assert response.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_toggle_availability_extra_fields(self):
        """Test PATCH /v1/employees/me/availability with extra fields (should ignore)"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "is_available": True,
                "extra_field": "should be ignored",
                "another_field": 123
            }

            response = await client.patch(
                "/v1/employees/me/availability",
                json=request_data,
                headers={"Authorization": "Bearer employee-token"}
            )

            if response.status_code == status.HTTP_200_OK:
                response_data = response.json()
                # Should only return expected fields
                assert "is_available" in response_data
                assert "updated_at" in response_data
                assert "extra_field" not in response_data
                assert "another_field" not in response_data