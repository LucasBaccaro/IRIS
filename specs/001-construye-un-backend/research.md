# Research Phase: Beauty Salon Management Backend

**Date**: 2025-09-18
**Purpose**: Resolve technical unknowns and establish architectural decisions for FastAPI + Supabase implementation

## Key Technical Decisions

### 1. Authentication Strategy
**Decision**: Hybrid Approach (Supabase Auth + FastAPI Middleware)
**Rationale**:
- Supabase Auth handles JWT lifecycle, user management, and security best practices
- FastAPI middleware provides application-specific logic like tenant context and rate limiting
- Row Level Security (RLS) + application-level checks for defense in depth
- tenant_id stored in app_metadata for security and RLS policy access

**Alternatives considered**:
- Pure Supabase Auth (limited business logic control)
- Custom JWT implementation (reinventing security wheels)

### 2. Database Access Pattern
**Decision**: Direct Supabase SDK with Optimized Connection Pooling
**Rationale**:
- Native integration with Supabase auth and real-time features
- Supavisor connection pooling with transaction-level mode for performance
- Async patterns throughout FastAPI for non-blocking I/O
- Production pool configuration: 25 connections, 10 overflow, 30s timeout

**Alternatives considered**:
- Raw PostgreSQL connections (loses Supabase integration benefits)
- ORM-based approach (additional complexity layer)

### 3. Real-time Capabilities
**Decision**: Supabase Realtime + FastAPI WebSockets
**Rationale**:
- Supabase Realtime for database change notifications (appointment CRUD)
- FastAPI WebSockets for salon-specific business logic and client connections
- Database triggers for appointment status changes and conflict detection
- Supabase Broadcast for ephemeral messages (live availability updates)

**Alternatives considered**:
- Pure WebSocket implementation (requires custom change detection)
- Polling-based updates (higher latency and resource usage)

### 4. Appointment Conflict Prevention
**Decision**: Multi-layered Approach
**Rationale**:
- PostgreSQL exclusion constraints prevent overlapping time slots at database level
- Application-level optimistic locking with version columns for business logic
- SELECT FOR UPDATE for critical booking operations
- Serializable transactions for high-concurrency periods

**Implementation**:
```sql
-- Database constraint for stylist time conflicts
ALTER TABLE appointments ADD CONSTRAINT no_overlap_appointments
EXCLUDE USING gist (
    stylist_id WITH =,
    tstzrange(start_time, end_time, '[]') WITH &&
) WHERE (status != 'cancelled');
```

**Alternatives considered**:
- Application-only conflict checking (race conditions possible)
- Pessimistic locking throughout (performance impact)

### 5. Loyalty Points System
**Decision**: Event-Sourcing + Materialized Views Pattern
**Rationale**:
- Immutable event log ensures audit trail and data integrity
- Materialized views provide fast balance calculations
- Background jobs handle complex rules and point expiration
- Temporal tables for historical analysis and compliance

**Schema Design**:
- loyalty_events table for all point transactions
- loyalty_balances materialized view for current balances
- Background refresh and point expiration processing

**Alternatives considered**:
- Simple balance columns (no audit trail, race conditions)
- Real-time calculation (performance impact at scale)

### 6. Multi-Tenant Architecture
**Decision**: Shared Database with RLS + Tenant ID Pattern
**Rationale**:
- Denormalized tenant_id in all business tables for simplicity
- RLS policies using JWT app_metadata for automatic tenant isolation
- Partition tables for high-volume data (appointments, transactions)
- Horizontal scaling preparation with proper indexing

**Tenant Isolation Example**:
```sql
CREATE POLICY tenant_isolation ON appointments
FOR ALL USING (
    tenant_id = (auth.jwt() ->> 'app_metadata')::json ->> 'tenant_id'
);
```

**Alternatives considered**:
- Separate databases per tenant (operational complexity)
- Schema-per-tenant (PostgreSQL connection limits)

## Service Pricing and Duration Clarifications

**Resolution for FR-004**: Services must include:
- Base price (money type)
- Duration in minutes (integer)
- Service category (hair, nails, beauty, etc.)
- Employee skill requirements (optional constraint)
- Booking buffer time (5-15 minutes between appointments)

## Appointment Policies Clarifications

**Resolution for FR-014**: Appointment management rules:
- Cancellation: Up to 24 hours before appointment
- Modification: Up to 2 hours before appointment (subject to availability)
- No-show: Automatic status update after 15-minute grace period
- Rescheduling: Preserves original loyalty point allocation

## Loyalty Points Rules Clarifications

**Resolution for FR-015 & FR-016**: Loyalty program specifications:
- **Point Calculation**: 1 point per $1 spent on services (configurable per salon)
- **Redemption Rate**: 100 points = $10 discount (configurable per salon)
- **Point Expiration**: 12 months from earned date
- **Benefit Types**: Service discounts, free add-ons, priority booking
- **Minimum Redemption**: 50 points minimum per transaction

## Performance and Scale Planning

**Target Metrics**:
- 500 concurrent requests/second
- <200ms p95 response time for booking operations
- Support for 100 salons, 10k active clients
- 50k appointments/month across all tenants

**Monitoring Strategy**:
- Supabase built-in monitoring for database performance
- FastAPI middleware for request tracing and performance metrics
- Connection pool monitoring and alerting
- RLS policy performance impact tracking

## Error Handling and Edge Cases

**Appointment Scheduling**:
- Outside business hours: Return 400 with available time windows
- Employee unavailable: Return 409 with alternative suggestions
- Service unavailable: Return 404 with salon service catalog
- Double booking attempt: Return 409 with conflict details

**Loyalty Points**:
- Insufficient balance: Return 400 with current balance
- Expired points: Automatic cleanup with notification
- Invalid redemption: Return 400 with available benefits

## Security Considerations

**Data Protection**:
- All PII encrypted at rest via Supabase default encryption
- JWT tokens with short expiration (1 hour) and refresh mechanism
- Rate limiting on booking endpoints (10 requests/minute per user)
- Input validation with Pydantic models for all API endpoints

**Compliance**:
- GDPR-compliant data retention policies
- User data export capabilities
- Right to deletion with appointment history anonymization

---

**Status**: ✅ All NEEDS CLARIFICATION items resolved
**Next Phase**: Design & Contracts (Phase 1)