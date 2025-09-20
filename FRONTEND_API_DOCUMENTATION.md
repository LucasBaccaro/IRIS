# IRIS Beauty Salon Management - Frontend API Documentation

**Version**: 1.0.0
**Date**: 2025-09-19
**Base URL**: `http://localhost:8000` (desarrollo) | `https://api.iris.com` (producción)

---

## 📋 **ÍNDICE**

1. [Autenticación](#authentication)
2. [Salon Owner Flows](#salon-owner-flows)
3. [Employee Flows](#employee-flows)
4. [Client Flows](#client-flows)
5. [Error Handling](#error-handling)
6. [Data Models](#data-models)

---

## 🔐 **AUTHENTICATION**

### **Registro de Usuarios (Supabase Auth)**

Todos los usuarios se registran a través de Supabase Auth antes de usar la API.

```javascript
// Registro Salon Owner
const { data, error } = await supabase.auth.signUp({
  email: 'owner@salon.com',
  password: 'SecurePass123!',
  options: {
    data: {
      role: 'salon_owner',
      first_name: 'Maria',
      last_name: 'Rodriguez'
    }
  }
})

// Registro Employee
const { data, error } = await supabase.auth.signUp({
  email: 'employee@salon.com',
  password: 'SecurePass123!',
  options: {
    data: {
      role: 'employee',
      first_name: 'Sarah',
      last_name: 'Johnson'
    }
  }
})

// Registro Client
const { data, error } = await supabase.auth.signUp({
  email: 'client@email.com',
  password: 'SecurePass123!',
  options: {
    data: {
      role: 'client',
      first_name: 'Jessica',
      last_name: 'Chen'
    }
  }
})
```

### **Headers de Autenticación**

Todas las llamadas a la API requieren el JWT token:

```javascript
const headers = {
  'Authorization': `Bearer ${user.access_token}`,
  'Content-Type': 'application/json'
}
```

---

## 👑 **SALON OWNER FLOWS**

### **1. GESTIÓN DE SALON**

#### **1.1 Crear Salon**

```http
POST /v1/salons
Authorization: Bearer {owner_token}
Content-Type: application/json
```

**Request:**
```json
{
  "name": "Bella Vista Salon",
  "address": "123 Main St, Downtown",
  "phone": "+1-555-0123",
  "email": "info@bellavista.com",
  "loyalty_point_rate": 1.0,
  "loyalty_redemption_rate": 0.1
}
```

**Response (201):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Bella Vista Salon",
  "unique_code": "BELLA123",
  "address": "123 Main St, Downtown",
  "phone": "+1-555-0123",
  "email": "info@bellavista.com",
  "loyalty_point_rate": 1.0,
  "loyalty_redemption_rate": 0.1,
  "tenant_id": "owner-user-id",
  "owner_id": "owner-user-id",
  "created_at": "2025-09-19T10:00:00Z",
  "updated_at": "2025-09-19T10:00:00Z"
}
```

#### **1.2 Obtener Detalles del Salon**

```http
GET /v1/salons/{salon_id}/details
Authorization: Bearer {owner_token}
```

**Response (200):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Bella Vista Salon",
  "unique_code": "BELLA123",
  "address": "123 Main St, Downtown",
  "business_hours": [
    {
      "day_of_week": 1,
      "open_time": "09:00",
      "close_time": "18:00"
    }
  ],
  "statistics": {
    "total_employees": 3,
    "total_clients": 150,
    "total_appointments_this_month": 45
  }
}
```

#### **1.3 Actualizar Salon**

```http
PUT /v1/salons/{salon_id}
Authorization: Bearer {owner_token}
```

**Request:**
```json
{
  "name": "Bella Vista Premium Salon",
  "phone": "+1-555-0124",
  "loyalty_point_rate": 1.5
}
```

### **2. GESTIÓN DE HORARIOS DE NEGOCIO**

#### **2.1 Configurar Horarios**

```http
POST /v1/salons/{salon_id}/business-hours
Authorization: Bearer {owner_token}
```

**Request:**
```json
[
  {
    "day_of_week": 1,
    "open_time": "09:00",
    "close_time": "18:00"
  },
  {
    "day_of_week": 2,
    "open_time": "09:00",
    "close_time": "18:00"
  }
]
```

**Response (200):**
```json
[
  {
    "id": "hrs-1",
    "salon_id": "550e8400-e29b-41d4-a716-446655440000",
    "day_of_week": 1,
    "open_time": "09:00",
    "close_time": "18:00",
    "created_at": "2025-09-19T10:00:00Z"
  }
]
```

### **3. GESTIÓN DE EMPLEADOS**

#### **3.1 Agregar Empleado por Email** ⭐ **NUEVA FUNCIONALIDAD**

```http
POST /v1/salons/{salon_id}/employees
Authorization: Bearer {owner_token}
```

**Request:**
```json
{
  "name": "Sarah Johnson",
  "user_email": "sarah@email.com",
  "position": "stylist",
  "hire_date": "2024-01-15",
  "phone": "+1-555-0125"
}
```

**Response (201):**
```json
{
  "id": "emp-1",
  "name": "Sarah Johnson",
  "email": "sarah@email.com",
  "phone": "+1-555-0125",
  "position": "stylist",
  "hire_date": "2024-01-15",
  "salon_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "user-id-from-auth",
  "is_available": true,
  "is_active": true,
  "created_at": "2025-09-19T10:00:00Z",
  "updated_at": "2025-09-19T10:00:00Z"
}
```

#### **3.2 Ver Todos los Empleados**

```http
GET /v1/employees/salon/{salon_id}
Authorization: Bearer {owner_token}
```

**Query Parameters:**
- `include_unavailable` (boolean): Incluir empleados no disponibles

**Response (200):**
```json
[
  {
    "id": "emp-1",
    "name": "Sarah Johnson",
    "email": "sarah@email.com",
    "position": "stylist",
    "is_available": true,
    "is_active": true,
    "hire_date": "2024-01-15"
  }
]
```

#### **3.3 Ver Empleados Disponibles**

```http
GET /v1/employees/salon/{salon_id}/available
Authorization: Bearer {owner_token}
```

**Response (200):**
```json
[
  {
    "id": "emp-1",
    "name": "Sarah Johnson",
    "position": "stylist",
    "is_available": true
  }
]
```

### **4. GESTIÓN DE SERVICIOS**

#### **4.1 Crear Servicio**

```http
POST /v1/services/salon/{salon_id}
Authorization: Bearer {owner_token}
```

**Request:**
```json
{
  "name": "Hair Cut & Style",
  "description": "Professional haircut with styling",
  "category": "hair",
  "duration_minutes": 60,
  "price": 45.00,
  "buffer_time_minutes": 10
}
```

**Response (201):**
```json
{
  "id": "svc-1",
  "name": "Hair Cut & Style",
  "description": "Professional haircut with styling",
  "category": "hair",
  "duration_minutes": 60,
  "price": 45.00,
  "buffer_time_minutes": 10,
  "salon_id": "550e8400-e29b-41d4-a716-446655440000",
  "is_active": true,
  "created_at": "2025-09-19T10:00:00Z"
}
```

#### **4.2 Ver Servicios del Salon**

```http
GET /v1/services/salon/{salon_id}
Authorization: Bearer {owner_token}
```

**Response (200):**
```json
[
  {
    "id": "svc-1",
    "name": "Hair Cut & Style",
    "category": "hair",
    "duration_minutes": 60,
    "price": 45.00,
    "is_active": true
  }
]
```

#### **4.3 Actualizar Servicio**

```http
PUT /v1/services/{service_id}
Authorization: Bearer {owner_token}
```

#### **4.4 Eliminar Servicio**

```http
DELETE /v1/services/{service_id}
Authorization: Bearer {owner_token}
```

### **5. GESTIÓN DE CLIENTES**

#### **5.1 Ver Clientes del Salon**

```http
GET /v1/clients/salon/{salon_id}
Authorization: Bearer {owner_token}
```

**Query Parameters:**
- `limit` (int): Número de clientes (default: 100)
- `offset` (int): Paginación (default: 0)

**Response (200):**
```json
[
  {
    "id": "client-1",
    "name": "Jessica Chen",
    "email": "jessica@email.com",
    "phone": "+1-555-0126",
    "date_of_birth": "1990-05-15",
    "created_at": "2025-09-19T10:00:00Z"
  }
]
```

#### **5.2 Buscar Clientes**

```http
GET /v1/clients/salon/{salon_id}/search?q=jessica
Authorization: Bearer {owner_token}
```

### **6. GESTIÓN DE CITAS**

#### **6.1 Ver Citas por Rango de Fechas**

```http
GET /v1/appointments?salon_id={salon_id}&start_date=2025-09-19&end_date=2025-09-25
Authorization: Bearer {owner_token}
```

**Query Parameters:**
- `salon_id` (string): ID del salon (requerido)
- `start_date` (string): Fecha inicio (YYYY-MM-DD)
- `end_date` (string): Fecha fin (YYYY-MM-DD)
- `employee_id` (string): Filtrar por empleado (opcional)
- `client_id` (string): Filtrar por cliente (opcional)

**Response (200):**
```json
[
  {
    "id": "apt-1",
    "client_name": "Jessica Chen",
    "employee_name": "Sarah Johnson",
    "service_name": "Hair Cut & Style",
    "start_time": "2025-09-19T10:00:00Z",
    "end_time": "2025-09-19T11:00:00Z",
    "status": "scheduled",
    "total_price": 45.00
  }
]
```

#### **6.2 Actualizar Estado de Cita**

```http
PATCH /v1/appointments/{appointment_id}/status
Authorization: Bearer {owner_token}
```

**Request:**
```json
{
  "status": "completed",
  "version": 1
}
```

#### **6.3 Estadísticas de Citas**

```http
GET /v1/appointments/stats/salon/{salon_id}?start_date=2025-09-01&end_date=2025-09-30
Authorization: Bearer {owner_token}
```

**Response (200):**
```json
{
  "total_appointments": 150,
  "completed_appointments": 135,
  "cancelled_appointments": 10,
  "no_show_appointments": 5,
  "total_revenue": 6750.00,
  "completion_rate": 90.0
}
```

### **7. PROGRAMA DE LEALTAD (ADMIN)**

#### **7.1 Estadísticas del Programa**

```http
GET /v1/loyalty/stats/salon/{salon_id}?start_date=2025-09-01T00:00:00Z&end_date=2025-09-30T23:59:59Z
Authorization: Bearer {owner_token}
```

#### **7.2 Ajustar Puntos de Cliente**

```http
POST /v1/loyalty/admin/salon/{salon_id}/client/{client_id}/adjust?points=100&reason=Bonus+for+referral
Authorization: Bearer {owner_token}
```

#### **7.3 Ver Balance de Cliente**

```http
GET /v1/loyalty/admin/salon/{salon_id}/client/{client_id}/balance
Authorization: Bearer {owner_token}
```

---

## 👥 **EMPLOYEE FLOWS**

### **1. PERFIL Y INFORMACIÓN**

#### **1.1 Ver Mi Perfil**

```http
GET /v1/employees/me
Authorization: Bearer {employee_token}
```

**Response (200):**
```json
{
  "id": "emp-1",
  "name": "Sarah Johnson",
  "email": "sarah@email.com",
  "phone": "+1-555-0125",
  "position": "stylist",
  "hire_date": "2024-01-15",
  "is_available": true,
  "is_active": true
}
```

#### **1.2 Ver Perfil con Información del Salon**

```http
GET /v1/employees/me/salon/{salon_id}
Authorization: Bearer {employee_token}
```

**Response (200):**
```json
{
  "id": "emp-1",
  "name": "Sarah Johnson",
  "position": "stylist",
  "is_available": true,
  "salon": {
    "id": "salon-1",
    "name": "Bella Vista Salon",
    "address": "123 Main St",
    "phone": "+1-555-0123"
  }
}
```

### **2. GESTIÓN DE DISPONIBILIDAD** ⭐ **FUNCIONALIDAD CORE**

#### **2.1 Cambiar Disponibilidad (Salon Principal)**

```http
PATCH /v1/employees/me/availability
Authorization: Bearer {employee_token}
```

**Request:**
```json
{
  "is_available": false
}
```

**Response (200):**
```json
{
  "id": "emp-1",
  "name": "Sarah Johnson",
  "is_available": false,
  "updated_at": "2025-09-19T14:30:00Z"
}
```

#### **2.2 Cambiar Disponibilidad (Salon Específico)**

```http
PATCH /v1/employees/me/salon/{salon_id}/availability
Authorization: Bearer {employee_token}
```

**Request:**
```json
{
  "is_available": true
}
```

### **3. CALENDARIO Y HORARIOS** ⭐ **FUNCIONALIDAD CORE**

#### **3.1 Ver Mi Horario**

```http
GET /v1/employees/me/salon/{salon_id}/schedule?start_date=2025-09-19&end_date=2025-09-25
Authorization: Bearer {employee_token}
```

**Response (200):**
```json
{
  "employee_id": "emp-1",
  "salon_id": "salon-1",
  "start_date": "2025-09-19",
  "end_date": "2025-09-25",
  "appointments": [
    {
      "id": "apt-1",
      "start_time": "2025-09-19T10:00:00Z",
      "end_time": "2025-09-19T11:00:00Z",
      "status": "scheduled",
      "client": {
        "first_name": "Jessica",
        "last_name": "Chen"
      },
      "service": {
        "name": "Hair Cut & Style",
        "duration_minutes": 60
      }
    }
  ],
  "total_appointments": 1,
  "total_hours": 1.0
}
```

### **4. GESTIÓN DE CITAS** ⭐ **FUNCIONALIDAD CORE**

#### **4.1 Ver Mis Citas**

```http
GET /v1/appointments?employee_id={my_employee_id}&start_date=2025-09-19&end_date=2025-09-25
Authorization: Bearer {employee_token}
```

#### **4.2 Actualizar Estado de Cita (Completar/Cancelar)**

```http
PATCH /v1/appointments/{appointment_id}/status
Authorization: Bearer {employee_token}
```

**Request:**
```json
{
  "status": "completed",
  "version": 1
}
```

**Response (200):**
```json
{
  "id": "apt-1",
  "status": "completed",
  "loyalty_points_awarded": 45,
  "version": 2,
  "updated_at": "2025-09-19T11:00:00Z"
}
```

**Estados válidos:**
- `confirmed`: Confirmar cita
- `in_progress`: Cita en progreso
- `completed`: Cita completada (otorga puntos de lealtad)
- `cancelled`: Cita cancelada
- `no_show`: Cliente no se presentó

---

## 🛍️ **CLIENT FLOWS**

### **1. REGISTRO Y PERFIL**

#### **1.1 Unirse a un Salon**

```http
POST /v1/clients/join
Authorization: Bearer {client_token}
```

**Request:**
```json
{
  "salon_code": "BELLA123",
  "first_name": "Jessica",
  "last_name": "Chen",
  "phone": "+1-555-0126",
  "date_of_birth": "1990-05-15"
}
```

**Response (201):**
```json
{
  "id": "client-1",
  "salon_id": "salon-1",
  "user_id": "user-id",
  "first_name": "Jessica",
  "last_name": "Chen",
  "email": "jessica@email.com",
  "phone": "+1-555-0126",
  "date_of_birth": "1990-05-15",
  "created_at": "2025-09-19T10:00:00Z"
}
```

#### **1.2 Ver Mis Salones**

```http
GET /v1/clients/me
Authorization: Bearer {client_token}
```

**Response (200):**
```json
[
  {
    "id": "client-1",
    "salon_id": "salon-1",
    "salon_name": "Bella Vista Salon",
    "loyalty_balance": 45
  },
  {
    "id": "client-2",
    "salon_id": "salon-2",
    "salon_name": "Another Salon",
    "loyalty_balance": 0
  }
]
```

#### **1.3 Ver Perfil en Salon Específico**

```http
GET /v1/clients/me/salon/{salon_id}
Authorization: Bearer {client_token}
```

#### **1.4 Actualizar Perfil**

```http
PUT /v1/clients/me/salon/{salon_id}
Authorization: Bearer {client_token}
```

**Request:**
```json
{
  "phone": "+1-555-0127",
  "emergency_contact": "John Chen +1-555-0128"
}
```

### **2. DESCUBRIMIENTO DE SERVICIOS**

#### **2.1 Buscar Salon por Código**

```http
GET /v1/salons/code/{salon_code}
Authorization: Bearer {client_token}
```

**Response (200):**
```json
{
  "id": "salon-1",
  "name": "Bella Vista Salon",
  "unique_code": "BELLA123",
  "address": "123 Main St, Downtown",
  "phone": "+1-555-0123",
  "email": "info@bellavista.com"
}
```

#### **2.2 Ver Servicios Disponibles**

```http
GET /v1/services/salon/{salon_id}
Authorization: Bearer {client_token}
```

**Response (200):**
```json
[
  {
    "id": "svc-1",
    "name": "Hair Cut & Style",
    "description": "Professional haircut with styling",
    "category": "hair",
    "duration_minutes": 60,
    "price": 45.00,
    "available_employees": [
      {
        "id": "emp-1",
        "name": "Sarah Johnson",
        "position": "stylist"
      }
    ]
  }
]
```

#### **2.3 Ver Categorías de Servicios**

```http
GET /v1/services/salon/{salon_id}/categories
Authorization: Bearer {client_token}
```

### **3. RESERVA DE CITAS**

#### **3.1 Verificar Disponibilidad**

```http
GET /v1/appointments/availability/slots?salon_id={salon_id}&employee_id={employee_id}&service_id={service_id}&target_date=2025-09-19
Authorization: Bearer {client_token}
```

**Response (200):**
```json
[
  {
    "start_time": "2025-09-19T09:00:00Z",
    "end_time": "2025-09-19T10:00:00Z",
    "employee_id": "emp-1",
    "employee_name": "Sarah Johnson"
  },
  {
    "start_time": "2025-09-19T10:10:00Z",
    "end_time": "2025-09-19T11:10:00Z",
    "employee_id": "emp-1",
    "employee_name": "Sarah Johnson"
  }
]
```

#### **3.2 Verificar Conflictos**

```http
POST /v1/appointments/conflicts/check
Authorization: Bearer {client_token}
```

**Request:**
```json
{
  "service_id": "svc-1",
  "employee_id": "emp-1",
  "start_time": "2025-09-19T10:10:00Z",
  "notes": "First visit, prefer layered cut"
}
```

**Response (200):**
```json
[]
```

#### **3.3 Crear Cita**

```http
POST /v1/appointments
Authorization: Bearer {client_token}
```

**Request:**
```json
{
  "service_id": "svc-1",
  "employee_id": "emp-1",
  "start_time": "2025-09-19T10:10:00Z",
  "notes": "First visit, prefer layered cut"
}
```

**Response (201):**
```json
{
  "id": "apt-1",
  "service_id": "svc-1",
  "employee_id": "emp-1",
  "client_id": "client-1",
  "start_time": "2025-09-19T10:10:00Z",
  "end_time": "2025-09-19T11:10:00Z",
  "status": "scheduled",
  "total_price": 45.00,
  "loyalty_points_awarded": 0,
  "notes": "First visit, prefer layered cut",
  "version": 1,
  "created_at": "2025-09-19T10:00:00Z"
}
```

#### **3.4 Reprogramar Cita**

```http
PATCH /v1/appointments/{appointment_id}/reschedule
Authorization: Bearer {client_token}
```

**Request:**
```json
{
  "new_time": "2025-09-19T14:00:00Z"
}
```

### **4. GESTIÓN DE CITAS**

#### **4.1 Ver Mis Citas**

```http
GET /v1/clients/me/salon/{salon_id}/appointments
Authorization: Bearer {client_token}
```

**Query Parameters:**
- `include_past` (boolean): Incluir citas pasadas (default: false)

**Response (200):**
```json
[
  {
    "id": "apt-1",
    "service_name": "Hair Cut & Style",
    "employee_name": "Sarah Johnson",
    "start_time": "2025-09-19T10:10:00Z",
    "end_time": "2025-09-19T11:10:00Z",
    "status": "scheduled",
    "total_price": 45.00
  }
]
```

#### **4.2 Ver Detalles de Cita**

```http
GET /v1/appointments/{appointment_id}/details
Authorization: Bearer {client_token}
```

**Response (200):**
```json
{
  "id": "apt-1",
  "start_time": "2025-09-19T10:10:00Z",
  "end_time": "2025-09-19T11:10:00Z",
  "status": "scheduled",
  "total_price": 45.00,
  "notes": "First visit, prefer layered cut",
  "client": {
    "first_name": "Jessica",
    "last_name": "Chen"
  },
  "employee": {
    "name": "Sarah Johnson",
    "position": "stylist"
  },
  "service": {
    "name": "Hair Cut & Style",
    "duration_minutes": 60,
    "price": 45.00
  },
  "salon": {
    "name": "Bella Vista Salon",
    "address": "123 Main St, Downtown"
  }
}
```

### **5. PROGRAMA DE LEALTAD**

#### **5.1 Ver Balance de Puntos**

```http
GET /v1/loyalty/balance/salon/{salon_id}
Authorization: Bearer {client_token}
```

**Response (200):**
```json
{
  "available_points": 45,
  "total_earned": 45,
  "total_redeemed": 0,
  "last_activity": "2025-09-18T11:10:00Z"
}
```

#### **5.2 Ver Historial de Puntos**

```http
GET /v1/loyalty/history/salon/{salon_id}
Authorization: Bearer {client_token}
```

**Query Parameters:**
- `limit` (int): Número de eventos (default: 50)
- `offset` (int): Paginación (default: 0)

**Response (200):**
```json
{
  "events": [
    {
      "event_type": "earned",
      "points": 45,
      "description": "Hair Cut & Style appointment completed",
      "reference_id": "apt-1",
      "created_at": "2025-09-18T11:10:00Z"
    }
  ],
  "total_events": 1
}
```

#### **5.3 Canjear Puntos**

```http
POST /v1/loyalty/redeem/salon/{salon_id}
Authorization: Bearer {client_token}
```

**Request:**
```json
{
  "points": 45,
  "redemption_type": "discount",
  "description": "10% discount on next service"
}
```

**Response (201):**
```json
{
  "id": "loyalty-event-2",
  "event_type": "redeemed",
  "points": -45,
  "description": "10% discount on next service",
  "created_at": "2025-09-19T10:00:00Z"
}
```

#### **5.4 Balance Alternativo (via Client endpoint)**

```http
GET /v1/clients/me/salon/{salon_id}/loyalty
Authorization: Bearer {client_token}
```

---

## ❌ **ERROR HANDLING**

### **Códigos de Estado HTTP**

| Código | Descripción | Cuándo ocurre |
|--------|-------------|---------------|
| `200` | OK | Operación exitosa |
| `201` | Created | Recurso creado exitosamente |
| `400` | Bad Request | Datos de entrada inválidos |
| `401` | Unauthorized | Token de autenticación faltante o inválido |
| `403` | Forbidden | Sin permisos para la operación |
| `404` | Not Found | Recurso no encontrado |
| `409` | Conflict | Conflicto de datos (ej: cita duplicada) |
| `422` | Unprocessable Entity | Validación de datos fallida |
| `500` | Internal Server Error | Error interno del servidor |

### **Formato de Errores**

Todos los errores siguen este formato:

```json
{
  "error": "error_code",
  "message": "Human readable error message",
  "type": "ErrorType",
  "details": {
    "field": "Additional context"
  }
}
```

### **Ejemplos de Errores Comunes**

#### **400 Bad Request - Validation Error**
```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "email"],
      "msg": "Field required",
      "input": {"name": "Test"}
    }
  ],
  "error": "validation_failed",
  "message": "Request validation failed",
  "type": "RequestValidationError"
}
```

#### **401 Unauthorized**
```json
{
  "error": "authentication_failed",
  "message": "Invalid token: Token has expired",
  "type": "AuthenticationError"
}
```

#### **403 Forbidden**
```json
{
  "error": "authorization_failed",
  "message": "Required role: salon_owner",
  "type": "AuthorizationError"
}
```

#### **404 Not Found**
```json
{
  "error": "not_found",
  "message": "Salon not found",
  "type": "NotFoundError"
}
```

#### **409 Conflict - Appointment Double Booking**
```json
{
  "error": "conflict",
  "message": "Time slot unavailable",
  "type": "AppointmentConflictError",
  "details": {
    "conflicting_appointment_id": "apt-existing",
    "suggested_slots": [
      {
        "start_time": "2025-09-19T11:20:00Z",
        "end_time": "2025-09-19T12:20:00Z"
      }
    ]
  }
}
```

---

## 📊 **DATA MODELS**

### **Salon Model**
```typescript
interface Salon {
  id: string;
  name: string;
  unique_code: string;
  address: string;
  phone: string;
  email: string;
  loyalty_point_rate: number;
  loyalty_redemption_rate: number;
  tenant_id: string;
  owner_id: string;
  created_at: string;
  updated_at: string;
}
```

### **Employee Model**
```typescript
interface Employee {
  id: string;
  name: string;
  email: string;
  phone: string | null;
  position: string; // "stylist" | "nail_tech" | "esthetician" | etc.
  hire_date: string;
  salon_id: string;
  user_id: string;
  tenant_id: string;
  is_available: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}
```

### **Service Model**
```typescript
interface Service {
  id: string;
  name: string;
  description: string;
  category: string; // "hair" | "nails" | "skin" | etc.
  duration_minutes: number;
  price: number;
  buffer_time_minutes: number;
  salon_id: string;
  tenant_id: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}
```

### **Client Model**
```typescript
interface Client {
  id: string;
  salon_id: string;
  user_id: string;
  first_name: string;
  last_name: string;
  email: string;
  phone: string | null;
  date_of_birth: string | null;
  emergency_contact: string | null;
  created_at: string;
  updated_at: string;
}
```

### **Appointment Model**
```typescript
interface Appointment {
  id: string;
  salon_id: string;
  client_id: string;
  employee_id: string;
  service_id: string;
  start_time: string;
  end_time: string;
  status: "scheduled" | "confirmed" | "in_progress" | "completed" | "cancelled" | "no_show";
  total_price: number;
  loyalty_points_awarded: number;
  notes: string | null;
  version: number;
  created_at: string;
  updated_at: string;
}
```

### **Loyalty Event Model**
```typescript
interface LoyaltyEvent {
  id: string;
  client_id: string;
  salon_id: string;
  event_type: "earned" | "redeemed" | "expired" | "adjusted";
  points: number;
  description: string;
  reference_id: string | null;
  created_by: string;
  created_at: string;
}
```

### **Business Hours Model**
```typescript
interface BusinessHours {
  id: string;
  salon_id: string;
  day_of_week: number; // 1-7 (Monday-Sunday)
  open_time: string; // "HH:MM"
  close_time: string; // "HH:MM"
  created_at: string;
}
```

---

## 🔧 **CONFIGURATION**

### **Environment Variables**
```bash
# API Base URL
VITE_API_BASE_URL=http://localhost:8000

# Supabase Configuration
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=eyJ...your-anon-key
```

### **Rate Limiting**
- **Límite**: 100 requests por hora por usuario
- **Headers de respuesta**:
  - `X-RateLimit-Limit`: Límite total
  - `X-RateLimit-Remaining`: Requests restantes
  - `X-RateLimit-Reset`: Timestamp de reset

### **Paginación**
Los endpoints que retornan listas soportan paginación:

**Query Parameters:**
- `limit`: Número de elementos (default: 20, max: 100)
- `offset`: Número de elementos a saltar (default: 0)

**Response Headers:**
- `X-Total-Count`: Total de elementos
- `X-Page-Count`: Total de páginas

---

## 🚀 **QUICK START FOR FRONTEND**

### **1. Estructura de Autenticación**
```typescript
// Tipos para roles
type UserRole = 'salon_owner' | 'employee' | 'client';

// Context de usuario
interface UserContext {
  user_id: string;
  email: string;
  role: UserRole;
  access_token: string;
}
```

### **2. Service Layer Example**
```typescript
class ApiService {
  private baseURL = process.env.VITE_API_BASE_URL;
  private token: string;

  setToken(token: string) {
    this.token = token;
  }

  private headers() {
    return {
      'Authorization': `Bearer ${this.token}`,
      'Content-Type': 'application/json'
    };
  }

  async get(endpoint: string) {
    const response = await fetch(`${this.baseURL}${endpoint}`, {
      headers: this.headers()
    });
    return this.handleResponse(response);
  }

  async post(endpoint: string, data: any) {
    const response = await fetch(`${this.baseURL}${endpoint}`, {
      method: 'POST',
      headers: this.headers(),
      body: JSON.stringify(data)
    });
    return this.handleResponse(response);
  }

  private async handleResponse(response: Response) {
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.message || 'API Error');
    }
    return response.json();
  }
}
```

### **3. Flujos de Interfaz Recomendados**

#### **Para Salon Owners:**
1. **Dashboard** → Estadísticas del salon
2. **Employees** → Lista y gestión de empleados
3. **Services** → Catálogo de servicios
4. **Appointments** → Calendario de citas
5. **Clients** → Base de datos de clientes
6. **Settings** → Configuración del salon

#### **Para Employees:**
1. **Dashboard** → Mi horario del día
2. **Calendar** → Vista semanal/mensual de citas
3. **Availability** → Toggle rápido on/off
4. **Profile** → Mi información personal

#### **Para Clients:**
1. **Salons** → Mis salones registrados
2. **Book** → Reservar nueva cita
3. **Appointments** → Mis citas programadas
4. **Loyalty** → Mis puntos de lealtad
5. **Profile** → Mi información personal

---

**🎯 Esta documentación cubre todos los flujos implementados y probados. El equipo frontend puede usar esta guía para implementar todas las funcionalidades del sistema.**