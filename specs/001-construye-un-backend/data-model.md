# Data Model: Beauty Salon Management Backend

**Date**: 2025-09-18
**Database**: Supabase (PostgreSQL)
**Architecture**: Multi-tenant with RLS + tenant_id pattern

## Core Entities

### 1. User (auth.users)
**Purpose**: Base authentication and user management (Supabase built-in)
**Relationships**: Referenced by salon_owners and clients
**Validation**: Email format, password strength via Supabase Auth

**Key Fields** (app_metadata):
- `tenant_id`: UUID - Links user to their salon
- `role`: string - 'salon_owner' | 'client' | 'employee'

### 2. Salon
**Purpose**: Represents a beauty salon business with unique identification

```sql
CREATE TABLE salons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL, -- For RLS isolation
    name VARCHAR(255) NOT NULL,
    unique_code VARCHAR(10) UNIQUE NOT NULL, -- Client signup code
    address TEXT,
    phone VARCHAR(20),
    email VARCHAR(255),
    owner_id UUID REFERENCES auth.users(id) NOT NULL,
    loyalty_point_rate DECIMAL(3,2) DEFAULT 1.00, -- Points per dollar
    loyalty_redemption_rate DECIMAL(3,2) DEFAULT 0.10, -- Dollar value per point
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

**Validation Rules**:
- unique_code: 6-10 alphanumeric characters, case-insensitive
- loyalty_point_rate: 0.1 to 10.0 (10 cents to $10 per point)
- loyalty_redemption_rate: 0.01 to 1.0 (1 cent to $1 per point)

**Relationships**:
- One-to-many: salon → employees
- One-to-many: salon → services
- One-to-many: salon → clients
- One-to-many: salon → appointments

### 3. Business Hours
**Purpose**: Defines salon operating hours by day of week

```sql
CREATE TABLE business_hours (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    day_of_week INTEGER NOT NULL, -- 0=Sunday, 1=Monday, ..., 6=Saturday
    open_time TIME,
    close_time TIME,
    is_closed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

**Validation Rules**:
- day_of_week: 0-6 range
- open_time < close_time when not closed
- No overlapping hours for same day

### 4. Employee
**Purpose**: Staff members who provide services and can access their calendar

```sql
CREATE TABLE employees (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    user_id UUID REFERENCES auth.users(id) NOT NULL, -- Required: all employees have app access
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    position VARCHAR(100), -- 'stylist', 'nail_tech', 'esthetician', etc.
    hire_date DATE,
    is_available BOOLEAN DEFAULT TRUE, -- Real-time availability toggle
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(salon_id, user_id) -- Prevent duplicate employee records per salon
);
```

**Validation Rules**:
- Email format required (for app registration)
- Position from predefined list or free text
- hire_date not in future
- One employee record per user per salon

**Relationships**:
- Many-to-one: employee → salon
- One-to-one: employee → user (required)
- One-to-many: employee → employee_schedules
- Many-to-many: employee ↔ services (via employee_services)
- One-to-many: employee → appointments

### 5. Employee Schedule
**Purpose**: Individual working hours for each employee

```sql
CREATE TABLE employee_schedules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    employee_id UUID REFERENCES employees(id) ON DELETE CASCADE,
    day_of_week INTEGER NOT NULL,
    start_time TIME,
    end_time TIME,
    is_available BOOLEAN DEFAULT TRUE,
    effective_date DATE DEFAULT CURRENT_DATE, -- For schedule changes
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

**Validation Rules**:
- day_of_week: 0-6 range
- start_time < end_time when available
- No overlapping schedules for same employee/day

### 6. Service
**Purpose**: Services offered by the salon

```sql
CREATE TABLE services (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    category VARCHAR(100), -- 'hair', 'nails', 'facial', 'massage', etc.
    duration_minutes INTEGER NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    buffer_time_minutes INTEGER DEFAULT 5, -- Time between appointments
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

**Validation Rules**:
- duration_minutes: 15-480 (15 minutes to 8 hours)
- price: > 0
- buffer_time_minutes: 0-60

**Relationships**:
- Many-to-one: service → salon
- Many-to-many: service ↔ employees (via employee_services)
- One-to-many: service → appointments

### 7. Employee Services
**Purpose**: Junction table for which employees can perform which services

```sql
CREATE TABLE employee_services (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    employee_id UUID REFERENCES employees(id) ON DELETE CASCADE,
    service_id UUID REFERENCES services(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(employee_id, service_id)
);
```

### 8. Client
**Purpose**: Customers associated with salons (can have multiple salon associations)

```sql
CREATE TABLE clients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    user_id UUID REFERENCES auth.users(id) NOT NULL,
    first_name VARCHAR(255) NOT NULL,
    last_name VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    date_of_birth DATE,
    preferences TEXT, -- JSON field for notes, allergies, etc.
    is_active BOOLEAN DEFAULT TRUE,
    joined_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(salon_id, user_id) -- One client record per user per salon
);
```

**Validation Rules**:
- Phone format validation
- date_of_birth: reasonable age range (13-120 years)
- preferences: valid JSON when provided
- One client record per user per salon (allows multi-salon membership)

**Relationships**:
- Many-to-one: client → salon
- Many-to-one: client → user (user can have multiple client records)
- One-to-many: client → appointments
- One-to-many: client → loyalty_events

**Multi-Salon Support**:
- User can be client at multiple salons
- Each salon association creates separate client record
- Loyalty points tracked per salon independently

### 9. Appointment
**Purpose**: Scheduled bookings between clients and employees for services

```sql
CREATE TABLE appointments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    client_id UUID REFERENCES clients(id) ON DELETE CASCADE,
    employee_id UUID REFERENCES employees(id) ON DELETE RESTRICT,
    service_id UUID REFERENCES services(id) ON DELETE RESTRICT,
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ NOT NULL,
    status VARCHAR(20) DEFAULT 'scheduled', -- 'scheduled', 'completed', 'cancelled', 'no_show'
    notes TEXT,
    total_price DECIMAL(10,2) NOT NULL,
    loyalty_points_awarded INTEGER DEFAULT 0,
    version INTEGER DEFAULT 1, -- For optimistic locking
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    -- Prevent overlapping appointments for same employee
    EXCLUDE USING gist (
        employee_id WITH =,
        tstzrange(start_time, end_time, '[]') WITH &&
    ) WHERE (status NOT IN ('cancelled'))
);
```

**Validation Rules**:
- start_time < end_time
- start_time in future (when creating)
- status in predefined list
- total_price >= 0
- loyalty_points_awarded >= 0

**State Transitions**:
- scheduled → completed (mark as done)
- scheduled → cancelled (cancel appointment)
- scheduled → no_show (auto-update after grace period)
- completed → cancelled (refund scenario)

### 10. Loyalty Events
**Purpose**: Immutable log of all loyalty point transactions (per salon)

```sql
CREATE TABLE loyalty_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    client_id UUID REFERENCES clients(id) ON DELETE CASCADE,
    event_type VARCHAR(20) NOT NULL, -- 'earned', 'redeemed', 'expired', 'refunded'
    points INTEGER NOT NULL, -- Positive for earned, negative for redeemed/expired
    reference_id UUID, -- appointment_id, redemption_id, etc.
    reference_type VARCHAR(50), -- 'appointment', 'redemption', 'manual_adjustment'
    description TEXT,
    expires_at TIMESTAMPTZ, -- For earned points
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

**Validation Rules**:
- event_type in predefined list
- points != 0
- expires_at required for 'earned' events (12 months from created_at)

### 11. Loyalty Balances (Materialized View)
**Purpose**: Real-time point balances for quick lookups

```sql
CREATE MATERIALIZED VIEW loyalty_balances AS
SELECT
    client_id,
    salon_id,
    SUM(CASE
        WHEN event_type = 'earned' AND (expires_at IS NULL OR expires_at > NOW())
        THEN points
        ELSE 0
    END) as available_points,
    SUM(CASE WHEN event_type = 'earned' THEN points ELSE 0 END) as total_earned,
    SUM(CASE WHEN event_type = 'redeemed' THEN ABS(points) ELSE 0 END) as total_redeemed,
    MAX(created_at) as last_activity
FROM loyalty_events
GROUP BY client_id, salon_id;

-- Refresh trigger
CREATE OR REPLACE FUNCTION refresh_loyalty_balances()
RETURNS TRIGGER AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY loyalty_balances;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER loyalty_events_trigger
AFTER INSERT OR UPDATE OR DELETE ON loyalty_events
FOR EACH STATEMENT EXECUTE FUNCTION refresh_loyalty_balances();
```

### 12. Benefits
**Purpose**: Redeemable rewards using loyalty points

```sql
CREATE TABLE benefits (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    point_cost INTEGER NOT NULL,
    benefit_type VARCHAR(50), -- 'discount_percentage', 'discount_amount', 'free_service', 'upgrade'
    benefit_value DECIMAL(10,2), -- Percentage (0.1 = 10%) or dollar amount
    applicable_service_id UUID REFERENCES services(id), -- Optional: specific service
    min_purchase_amount DECIMAL(10,2) DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

**Validation Rules**:
- point_cost > 0
- benefit_value > 0 when applicable
- benefit_type in predefined list

## Indexes for Performance

```sql
-- Core business queries
CREATE INDEX idx_appointments_employee_time ON appointments (employee_id, start_time);
CREATE INDEX idx_appointments_client_time ON appointments (client_id, start_time);
CREATE INDEX idx_appointments_salon_time ON appointments (salon_id, start_time);
CREATE INDEX idx_appointments_status ON appointments (status);

-- Tenant isolation (RLS performance)
CREATE INDEX idx_salons_tenant ON salons (tenant_id);
CREATE INDEX idx_employees_tenant ON employees (tenant_id);
CREATE INDEX idx_services_tenant ON services (tenant_id);
CREATE INDEX idx_clients_tenant ON clients (tenant_id);
CREATE INDEX idx_appointments_tenant ON appointments (tenant_id);
CREATE INDEX idx_loyalty_events_tenant ON loyalty_events (tenant_id);

-- Loyalty system performance
CREATE INDEX idx_loyalty_events_client_type ON loyalty_events (client_id, event_type);
CREATE INDEX idx_loyalty_events_expires ON loyalty_events (expires_at) WHERE event_type = 'earned';

-- Lookup optimizations
CREATE UNIQUE INDEX idx_salons_unique_code ON salons (LOWER(unique_code));
CREATE INDEX idx_employee_schedules_day ON employee_schedules (employee_id, day_of_week);
```

## Row Level Security Policies

```sql
-- Enable RLS on all tables
ALTER TABLE salons ENABLE ROW LEVEL SECURITY;
ALTER TABLE employees ENABLE ROW LEVEL SECURITY;
ALTER TABLE services ENABLE ROW LEVEL SECURITY;
ALTER TABLE clients ENABLE ROW LEVEL SECURITY;
ALTER TABLE appointments ENABLE ROW LEVEL SECURITY;
ALTER TABLE loyalty_events ENABLE ROW LEVEL SECURITY;

-- Salon ownership policy
CREATE POLICY salon_owner_access ON salons
FOR ALL USING (
    owner_id = auth.uid()
);

-- Employee access policy (own salon data only)
CREATE POLICY employee_salon_access ON salons
FOR SELECT USING (
    id IN (
        SELECT salon_id FROM employees
        WHERE user_id = auth.uid()
    )
);

-- Client multi-salon access policy
CREATE POLICY client_salon_access ON salons
FOR SELECT USING (
    id IN (
        SELECT salon_id FROM clients
        WHERE user_id = auth.uid()
    )
);

-- Employees table policies
CREATE POLICY employee_own_record ON employees
FOR ALL USING (
    user_id = auth.uid() OR
    salon_id IN (SELECT id FROM salons WHERE owner_id = auth.uid())
);

-- Clients table policies
CREATE POLICY client_own_records ON clients
FOR ALL USING (
    user_id = auth.uid() OR
    salon_id IN (SELECT id FROM salons WHERE owner_id = auth.uid())
);

-- Appointments access
CREATE POLICY appointment_access ON appointments
FOR ALL USING (
    client_id IN (SELECT id FROM clients WHERE user_id = auth.uid()) OR
    employee_id IN (SELECT id FROM employees WHERE user_id = auth.uid()) OR
    salon_id IN (SELECT id FROM salons WHERE owner_id = auth.uid())
);

-- Loyalty events access
CREATE POLICY loyalty_access ON loyalty_events
FOR ALL USING (
    client_id IN (SELECT id FROM clients WHERE user_id = auth.uid()) OR
    salon_id IN (SELECT id FROM salons WHERE owner_id = auth.uid())
);
```

## Data Integrity Constraints

**Business Rule Constraints**:
1. Appointments must be within salon business hours
2. Employee schedules must be within salon business hours
3. Appointment duration must match service duration (±buffer time)
4. Loyalty points cannot create negative balances
5. Salon unique codes must be globally unique (case-insensitive)

**Referential Integrity**:
- Cascade deletions for dependent records (schedules, services)
- Restrict deletions for referenced records (appointments keep employee/service references)
- Soft deletes for business-critical entities (clients, employees)

---

**Status**: ✅ Data model complete
**Next Steps**: API contracts and quickstart guide