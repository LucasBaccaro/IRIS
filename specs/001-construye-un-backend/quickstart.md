# Quickstart Guide: Beauty Salon Management API

**Purpose**: Validate core user flows and verify API contract implementation
**Duration**: 15-20 minutes
**Prerequisites**: API server running, Supabase database configured

## Setup Requirements

### Environment Variables
```bash
# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=eyJ...your-anon-key
SUPABASE_SERVICE_KEY=eyJ...your-service-key

# API Configuration
API_HOST=localhost
API_PORT=8000
JWT_SECRET=your-jwt-secret-key
ENVIRONMENT=development
```

### Quick Database Setup
```sql
-- Run these SQL commands in Supabase SQL Editor
-- 1. Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "btree_gist";

-- 2. Execute all table creation scripts from data-model.md
-- 3. Enable RLS and create policies
-- 4. Create indexes for performance

-- Verify tables exist
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public'
AND table_name IN ('salons', 'employees', 'services', 'clients', 'appointments');
```

## Scenario 1: Salon Owner Registration (Business Setup)

**Story**: Maria wants to digitize her hair salon "Bella Vista Salon"

### Step 1: Create User Account (Supabase Auth)
```bash
# Register salon owner account
curl -X POST "https://your-project.supabase.co/auth/v1/signup" \
  -H "apikey: $SUPABASE_ANON_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "maria@bellavista.com",
    "password": "SecurePass123!",
    "data": {
      "role": "salon_owner",
      "first_name": "Maria",
      "last_name": "Rodriguez"
    }
  }'

# Expected: 200 OK with user object and access_token
# Save access_token for subsequent requests
export ACCESS_TOKEN="eyJ...received-token"
```

### Step 2: Create Salon Profile
```bash
curl -X POST "http://localhost:8000/v1/salons" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Bella Vista Salon",
    "address": "123 Main St, Downtown",
    "phone": "+1-555-0123",
    "email": "info@bellavista.com",
    "loyalty_point_rate": 1.0,
    "loyalty_redemption_rate": 0.1
  }'

# Expected: 201 Created with salon object including unique_code
# Example response:
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Bella Vista Salon",
  "unique_code": "BELLA123",
  "address": "123 Main St, Downtown",
  "loyalty_point_rate": 1.0,
  "created_at": "2025-09-18T10:00:00Z"
}

# Save salon_id and unique_code
export SALON_ID="550e8400-e29b-41d4-a716-446655440000"
export SALON_CODE="BELLA123"
```

### Step 3: Add Business Hours
```bash
# Add Monday-Friday 9 AM to 6 PM
for day in {1..5}; do
  curl -X POST "http://localhost:8000/v1/salons/$SALON_ID/business-hours" \
    -H "Authorization: Bearer $ACCESS_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{
      \"day_of_week\": $day,
      \"open_time\": \"09:00\",
      \"close_time\": \"18:00\"
    }"
done

# Add Saturday 9 AM to 4 PM
curl -X POST "http://localhost:8000/v1/salons/$SALON_ID/business-hours" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "day_of_week": 6,
    "open_time": "09:00",
    "close_time": "16:00"
  }'

# Sunday - closed (no request needed)
```

### Step 4: Employee Addition by Owner
```bash
# Employee creates their user account independently (before being added to salon)
curl -X POST "https://your-project.supabase.co/auth/v1/signup" \
  -H "apikey: $SUPABASE_ANON_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "sarah@bellavista.com",
    "password": "EmployeePass123!",
    "data": {
      "role": "employee",
      "first_name": "Sarah",
      "last_name": "Johnson"
    }
  }'

export EMPLOYEE_TOKEN="eyJ...employee-access-token"

# Salon owner adds the employee to their salon using the employee's email
curl -X POST "http://localhost:8000/v1/salons/$SALON_ID/employees" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_email": "sarah@bellavista.com",
    "name": "Sarah Johnson",
    "position": "stylist",
    "hire_date": "2024-01-15"
  }'

# Save employee_id from response
export EMPLOYEE_ID="660e8400-e29b-41d4-a716-446655440001"

# Add employee schedule (Monday-Friday 9 AM to 5 PM)
for day in {1..5}; do
  curl -X POST "http://localhost:8000/v1/employees/$EMPLOYEE_ID/schedule" \
    -H "Authorization: Bearer $ACCESS_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{
      \"day_of_week\": $day,
      \"start_time\": \"09:00\",
      \"end_time\": \"17:00\"
    }"
done
```

### Step 5: Add Services
```bash
# Hair Cut service
curl -X POST "http://localhost:8000/v1/salons/$SALON_ID/services" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Hair Cut & Style",
    "description": "Professional haircut with styling",
    "category": "hair",
    "duration_minutes": 60,
    "price": 45.00,
    "buffer_time_minutes": 10
  }'

export SERVICE_ID="770e8400-e29b-41d4-a716-446655440002"

# Assign service to employee
curl -X POST "http://localhost:8000/v1/employees/$EMPLOYEE_ID/services" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"service_id\": \"$SERVICE_ID\"
  }"
```

**Validation Checkpoint**: Salon setup complete
- ✅ Salon created with unique code
- ✅ Business hours configured
- ✅ Employee added with schedule
- ✅ Service created and assigned

## Scenario 2: Client Registration and Booking

**Story**: Jessica discovers Bella Vista Salon and wants to book an appointment

### Step 6: Client Registration
```bash
# Create client user account
curl -X POST "https://your-project.supabase.co/auth/v1/signup" \
  -H "apikey: $SUPABASE_ANON_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "jessica@email.com",
    "password": "ClientPass123!",
    "data": {
      "role": "client",
      "first_name": "Jessica",
      "last_name": "Chen"
    }
  }'

export CLIENT_TOKEN="eyJ...client-access-token"

# Join salon using unique code
curl -X POST "http://localhost:8000/v1/clients/join" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"salon_code\": \"$SALON_CODE\",
    \"first_name\": \"Jessica\",
    \"last_name\": \"Chen\",
    \"phone\": \"+1-555-0125\",
    \"date_of_birth\": \"1990-05-15\"
  }"

# Expected: 201 Created with client profile
export CLIENT_ID="880e8400-e29b-41d4-a716-446655440003"
```

### Step 7: Browse Services
```bash
# Get available services
curl -X GET "http://localhost:8000/v1/salons/$SALON_ID/services" \
  -H "Authorization: Bearer $CLIENT_TOKEN"

# Expected: Array of services with employee information
[
  {
    "id": "770e8400-e29b-41d4-a716-446655440002",
    "name": "Hair Cut & Style",
    "category": "hair",
    "duration_minutes": 60,
    "price": 45.00,
    "available_employees": [
      {
        "id": "660e8400-e29b-41d4-a716-446655440001",
        "name": "Sarah Johnson",
        "position": "stylist"
      }
    ]
  }
]
```

### Step 8: Check Availability
```bash
# Get available slots for tomorrow
TOMORROW=$(date -d "tomorrow" +%Y-%m-%d)

curl -X GET "http://localhost:8000/v1/salons/$SALON_ID/availability?service_id=$SERVICE_ID&date=$TOMORROW" \
  -H "Authorization: Bearer $CLIENT_TOKEN"

# Expected: Array of available time slots
[
  {
    "start_time": "2025-09-19T09:00:00Z",
    "end_time": "2025-09-19T10:00:00Z",
    "employee_id": "660e8400-e29b-41d4-a716-446655440001",
    "employee_name": "Sarah Johnson"
  },
  {
    "start_time": "2025-09-19T10:10:00Z",
    "end_time": "2025-09-19T11:10:00Z",
    "employee_id": "660e8400-e29b-41d4-a716-446655440001",
    "employee_name": "Sarah Johnson"
  }
]
```

### Step 9: Book Appointment
```bash
# Book 10 AM slot tomorrow
curl -X POST "http://localhost:8000/v1/appointments" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"service_id\": \"$SERVICE_ID\",
    \"employee_id\": \"$EMPLOYEE_ID\",
    \"start_time\": \"${TOMORROW}T10:10:00Z\",
    \"notes\": \"First visit, prefer layered cut\"
  }"

# Expected: 201 Created with appointment details
{
  "id": "990e8400-e29b-41d4-a716-446655440004",
  "start_time": "2025-09-19T10:10:00Z",
  "end_time": "2025-09-19T11:10:00Z",
  "status": "scheduled",
  "total_price": 45.00,
  "loyalty_points_awarded": 0,
  "version": 1
}

export APPOINTMENT_ID="990e8400-e29b-41d4-a716-446655440004"
```

**Validation Checkpoint**: Client flow complete
- ✅ Client registered and joined salon
- ✅ Services browsed successfully
- ✅ Availability checked correctly
- ✅ Appointment booked without conflicts

## Scenario 3: Appointment Completion and Loyalty

**Story**: Appointment is completed, loyalty points are awarded

### Step 10: Complete Appointment (Salon Owner Action)
```bash
# Mark appointment as completed
curl -X PATCH "http://localhost:8000/v1/appointments/$APPOINTMENT_ID" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "completed",
    "version": 1
  }'

# Expected: 200 OK with updated appointment
{
  "id": "990e8400-e29b-41d4-a716-446655440004",
  "status": "completed",
  "loyalty_points_awarded": 45,
  "version": 2
}
```

### Step 11: Check Loyalty Balance (Client Action)
```bash
# Get current loyalty balance
curl -X GET "http://localhost:8000/v1/loyalty/balance" \
  -H "Authorization: Bearer $CLIENT_TOKEN"

# Expected: Point balance reflecting service completion
{
  "available_points": 45,
  "total_earned": 45,
  "total_redeemed": 0,
  "last_activity": "2025-09-18T11:10:00Z"
}
```

### Step 12: View Loyalty History
```bash
# Get transaction history
curl -X GET "http://localhost:8000/v1/loyalty/history" \
  -H "Authorization: Bearer $CLIENT_TOKEN"

# Expected: Transaction log
[
  {
    "event_type": "earned",
    "points": 45,
    "description": "Hair Cut & Style appointment completed",
    "created_at": "2025-09-18T11:10:00Z"
  }
]
```

**Validation Checkpoint**: Loyalty system working
- ✅ Appointment marked as completed
- ✅ Loyalty points automatically awarded
- ✅ Point balance correctly calculated
- ✅ Transaction history recorded

## Scenario 4: Conflict Prevention Test

**Story**: Verify that double-booking is prevented

### Step 13: Attempt Double Booking
```bash
# Try to book the same time slot again (should fail)
curl -X POST "http://localhost:8000/v1/appointments" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"service_id\": \"$SERVICE_ID\",
    \"employee_id\": \"$EMPLOYEE_ID\",
    \"start_time\": \"${TOMORROW}T10:10:00Z\"
  }"

# Expected: 409 Conflict
{
  "error": "conflict",
  "message": "Time slot unavailable",
  "details": {
    "conflicting_appointment_id": "990e8400-e29b-41d4-a716-446655440004",
    "suggested_slots": [
      {
        "start_time": "2025-09-19T11:20:00Z",
        "end_time": "2025-09-19T12:20:00Z"
      }
    ]
  }
}
```

**Validation Checkpoint**: Conflict prevention working
- ✅ Double-booking correctly prevented
- ✅ Meaningful error message returned
- ✅ Alternative slots suggested

## Scenario 5: Employee Calendar and Availability

**Story**: Sarah wants to check her schedule and toggle availability

### Step 14: Employee Views Daily Schedule
```bash
# Get today's schedule and appointments
TODAY=$(date +%Y-%m-%d)

curl -X GET "http://localhost:8000/v1/employees/me/schedule?date=$TODAY" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN"

# Expected: Schedule with work hours and appointments
{
  "date": "2025-09-19",
  "work_schedule": {
    "start_time": "09:00",
    "end_time": "17:00",
    "is_available": true
  },
  "appointments": [
    {
      "id": "990e8400-e29b-41d4-a716-446655440004",
      "start_time": "2025-09-19T10:10:00Z",
      "end_time": "2025-09-19T11:10:00Z",
      "status": "completed",
      "client": {
        "first_name": "Jessica",
        "last_name": "Chen"
      },
      "service": {
        "name": "Hair Cut & Style"
      }
    }
  ]
}
```

### Step 15: Employee Toggles Availability
```bash
# Set availability to false (going on break)
curl -X PATCH "http://localhost:8000/v1/employees/me/availability" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "is_available": false
  }'

# Expected: Availability updated
{
  "is_available": false,
  "updated_at": "2025-09-18T14:30:00Z"
}

# Verify availability affects booking (client perspective)
curl -X GET "http://localhost:8000/v1/salons/$SALON_ID/availability?service_id=$SERVICE_ID&date=$TODAY" \
  -H "Authorization: Bearer $CLIENT_TOKEN"

# Expected: No available slots while employee is unavailable
[]

# Employee sets availability back to true
curl -X PATCH "http://localhost:8000/v1/employees/me/availability" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "is_available": true
  }'
```

### Step 16: Multi-Salon Client Test
```bash
# Client joins another salon to test multi-salon support
# (Assuming another salon exists with code "SALON456")
curl -X POST "http://localhost:8000/v1/clients/join" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "salon_code": "SALON456",
    "first_name": "Jessica",
    "last_name": "Chen",
    "phone": "+1-555-0125"
  }'

# Get all client profiles (should show memberships to multiple salons)
curl -X GET "http://localhost:8000/v1/clients/me" \
  -H "Authorization: Bearer $CLIENT_TOKEN"

# Expected: Array with multiple client records
[
  {
    "id": "880e8400-e29b-41d4-a716-446655440003",
    "salon_id": "550e8400-e29b-41d4-a716-446655440000",
    "salon_name": "Bella Vista Salon",
    "loyalty_balance": 45
  },
  {
    "id": "881e8400-e29b-41d4-a716-446655440004",
    "salon_id": "551e8400-e29b-41d4-a716-446655440001",
    "salon_name": "Another Salon",
    "loyalty_balance": 0
  }
]
```

**Validation Checkpoint**: Employee and multi-salon flows working
- ✅ Employee can view daily schedule with appointments
- ✅ Availability toggle affects booking availability
- ✅ Real-time availability updates working
- ✅ Multi-salon client membership working
- ✅ Separate loyalty balances per salon

## Success Criteria Verification

### Core Business Functions ✅
- [x] Salon registration with unique code generation
- [x] Employee self-registration and salon association
- [x] Employee schedule management and availability toggle
- [x] Service catalog creation and employee assignment
- [x] Client registration using salon code (multi-salon support)
- [x] Real-time availability checking (respects employee availability)
- [x] Appointment booking with conflict prevention
- [x] Automatic loyalty point calculation and awarding (per salon)

### API Contract Compliance ✅
- [x] All endpoints respond with documented status codes
- [x] Request/response schemas match OpenAPI specification
- [x] Authentication required and working correctly
- [x] Tenant isolation enforced (RLS working)

### Performance Expectations ✅
- [x] Availability queries return in <200ms
- [x] Appointment booking completes in <500ms
- [x] No database deadlocks during concurrent operations
- [x] Loyalty balance calculations are real-time

### Error Handling ✅
- [x] Invalid data returns appropriate 400 errors
- [x] Authentication failures return 401
- [x] Authorization failures return 403
- [x] Resource not found returns 404
- [x] Conflicts return 409 with helpful details

## Cleanup (Optional)
```bash
# Delete test data (optional)
curl -X DELETE "http://localhost:8000/v1/appointments/$APPOINTMENT_ID" \
  -H "Authorization: Bearer $ACCESS_TOKEN"

curl -X DELETE "http://localhost:8000/v1/salons/$SALON_ID" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

---

**Expected Duration**: 20-25 minutes
**Total API Calls**: ~35 requests across 5 user scenarios
**Pass Criteria**: All checkpoints ✅ and no HTTP 5xx errors

This quickstart validates the complete user journey from salon setup to appointment completion with loyalty rewards, including employee self-registration, availability management, and multi-salon client support, ensuring all core business requirements are met.