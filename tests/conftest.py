"""Pytest configuration and fixtures for Beauty Salon Management Backend tests"""

import pytest
import asyncio
import jwt
from datetime import datetime, timezone, timedelta
from typing import AsyncGenerator
from httpx import AsyncClient
from unittest.mock import patch

from src.main import app


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Create an async HTTP client for testing"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


def create_test_jwt(user_id: str, role: str, tenant_id: str = "550e8400-e29b-41d4-a716-446655440000") -> str:
    """Create a test JWT token"""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "role": role,
        "tenant_id": tenant_id,
        "email": f"test-{role}@example.com",
        "iat": now,
        "exp": now + timedelta(hours=1),
        "aud": "authenticated",
        "iss": "https://test.supabase.co/auth/v1"
    }
    # Use a test secret for JWT signing
    return jwt.encode(payload, "test-secret", algorithm="HS256")


@pytest.fixture
def auth_headers():
    """Mock authentication headers for testing"""
    return {
        "salon_owner": {
            "Authorization": f"Bearer {create_test_jwt('660e8400-e29b-41d4-a716-446655440001', 'salon_owner')}"
        },
        "employee": {
            "Authorization": f"Bearer {create_test_jwt('770e8400-e29b-41d4-a716-446655440002', 'employee')}"
        },
        "client": {
            "Authorization": f"Bearer {create_test_jwt('880e8400-e29b-41d4-a716-446655440003', 'client')}"
        },
    }


@pytest.fixture(autouse=True)
def mock_jwt_decoder():
    """Mock JWT decoder for testing"""
    def mock_decode(token: str):
        # Remove Bearer prefix if present
        if token.startswith('Bearer '):
            token = token[7:]

        # Handle special test tokens
        if token == "employee-token":
            return {
                "sub": "770e8400-e29b-41d4-a716-446655440002",
                "role": "employee",
                "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "employee@example.com"
            }
        elif token == "client-token":
            return {
                "sub": "880e8400-e29b-41d4-a716-446655440003",
                "role": "client",
                "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "client@example.com"
            }
        elif token == "salon-owner-token":
            return {
                "sub": "660e8400-e29b-41d4-a716-446655440001",
                "role": "salon_owner",
                "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "owner@example.com"
            }

        # Decode test JWT
        try:
            return jwt.decode(token, "test-secret", algorithms=["HS256"])
        except:
            # Fallback for any token that doesn't decode
            return {
                "sub": "660e8400-e29b-41d4-a716-446655440001",
                "role": "salon_owner",
                "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "test@example.com"
            }

    with patch('src.lib.auth_middleware.JWTDecoder.decode_jwt', side_effect=mock_decode):
        yield


# Mock test data for integration tests
@pytest.fixture
def test_salon_data():
    """Sample salon data for testing"""
    return {
        "name": "Test Salon",
        "address": "123 Test Street",
        "phone": "+1-555-0123",
        "email": "test@salon.com",
        "loyalty_point_rate": 1.0,
        "loyalty_redemption_rate": 0.1
    }


@pytest.fixture
def test_client_data():
    """Sample client data for testing"""
    return {
        "salon_code": "TEST123",
        "first_name": "Test",
        "last_name": "Client",
        "phone": "+1-555-0124",
        "date_of_birth": "1990-01-01"
    }


@pytest.fixture
def test_appointment_data():
    """Sample appointment data for testing"""
    return {
        "service_id": "550e8400-e29b-41d4-a716-446655440000",
        "employee_id": "660e8400-e29b-41d4-a716-446655440001",
        "start_time": "2025-09-20T10:00:00Z",
        "notes": "Test appointment"
    }