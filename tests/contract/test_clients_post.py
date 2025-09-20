"""Contract test for POST /v1/clients/join endpoint"""

import pytest
from httpx import AsyncClient
from fastapi import status

from src.main import app


class TestClientsJoinContract:
    """Contract tests for client salon join endpoint"""

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_join_salon_valid_request(self):
        """Test POST /v1/clients/join with valid salon code and client data"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "salon_code": "SALON123",
                "first_name": "Jessica",
                "last_name": "Chen",
                "phone": "+1-555-0125",
                "date_of_birth": "1990-05-15"
            }

            response = await client.post(
                "/v1/clients/join",
                json=request_data,
                headers={"Authorization": "Bearer client-token"}
            )

            # Contract expectations for successful join
            if response.status_code == status.HTTP_201_CREATED:
                response_data = response.json()
                assert "id" in response_data
                assert "salon_id" in response_data
                assert "user_id" in response_data
                assert response_data["first_name"] == request_data["first_name"]
                assert response_data["last_name"] == request_data["last_name"]
                assert response_data["phone"] == request_data["phone"]
                assert response_data["date_of_birth"] == request_data["date_of_birth"]
                assert "loyalty_balance" in response_data
                assert response_data["loyalty_balance"] == 0
                assert "joined_at" in response_data
                assert response_data["is_active"] is True
            else:
                # Could be 400 if salon code invalid or 409 if already joined
                assert response.status_code in [
                    status.HTTP_400_BAD_REQUEST,
                    status.HTTP_409_CONFLICT
                ]

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_join_salon_invalid_code(self):
        """Test POST /v1/clients/join with invalid salon code"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "salon_code": "INVALID",
                "first_name": "Test",
                "last_name": "User",
                "phone": "+1-555-0000"
            }

            response = await client.post(
                "/v1/clients/join",
                json=request_data,
                headers={"Authorization": "Bearer client-token"}
            )

            assert response.status_code == status.HTTP_400_BAD_REQUEST
            error_data = response.json()
            assert "detail" in error_data

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_join_salon_missing_required_fields(self):
        """Test POST /v1/clients/join with missing required fields"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Missing first_name and last_name
            request_data = {
                "salon_code": "SALON123",
                "phone": "+1-555-0000"
            }

            response = await client.post(
                "/v1/clients/join",
                json=request_data,
                headers={"Authorization": "Bearer client-token"}
            )

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_join_salon_already_joined(self):
        """Test POST /v1/clients/join when already joined to salon"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "salon_code": "SALON123",
                "first_name": "Existing",
                "last_name": "Client",
                "phone": "+1-555-0001"
            }

            # First join attempt
            response1 = await client.post(
                "/v1/clients/join",
                json=request_data,
                headers={"Authorization": "Bearer existing-client-token"}
            )

            # Second join attempt with same user/salon
            response2 = await client.post(
                "/v1/clients/join",
                json=request_data,
                headers={"Authorization": "Bearer existing-client-token"}
            )

            # Second attempt should return conflict
            if response1.status_code == status.HTTP_201_CREATED:
                assert response2.status_code == status.HTTP_409_CONFLICT

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_join_salon_invalid_phone_format(self):
        """Test POST /v1/clients/join with invalid phone format"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "salon_code": "SALON123",
                "first_name": "Test",
                "last_name": "User",
                "phone": "invalid-phone"
            }

            response = await client.post(
                "/v1/clients/join",
                json=request_data,
                headers={"Authorization": "Bearer client-token"}
            )

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_join_salon_unauthorized(self):
        """Test POST /v1/clients/join without authentication"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            request_data = {
                "salon_code": "SALON123",
                "first_name": "Test",
                "last_name": "User"
            }

            response = await client.post("/v1/clients/join", json=request_data)

            assert response.status_code == status.HTTP_401_UNAUTHORIZED