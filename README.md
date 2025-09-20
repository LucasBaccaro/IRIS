# Beauty Salon Management Backend

FastAPI-based backend for managing beauty salon operations with multi-tenant support, real-time appointment booking, and loyalty rewards system.

## Features

- **Multi-tenant Architecture**: Salon owners, employees, and clients with role-based access
- **Appointment Management**: Real-time booking with conflict prevention
- **Employee Management**: Self-registration, availability toggle, calendar access
- **Multi-salon Support**: Clients can join multiple salons
- **Loyalty Program**: Event-sourced points system with automatic calculation
- **Real-time Updates**: Supabase realtime for availability changes

## Tech Stack

- **Backend**: FastAPI + Python 3.11+
- **Database**: Supabase (PostgreSQL with RLS)
- **Authentication**: Supabase Auth + FastAPI middleware
- **Testing**: pytest with contract and integration tests
- **Validation**: Pydantic models with comprehensive validation

## Quick Start

### Prerequisites

- Python 3.11+
- Supabase account and project
- Git

### Installation

1. **Clone and setup**:
```bash
git clone <repository-url>
cd IRIS
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Environment setup**:
```bash
cp .env.example .env
# Edit .env with your Supabase credentials
```

3. **Database setup**:
```bash
# Run SQL scripts in your Supabase SQL Editor:
# 1. database/001_initial_schema.sql
# 2. database/002_rls_policies.sql
```

4. **Run the application**:
```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

5. **Access the API**:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

## Development Status

### ✅ Completed (TDD Setup Phase)

- [x] **T001-T005**: Project structure and configuration
- [x] **T006-T025**: Complete test suite (contract + integration tests)
- [x] **Database Schema**: Multi-tenant schema with RLS policies
- [x] **API Contracts**: OpenAPI specification with 14+ endpoints
- [x] **Test Framework**: pytest with async support and fixtures

### 🚧 Current Status: Ready for Implementation

The project follows **Test-Driven Development (TDD)**:

1. ✅ **Tests Written First**: All contract and integration tests are implemented
2. 🔄 **Tests Currently Fail**: As expected in TDD (no implementation yet)
3. ⏳ **Next Phase**: Implement features to make tests pass

### 📋 Next Tasks (T026+)

- **T026-T036**: Pydantic models for all entities
- **T037-T039**: Supabase integration and auth middleware
- **T040-T045**: Business logic services
- **T046-T053**: FastAPI route implementations

## Testing

### Run Tests

```bash
# All tests
python -m pytest

# Contract tests only
python -m pytest tests/contract/ -v

# Integration tests only
python -m pytest tests/integration/ -v

# Specific test file
python -m pytest tests/contract/test_salons_post.py -v

# With coverage
python -m pytest --cov=src tests/
```

### Test Structure

```
tests/
├── contract/         # API contract tests (OpenAPI validation)
├── integration/      # End-to-end business flow tests
├── unit/             # Unit tests for business logic
└── conftest.py       # Test configuration and fixtures
```

## API Documentation

### Authentication Flows

1. **Salon Owners**: Register → Create salon → Get unique code
2. **Clients**: Register → Use salon code(s) → Associate with multiple salons
3. **Employees**: Register → Salon owner associates them → Access calendar

### Key Endpoints

- `POST /v1/salons` - Create salon
- `POST /v1/clients/join` - Join salon using code
- `POST /v1/appointments` - Book appointment
- `PATCH /v1/employees/me/availability` - Toggle availability
- `GET /v1/loyalty/balance` - Check loyalty points

### Example Usage

See `specs/001-construye-un-backend/quickstart.md` for complete API usage examples.

## Database Schema

### Core Entities

- **Salons**: Business profiles with unique codes
- **Employees**: Staff with schedules and availability
- **Clients**: Multi-salon customers with loyalty accounts
- **Appointments**: Bookings with conflict prevention
- **Services**: Salon offerings with pricing
- **Loyalty Events**: Point transactions (event sourcing)

### Security

- **Row Level Security (RLS)**: Automatic tenant isolation
- **JWT Authentication**: Supabase Auth integration
- **Role-based Access**: Owner/Employee/Client permissions

## Development Guidelines

### Code Style

```bash
# Format code
black src/ tests/
isort src/ tests/

# Type checking
mypy src/

# Linting
flake8 src/ tests/
```

### TDD Workflow

1. **Red**: Tests fail (current state)
2. **Green**: Implement minimum code to pass tests
3. **Refactor**: Improve code while keeping tests green

### Parallel Development

Tasks marked `[P]` can be developed in parallel:
- Pydantic models (different files)
- Contract tests (independent endpoints)
- Service classes (separate business domains)

## Architecture

### Multi-tenant Design

- **Salon-level isolation**: RLS policies based on salon association
- **User roles**: Single role per user (owner|employee|client)
- **Multi-salon clients**: Separate client records per salon

### Real-time Features

- **Availability updates**: Employee availability toggle
- **Appointment conflicts**: Real-time conflict detection
- **Loyalty points**: Automatic calculation on completion

### Performance

- **Connection pooling**: Optimized Supabase connections
- **Exclusion constraints**: Database-level conflict prevention
- **Materialized views**: Fast loyalty balance calculations
- **Indexed queries**: Optimized for tenant isolation

## Contributing

1. **Follow TDD**: Write tests before implementation
2. **Use type hints**: Full mypy compliance required
3. **Test coverage**: Maintain >90% coverage
4. **Security first**: Never expose sensitive data

## License

MIT License - see LICENSE file for details.

---

**Status**: TDD Setup Complete ✅ | Ready for Implementation 🚀