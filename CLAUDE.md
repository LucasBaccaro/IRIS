# IRIS Development Guidelines

Auto-generated from all feature plans. Last updated: 2025-09-18

## Active Technologies
- Python 3.11+ with FastAPI framework (001-construye-un-backend)
- Supabase (PostgreSQL with real-time capabilities) (001-construye-un-backend)
- Pydantic for data validation (001-construye-un-backend)
- pytest for testing (001-construye-un-backend)

## Project Structure
```
src/
├── models/          # Pydantic data models and database entities
├── services/        # Business logic and service layer
├── cli/            # Command-line interface for admin functions
└── lib/            # Shared libraries and utilities

tests/
├── contract/       # API contract tests (OpenAPI validation)
├── integration/    # End-to-end business flow tests
└── unit/          # Unit tests for individual components

specs/
└── 001-construye-un-backend/  # Current feature specification
    ├── spec.md               # Business requirements
    ├── plan.md              # Implementation plan
    ├── data-model.md        # Database schema design
    ├── quickstart.md        # Validation scenarios
    └── contracts/           # API contracts (OpenAPI)
```

## Commands
```bash
# Development
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Testing
pytest tests/ -v
pytest tests/contract/ -v  # API contract validation
pytest tests/integration/ -v  # Business flow tests

# Database
supabase start  # Local development
supabase db reset  # Reset local database
supabase db push  # Deploy schema changes
```

## Code Style
- **Multi-tenant Architecture**: All business tables include `tenant_id` for RLS isolation
- **Async/Await**: Use async patterns throughout FastAPI application
- **Pydantic Models**: Define request/response schemas with validation
- **Error Handling**: Return appropriate HTTP status codes with meaningful error messages
- **Authentication**: Use Supabase Auth with FastAPI middleware for tenant context
- **Database Access**: Use Supabase Python SDK directly, avoid raw SQL queries
- **Testing**: TDD approach - write tests before implementation

## Database Patterns
- **Row Level Security (RLS)**: Enabled on all business tables with tenant isolation
- **Optimistic Locking**: Use version fields for appointment booking conflicts
- **Event Sourcing**: Loyalty points stored as immutable events, not balances
- **Exclusion Constraints**: Prevent appointment time conflicts at database level
- **Materialized Views**: For real-time loyalty balance calculations

## API Conventions
- **REST Endpoints**: Follow standard HTTP methods and status codes
- **Authentication**: Bearer token (Supabase JWT) required for all endpoints
- **Response Format**: Consistent JSON structure with error details
- **Validation**: Use Pydantic for request validation and OpenAPI schema generation
- **Versioning**: API versioned at `/v1/` prefix

## Recent Changes
- 001-construye-un-backend: Added beauty salon management backend with FastAPI + Supabase
  - Multi-tenant salon, employee, and client management
  - Appointment booking with real-time conflict prevention
  - Loyalty points system with event sourcing pattern
  - Comprehensive API contracts and integration test scenarios

<!-- MANUAL ADDITIONS START -->
<!-- Add project-specific guidelines, conventions, or notes here -->
<!-- MANUAL ADDITIONS END -->