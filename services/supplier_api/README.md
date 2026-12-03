# Supplier Management System - Implementation Guide

This document explains how the HealthCore Supplier Management System works and how to run it.

## Overview

The Supplier Management System is a full-stack application that allows HealthCore's procurement teams to centrally manage supplier information across USA and UK locations.

**Technology Stack:**
- **Backend:** Python + FastAPI + Pydantic + TinyDB
- **Frontend:** HTML + CSS + Vanilla JavaScript (with Fetch API)
- **Database:** TinyDB (JSON-based, persistent storage)
- **Package Manager:** UV + pip (Python)

## Architecture

```
healthcore-monorepo/
├── services/supplier_api/          # Backend API
│   ├── app.py                      # FastAPI application & endpoints
│   ├── models.py                   # Pydantic data models & validation
│   ├── database.py                 # TinyDB integration
│   ├── seed.py                     # Database seeder script
│   └── db.json                     # TinyDB persistent storage (created at runtime)
├── uis/backoffice/
│   ├── index.html                  # Main dashboard (modified to add Suppliers link)
│   └── src/
│       ├── supplier-directory.html # Supplier Directory page
│       ├── supplier-directory.js   # Frontend application logic
│       ├── main.js                 # Existing dashboard logic
│       └── styles.css              # Existing + new styles
└── pyproject.toml                  # Python project configuration (new)
```

## Setup & Running Locally

### Prerequisites

- Python 3.11 or later
- pip or UV for Python dependency management
- A terminal/command prompt

### Installation Steps

1. **Clone/navigate to the repository:**
   ```bash
   cd /workspaces/healthcore-monorepo-espedroneptune
   ```

2. **Create a Python virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install fastapi uvicorn pydantic tinydb
   ```
   
   Or, if you have UV installed:
   ```bash
   uv sync
   ```

4. **Seed the database with initial suppliers:**
   ```bash
   cd services/supplier_api
   python3 -m seed
   ```
   
   This creates `db.json` with 15 suppliers from BRIEFING_supplier.md. Running the script multiple times is safe—it won't create duplicates (idempotent).

5. **Start the API server:**
   ```bash
   python3 -m uvicorn services.supplier_api.app:app --host 0.0.0.0 --port 8000
   ```
   
   The API will be available at:
   - **API:** `http://localhost:8000`
   - **Interactive Docs:** `http://localhost:8000/docs` (Swagger UI)
   - **Alternative Docs:** `http://localhost:8000/redoc` (ReDoc)

6. **Start the frontend (in another terminal):**
   ```bash
   cd uis/backoffice
   npm install  # Only needed first time
   npm run dev
   ```
   
   The frontend will be available at `http://localhost:5173`
   
   > **Note:** If Node.js/npm is not available, you can:
   > - Use GitHub Codespaces (which includes Node.js)
   > - Or test the API directly using the interactive docs at `/docs`

7. **Access the Supplier Directory:**
   - Navigate to `http://localhost:5173/src/supplier-directory.html`
   - Or click "Suppliers" in the operations dashboard sidebar

---

## API Endpoints

### Health Check
```
GET /health
Response: { "status": "healthy", "service": "supplier-management-api" }
```

### Create Supplier
```
POST /suppliers
Content-Type: application/json

Request Body:
{
  "name": "Supplier Name",
  "country": "USA",           // or "UK"
  "categories": ["medical_supplies"],
  "monthly_rate": 1500.0,
  "currency": "USD",          // USD for USA, GBP for UK
  "status": "active",
  "compliance_agreement": "BAA",  // Optional: BAA, DPA, both, or null
  "contract_renewal_date": "2025-12-31",  // Optional
  "contact_email": "contact@supplier.com",  // Optional
  "notes": "Internal notes"  // Optional
}

Response: 201 Created
{
  "id": 16,
  "name": "Supplier Name",
  "country": "USA",
  "categories": ["medical_supplies"],
  "monthly_rate": 1500.0,
  "currency": "USD",
  "status": "active",
  "updated_at": "2026-12-03T17:43:16.415310",
  "compliance_agreement": "BAA",
  "contract_renewal_date": "2025-12-31",
  "contact_email": "contact@supplier.com",
  "notes": "Internal notes"
}
```

### List All Suppliers
```
GET /suppliers
GET /suppliers?country=USA
GET /suppliers?category=medical_supplies
GET /suppliers?country=USA&category=it_infrastructure

Response: 200 OK
[
  { "id": 1, "name": "...", ... },
  { "id": 2, "name": "...", ... }
]
```

**Query Parameters:**
- `country`: Filter by "USA" or "UK"
- `category`: Filter by category name (e.g., "medical_supplies")

### Get Single Supplier
```
GET /suppliers/{id}

Response: 200 OK
{
  "id": 1,
  "name": "McKesson Medical Supplies",
  "country": "USA",
  "categories": ["medical_supplies"],
  "monthly_rate": 4200.0,
  "currency": "USD",
  "status": "active",
  "updated_at": "2026-12-03T17:42:26.925247",
  "compliance_agreement": "BAA",
  "contract_renewal_date": "2025-06-30",
  "contact_email": "accounts@mckesson.com",
  "notes": "Primary clinical supplies provider for the 9 USA clinics."
}

Error: 404 Not Found
{
  "detail": "Supplier not found"
}
```

### Update Supplier Rate
```
PATCH /suppliers/{id}/rate
Content-Type: application/json

Request Body:
{
  "monthly_rate": 5000.0
}

Response: 200 OK
{ "id": 1, "name": "...", "monthly_rate": 5000.0, "updated_at": "2026-12-03T17:43:27.186677", ... }
```

**Note:** The `updated_at` timestamp is automatically recorded.

### Update Supplier Status
```
PATCH /suppliers/{id}/status
Content-Type: application/json

Request Body:
{
  "status": "suspended"  // or "active"
}

Response: 200 OK
{ "id": 1, "name": "...", "status": "suspended", "updated_at": "2026-12-03T17:43:30.237921", ... }
```

### Delete Supplier
```
DELETE /suppliers/{id}

Response: 204 No Content
```

---

## Pydantic Models & Validation

The backend uses **Pydantic** for automatic data validation. This means:

1. **Type safety:** Data is checked before reaching the database
2. **Automatic validation:** Pydantic rejects invalid requests
3. **Error messages:** Validation errors explain what went wrong (HTTP 422)

### Valid Categories
```python
[
  "medical_supplies",
  "laboratory_services",
  "pharmaceutical",
  "clinical_software",
  "it_infrastructure",
  "hr_and_payroll_software",
  "cleaning_and_facilities",
  "patient_communication",
  "billing_and_coding_software",
  "training_platforms"
]
```

### Valid Statuses
```python
["active", "suspended"]
```

### Validation Rules

| Field | Type | Validation |
|-------|------|-----------|
| `name` | string | Required, minimum 1 character |
| `country` | string | Required, must be "USA" or "UK" |
| `categories` | array | Required, minimum 1 item, valid category values |
| `monthly_rate` | float | Required, must be > 0 |
| `currency` | string | Required, must match country (USD for USA, GBP for UK) |
| `status` | string | Required, must be "active" or "suspended" |
| `compliance_agreement` | string | Optional, must be "BAA", "DPA", "both", or null |
| `contract_renewal_date` | string | Optional, format YYYY-MM-DD |
| `contact_email` | string | Optional |
| `notes` | string | Optional |

### Example: Validation Error

If you try to create a supplier with a negative rate:
```bash
curl -X POST http://localhost:8000/suppliers \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Invalid",
    "country": "USA",
    "categories": ["medical_supplies"],
    "monthly_rate": -100.0,
    "currency": "USD"
  }'
```

**Response: 422 Unprocessable Entity**
```json
{
  "detail": [
    {
      "type": "greater_than",
      "loc": ["body", "monthly_rate"],
      "msg": "Input should be greater than 0",
      "input": -100.0,
      "ctx": {"gt": 0.0}
    }
  ]
}
```

---

## TinyDB Database

**TinyDB** is a lightweight JSON database that:
- Stores data in a simple JSON file (`db.json`)
- Requires no external database server
- Generates unique document IDs automatically
- Supports basic queries and filtering

### Database File

The database is stored at: `services/supplier_api/db.json`

This file is created automatically when you first run the seeder or the API.

### Example db.json (conceptual)

```json
{
  "_default": {
    "1": {
      "name": "McKesson Medical Supplies",
      "country": "USA",
      "categories": ["medical_supplies"],
      "monthly_rate": 4200.0,
      "currency": "USD",
      "status": "active",
      "updated_at": "2026-12-03T17:42:26.925247",
      "compliance_agreement": "BAA",
      "contract_renewal_date": "2025-06-30",
      "contact_email": "accounts@mckesson.com",
      "notes": "Primary clinical supplies provider for the 9 USA clinics."
    },
    "2": { ... }
  }
}
```

### Persistence

Data persists automatically:
- Every API change (POST, PATCH, DELETE) is saved to `db.json`
- When you restart the backend, all data is restored from `db.json`
- The seeder is idempotent: running it multiple times doesn't create duplicates

---

## Database Seeder

The seeder script (`services/supplier_api/seed.py`) initializes the database with 15 suppliers from BRIEFING_supplier.md.

### Running the Seeder

```bash
cd services/supplier_api
python3 -m seed
```

**Output:**
```
🌱 Starting database seeding...

✅ Inserted McKesson Medical Supplies (USA) with ID 1
✅ Inserted NHS Supply Chain (UK) with ID 2
...
✅ Inserted Nuffield Health Supplies (UK) with ID 15

📊 Seeding complete:
   • Inserted: 15
   • Skipped: 0
   • Total: 15
```

### Idempotency

Running the seeder multiple times is safe:
```bash
$ python3 -m seed
📊 Seeding complete: Inserted: 15, Skipped: 0, Total: 15

$ python3 -m seed
⏭️  Skipping McKesson Medical Supplies (USA) - already exists
⏭️  Skipping NHS Supply Chain (UK) - already exists
...
📊 Seeding complete: Inserted: 0, Skipped: 15, Total: 15
```

The seeder checks for duplicates using `(name, country)` combination before inserting.

### Initial Suppliers

The seeder loads exactly these 15 suppliers:

1. McKesson Medical Supplies (USA) - Medical Supplies
2. NHS Supply Chain (UK) - Medical Supplies
3. Quest Diagnostics (USA) - Laboratory Services
4. Synnovis UK (UK) - Laboratory Services
5. Epic Systems (USA) - Clinical Software
6. EMIS Health (UK) - Clinical Software
7. Availity (USA) - Billing & Coding Software
8. Twilio (USA) - Patient Communication
9. AWS Healthcare (USA) - IT Infrastructure
10. Microsoft Azure UK (UK) - IT Infrastructure
11. Workday (USA) - HR & Payroll Software
12. Sage Payroll UK (UK) - HR & Payroll Software
13. ServiceMaster Clean (USA) - Cleaning & Facilities
14. Healthstream LMS (USA) - Training Platforms (suspended)
15. Nuffield Health Supplies (UK) - Medical Supplies + Cleaning & Facilities

---

## Frontend Application

The Supplier Directory is a single-page application built with vanilla JavaScript.

### Features

1. **Directory View**
   - Display all suppliers in a table
   - Shows: Name, Country, Categories, Rate, Status, Compliance Agreement
   - Real-time filtering by country and category

2. **Register Supplier Form**
   - Create new suppliers with validation
   - Display API validation errors
   - Auto-detects currency based on country
   - Tab-based navigation between views

3. **Inline Actions**
   - **Edit Rate:** Update monthly_rate inline
   - **Toggle Status:** Activate/suspend suppliers
   - **Delete:** Remove suppliers (with confirmation)

4. **Error Handling**
   - Displays validation errors from API (HTTP 422)
   - User-friendly error messages
   - API connection errors

### How It Works

1. **Page Load:** JavaScript fetches all suppliers from `/suppliers`
2. **Filtering:** Select country/category → JavaScript filters local list
3. **Create Supplier:** Fill form → POST to `/suppliers` → reload
4. **Update Rate:** Click "Edit Rate" → PATCH to `/suppliers/{id}/rate` → reload
5. **Toggle Status:** Click "Suspend/Activate" → PATCH to `/suppliers/{id}/status` → reload
6. **Delete:** Click "Delete" → DELETE `/suppliers/{id}` → reload

### File Structure

```
uis/backoffice/src/
├── supplier-directory.html   # UI markup and structure
├── supplier-directory.js     # Application logic (Fetch API, DOM manipulation)
├── main.js                   # Existing dashboard logic
└── styles.css               # CSS (existing + new styles for Supplier Directory)
```

---

## Code Walkthrough: Key Concepts

### 1. Pydantic Models (Python)

Pydantic automatically validates data:

```python
class SupplierCreate(BaseModel):
    name: str = Field(..., min_length=1)
    country: SupplierCountry  # Enum: USA or UK
    monthly_rate: float = Field(..., gt=0)  # Must be > 0
    currency: Currency  # Enum: USD or GBP
    
    @field_validator("currency")
    @classmethod
    def validate_currency_matches_country(cls, currency, info):
        """Business rule: USA suppliers use USD, UK suppliers use GBP"""
        if info.data["country"] == SupplierCountry.USA and currency != Currency.USD:
            raise ValueError("USA suppliers must use USD currency")
        return currency
```

**Teaching point:** Validators let us enforce business rules automatically.

### 2. FastAPI Endpoints (Python)

FastAPI automatically generates API documentation and validates requests:

```python
@app.post("/suppliers", response_model=SupplierResponse, status_code=201)
def create_supplier(supplier: SupplierCreate):
    """
    Create a new supplier.
    
    Pydantic automatically:
    - Validates all required fields are present
    - Checks data types are correct
    - Runs custom validators
    
    If validation fails, returns HTTP 422 with error details.
    """
    db = get_database()
    supplier_data = supplier.model_dump()
    supplier_data["updated_at"] = datetime.now().isoformat()
    doc_id = db.insert_supplier(supplier_data)
    return db.get_supplier_by_id(doc_id)
```

**Teaching point:** FastAPI handles validation, documentation, and serialization automatically.

### 3. Frontend Fetch API (JavaScript)

The frontend communicates with the backend using Fetch:

```javascript
// Load suppliers from API
async function loadSuppliers() {
    try {
        const response = await fetch(`${API_BASE_URL}/suppliers`);
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        state.suppliers = await response.json();
        renderSuppliers();
    } catch (error) {
        showError(`Failed to load suppliers: ${error.message}`);
    }
}

// Create new supplier
async function handleFormSubmit(e) {
    e.preventDefault();
    const formData = new FormData(e.target);
    
    const supplierData = {
        name: formData.get('name'),
        country: formData.get('country'),
        categories: Array.from(formData.getAll('categories')),
        monthly_rate: parseFloat(formData.get('monthly_rate')),
        currency: formData.get('country') === 'USA' ? 'USD' : 'GBP',
        status: 'active'
    };
    
    const response = await fetch(`${API_BASE_URL}/suppliers`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(supplierData)
    });
    
    if (!response.ok) {
        const error = await response.json();
        showFormError(error.detail);
        return;
    }
    
    const newSupplier = await response.json();
    state.suppliers.push(newSupplier);
    renderSuppliers();
}
```

**Teaching point:** `async/await` makes HTTP requests readable. `JSON.stringify()` converts objects to JSON for sending.

---

## Troubleshooting

### "API not responding" / "No suppliers load"

1. Check the API server is running:
   ```bash
   curl http://localhost:8000/health
   ```

2. Check the API logs:
   ```bash
   cat /tmp/api.log
   ```

3. Verify the database was seeded:
   ```bash
   ls -la services/supplier_api/db.json
   ```

### "Cannot POST to API from frontend"

This is likely a **CORS** issue. The API has CORS enabled, but make sure:
- Backend is running on `http://localhost:8000`
- Frontend is running on `http://localhost:5173`
- Both are accessible from your browser

### "Validation error when creating supplier"

Check the error message in the HTTP 422 response. Common issues:
- Missing required fields
- Negative or zero `monthly_rate`
- Country/currency mismatch (USA must use USD, UK must use GBP)
- Invalid status or category

---

## Git Workflow

This work is on the `feature/supplier-management` branch.

### Commits Made

The following commits should be created after implementation:

1. Backend models and database setup
2. FastAPI endpoints and seeder
3. Frontend HTML and JavaScript
4. Project documentation

### Pull Request

When ready to merge, create a pull request:
- **Title:** "Implement Supplier Management System"
- **Description:**
  ```
  - Add FastAPI backend with Pydantic validation
  - Implement TinyDB persistence
  - Create database seeder with 15 initial suppliers
  - Build Supplier Directory frontend page
  - Add filtering, create/update/delete operations
  - All endpoints tested and working
  - Database persistence verified
  ```

---

## Educational Notes

This implementation teaches:

1. **Python type hints** – Make code more readable and catch errors early
2. **Pydantic validation** – Automatic data validation and error messages
3. **FastAPI** – Modern web framework with auto-documentation
4. **Enums** – Restrict values to a known set
5. **CRUD operations** – Create, Read, Update, Delete patterns
6. **TinyDB** – Lightweight persistence without a database server
7. **Fetch API** – Making HTTP requests from JavaScript
8. **DOM manipulation** – Dynamically updating HTML
9. **Error handling** – Try/catch blocks and user feedback
10. **REST API design** – HTTP methods, status codes, URL patterns

Each file is designed to be self-contained and educational. See inline code comments for explanations of key concepts.

---

## Next Steps

After deployment:

1. Add authentication/authorization (optional)
2. Add supplier contacts management
3. Add compliance tracking dashboard
4. Add audit logging for all changes
5. Migrate to a production database (PostgreSQL) if needed
6. Add comprehensive test suite

---

*Document Version: 1.0*
*Created: 2026-12-03*
*HealthCore Digital - Supplier Management System*
