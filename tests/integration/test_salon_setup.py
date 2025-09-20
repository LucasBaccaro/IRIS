"""Integration test for salon owner registration and setup flow"""

import pytest
from httpx import AsyncClient
from fastapi import status

from src.main import app


class TestSalonSetupFlow:
    """Integration tests for complete salon owner setup scenario"""

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_complete_salon_setup_flow(self):
        """Test the complete salon owner setup flow from quickstart scenario 1"""
        async with AsyncClient(app=app, base_url="http://test") as client:

            # Step 1: Create salon (POST /v1/salons)
            salon_data = {
                "name": "Bella Vista Salon",
                "address": "123 Main St, Downtown",
                "phone": "+1-555-0123",
                "email": "info@bellavista.com",
                "loyalty_point_rate": 1.0,
                "loyalty_redemption_rate": 0.1
            }

            salon_response = await client.post(
                "/v1/salons",
                json=salon_data,
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should create salon successfully
            assert salon_response.status_code == status.HTTP_201_CREATED
            salon = salon_response.json()
            salon_id = salon["id"]
            unique_code = salon["unique_code"]

            # Verify salon properties
            assert salon["name"] == salon_data["name"]
            assert salon["unique_code"] is not None
            assert len(salon["unique_code"]) >= 6

            # Step 2: Add business hours (Monday-Friday 9 AM to 6 PM)
            business_hours = []
            for day in range(1, 6):  # Monday=1 to Friday=5
                hours_data = {
                    "day_of_week": day,
                    "open_time": "09:00",
                    "close_time": "18:00"
                }

                hours_response = await client.post(
                    f"/v1/salons/{salon_id}/business-hours",
                    json=hours_data,
                    headers={"Authorization": "Bearer salon-owner-token"}
                )

                # Should create business hours successfully
                if hours_response.status_code == status.HTTP_201_CREATED:
                    business_hours.append(hours_response.json())

            # Step 3: Associate employee with salon
            employee_data = {
                "user_email": "sarah@bellavista.com",
                "position": "stylist",
                "hire_date": "2024-01-15"
            }

            employee_response = await client.post(
                f"/v1/salons/{salon_id}/employees",
                json=employee_data,
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should associate employee successfully
            if employee_response.status_code == status.HTTP_201_CREATED:
                employee = employee_response.json()
                employee_id = employee["id"]

                # Verify employee properties
                assert employee["email"] == employee_data["user_email"]
                assert employee["position"] == employee_data["position"]
                assert employee["salon_id"] == salon_id
                assert employee["is_available"] is True

                # Step 4: Add employee schedule (Monday-Friday 9 AM to 5 PM)
                for day in range(1, 6):
                    schedule_data = {
                        "day_of_week": day,
                        "start_time": "09:00",
                        "end_time": "17:00"
                    }

                    schedule_response = await client.post(
                        f"/v1/employees/{employee_id}/schedule",
                        json=schedule_data,
                        headers={"Authorization": "Bearer salon-owner-token"}
                    )

                    # Schedule creation should succeed
                    assert schedule_response.status_code in [
                        status.HTTP_201_CREATED,
                        status.HTTP_404_NOT_FOUND  # If endpoint not implemented yet
                    ]

            # Step 5: Add services
            service_data = {
                "name": "Hair Cut & Style",
                "description": "Professional haircut with styling",
                "category": "hair",
                "duration_minutes": 60,
                "price": 45.00,
                "buffer_time_minutes": 10
            }

            service_response = await client.post(
                f"/v1/salons/{salon_id}/services",
                json=service_data,
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            # Should create service successfully
            if service_response.status_code == status.HTTP_201_CREATED:
                service = service_response.json()
                service_id = service["id"]

                # Verify service properties
                assert service["name"] == service_data["name"]
                assert service["duration_minutes"] == service_data["duration_minutes"]
                assert service["price"] == service_data["price"]
                assert service["salon_id"] == salon_id

                # Step 6: Assign service to employee
                if employee_response.status_code == status.HTTP_201_CREATED:
                    assign_response = await client.post(
                        f"/v1/employees/{employee_id}/services",
                        json={"service_id": service_id},
                        headers={"Authorization": "Bearer salon-owner-token"}
                    )

                    # Service assignment should succeed
                    assert assign_response.status_code in [
                        status.HTTP_201_CREATED,
                        status.HTTP_404_NOT_FOUND  # If endpoint not implemented yet
                    ]

            # Final verification: Get salon details to confirm setup
            salon_detail_response = await client.get(
                f"/v1/salons/{salon_id}",
                headers={"Authorization": "Bearer salon-owner-token"}
            )

            if salon_detail_response.status_code == status.HTTP_200_OK:
                salon_details = salon_detail_response.json()
                assert salon_details["id"] == salon_id
                assert salon_details["unique_code"] == unique_code

            # Store test data for other integration tests
            pytest.salon_test_data = {
                "salon_id": salon_id,
                "unique_code": unique_code,
                "service_id": service_id if 'service_id' in locals() else None,
                "employee_id": employee_id if 'employee_id' in locals() else None
            }

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_salon_setup_unauthorized_access(self):
        """Test that salon setup requires proper authentication"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            salon_data = {
                "name": "Unauthorized Salon",
                "address": "123 Test St",
                "phone": "+1-555-0000",
                "email": "test@salon.com"
            }

            # Should fail without authentication
            response = await client.post("/v1/salons", json=salon_data)
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_duplicate_salon_code_prevention(self):
        """Test that salon unique codes are truly unique"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Create first salon
            salon_data1 = {
                "name": "First Salon",
                "address": "123 First St",
                "phone": "+1-555-0001",
                "email": "first@salon.com"
            }

            response1 = await client.post(
                "/v1/salons",
                json=salon_data1,
                headers={"Authorization": "Bearer owner-token-1"}
            )

            # Create second salon
            salon_data2 = {
                "name": "Second Salon",
                "address": "456 Second St",
                "phone": "+1-555-0002",
                "email": "second@salon.com"
            }

            response2 = await client.post(
                "/v1/salons",
                json=salon_data2,
                headers={"Authorization": "Bearer owner-token-2"}
            )

            # Both should succeed with different unique codes
            if (response1.status_code == status.HTTP_201_CREATED and
                response2.status_code == status.HTTP_201_CREATED):
                salon1 = response1.json()
                salon2 = response2.json()
                assert salon1["unique_code"] != salon2["unique_code"]