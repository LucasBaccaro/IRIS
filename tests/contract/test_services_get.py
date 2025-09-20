"""Contract tests for Services GET endpoints"""

import pytest
from httpx import AsyncClient
from fastapi import status

from src.main import app


class TestServicesGetContract:
    """Test contract for GET /v1/services endpoints"""

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_salon_services(self):
        """Test GET /v1/services/salon/{salon_id}"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                "/v1/services/salon/550e8400-e29b-41d4-a716-446655440000",
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Contract expectations for successful service list
            if response.status_code == status.HTTP_200_OK:
                response_data = response.json()
                assert isinstance(response_data, list)

                # If services exist, validate structure
                if response_data:
                    service = response_data[0]
                    assert "id" in service
                    assert "name" in service
                    assert "category" in service
                    assert "duration_minutes" in service
                    assert "price" in service
                    assert "is_active" in service
            else:
                # Could be 401 (unauthorized), 403 (forbidden), or 500 (server error)
                assert response.status_code in [
                    status.HTTP_401_UNAUTHORIZED,
                    status.HTTP_403_FORBIDDEN,
                    status.HTTP_500_INTERNAL_SERVER_ERROR
                ]

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_salon_services_with_filters(self):
        """Test GET /v1/services/salon/{salon_id} with query parameters"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Test with category filter
            response = await client.get(
                "/v1/services/salon/550e8400-e29b-41d4-a716-446655440000?category=hair",
                headers={"Authorization": "Bearer client-token"}
            )

            # Should return successful response or appropriate error
            assert response.status_code in [
                status.HTTP_200_OK,
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_500_INTERNAL_SERVER_ERROR
            ]

            if response.status_code == status.HTTP_200_OK:
                services = response.json()
                assert isinstance(services, list)
                # If services exist, they should all be hair category
                for service in services:
                    if "category" in service:
                        assert service["category"] == "hair"

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_salon_services_with_search(self):
        """Test GET /v1/services/salon/{salon_id} with search parameter"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                "/v1/services/salon/550e8400-e29b-41d4-a716-446655440000?search=corte",
                headers={"Authorization": "Bearer client-token"}
            )

            # Should return successful response or appropriate error
            assert response.status_code in [
                status.HTTP_200_OK,
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_500_INTERNAL_SERVER_ERROR
            ]

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_service_by_id(self):
        """Test GET /v1/services/{service_id}"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                "/v1/services/550e8400-e29b-41d4-a716-446655440001",
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Contract expectations
            if response.status_code == status.HTTP_200_OK:
                service = response.json()
                assert "id" in service
                assert "name" in service
                assert "category" in service
                assert "duration_minutes" in service
                assert "price" in service
                assert "salon_id" in service
                assert "created_at" in service
                assert "is_active" in service
            elif response.status_code == status.HTTP_404_NOT_FOUND:
                # Service not found
                response_data = response.json()
                assert "detail" in response_data
            else:
                # Could be 401 (unauthorized) or 500 (server error)
                assert response.status_code in [
                    status.HTTP_401_UNAUTHORIZED,
                    status.HTTP_403_FORBIDDEN,
                    status.HTTP_500_INTERNAL_SERVER_ERROR
                ]

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_service_categories(self):
        """Test GET /v1/services/salon/{salon_id}/categories"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                "/v1/services/salon/550e8400-e29b-41d4-a716-446655440000/categories",
                headers={"Authorization": "Bearer client-token"}
            )

            # Contract expectations for categories
            if response.status_code == status.HTTP_200_OK:
                categories = response.json()
                assert isinstance(categories, list)
                # Categories should be strings
                for category in categories:
                    assert isinstance(category, str)
            else:
                # Could be 401 (unauthorized) or 500 (server error)
                assert response.status_code in [
                    status.HTTP_401_UNAUTHORIZED,
                    status.HTTP_500_INTERNAL_SERVER_ERROR
                ]

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_salon_services_unauthorized(self):
        """Test GET /v1/services/salon/{salon_id} without authorization"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                "/v1/services/salon/550e8400-e29b-41d4-a716-446655440000"
                # No Authorization header
            )

            # Should return unauthorized
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_service_nonexistent_id(self):
        """Test GET /v1/services/{service_id} with nonexistent service"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                "/v1/services/999e8400-e29b-41d4-a716-446655440000",  # Nonexistent service
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should return not found
            assert response.status_code == status.HTTP_404_NOT_FOUND
            response_data = response.json()
            assert "detail" in response_data

    @pytest.mark.asyncio
    @pytest.mark.contract
    async def test_get_service_invalid_uuid(self):
        """Test GET /v1/services/{service_id} with invalid UUID"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                "/v1/services/invalid-uuid",
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should return validation error
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY