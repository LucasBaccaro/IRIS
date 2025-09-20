"""Contract tests for Services PUT and DELETE endpoints"""

import pytest
from httpx import AsyncClient
from fastapi import status

from src.main import app


class TestServicesPutContract:
    """Test contract for PUT /v1/services/{service_id}"""

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_update_service_valid_request(self):
        """Test PUT /v1/services/{service_id} with valid data"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            update_data = {
                "name": "Corte de Cabello Premium",
                "price": 35.99,
                "duration_minutes": 60
            }

            response = await client.put(
                "/v1/services/550e8400-e29b-41d4-a716-446655440001",
                json=update_data,
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Contract expectations for successful service update
            if response.status_code == status.HTTP_200_OK:
                response_data = response.json()
                assert "id" in response_data
                assert response_data["name"] == update_data["name"]
                assert float(response_data["price"]) == update_data["price"]
                assert response_data["duration_minutes"] == update_data["duration_minutes"]
                assert "updated_at" in response_data
            elif response.status_code == status.HTTP_404_NOT_FOUND:
                # Service not found
                response_data = response.json()
                assert "detail" in response_data
            else:
                # Could be 400 (validation), 401 (unauthorized), or 403 (forbidden)
                assert response.status_code in [
                    status.HTTP_400_BAD_REQUEST,
                    status.HTTP_401_UNAUTHORIZED,
                    status.HTTP_403_FORBIDDEN
                ]

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_update_service_partial_data(self):
        """Test PUT /v1/services/{service_id} with partial update"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            update_data = {
                "price": 29.99
                # Only updating price
            }

            response = await client.put(
                "/v1/services/550e8400-e29b-41d4-a716-446655440001",
                json=update_data,
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should work for partial updates
            assert response.status_code in [
                status.HTTP_200_OK,
                status.HTTP_404_NOT_FOUND,
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN
            ]

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_update_service_invalid_price(self):
        """Test PUT /v1/services/{service_id} with invalid price"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            invalid_data = {
                "price": -5.00  # Invalid: price must be positive
            }

            response = await client.put(
                "/v1/services/550e8400-e29b-41d4-a716-446655440001",
                json=invalid_data,
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should return validation error
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_update_service_unauthorized(self):
        """Test PUT /v1/services/{service_id} without authorization"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            update_data = {"price": 25.00}

            response = await client.put(
                "/v1/services/550e8400-e29b-41d4-a716-446655440001",
                json=update_data
                # No Authorization header
            )

            # Should return unauthorized
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_update_service_non_owner(self):
        """Test PUT /v1/services/{service_id} with non-owner user"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            update_data = {"price": 25.00}

            response = await client.put(
                "/v1/services/550e8400-e29b-41d4-a716-446655440001",
                json=update_data,
                headers={"Authorization": "Bearer employee-token"}  # Employee, not owner
            )

            # Should return forbidden
            assert response.status_code == status.HTTP_403_FORBIDDEN

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_update_service_nonexistent(self):
        """Test PUT /v1/services/{service_id} with nonexistent service"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            update_data = {"price": 25.00}

            response = await client.put(
                "/v1/services/999e8400-e29b-41d4-a716-446655440000",  # Nonexistent service
                json=update_data,
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should return not found
            assert response.status_code == status.HTTP_404_NOT_FOUND


class TestServicesDeleteContract:
    """Test contract for DELETE /v1/services/{service_id}"""

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_delete_service_valid_request(self):
        """Test DELETE /v1/services/{service_id} with valid request"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.delete(
                "/v1/services/550e8400-e29b-41d4-a716-446655440001",
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Contract expectations for successful service deletion
            if response.status_code == status.HTTP_204_NO_CONTENT:
                # Should return no content for successful deletion
                assert response.content == b""
            elif response.status_code == status.HTTP_404_NOT_FOUND:
                # Service not found
                response_data = response.json()
                assert "detail" in response_data
            elif response.status_code == status.HTTP_400_BAD_REQUEST:
                # Service has future appointments
                response_data = response.json()
                assert "detail" in response_data
            else:
                # Could be 401 (unauthorized) or 403 (forbidden)
                assert response.status_code in [
                    status.HTTP_401_UNAUTHORIZED,
                    status.HTTP_403_FORBIDDEN
                ]

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_delete_service_unauthorized(self):
        """Test DELETE /v1/services/{service_id} without authorization"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.delete(
                "/v1/services/550e8400-e29b-41d4-a716-446655440001"
                # No Authorization header
            )

            # Should return unauthorized
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_delete_service_non_owner(self):
        """Test DELETE /v1/services/{service_id} with non-owner user"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.delete(
                "/v1/services/550e8400-e29b-41d4-a716-446655440001",
                headers={"Authorization": "Bearer employee-token"}  # Employee, not owner
            )

            # Should return forbidden
            assert response.status_code == status.HTTP_403_FORBIDDEN

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_delete_service_nonexistent(self):
        """Test DELETE /v1/services/{service_id} with nonexistent service"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.delete(
                "/v1/services/999e8400-e29b-41d4-a716-446655440000",  # Nonexistent service
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should return not found
            assert response.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_delete_service_with_future_appointments(self):
        """Test DELETE /v1/services/{service_id} when service has future appointments"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.delete(
                "/v1/services/550e8400-e29b-41d4-a716-446655440002",  # Service with appointments
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should return bad request if service has future appointments
            if response.status_code == status.HTTP_400_BAD_REQUEST:
                response_data = response.json()
                assert "detail" in response_data
                assert "future appointments" in response_data["detail"].lower()
            else:
                # Could also be 204 (no future appointments), 404 (not found), etc.
                assert response.status_code in [
                    status.HTTP_204_NO_CONTENT,
                    status.HTTP_404_NOT_FOUND,
                    status.HTTP_401_UNAUTHORIZED,
                    status.HTTP_403_FORBIDDEN
                ]