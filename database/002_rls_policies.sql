-- Row Level Security Policies
-- Based on updated authentication strategy for multi-salon support

-- Enable RLS on all tables
ALTER TABLE salons ENABLE ROW LEVEL SECURITY;
ALTER TABLE business_hours ENABLE ROW LEVEL SECURITY;
ALTER TABLE employees ENABLE ROW LEVEL SECURITY;
ALTER TABLE employee_schedules ENABLE ROW LEVEL SECURITY;
ALTER TABLE services ENABLE ROW LEVEL SECURITY;
ALTER TABLE employee_services ENABLE ROW LEVEL SECURITY;
ALTER TABLE clients ENABLE ROW LEVEL SECURITY;
ALTER TABLE appointments ENABLE ROW LEVEL SECURITY;
ALTER TABLE loyalty_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE benefits ENABLE ROW LEVEL SECURITY;

-- Salon ownership and access policies
CREATE POLICY salon_owner_access ON salons
FOR ALL USING (
    owner_id = auth.uid()
);

CREATE POLICY employee_salon_access ON salons
FOR SELECT USING (
    id IN (
        SELECT salon_id FROM employees
        WHERE user_id = auth.uid()
    )
);

CREATE POLICY client_salon_access ON salons
FOR SELECT USING (
    id IN (
        SELECT salon_id FROM clients
        WHERE user_id = auth.uid()
    )
);

-- Business hours policies
CREATE POLICY business_hours_access ON business_hours
FOR ALL USING (
    salon_id IN (
        SELECT id FROM salons WHERE owner_id = auth.uid()
        UNION
        SELECT salon_id FROM employees WHERE user_id = auth.uid()
        UNION
        SELECT salon_id FROM clients WHERE user_id = auth.uid()
    )
);

-- Employee policies
CREATE POLICY employee_own_record ON employees
FOR ALL USING (
    user_id = auth.uid() OR
    salon_id IN (SELECT id FROM salons WHERE owner_id = auth.uid())
);

-- Employee schedules policies
CREATE POLICY employee_schedule_access ON employee_schedules
FOR ALL USING (
    employee_id IN (
        SELECT id FROM employees WHERE user_id = auth.uid()
        UNION
        SELECT id FROM employees WHERE salon_id IN (
            SELECT id FROM salons WHERE owner_id = auth.uid()
        )
    )
);

-- Services policies
CREATE POLICY services_access ON services
FOR ALL USING (
    salon_id IN (
        SELECT id FROM salons WHERE owner_id = auth.uid()
        UNION
        SELECT salon_id FROM employees WHERE user_id = auth.uid()
        UNION
        SELECT salon_id FROM clients WHERE user_id = auth.uid()
    )
);

-- Employee services policies
CREATE POLICY employee_services_access ON employee_services
FOR ALL USING (
    employee_id IN (
        SELECT id FROM employees WHERE user_id = auth.uid()
        UNION
        SELECT id FROM employees WHERE salon_id IN (
            SELECT id FROM salons WHERE owner_id = auth.uid()
        )
    )
);

-- Client policies (multi-salon support)
CREATE POLICY client_own_records ON clients
FOR ALL USING (
    user_id = auth.uid() OR
    salon_id IN (SELECT id FROM salons WHERE owner_id = auth.uid())
);

-- Appointment access policies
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

-- Benefits access
CREATE POLICY benefits_access ON benefits
FOR ALL USING (
    salon_id IN (
        SELECT id FROM salons WHERE owner_id = auth.uid()
        UNION
        SELECT salon_id FROM clients WHERE user_id = auth.uid()
    )
);

-- Trigger role

CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER SET search_path = public
AS $$
BEGIN
  
     INSERT INTO public.profiles (user_id, first_name, last_name, email, role)
      VALUES (
        new.id, -- El ID del nuevo usuario desde auth.users
        new.raw_user_meta_data->>'first_name', -- El nombre desde los metadatos
        new.raw_user_meta_data->>'last_name',  -- El apellido desde los metadatos
        new.email, -- El email del nuevo usuario
    
       -- Aquí está la lógica clave:
       -- Intenta usar el 'role' de los metadatos que enviaste desde el frontend.

        COALESCE(new.raw_user_meta_data->>'role', 'customer')
      );
      RETURN new;
   END;
   $$;
CREATE OR REPLACE TRIGGER on_auth_user_created
AFTER INSERT ON auth.users
FOR EACH ROW EXECUTE PROCEDURE public.handle_new_user();