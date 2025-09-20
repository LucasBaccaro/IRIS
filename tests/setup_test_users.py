#!/usr/bin/env python3
"""
Setup script to create test users in Supabase for testing.
This script creates the users that are referenced in our test JWT tokens.
"""

import asyncio
import os
from datetime import datetime, timezone
from supabase import create_client, Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Test user data that matches our JWT tokens in conftest.py
TEST_USERS = [
    {
        "id": "660e8400-e29b-41d4-a716-446655440001",  # salon_owner
        "email": "test-salon-owner@example.com",
        "password": "TestPass123!",
        "role": "salon_owner",
        "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
        "first_name": "Test",
        "last_name": "Owner"
    },
    {
        "id": "770e8400-e29b-41d4-a716-446655440002",  # employee
        "email": "test-employee@example.com",
        "password": "TestPass123!",
        "role": "employee",
        "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
        "first_name": "Test",
        "last_name": "Employee"
    },
    {
        "id": "880e8400-e29b-41d4-a716-446655440003",  # client
        "email": "test-client@example.com",
        "password": "TestPass123!",
        "role": "client",
        "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
        "first_name": "Test",
        "last_name": "Client"
    }
]

def get_supabase_client() -> Client:
    """Create Supabase client with service key for admin operations"""
    url = os.getenv("SUPABASE_URL")
    service_key = os.getenv("SUPABASE_SERVICE_KEY")

    if not url or not service_key:
        raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_KEY must be set in environment")

    return create_client(url, service_key)

def create_test_user(supabase: Client, user_data: dict):
    """Create a test user in Supabase Auth"""
    try:
        # Create user via Admin API
        response = supabase.auth.admin.create_user({
            "id": user_data["id"],
            "email": user_data["email"],
            "password": user_data["password"],
            "email_confirm": True,  # Auto-confirm email for testing
            "app_metadata": {
                "role": user_data["role"],
                "tenant_id": user_data["tenant_id"]
            },
            "user_metadata": {
                "first_name": user_data["first_name"],
                "last_name": user_data["last_name"]
            }
        })

        print(f"✅ Created user: {user_data['email']} ({user_data['role']})")
        return response

    except Exception as e:
        # Check if user already exists
        if "already exists" in str(e).lower() or "user_already_exists" in str(e).lower():
            print(f"⚠️  User already exists: {user_data['email']} ({user_data['role']})")
            return None
        else:
            print(f"❌ Failed to create user {user_data['email']}: {e}")
            raise

def verify_user_exists(supabase: Client, user_id: str, email: str):
    """Verify that a user exists in the database"""
    try:
        # Try to get user by ID
        response = supabase.auth.admin.get_user_by_id(user_id)
        if response.user:
            print(f"✅ Verified user exists: {email}")
            return True
        else:
            print(f"❌ User not found: {email}")
            return False
    except Exception as e:
        print(f"❌ Error verifying user {email}: {e}")
        return False

async def main():
    """Main function to create test users"""
    print("🚀 Setting up test users for IRIS Beauty Salon Backend...")
    print()

    try:
        # Create Supabase client
        supabase = get_supabase_client()
        print("✅ Connected to Supabase")
        print()

        # Create each test user
        print("Creating test users...")
        for user_data in TEST_USERS:
            create_test_user(supabase, user_data)

        print()
        print("Verifying users were created...")
        all_verified = True
        for user_data in TEST_USERS:
            verified = verify_user_exists(supabase, user_data["id"], user_data["email"])
            if not verified:
                all_verified = False

        print()
        if all_verified:
            print("🎉 All test users created and verified successfully!")
            print()
            print("Test user credentials:")
            for user_data in TEST_USERS:
                print(f"  {user_data['role']}: {user_data['email']} / {user_data['password']}")
        else:
            print("❌ Some users were not created successfully")
            return 1

    except Exception as e:
        print(f"❌ Setup failed: {e}")
        return 1

    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)