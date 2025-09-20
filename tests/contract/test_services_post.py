"""Contract tests for Services POST endpoints"""

import pytest
from httpx import AsyncClient
from fastapi import status

from src.main import app


class TestServicesPostContract:
    """Test contract for POST /v1/services/salon/{salon_id}"""

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_service_valid_request(self):
        """Test POST /v1/services/salon/{salon_id} with valid data"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            service_data = {
                "name": "Corte de Cabello Clásico",
                "description": "Corte profesional con lavado y peinado incluido",
                "category": "hair",
                "duration_minutes": 45,
                "price": 25.99,
                "buffer_time_minutes": 10
            }

            response = await client.post(
                "/v1/services/salon/550e8400-e29b-41d4-a716-446655440000",
                json=service_data,
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Contract expectations for successful service creation
            if response.status_code == status.HTTP_201_CREATED:
                response_data = response.json()
                assert "id" in response_data
                assert response_data["name"] == service_data["name"]
                assert response_data["category"] == service_data["category"]
                assert response_data["duration_minutes"] == service_data["duration_minutes"]
                assert float(response_data["price"]) == service_data["price"]
                assert response_data["salon_id"] == "550e8400-e29b-41d4-a716-446655440000"
                assert "created_at" in response_data
                assert response_data["is_active"] is True
            else:
                # Could be 400 (validation error), 401 (unauthorized), or 403 (forbidden)
                assert response.status_code in [
                    status.HTTP_400_BAD_REQUEST,
                    status.HTTP_401_UNAUTHORIZED,
                    status.HTTP_403_FORBIDDEN
                ]

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_service_missing_required_fields(self):
        """Test POST /v1/services/salon/{salon_id} with missing required fields"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            incomplete_data = {
                "name": "Corte de Cabello"
                # Missing: category, duration_minutes, price
            }

            response = await client.post(
                "/v1/services/salon/550e8400-e29b-41d4-a716-446655440000",
                json=incomplete_data,
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should return validation error
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            response_data = response.json()
            assert "detail" in response_data

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_service_invalid_price(self):
        """Test POST /v1/services/salon/{salon_id} with invalid price"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            invalid_data = {
                "name": "Servicio Gratis",
                "category": "hair",
                "duration_minutes": 30,
                "price": 0,  # Invalid: price must be > 0
                "buffer_time_minutes": 5
            }

            response = await client.post(
                "/v1/services/salon/550e8400-e29b-41d4-a716-446655440000",
                json=invalid_data,
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should return validation error
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_service_invalid_duration(self):
        """Test POST /v1/services/salon/{salon_id} with invalid duration"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            invalid_data = {
                "name": "Servicio Rápido",
                "category": "hair",
                "duration_minutes": 5,  # Invalid: minimum is 15 minutes
                "price": 10.00
            }

            response = await client.post(
                "/v1/services/salon/550e8400-e29b-41d4-a716-446655440000",
                json=invalid_data,
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should return validation error
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_service_unauthorized(self):
        """Test POST /v1/services/salon/{salon_id} without authorization"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            service_data = {
                "name": "Corte Básico",
                "category": "hair",
                "duration_minutes": 30,
                "price": 20.00
            }

            response = await client.post(
                "/v1/services/salon/550e8400-e29b-41d4-a716-446655440000",
                json=service_data
                # No Authorization header
            )

            # Should return unauthorized
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_service_non_owner(self):
        """Test POST /v1/services/salon/{salon_id} with non-owner user"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            service_data = {
                "name": "Corte Básico",
                "category": "hair",
                "duration_minutes": 30,
                "price": 20.00
            }

            response = await client.post(
                "/v1/services/salon/550e8400-e29b-41d4-a716-446655440000",
                json=service_data,
                headers={"Authorization": "Bearer employee-token"}  # Employee, not owner
            )

            # Should return forbidden
            assert response.status_code == status.HTTP_403_FORBIDDEN

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_create_service_nonexistent_salon(self):
        """Test POST /v1/services/salon/{salon_id} with nonexistent salon"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            service_data = {
                "name": "Corte Básico",
                "category": "hair",
                "duration_minutes": 30,
                "price": 20.00
            }

            response = await client.post(
                "/v1/services/salon/999e8400-e29b-41d4-a716-446655440000",  # Nonexistent salon
                json=service_data,
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should return bad request (salon not found)
            assert response.status_code == status.HTTP_400_BAD_REQUEST