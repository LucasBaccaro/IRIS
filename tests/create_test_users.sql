-- Create test users for IRIS Beauty Salon Backend testing
-- These users correspond to the UUIDs used in our test JWT tokens

-- Insert test users directly into auth.users table
INSERT INTO auth.users (
    id,
    aud,
    role,
    email,
    encrypted_password,
    email_confirmed_at,
    raw_app_meta_data,
    raw_user_meta_data,
    created_at,
    updated_at,
    confirmation_token,
    email_change_token_new,
    recovery_token
) VALUES
-- Salon Owner
(
    '660e8400-e29b-41d4-a716-446655440001',
    'authenticated',
    'authenticated',
    'test-salon-owner@example.com',
    crypt('TestPass123!', gen_salt('bf')),
    NOW(),
    '{"role": "salon_owner", "tenant_id": "550e8400-e29b-41d4-a716-446655440000"}',
    '{"first_name": "Test", "last_name": "Owner"}',
    NOW(),
    NOW(),
    '',
    '',
    ''
),
-- Employee
(
    '770e8400-e29b-41d4-a716-446655440002',
    'authenticated',
    'authenticated',
    'test-employee@example.com',
    crypt('TestPass123!', gen_salt('bf')),
    NOW(),
    '{"role": "employee", "tenant_id": "550e8400-e29b-41d4-a716-446655440000"}',
    '{"first_name": "Test", "last_name": "Employee"}',
    NOW(),
    NOW(),
    '',
    '',
    ''
),
-- Client
(
    '880e8400-e29b-41d4-a716-446655440003',
    'authenticated',
    'authenticated',
    'test-client@example.com',
    crypt('TestPass123!', gen_salt('bf')),
    NOW(),
    '{"role": "client", "tenant_id": "550e8400-e29b-41d4-a716-446655440000"}',
    '{"first_name": "Test", "last_name": "Client"}',
    NOW(),
    NOW(),
    '',
    '',
    ''
)
ON CONFLICT (id) DO UPDATE SET
    email = EXCLUDED.email,
    raw_app_meta_data = EXCLUDED.raw_app_meta_data,
    raw_user_meta_data = EXCLUDED.raw_user_meta_data,
    updated_at = NOW();

-- Verify users were created
SELECT
    id,
    email,
    raw_app_meta_data->>'role' as role,
    raw_app_meta_data->>'tenant_id' as tenant_id,
    created_at
FROM auth.users
WHERE id IN (
    '660e8400-e29b-41d4-a716-446655440001',
    '770e8400-e29b-41d4-a716-446655440002',
    '880e8400-e29b-41d4-a716-446655440003'
)
ORDER BY email;