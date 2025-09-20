"""Contract test for POST /v1/salons endpoint"""

import pytest
from httpx import AsyncClient
from fastapi import status

from src.main import app


class TestSalonsPostContract:
    """Contract tests for salon creation endpoint"""

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_salon_valid_request(self, auth_headers):
        """Test POST /v1/salons with valid salon data"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Valid salon creation request
            request_data = {
                "name": "Bella Vista Salon",
                "address": "123 Main St, Downtown",
                "phone": "+1-555-0123",
                "email": "info@bellavista.com",
                "loyalty_point_rate": 1.0,
                "loyalty_redemption_rate": 0.1
            }

            response = await client.post(
                "/v1/salons",
                json=request_data,
                headers=auth_headers["salon_owner"]
            )

            # Contract expectations
            print(f"✅ Response status: {response.status_code}")
            if response.status_code != status.HTTP_201_CREATED:
                print(f"❌ Response body: {response.text}")
            else:
                print(f"✅ Success! Salon created!")
            assert response.status_code == status.HTTP_201_CREATED

            response_data = response.json()
            assert "id" in response_data
            assert "unique_code" in response_data
            assert response_data["name"] == request_data["name"]
            assert response_data["address"] == request_data["address"]
            assert response_data["phone"] == request_data["phone"]
            assert response_data["email"] == request_data["email"]
            assert response_data["loyalty_point_rate"] == 1.0
            assert response_data["loyalty_redemption_rate"] == 0.1
            assert "created_at" in response_data
            assert "updated_at" in response_data

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_salon_missing_required_fields(self):
        """Test POST /v1/salons with missing required fields"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Missing required field 'name'
            request_data = {
                "address": "123 Main St",
                "phone": "+1-555-0123",
                "email": "info@salon.com"
            }

            response = await client.post(
                "/v1/salons",
                json=request_data,
                headers={"Authorization": "Bearer valid-token"}
            )

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            error_data = response.json()
            assert "detail" in error_data

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_salon_invalid_email(self):
        """Test POST /v1/salons with invalid email format"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "name": "Test Salon",
                "address": "123 Main St",
                "phone": "+1-555-0123",
                "email": "invalid-email-format"
            }

            response = await client.post(
                "/v1/salons",
                json=request_data,
                headers={"Authorization": "Bearer valid-token"}
            )

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_salon_unauthorized(self):
        """Test POST /v1/salons without authentication"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "name": "Test Salon",
                "address": "123 Main St",
                "phone": "+1-555-0123",
                "email": "info@salon.com"
            }

            response = await client.post("/v1/salons", json=request_data)

            assert response.status_code == status.HTTP_401_UNAUTHORIZED