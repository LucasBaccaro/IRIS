# Implementation Plan: Beauty Salon Management Backend

**Branch**: `001-construye-un-backend` | **Date**: 2025-09-18 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-construye-un-backend/spec.md`

## Execution Flow (/plan command scope)
```
1. Load feature spec from Input path
   → If not found: ERROR "No feature spec at {path}"
2. Fill Technical Context (scan for NEEDS CLARIFICATION)
   → Detect Project Type from context (web=frontend+backend, mobile=app+api)
   → Set Structure Decision based on project type
3. Fill the Constitution Check section based on the content of the constitution document.
4. Evaluate Constitution Check section below
   → If violations exist: Document in Complexity Tracking
   → If no justification possible: ERROR "Simplify approach first"
   → Update Progress Tracking: Initial Constitution Check
5. Execute Phase 0 → research.md
   → If NEEDS CLARIFICATION remain: ERROR "Resolve unknowns"
6. Execute Phase 1 → contracts, data-model.md, quickstart.md, agent-specific template file (e.g., `CLAUDE.md` for Claude Code, `.github/copilot-instructions.md` for GitHub Copilot, `GEMINI.md` for Gemini CLI, `QWEN.md` for Qwen Code or `AGENTS.md` for opencode).
7. Re-evaluate Constitution Check section
   → If new violations: Refactor design, return to Phase 1
   → Update Progress Tracking: Post-Design Constitution Check
8. Plan Phase 2 → Describe task generation approach (DO NOT create tasks.md)
9. STOP - Ready for /tasks command
```

**IMPORTANT**: The /plan command STOPS at step 7. Phases 2-4 are executed by other commands:
- Phase 2: /tasks command creates tasks.md
- Phase 3-4: Implementation execution (manual or via tools)

## Summary
Beauty salon management backend that enables salon owners to register their businesses, manage employee schedules, define services, and track client appointments with an integrated loyalty rewards system. Clients can associate with salons via unique codes, book appointments respecting availability constraints, and earn/redeem loyalty points. Implementation uses FastAPI for the REST API and Supabase as the PostgreSQL database with real-time capabilities.

## Technical Context
**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI, Supabase Python SDK, Pydantic, uvicorn
**Storage**: Supabase (PostgreSQL with real-time subscriptions)
**Testing**: pytest, httpx for async testing
**Target Platform**: Linux server / containerized deployment
**Project Type**: single (backend API only)
**Performance Goals**: 500 req/s, <200ms p95 response time
**Constraints**: Real-time availability updates, appointment conflict prevention, multi-salon client support
**Scale/Scope**: 100 salons, 10k clients (multi-salon), 50k appointments/month

## Authentication Strategy Updates
**User Registration Flows**:
- **Salon Owners**: Register → Create salon → Get unique salon code
- **Clients**: Register → Use salon code(s) → Associate with multiple salons
- **Employees**: Register → Salon owner associates them → Access calendar & availability toggle

**Role Management**:
- **Single role per user**: salon_owner | client | employee (no combinations)
- **Multi-salon clients**: Multiple client records per user (one per salon association)
- **Employee access**: View daily calendar, toggle availability on/off

**Tenant Isolation**:
- **Clients**: Salon-specific isolation (no global tenant_id)
- **Employees**: Salon-specific access via association
- **Salon Owners**: Own salon data only

## Constitution Check
*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Note**: Constitution template is generic - applying relevant principles:
- **Library-First**: FastAPI app structured as modular libraries (auth, scheduling, loyalty)
- **CLI Interface**: Expose admin functions via CLI for salon management
- **Test-First**: TDD approach with contract tests before implementation
- **Integration Testing**: Focus on appointment booking flow and data consistency
- **Simplicity**: Start with essential features, avoid over-engineering

**Initial Assessment**: PASS - Standard FastAPI + Supabase stack aligns with simplicity principles

## Project Structure

### Documentation (this feature)
```
specs/001-construye-un-backend/
├── plan.md              # This file (/plan command output)
├── research.md          # Phase 0 output (/plan command)
├── data-model.md        # Phase 1 output (/plan command)
├── quickstart.md        # Phase 1 output (/plan command)
├── contracts/           # Phase 1 output (/plan command)
└── tasks.md             # Phase 2 output (/tasks command - NOT created by /plan)
```

### Source Code (repository root)
```
# Option 1: Single project (DEFAULT)
src/
├── models/
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/
```

**Structure Decision**: Option 1 (single backend API project)

## Phase 0: Outline & Research

1. **Extract unknowns from Technical Context** above:
   - ✅ Service pricing and duration specification → Research completed
   - ✅ Appointment cancellation/modification policies → Research completed
   - ✅ Loyalty point calculation rules → Research completed
   - ✅ FastAPI + Supabase integration patterns → Research completed

2. **Generate and dispatch research agents**:
   ✅ FastAPI + Supabase best practices research completed
   ✅ Multi-tenant architecture patterns evaluated
   ✅ Real-time appointment booking conflict prevention researched
   ✅ Loyalty program implementation patterns analyzed

3. **Consolidate findings** in `research.md`:
   ✅ All technical decisions documented with rationale
   ✅ Authentication strategy: Hybrid Supabase Auth + FastAPI middleware
   ✅ Database access: Direct Supabase SDK with optimized connection pooling
   ✅ Conflict prevention: Multi-layered approach with exclusion constraints
   ✅ Loyalty system: Event-sourcing + materialized views pattern

**Output**: ✅ research.md completed with all NEEDS CLARIFICATION resolved

## Phase 1: Design & Contracts
*Prerequisites: research.md complete*

1. **Extract entities from feature spec** → `data-model.md`:
   ✅ 12 core entities identified: Salon, Employee, Service, Client, Appointment, etc.
   ✅ Multi-tenant RLS architecture with tenant_id pattern
   ✅ Exclusion constraints for appointment conflict prevention
   ✅ Event-sourcing pattern for loyalty points system
   ✅ Performance indexes and referential integrity defined

2. **Generate API contracts** from functional requirements:
   ✅ OpenAPI 3.0 specification with 15+ endpoints
   ✅ Complete request/response schemas with validation
   ✅ Authentication and error handling documented
   ✅ Multi-tenant salon management, client booking, and loyalty APIs

3. **Generate contract tests** from contracts:
   📋 Contract test generation planned for /tasks phase
   📋 Integration test scenarios defined in quickstart.md

4. **Extract test scenarios** from user stories:
   ✅ Quickstart.md with 4 complete user scenarios:
   - Salon owner registration and business setup
   - Client registration and appointment booking
   - Appointment completion and loyalty point awarding
   - Conflict prevention validation

5. **Update agent file incrementally**:
   ✅ CLAUDE.md updated with project-specific guidelines
   ✅ FastAPI + Supabase patterns documented
   ✅ Database and API conventions established
   ✅ Development commands and testing approach defined

**Output**: ✅ data-model.md, /contracts/openapi.yaml, quickstart.md, CLAUDE.md complete

## Phase 2: Task Planning Approach
*This section describes what the /tasks command will do - DO NOT execute during /plan*

**Task Generation Strategy**:
- Load `.specify/templates/tasks-template.md` as base
- Generate tasks from Phase 1 design docs (contracts, data model, quickstart)
- Each API endpoint → contract test task [P]
- Each database table → model creation task [P]
- Each user scenario → integration test task
- Implementation tasks to make tests pass

**Ordering Strategy**:
- TDD order: Tests before implementation
- Dependency order: Models before services before API routes
- Mark [P] for parallel execution (independent components)

**Estimated Tasks**:
1. Database schema setup and migration scripts
2. Pydantic model definitions (12 core entities) [P]
3. Supabase client and authentication middleware setup
4. Contract tests for all API endpoints (15+ tests) [P]
5. Business logic services (salon, appointment, loyalty) [P]
6. FastAPI route implementations
7. Integration tests for user scenarios (4 scenarios)
8. Error handling and validation middleware
9. Performance optimization and monitoring setup

**Estimated Output**: 25-30 numbered, ordered tasks in tasks.md

**IMPORTANT**: This phase is executed by the /tasks command, NOT by /plan

## Phase 3+: Future Implementation
*These phases are beyond the scope of the /plan command*

**Phase 3**: Task execution (/tasks command creates tasks.md)
**Phase 4**: Implementation (execute tasks.md following constitutional principles)
**Phase 5**: Validation (run tests, execute quickstart.md, performance validation)

## Complexity Tracking
*Fill ONLY if Constitution Check has violations that must be justified*

No constitutional violations identified. Standard FastAPI + Supabase architecture aligns with simplicity principles.

## Progress Tracking
*This checklist is updated during execution flow*

**Phase Status**:
- [x] Phase 0: Research complete (/plan command)
- [x] Phase 1: Design complete (/plan command) - **UPDATED with authentication clarifications**
- [x] Phase 2: Task planning complete (/plan command - describe approach only)
- [ ] Phase 3: Tasks generated (/tasks command)
- [ ] Phase 4: Implementation complete
- [ ] Phase 5: Validation passed

**Gate Status**:
- [x] Initial Constitution Check: PASS
- [x] Post-Design Constitution Check: PASS
- [x] All NEEDS CLARIFICATION resolved (including authentication flows)
- [x] Complexity deviations documented (none required)

**Recent Updates (Authentication Clarifications)**:
- ✅ Employee self-registration and salon association flow defined
- ✅ Multi-salon client support implemented
- ✅ Real-time availability toggle for employees added
- ✅ RLS policies updated for role-based access without global tenant_id
- ✅ API contracts extended with employee management endpoints
- ✅ Quickstart scenarios updated with all 5 user flows

---
*Based on Constitution v2.1.1 - See `/memory/constitution.md`*