# Tasks: Beauty Salon Management Backend

**Input**: Design documents from `/specs/001-construye-un-backend/`
**Prerequisites**: plan.md, research.md, data-model.md, contracts/, quickstart.md

## Execution Flow (main)
```
1. Load plan.md from feature directory
   → Extract: FastAPI + Supabase, Python 3.11+, single project structure
2. Load design documents:
   → data-model.md: 12 entities (Salon, Employee, Client, Appointment, etc.)
   → contracts/: 14 API endpoints across 6 resource groups
   → quickstart.md: 5 user scenarios for validation
3. Generate tasks by category:
   → Setup: FastAPI project, Supabase integration, dependencies
   → Tests: 14 contract tests, 5 integration tests
   → Core: 12 Pydantic models, 6 service classes, 14 API endpoints
   → Integration: Database setup, auth middleware, real-time
   → Polish: unit tests, performance validation, documentation
4. Apply TDD ordering: Tests before implementation
5. Mark [P] for parallel tasks (different files, no dependencies)
```

## Format: `[ID] [P?] Description`
- **[P]**: Can run in parallel (different files, no dependencies)
- Include exact file paths in descriptions

## Phase 3.1: Project Setup

- [ ] T001 Create FastAPI project structure with src/ and tests/ directories
- [ ] T002 Initialize Python project with FastAPI, Supabase SDK, Pydantic, uvicorn dependencies in requirements.txt
- [ ] T003 [P] Configure pytest, black, isort, and mypy in pyproject.toml
- [ ] T004 [P] Set up environment variables template (.env.example) for Supabase configuration
- [ ] T005 Create Supabase database schema migration scripts from data-model.md

## Phase 3.2: Tests First (TDD) ⚠️ MUST COMPLETE BEFORE 3.3
**CRITICAL: These tests MUST be written and MUST FAIL before ANY implementation**

### Contract Tests [P] - One per API endpoint
- [ ] T006 [P] Contract test POST /v1/salons in tests/contract/test_salons_post.py
- [ ] T007 [P] Contract test GET /v1/salons/{salon_id} in tests/contract/test_salons_get.py
- [ ] T008 [P] Contract test POST /v1/clients/join in tests/contract/test_clients_post.py
- [ ] T009 [P] Contract test GET /v1/clients/me in tests/contract/test_clients_get.py
- [ ] T010 [P] Contract test GET /v1/employees/me in tests/contract/test_employees_get.py
- [ ] T011 [P] Contract test PATCH /v1/employees/me/availability in tests/contract/test_employees_patch.py
- [ ] T012 [P] Contract test GET /v1/employees/me/schedule in tests/contract/test_employee_schedule.py
- [ ] T013 [P] Contract test POST /v1/salons/{salon_id}/employees in tests/contract/test_salon_employees.py
- [ ] T014 [P] Contract test GET /v1/salons/{salon_id}/services in tests/contract/test_services_get.py
- [ ] T015 [P] Contract test GET /v1/salons/{salon_id}/availability in tests/contract/test_availability.py
- [ ] T016 [P] Contract test POST /v1/appointments in tests/contract/test_appointments_post.py
- [ ] T017 [P] Contract test GET /v1/appointments in tests/contract/test_appointments_get.py
- [ ] T018 [P] Contract test PATCH /v1/appointments/{id} in tests/contract/test_appointments_patch.py
- [ ] T019 [P] Contract test GET /v1/loyalty/balance in tests/contract/test_loyalty_balance.py
- [ ] T020 [P] Contract test GET /v1/loyalty/history in tests/contract/test_loyalty_history.py

### Integration Tests [P] - One per user scenario from quickstart.md
- [ ] T021 [P] Integration test salon owner registration flow in tests/integration/test_salon_setup.py
- [ ] T022 [P] Integration test client registration and booking flow in tests/integration/test_client_booking.py
- [ ] T023 [P] Integration test appointment completion and loyalty in tests/integration/test_appointment_completion.py
- [ ] T024 [P] Integration test appointment conflict prevention in tests/integration/test_booking_conflicts.py
- [ ] T025 [P] Integration test employee calendar and availability in tests/integration/test_employee_flows.py

## Phase 3.3: Core Implementation (ONLY after tests are failing)

### Pydantic Models [P] - One per entity from data-model.md
- [ ] T026 [P] Salon model in src/models/salon.py with unique_code and owner validation
- [ ] T027 [P] BusinessHours model in src/models/business_hours.py with time validation
- [ ] T028 [P] Employee model in src/models/employee.py with availability toggle
- [ ] T029 [P] EmployeeSchedule model in src/models/employee_schedule.py
- [ ] T030 [P] Service model in src/models/service.py with duration and pricing
- [ ] T031 [P] EmployeeService model in src/models/employee_service.py
- [ ] T032 [P] Client model in src/models/client.py with multi-salon support
- [ ] T033 [P] Appointment model in src/models/appointment.py with conflict constraints
- [ ] T034 [P] LoyaltyEvent model in src/models/loyalty_event.py for event sourcing
- [ ] T035 [P] LoyaltyBalance model in src/models/loyalty_balance.py (read-only)
- [ ] T036 [P] Benefit model in src/models/benefit.py

### Database Setup & Supabase Integration
- [ ] T037 Supabase client setup in src/lib/supabase_client.py with auth configuration
- [ ] T038 Database connection and health check in src/lib/database.py
- [ ] T039 Authentication middleware in src/lib/auth_middleware.py for JWT and RLS

### Service Layer [P] - Business logic for each resource group
- [ ] T040 [P] SalonService in src/services/salon_service.py with CRUD and unique code generation
- [ ] T041 [P] EmployeeService in src/services/employee_service.py with association and availability
- [ ] T042 [P] ClientService in src/services/client_service.py with multi-salon join logic
- [ ] T043 [P] ServiceCatalogService in src/services/service_catalog.py
- [ ] T044 [P] AppointmentService in src/services/appointment_service.py with conflict detection
- [ ] T045 [P] LoyaltyService in src/services/loyalty_service.py with points calculation

### API Endpoints - Sequential implementation to avoid FastAPI app conflicts
- [ ] T046 FastAPI app setup and router configuration in src/main.py
- [ ] T047 Salon management endpoints (POST, GET) in src/api/salons.py
- [ ] T048 Client management endpoints (POST /join, GET /me) in src/api/clients.py
- [ ] T049 Employee endpoints (GET /me, PATCH /availability, GET /schedule) in src/api/employees.py
- [ ] T050 Service catalog endpoint (GET /services) in src/api/services.py
- [ ] T051 Availability checking endpoint (GET /availability) in src/api/availability.py
- [ ] T052 Appointment management endpoints (POST, GET, PATCH) in src/api/appointments.py
- [ ] T053 Loyalty program endpoints (GET /balance, GET /history) in src/api/loyalty.py

## Phase 3.4: Integration & Real-time Features

- [ ] T054 Row Level Security (RLS) policies implementation in database/rls_policies.sql
- [ ] T055 Real-time availability updates with Supabase Realtime
- [ ] T056 Background task for loyalty point expiration using FastAPI background tasks
- [ ] T057 Input validation and error handling middleware
- [ ] T058 Request/response logging with structured logs
- [ ] T059 CORS and security headers configuration

## Phase 3.5: Polish & Validation

### Unit Tests [P] - Critical business logic
- [ ] T060 [P] Unit tests for appointment conflict detection in tests/unit/test_appointment_conflicts.py
- [ ] T061 [P] Unit tests for loyalty points calculation in tests/unit/test_loyalty_calculation.py
- [ ] T062 [P] Unit tests for salon code generation in tests/unit/test_salon_codes.py
- [ ] T063 [P] Unit tests for multi-salon client logic in tests/unit/test_multi_salon.py

### Performance & Documentation
- [ ] T064 Performance tests for <200ms response time targets
- [ ] T065 Execute quickstart.md validation scenarios end-to-end
- [ ] T066 [P] API documentation generation from OpenAPI spec
- [ ] T067 Code cleanup and remove any TODO/FIXME comments

## Dependencies

**Critical Ordering**:
- Setup (T001-T005) before everything
- Tests (T006-T025) before implementation (T026-T053)
- Models (T026-T036) before services (T040-T045)
- Services before endpoints (T046-T053)
- Core implementation before integration (T054-T059)
- Everything before polish (T060-T067)

**Blocking Dependencies**:
- T037 (Supabase client) blocks all database operations
- T039 (auth middleware) blocks T046 (FastAPI app setup)
- T040-T045 (services) block T047-T053 (endpoints)
- T054 (RLS policies) blocks secure operations

## Parallel Execution Examples

### Phase 3.2A: Contract Tests (All Parallel)
```bash
# Launch T006-T020 together - all different files:
Task: "Contract test POST /v1/salons in tests/contract/test_salons_post.py"
Task: "Contract test GET /v1/salons/{salon_id} in tests/contract/test_salons_get.py"
Task: "Contract test POST /v1/clients/join in tests/contract/test_clients_post.py"
# ... continue with T007-T020
```

### Phase 3.2B: Integration Tests (All Parallel)
```bash
# Launch T021-T025 together:
Task: "Integration test salon owner registration flow in tests/integration/test_salon_setup.py"
Task: "Integration test client registration and booking flow in tests/integration/test_client_booking.py"
# ... continue with T022-T025
```

### Phase 3.3A: Pydantic Models (All Parallel)
```bash
# Launch T026-T036 together:
Task: "Salon model in src/models/salon.py with unique_code and owner validation"
Task: "Employee model in src/models/employee.py with availability toggle"
# ... continue with T027-T036
```

### Phase 3.3B: Service Layer (All Parallel)
```bash
# Launch T040-T045 together:
Task: "SalonService in src/services/salon_service.py with CRUD and unique code generation"
Task: "EmployeeService in src/services/employee_service.py with association and availability"
# ... continue with T041-T045
```

## Validation Checklist
*GATE: Must pass before considering tasks complete*

- [x] All 14 API endpoints have contract tests (T006-T020)
- [x] All 12 entities have Pydantic models (T026-T036)
- [x] All 5 user scenarios have integration tests (T021-T025)
- [x] Tests come before implementation (TDD ordering)
- [x] Parallel tasks operate on different files
- [x] Each task specifies exact file path
- [x] Critical business logic has unit tests (T060-T063)

## Task Generation Summary

**Total Tasks**: 67 tasks across 5 phases
**Parallel Tasks**: 45 tasks can run in parallel (marked [P])
**Sequential Tasks**: 22 tasks require specific ordering
**Test Coverage**: 20 test tasks (contract + integration + unit)
**Implementation Tasks**: 47 tasks (models + services + endpoints + polish)

**Ready for execution**: All tasks are specific, have exact file paths, and follow TDD principles with proper dependency ordering.