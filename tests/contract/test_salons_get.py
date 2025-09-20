"""Contract test for GET /v1/salons/{salon_id} endpoint"""

import pytest
from httpx import AsyncClient
from fastapi import status
import uuid

from src.main import app


class TestSalonsGetContract:
    """Contract tests for salon retrieval endpoint"""

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_salon_valid_id(self):
        """Test GET /v1/salons/{salon_id} with valid salon ID"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            salon_id = str(uuid.uuid4())

            response = await client.get(
                f"/v1/salons/{salon_id}",
                headers={"Authorization": "Bearer valid-token"}
            )

            # Contract expectations for successful retrieval
            if response.status_code == status.HTTP_200_OK:
                response_data = response.json()
                assert "id" in response_data
                assert "name" in response_data
                assert "unique_code" in response_data
                assert "address" in response_data
                assert "phone" in response_data
                assert "email" in response_data
                assert "owner_id" in response_data
                assert "loyalty_point_rate" in response_data
                assert "loyalty_redemption_rate" in response_data
                assert "created_at" in response_data
                assert "updated_at" in response_data

                # Validate data types
                assert isinstance(response_data["loyalty_point_rate"], (int, float))
                assert isinstance(response_data["loyalty_redemption_rate"], (int, float))
                assert response_data["loyalty_point_rate"] >= 0.1
                assert response_data["loyalty_redemption_rate"] >= 0.01
            else:
                # Should return 404 if salon doesn't exist
                assert response.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_salon_invalid_uuid(self):
        """Test GET /v1/salons/{salon_id} with invalid UUID format"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                "/v1/salons/invalid-uuid",
                headers={"Authorization": "Bearer valid-token"}
            )

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_salon_not_found(self):
        """Test GET /v1/salons/{salon_id} with non-existent salon ID"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Use a valid UUID that doesn't exist
            non_existent_id = str(uuid.uuid4())

            response = await client.get(
                f"/v1/salons/{non_existent_id}",
                headers={"Authorization": "Bearer valid-token"}
            )

            assert response.status_code == status.HTTP_404_NOT_FOUND
            error_data = response.json()
            assert "detail" in error_data

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_salon_unauthorized(self):
        """Test GET /v1/salons/{salon_id} without authentication"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            salon_id = str(uuid.uuid4())

            response = await client.get(f"/v1/salons/{salon_id}")

            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_salon_forbidden_access(self):
        """Test GET /v1/salons/{salon_id} with unauthorized access to salon"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            salon_id = str(uuid.uuid4())

            response = await client.get(
                f"/v1/salons/{salon_id}",
                headers={"Authorization": "Bearer different-user-token"}
            )

            # Should return 403 if user doesn't have access to this salon
            if response.status_code not in [status.HTTP_404_NOT_FOUND]:
                assert response.status_code == status.HTTP_403_FORBIDDEN