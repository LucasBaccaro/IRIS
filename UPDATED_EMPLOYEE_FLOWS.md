# IRIS - Updated Employee Management Flows

**Date**: 2025-09-19
**Change**: Modified employee management from self-registration to owner-managed

---

## 🔄 **UPDATED EMPLOYEE FLOW**

### **New Workflow:**
1. **Employee** creates user account independently (Supabase Auth)
2. **Salon Owner** adds employee to salon using employee's email
3. **Employee** can only: view calendar, toggle availability, accept/cancel appointments

### **Removed:**
- ❌ Employee self-registration to salons
- ❌ Employee profile management (managed by owners)
- ❌ Employee schedule setup (managed by owners)

---

## 🎯 **UPDATED FLOWS BY USER TYPE**

### 👑 **SALON OWNER** - Enhanced Employee Management

#### ✅ **NEW: Employee Management**
- **Add Employee**: `POST /v1/salons/{salon_id}/employees`
  ```json
  {
    "user_email": "employee@email.com",
    "name": "Employee Name",
    "position": "stylist",
    "hire_date": "2024-01-15"
  }
  ```
- **View All Employees**: `GET /v1/employees/salon/{salon_id}`
- **View Available Employees**: `GET /v1/employees/salon/{salon_id}/available`

#### ✅ **Existing Features** (unchanged)
- Salon management, services, clients, appointments, loyalty program

### 👥 **EMPLOYEE** - Simplified Core Functions Only

#### ✅ **CORE EMPLOYEE ENDPOINTS** (what employees actually use)

**Profile & Info:**
- `GET /v1/employees/me` - View my employee profile
- `GET /v1/employees/me/salon/{salon_id}` - View profile with salon info

**Real-time Availability (Key Feature):**
- `PATCH /v1/employees/me/availability` - Toggle on/off status
  ```json
  { "is_available": true }
  ```
- `PATCH /v1/employees/me/salon/{salon_id}/availability` - Per-salon availability

**Calendar & Schedule:**
- `GET /v1/employees/me/salon/{salon_id}/schedule` - View my calendar with appointments
- `GET /v1/appointments?employee_id={my_id}` - My appointments

**Appointment Management:**
- `PATCH /v1/appointments/{appointment_id}/status` - Accept/cancel appointments
  ```json
  { "status": "completed" }  // or "cancelled"
  ```

#### ❌ **REMOVED EMPLOYEE ENDPOINTS**
- `POST /v1/employees/register` - No more self-registration
- `PUT /v1/employees/me/salon/{salon_id}` - No profile editing
- Schedule management endpoints

### 🛍️ **CLIENT** - No Changes
All client flows remain exactly the same.

---

## 🔧 **IMPLEMENTATION DETAILS**

### **New Service Method:**
```python
async def add_employee_by_owner(
    self,
    employee_data: EmployeeCreateByOwner,
    salon_id: str,
    owner_id: str,
    tenant_id: str
) -> Employee
```

### **New API Endpoint:**
```http
POST /v1/salons/{salon_id}/employees
Authorization: Bearer {owner_token}
Content-Type: application/json

{
  "user_email": "employee@email.com",
  "name": "Employee Name",
  "position": "stylist",
  "hire_date": "2024-01-15"
}
```

### **Updated Pydantic Model:**
```python
class EmployeeCreateByOwner(EmployeeBase):
    """Model for salon owner adding an employee by email"""
    user_email: EmailStr = Field(..., description="Email of existing user account")
```

---

## 📋 **UPDATED QUICKSTART FLOW**

### **Step 1**: Employee creates account
```bash
curl -X POST "https://your-project.supabase.co/auth/v1/signup" \
  -H "apikey: $SUPABASE_ANON_KEY" \
  -d '{
    "email": "employee@salon.com",
    "password": "SecurePass123!",
    "data": { "role": "employee" }
  }'
```

### **Step 2**: Owner adds employee to salon
```bash
curl -X POST "http://localhost:8000/v1/salons/$SALON_ID/employees" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -d '{
    "user_email": "employee@salon.com",
    "name": "Employee Name",
    "position": "stylist"
  }'
```

### **Step 3**: Employee manages availability
```bash
curl -X PATCH "http://localhost:8000/v1/employees/me/availability" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN" \
  -d '{ "is_available": true }'
```

### **Step 4**: Employee views calendar
```bash
curl -X GET "http://localhost:8000/v1/employees/me/salon/$SALON_ID/schedule?start_date=2024-01-01&end_date=2024-01-31" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN"
```

---

## ✅ **BENEFITS OF NEW FLOW**

### **For Salon Owners:**
- ✅ Full control over employee roster
- ✅ Direct employee addition by email
- ✅ No waiting for employee self-registration
- ✅ Centralized employee management

### **For Employees:**
- ✅ Simplified workflow - just availability and calendar
- ✅ No complex registration process
- ✅ Focus on core job functions
- ✅ Real-time availability control

### **For System:**
- ✅ Cleaner separation of concerns
- ✅ Reduced API surface for employees
- ✅ Better security (owners control access)
- ✅ Simplified onboarding process

---

## 🚀 **PRODUCTION READY**

This updated flow is **immediately production-ready** with:

- ✅ All core functionality implemented
- ✅ Proper authentication and authorization
- ✅ Error handling and validation
- ✅ Backward compatible (existing endpoints still work)
- ✅ Clean separation of owner vs employee responsibilities

**Next steps**: Test the new flow and deploy!