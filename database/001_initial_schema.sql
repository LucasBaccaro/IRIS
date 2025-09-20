-- Beauty Salon Management Backend - Initial Schema
-- Based on data-model.md specifications

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "btree_gist";

-- 1. Salons table
CREATE TABLE salons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    name VARCHAR(255) NOT NULL,
    unique_code VARCHAR(10) UNIQUE NOT NULL,
    address TEXT,
    phone VARCHAR(20),
    email VARCHAR(255),
    owner_id UUID REFERENCES auth.users(id) NOT NULL,
    loyalty_point_rate DECIMAL(3,2) DEFAULT 1.00,
    loyalty_redemption_rate DECIMAL(3,2) DEFAULT 0.10,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Business Hours table
CREATE TABLE business_hours (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    day_of_week INTEGER NOT NULL CHECK (day_of_week >= 0 AND day_of_week <= 6),
    open_time TIME,
    close_time TIME,
    is_closed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT valid_hours CHECK (
        (is_closed = TRUE) OR
        (is_closed = FALSE AND open_time IS NOT NULL AND close_time IS NOT NULL AND open_time < close_time)
    )
);

-- 3. Employees table
CREATE TABLE employees (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    user_id UUID REFERENCES auth.users(id) NOT NULL,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    position VARCHAR(100),
    hire_date DATE,
    is_available BOOLEAN DEFAULT TRUE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(salon_id, user_id)
);

-- 4. Employee Schedules table
CREATE TABLE employee_schedules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    employee_id UUID REFERENCES employees(id) ON DELETE CASCADE,
    day_of_week INTEGER NOT NULL CHECK (day_of_week >= 0 AND day_of_week <= 6),
    start_time TIME,
    end_time TIME,
    is_available BOOLEAN DEFAULT TRUE,
    effective_date DATE DEFAULT CURRENT_DATE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT valid_schedule_hours CHECK (
        (is_available = FALSE) OR
        (is_available = TRUE AND start_time IS NOT NULL AND end_time IS NOT NULL AND start_time < end_time)
    )
);

-- 5. Services table
CREATE TABLE services (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    category VARCHAR(100),
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes >= 15 AND duration_minutes <= 480),
    price DECIMAL(10,2) NOT NULL CHECK (price > 0),
    buffer_time_minutes INTEGER DEFAULT 5 CHECK (buffer_time_minutes >= 0 AND buffer_time_minutes <= 60),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 6. Employee Services junction table
CREATE TABLE employee_services (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    employee_id UUID REFERENCES employees(id) ON DELETE CASCADE,
    service_id UUID REFERENCES services(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(employee_id, service_id)
);

-- 7. Clients table (updated for multi-salon support)
CREATE TABLE clients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    user_id UUID REFERENCES auth.users(id) NOT NULL,
    first_name VARCHAR(255) NOT NULL,
    last_name VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    date_of_birth DATE,
    preferences TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    joined_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(salon_id, user_id)
);

-- 8. Appointments table with conflict prevention
CREATE TABLE appointments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    client_id UUID REFERENCES clients(id) ON DELETE CASCADE,
    employee_id UUID REFERENCES employees(id) ON DELETE RESTRICT,
    service_id UUID REFERENCES services(id) ON DELETE RESTRICT,
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ NOT NULL,
    status VARCHAR(20) DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'completed', 'cancelled', 'no_show')),
    notes TEXT,
    total_price DECIMAL(10,2) NOT NULL CHECK (total_price >= 0),
    loyalty_points_awarded INTEGER DEFAULT 0 CHECK (loyalty_points_awarded >= 0),
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT valid_appointment_time CHECK (start_time < end_time),
    -- Prevent overlapping appointments for same employee
    EXCLUDE USING gist (
        employee_id WITH =,
        tstzrange(start_time, end_time, '[]') WITH &&
    ) WHERE (status NOT IN ('cancelled'))
);

-- 9. Loyalty Events table (event sourcing)
CREATE TABLE loyalty_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    client_id UUID REFERENCES clients(id) ON DELETE CASCADE,
    event_type VARCHAR(20) NOT NULL CHECK (event_type IN ('earned', 'redeemed', 'expired', 'refunded')),
    points INTEGER NOT NULL CHECK (points != 0),
    reference_id UUID,
    reference_type VARCHAR(50),
    description TEXT,
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 10. Benefits table
CREATE TABLE benefits (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    salon_id UUID REFERENCES salons(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    point_cost INTEGER NOT NULL CHECK (point_cost > 0),
    benefit_type VARCHAR(50) CHECK (benefit_type IN ('discount_percentage', 'discount_amount', 'free_service', 'upgrade')),
    benefit_value DECIMAL(10,2),
    applicable_service_id UUID REFERENCES services(id),
    min_purchase_amount DECIMAL(10,2) DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX idx_appointments_employee_time ON appointments (employee_id, start_time);
CREATE INDEX idx_appointments_client_time ON appointments (client_id, start_time);
CREATE INDEX idx_appointments_salon_time ON appointments (salon_id, start_time);
CREATE INDEX idx_appointments_status ON appointments (status);

-- Tenant isolation indexes (for RLS performance)
CREATE INDEX idx_salons_tenant ON salons (tenant_id);
CREATE INDEX idx_employees_tenant ON employees (tenant_id);
CREATE INDEX idx_services_tenant ON services (tenant_id);
CREATE INDEX idx_appointments_tenant ON appointments (tenant_id);

-- Loyalty system performance
CREATE INDEX idx_loyalty_events_client_type ON loyalty_events (client_id, event_type);
CREATE INDEX idx_loyalty_events_expires ON loyalty_events (expires_at) WHERE event_type = 'earned';

-- Lookup optimizations
CREATE UNIQUE INDEX idx_salons_unique_code ON salons (LOWER(unique_code));
CREATE INDEX idx_employee_schedules_day ON employee_schedules (employee_id, day_of_week);

-- Create loyalty balances materialized view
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

-- Create unique index on materialized view
CREATE UNIQUE INDEX idx_loyalty_balances_client_salon ON loyalty_balances (client_id, salon_id);

-- Refresh trigger for loyalty balances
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

-- Crear la tabla profiles que el trigger necesita
  CREATE TABLE IF NOT EXISTS public.profiles (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE UNIQUE,
      first_name TEXT,
      last_name TEXT,
      email TEXT,
      role TEXT,
      created_at TIMESTAMPTZ DEFAULT NOW(),
      updated_at TIMESTAMPTZ DEFAULT NOW()
  );

  -- Habilitar RLS en profiles
  ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

  -- Crear política básica para profiles
  CREATE POLICY "Users can view own profile" ON public.profiles
      FOR SELECT USING (auth.uid() = user_id);

  CREATE POLICY "Users can update own profile" ON public.profiles
      FOR UPDATE USING (auth.uid() = user_id);