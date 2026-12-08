# Backend Architecture Proposal — HealthCore

**Prepared by:** HealthCore Digital Team  
**Date:** December 2026  
**Version:** 1.0  
**Status:** Proposal (Pending CTO Approval)

---

## 1. Company and System Context

### 1.1 Business Overview

HealthCore is an outpatient healthcare services company founded in 2011 operating a network of **12 clinics** across two countries:

- **United States:** 9 clinics (Austin TX, Miami FL, Atlanta GA)
- **United Kingdom:** 3 clinics (London, Manchester)

**Key metrics:**
- ~600 patient visits per week
- ~200 employees (clinical and administrative staff)
- ~$28 million annual revenue
- Bilingual services (English/Spanish at US locations)

### 1.2 Business Drivers and Critical Workflows

HealthCore faces three pressing operational challenges that motivate this backend architecture:

#### Problem 1: Billing Denial Tracking
- **Current state:** Tom Callahan's billing team calculates denial rates manually from CSV exports
- **Business impact:** No real-time visibility into which payers and locations have high denial rates; lost revenue, manual reconciliation errors
- **Requirement:** Backend must track claims, categorize denials, and calculate rates by payer and location

#### Problem 2: No-Show Cost Estimation
- **Current state:** Marcus Reid's clinical team has no way to estimate revenue lost to missed appointments
- **Business impact:** Cannot quantify operational cost of no-shows; no data-driven scheduling improvements
- **Requirement:** Backend must calculate per-appointment value and aggregate no-show costs by location and week

#### Problem 3: CME Compliance Monitoring
- **Current state:** Diane Foster's people team tracks CME hours in a spreadsheet with no alerts
- **Business impact:** Regulatory risk; clinicians may let licenses expire; non-compliance penalties
- **Requirement:** Backend must track CME cycles, flag at-risk clinicians, and monitor license expiration

### 1.3 Core Data Entities

The backend must reliably handle four main business entities:

1. **Claims** – billing requests to insurance payers with status tracking and denial reasons
2. **Appointments** – scheduled patient visits with confirmation and no-show tracking
3. **Clinicians** – licensed staff with CME requirements and license expiration dates
4. **Locations** – clinic sites with fees and identifiers

### 1.4 Key Operational Constraints

- **Regulatory compliance:** US healthcare regulations (CMS, state insurance boards); UK health service standards
- **Data sensitivity:** Patient data must comply with HIPAA (US) and UK Data Protection Act
- **Multi-currency/geography:** Some fees in USD, UK operations use GBP (conversion in reporting)
- **Bilingual operations:** Staff and patient-facing systems must support English/Spanish
- **Scalability:** Currently 600 visits/week; growth expected to 1,000+ visits/week

---

## 2. Architectural Pattern Selection

### 2.1 Patterns Evaluated

#### Option 1: Monolithic MVC (Model-View-Controller)
**How it works:** Single FastAPI app with models, services, and routers in one deployable unit.

**Pros:**
- Simplest to understand and maintain
- Minimal infrastructure complexity
- Easy local development and testing
- Fast initial deployment

**Cons:**
- As domains grow, the monolith becomes harder to reason about
- Scaling requires scaling the entire app, not individual services

**Fit for HealthCore:** ✅ Acceptable – right now, we have three clear domains (billing, appointments, clinicians). We don't yet need independent scaling.

---

#### Option 2: Modular Monolith (this proposal)
**How it works:** One FastAPI application, organized into isolated modules by business domain. Each module has its own routers, services, and data access layer. Modules communicate via internal service classes, not HTTP.

**Pros:**
- Clear separation of concerns: billing, appointments, clinicians are independent
- Easy to understand the system: each domain has its own folder
- When ready, one module can be extracted to a microservice without major refactoring
- Local development is straightforward (single app server)
- Perfect for a junior team adding features incrementally

**Cons:**
- Scaling one domain independently would require later extraction

**Fit for HealthCore:** ✅ Excellent fit – aligns with current 3-domain structure; allows modular growth without premature microservice complexity.

---

#### Option 3: Microservices
**How it works:** Separate services per domain (appointment-service, billing-service, clinician-service), each with its own database and API, coordinated by a gateway.

**Pros:**
- Independent scaling per domain
- Fault isolation: one service failing doesn't take down others
- Different teams can own different services

**Cons:**
- Significantly more infrastructure (more containers, networking, logging)
- Distributed tracing and debugging become complex
- Data consistency becomes harder (eventual consistency, sagas)
- Operational overhead beyond team capacity now

**Fit for HealthCore:** ❌ Overengineered for current state – we have one team, one deployment environment, and no evidence that appointment traffic patterns differ significantly from billing or CME processing.

---

#### Option 4: Serverless (Lambda, Cloud Functions)
**How it works:** Each endpoint runs as a stateless function; infrastructure auto-scales; pay-per-invocation.

**Pros:**
- Automatic scaling for unpredictable load
- Low operational overhead
- Good for occasional traffic spikes

**Cons:**
- Cold start latency for time-sensitive operations (e.g., appointment confirmations)
- Harder to maintain database connections
- Not ideal for sustained, predictable load (like 600 visits/week)
- Vendor lock-in

**Fit for HealthCore:** ❌ Not suitable – HealthCore has predictable, sustained load; serverless adds latency where responsiveness matters (patient-facing confirmation).

---

### 2.2 Selected Pattern: Modular Monolith

**Decision:** Implement HealthCore backend as a **modular monolith** using FastAPI.

**Justification:**

1. **Business alignment:** Three distinct operational domains (billing, appointments, clinicians/CME) map cleanly to modules; each has clear ownership (Tom, Marcus, Diane).

2. **Team capacity:** A single backend team can operate one FastAPI app; we avoid distributed systems complexity until we have clear evidence of independent scaling needs.

3. **Clear scalability path:** If billing processing outgrows the shared infrastructure later, the billing module can be extracted to its own service without major architectural changes.

4. **FastAPI conventions:** FastAPI's `APIRouter` pattern and Python module structure natively support modular organization.

5. **Developer experience:** Junior and intermediate engineers can reason about the entire system; adding features doesn't require learning message queues or service discovery.

**Benefits:**

- **Maintainability:** Each domain is isolated; changes to billing don't risk the appointment module
- **Testability:** Services can be tested independently with minimal mocking
- **Deployability:** One deployment pipeline; rolling updates affect the whole app but are simpler to manage
- **Cost:** Single server/container; no inter-service network overhead
- **Debugging:** Synchronous calls between modules; stack traces are clear

**Trade-offs and Limitations:**

- **Scaling ceiling:** If one domain becomes CPU-intensive (e.g., CME report generation on 10,000 clinicians), the entire app feels the load. Mitigation: defer heavy reports to background jobs (Celery/task queue) *within* the same app.
- **Deployment coupling:** A bug in the billing module requires a full app restart. Mitigation: comprehensive testing and feature flags for gradual rollouts.
- **Database coupling:** All modules share one database connection pool. Mitigation: each module has its own schema/tables; no cross-module queries.

---

## 3. Backend Folder and Module Structure

### 3.1 Proposed Directory Tree

```
services/
├── README.md
├── healthcore-api/                # Main FastAPI application
│   ├── __init__.py
│   ├── main.py                    # FastAPI app initialization, middleware, settings
│   ├── config.py                  # Settings and environment variables
│   ├── dependencies.py            # Shared dependencies (DB, auth, etc.)
│   │
│   ├── routers/                   # Main router entry points (by domain)
│   │   ├── __init__.py
│   │   ├── appointments.py        # Appointments domain router
│   │   ├── billing.py             # Billing domain router
│   │   └── clinicians.py          # Clinicians & CME domain router
│   │
│   ├── schemas/                   # Pydantic models for request/response validation
│   │   ├── __init__.py
│   │   ├── appointments.py        # AppointmentCreate, AppointmentResponse, etc.
│   │   ├── billing.py             # ClaimCreate, DenialReport, etc.
│   │   ├── clinicians.py          # ClinicianResponse, CMEReport, etc.
│   │   └── common.py              # Shared schemas (errors, pagination)
│   │
│   ├── models/                    # SQLAlchemy ORM models (database tables)
│   │   ├── __init__.py
│   │   ├── appointment.py         # Appointment model
│   │   ├── claim.py               # Claim model
│   │   ├── clinician.py           # Clinician model
│   │   └── location.py            # Location model
│   │
│   ├── services/                  # Business logic layer (domain logic, calculations)
│   │   ├── __init__.py
│   │   ├── appointment_service.py # Appointment queries, no-show cost calculations
│   │   ├── billing_service.py     # Claim queries, denial rate calculations
│   │   ├── clinician_service.py   # Clinician queries, CME compliance checks
│   │   └── location_service.py    # Location queries, fee lookups
│   │
│   ├── database/                  # Data access and database utilities
│   │   ├── __init__.py
│   │   ├── connection.py          # Database connection and session management
│   │   ├── migrations.py          # Alembic migrations (if applicable)
│   │   └── seed.py                # Sample data for development/testing
│   │
│   ├── utils/                     # Utilities and helpers
│   │   ├── __init__.py
│   │   ├── date_helpers.py        # Date/time calculations (CME cycles, week boundaries)
│   │   ├── currency.py            # USD/GBP conversion for reporting
│   │   └── validators.py          # Cross-domain validation functions
│   │
│   ├── middleware/                # Custom middleware (logging, error handling, auth)
│   │   ├── __init__.py
│   │   └── error_handler.py       # Global error handling, standardized error responses
│   │
│   └── tests/                     # Test suite (mirrors the app structure)
│       ├── __init__.py
│       ├── test_appointments.py
│       ├── test_billing.py
│       ├── test_clinicians.py
│       └── conftest.py            # pytest fixtures
│
└── docker-compose.yml             # Local dev orchestration (database, app, etc.)
```

### 3.2 Module Responsibilities

#### **Main App (`main.py`)**
- Instantiate FastAPI application
- Register routers from each domain
- Apply middleware (CORS, error handling, logging)
- Define global exception handlers
- Lifespan events (startup, shutdown)

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import appointments, billing, clinicians
from app.config import settings

app = FastAPI(title="HealthCore API", version="1.0.0")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(appointments.router, prefix="/api/v1/appointments", tags=["appointments"])
app.include_router(billing.router, prefix="/api/v1/billing", tags=["billing"])
app.include_router(clinicians.router, prefix="/api/v1/clinicians", tags=["clinicians"])
```

#### **Configuration (`config.py`)**
- Environment variables (database URL, API keys, allowed CORS origins)
- Pydantic `BaseSettings` for validation
- Environment-specific overrides (dev, staging, production)

#### **Routers (by domain)**

**`routers/appointments.py`** – Appointments domain
- Endpoints to list, retrieve, create, update appointments
- Endpoints to calculate no-show costs and rates
- Example: `GET /api/v1/appointments/no-show-cost?locationId=us-tx-001&weekEnding=2026-12-14`

**`routers/billing.py`** – Billing domain
- Endpoints to list, retrieve, create claims
- Endpoints to get denial rates by payer and location
- Endpoints to flag high-denial payers
- Example: `GET /api/v1/billing/claims?payerId=BlueCross&status=denied`

**`routers/clinicians.py`** – Clinicians & CME domain
- Endpoints to list, retrieve, create clinician records
- Endpoints to generate CME reports
- Endpoints to flag clinicians at risk of non-compliance
- Example: `GET /api/v1/clinicians/cme-report?asOfDate=2026-12-08`

#### **Schemas (Pydantic models)**

Purpose: Validate incoming requests, serialize database models for API responses.

**Example: `schemas/billing.py`**
```python
from pydantic import BaseModel, Field

class ClaimCreate(BaseModel):
    patient_id: str
    location_id: str
    payer_name: str
    claim_amount: float = Field(gt=0)
    service_type: str

class ClaimResponse(BaseModel):
    claim_id: str
    status: str
    denial_reason: Optional[str]
    
    class Config:
        from_attributes = True  # Support ORM model conversion
```

#### **Models (SQLAlchemy ORM)**

Purpose: Define database tables and relationships.

**Example: `models/claim.py`**
```python
from sqlalchemy import Column, String, Float, Date, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.database.connection import Base

class Claim(Base):
    __tablename__ = "claims"
    
    claim_id = Column(String(50), primary_key=True)
    patient_id = Column(String(50), nullable=False)
    location_id = Column(String(50), ForeignKey("locations.location_id"))
    claim_amount = Column(Float, nullable=False)
    status = Column(String(20), nullable=False)
    denial_reason = Column(String(100), nullable=True)
    submission_date = Column(Date, nullable=False)
    
    location = relationship("Location", back_populates="claims")
```

#### **Services (Business Logic)**

Purpose: Implement domain-specific calculations and queries. Services query models and return data suitable for routers.

**Example: `services/billing_service.py`**
```python
from sqlalchemy.orm import Session
from app.models.claim import Claim

class BillingService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_denial_rate(self) -> float:
        """Calculate denial rate across all claims."""
        total_claims = self.db.query(Claim).count()
        denied_claims = self.db.query(Claim).filter(Claim.status == "denied").count()
        return (denied_claims / total_claims * 100) if total_claims > 0 else 0.0
    
    def get_denial_rate_by_payer(self) -> Dict[str, float]:
        """Calculate denial rate grouped by payer."""
        # Group, count, calculate...
```

#### **Database (`database/`)**

**`connection.py`** – Database connection and session management
```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "postgresql://user:password@db:5432/healthcore"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

**`seed.py`** – Initial data for development/testing
```python
def seed_locations():
    """Populate sample locations."""
    # Insert sample location data

def seed_sample_claims():
    """Populate sample claims for testing."""
    # Insert sample claims
```

#### **Utils**

**`date_helpers.py`** – Date calculations for CME cycles and week boundaries
**`validators.py`** – Cross-domain validation (e.g., does `locationId` exist?)

---

## 4. FastAPI Routers and Endpoints

### 4.1 API Versioning Strategy

**URL structure:** `/api/v1/{domain}/{resource}`

**Example:**
- `GET /api/v1/appointments/list`
- `POST /api/v1/billing/claims`
- `GET /api/v1/clinicians/cme-report`

**Rationale:**
- Clear version separation: if we need v2 later, we add `/api/v2/...` without breaking existing integrations
- Domains are explicit: easier to route traffic, monitor performance per domain

### 4.2 Business Domains and Proposed Endpoints

#### **Domain 1: Appointments**

| Business Purpose | Router | HTTP Method | Endpoint | Purpose |
|---|---|---|---|---|
| List appointments | `appointments` | GET | `/api/v1/appointments` | Retrieve appointments with optional filters (location, status, date range) |
| Get one appointment | `appointments` | GET | `/api/v1/appointments/{appointmentId}` | Retrieve a single appointment by ID |
| Create appointment | `appointments` | POST | `/api/v1/appointments` | Create new appointment (requires patient ID, location, date/time) |
| Update appointment | `appointments` | PUT | `/api/v1/appointments/{appointmentId}` | Update appointment (status, confirmation, reschedule) |
| Calculate no-show cost | `appointments` | GET | `/api/v1/appointments/analytics/no-show-cost` | Calculate total no-show cost for a location in a week |
| Get no-show rate | `appointments` | GET | `/api/v1/appointments/analytics/no-show-rate` | No-show rate by location |
| Flag high no-show locations | `appointments` | GET | `/api/v1/appointments/analytics/high-no-show` | Locations exceeding no-show threshold |

---

#### **Domain 2: Billing**

| Business Purpose | Router | HTTP Method | Endpoint | Purpose |
|---|---|---|---|---|
| List claims | `billing` | GET | `/api/v1/billing/claims` | Retrieve claims with filters (location, payer, status, date range) |
| Get one claim | `billing` | GET | `/api/v1/billing/claims/{claimId}` | Retrieve claim details |
| Submit claim | `billing` | POST | `/api/v1/billing/claims` | Create new claim (after appointment, billing data ready) |
| Update claim | `billing` | PUT | `/api/v1/billing/claims/{claimId}` | Update claim status (e.g., approved, denied, appealed) |
| Get denial rate | `billing` | GET | `/api/v1/billing/analytics/denial-rate` | Overall denial rate |
| Get denial rate by payer | `billing` | GET | `/api/v1/billing/analytics/denial-rate-by-payer` | Denial rate per payer |
| Get denial rate by location | `billing` | GET | `/api/v1/billing/analytics/denial-rate-by-location` | Denial rate per location |
| Flag high-denial payers | `billing` | GET | `/api/v1/billing/analytics/high-denial-payers` | Payers exceeding denial threshold |

---

#### **Domain 3: Clinicians & CME**

| Business Purpose | Router | HTTP Method | Endpoint | Purpose |
|---|---|---|---|---|
| List clinicians | `clinicians` | GET | `/api/v1/clinicians` | Retrieve clinicians with optional filters (location, role, license expiry) |
| Get one clinician | `clinicians` | GET | `/api/v1/clinicians/{clinicianId}` | Retrieve clinician details |
| Create clinician | `clinicians` | POST | `/api/v1/clinicians` | Register new clinician (name, role, license, CME requirement) |
| Update clinician | `clinicians` | PUT | `/api/v1/clinicians/{clinicianId}` | Update clinician info (CME hours, license expiry) |
| Generate CME report | `clinicians` | GET | `/api/v1/clinicians/cme/report` | Full CME compliance report for all clinicians |
| Get clinicians at risk | `clinicians` | GET | `/api/v1/clinicians/cme/at-risk` | Clinicians at risk of non-compliance |
| Get clinicians with expiring licenses | `clinicians` | GET | `/api/v1/clinicians/licenses/expiring` | Clinicians whose licenses expire soon (90-day, 30-day alerts) |

---

### 4.3 Endpoint Design Principles

**Request/Response Format:**
- All requests and responses use JSON
- Standardized error response:
  ```json
  {
    "error": {
      "code": "INVALID_LOCATION",
      "message": "Location us-tx-001 not found",
      "details": { }
    }
  }
  ```

**Pagination (for list endpoints):**
- Query parameters: `?page=1&pageSize=50`
- Response includes `total`, `page`, `pageSize`, `data`

**Date formats:**
- ISO 8601 for dates: `2026-12-08`
- ISO 8601 for datetimes: `2026-12-08T14:30:00Z`

**Filtering (for list endpoints):**
- Example: `GET /api/v1/appointments?locationId=us-tx-001&status=scheduled&dateFrom=2026-12-01`

---


## 5. Initial Technical Decisions

### 5.1 FastAPI Selection

**Decision:** Use FastAPI as the primary backend framework.

**Rationale:**
- **Built for async:** FastAPI uses Python's async/await, essential for I/O-bound operations (database queries, external API calls)
- **Data validation:** Pydantic models provide runtime validation of requests and automatic OpenAPI documentation
- **Performance:** FastAPI is one of the fastest Python frameworks (comparable to Node.js and Go)
- **Developer experience:** Automatic interactive API docs (`/docs`, `/redoc`); type hints integrated throughout
- **Learning curve:** Appropriate for junior-to-intermediate engineers; intuitive decorator-based routing

**Confirmed requirements:**
- Async request handling (database, API calls)
- Automatic validation and documentation
- Modular routing via `APIRouter`

**Pending decisions:**
- Deployment: Uvicorn (development) vs. Gunicorn + Uvicorn (production)

---

### 5.2 Data Validation with Pydantic

**Decision:** Use Pydantic v2 (via FastAPI) for all request/response validation.

**How it works:**
1. Define a Pydantic model for each request type (e.g., `ClaimCreate`, `AppointmentUpdate`)
2. FastAPI automatically validates incoming JSON against the model
3. If invalid, FastAPI returns a 422 Unprocessable Entity response with detailed error messages
4. Response models serialize database objects to JSON automatically

**Example:**
```python
from pydantic import BaseModel, Field

class ClaimCreate(BaseModel):
    patient_id: str
    claim_amount: float = Field(gt=0, description="Amount must be greater than 0")
    service_type: str

@app.post("/api/v1/billing/claims")
async def create_claim(claim: ClaimCreate, db: Session = Depends(get_db)):
    # At this point, claim is guaranteed to meet the Pydantic schema
    # FastAPI rejects non-conforming requests before reaching this handler
    pass
```

**Benefits:**
- **Type safety:** Python type hints prevent many bugs before runtime
- **Auto-documentation:** Pydantic models auto-populate OpenAPI schemas
- **User feedback:** Validation errors are detailed and actionable

**Confirmed requirements:**
- Validate claim amounts > 0
- Validate date formats and ranges (CME cycle dates)
- Validate locationIds exist

**Pending decisions:**
- Custom validators for cross-field logic (e.g., "if status=denied, denialReason must be present")

---

### 5.3 Database and Data Access

**Decision:** PostgreSQL as the primary database; SQLAlchemy as the ORM.

**Why PostgreSQL:**
- Reliable and mature (used by startups to enterprises)
- Supports complex queries (required for denial rate aggregations, CME cycle queries)
- Excellent support for date/time functions (critical for CME cycle calculations)
- Multi-country compliance: strong audit logging and permissions

**Why SQLAlchemy:**
- Industry standard ORM for Python
- Supports both synchronous and asynchronous queries
- Alembic for schema migrations
- Integrates seamlessly with FastAPI

**Database schema structure:**
- Separate tables for claims, appointments, clinicians, locations
- Each table has a primary key and timestamps (created_at, updated_at)
- Foreign keys maintain referential integrity (claims → locations → clinicians)

**Data access layer:**
```python
class BillingService:
    def __init__(self, db: Session):
        self.db = db  # Injected per request (via FastAPI dependency)
    
    def get_claim_by_id(self, claim_id: str) -> Claim:
        return self.db.query(Claim).filter(Claim.claim_id == claim_id).first()
```

**Confirmed requirements:**
- Track claims with status and denial reasons
- Track appointments with no-show reason
- Track clinician CME hours and license expiry
- Multi-location support

**Pending decisions:**
- Caching strategy (e.g., Redis for high-frequency queries)
- Read replicas for reporting queries (defer until analytics load increases)

---

### 5.4 Configuration and Environment Variables

**Decision:** Use Pydantic `BaseSettings` for environment-based configuration.

**How it works:**
```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    api_key: str
    cors_origins: list[str]
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"

settings = Settings()  # Automatically reads from environment or .env
```

**Environment-specific configs:**
- **Development:** `.env.local` with SQLite for quick testing or local PostgreSQL
- **Staging:** `.env.staging` with actual PostgreSQL, staging API keys
- **Production:** Environment variables only (never committed .env files)

**Confirmed requirements:**
- Database connection string (varies by environment)
- CORS origins (frontends vary by environment)
- API keys for external services (if any)

**Pending decisions:**
- Secrets management (AWS Secrets Manager, Vault, etc.) for production

---

### 5.5 Error Handling

**Decision:** Implement standardized error responses and logging.

**Error response format:**
```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "Appointment APT-123456 not found",
    "details": {
      "appointment_id": "APT-123456"
    }
  }
}
```

**HTTP status codes:**
- **400 Bad Request:** Invalid input (validation error)
- **404 Not Found:** Resource does not exist
- **409 Conflict:** Data conflict (e.g., duplicate claim)
- **500 Internal Server Error:** Unexpected server error (logged)

**Global exception handler:**
```python
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=400,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Invalid request",
                "details": exc.errors()
            }
        }
    )
```

**Logging:**
- Structured logging (JSON format) for production
- Logs include request ID, timestamp, severity, error message
- Database errors logged but not exposed to client

**Confirmed requirements:**
- Clear error messages for validation failures
- Logging for auditing (which clinician, which appointment, etc.)

**Pending decisions:**
- Sentry or similar for error tracking in production

---

### 5.6 Authentication and Authorization

**Current decision:** Authentication deferred to Milestone 4+.

**Rationale:**
- Milestone 3 (Backend Architecture Proposal) is a planning document
- Milestone 4+ will implement actual backend
- For now, assume API endpoints are called by trusted internal systems (desktop backoffice, scheduler)

**Future approach (Milestone 4+):**
- **Internal API key authentication:** Backoffice and scheduler authenticate with API key (simple, suitable for internal services)
- **User-level auth (optional):** If patient-facing appointment booking is added, implement OAuth2 or JWT tokens

**Confirmed requirements:**
- Audit log of who accessed/modified sensitive data (claims, CME records)

**Pending decisions:**
- API key format and rotation
- OAuth2 scope definition (if patient-facing)

---

### 5.7 API Versioning

**Decision:** Versioning via URL prefix: `/api/v1/`, `/api/v2/`, etc.

**Rationale:**
- Clear separation between breaking changes
- Clients can migrate at their own pace
- Avoids deploying multiple code versions simultaneously

**Example:**
```python
app.include_router(appointments_v1.router, prefix="/api/v1/appointments")
app.include_router(appointments_v2.router, prefix="/api/v2/appointments")
```

**Confirmed requirements:**
- v1 is the initial production version
- Future breaking changes go to v2 without removing v1 endpoints

**Pending decisions:**
- Deprecation timeline (e.g., v1 supported for 2 years, then sunset)

---

### 5.8 Testing Strategy

**Decision:** Implement unit and integration tests at the service and router layer.

**Testing pyramid:**
```
        / \           E2E (few, slow)
       /   \          
      /     \         Integration (many)
     /_______\        
    /_________\       Unit (many, fast)
```

**Test structure:**
```
tests/
├── test_billing_service.py        # Service layer: denial rate calculation
├── test_appointments_service.py   # Service layer: no-show cost
├── test_clinicians_service.py     # Service layer: CME compliance
├── test_billing_endpoints.py      # Router layer: HTTP contract
├── test_appointments_endpoints.py
└── conftest.py                    # Shared fixtures (mock DB, etc.)
```

**Example unit test:**
```python
def test_calculate_denial_rate(sample_claims):
    service = BillingService(db)
    rate = service.calculate_denial_rate(sample_claims)
    assert rate == 25.0  # 1 denied out of 4 claims

def test_no_show_cost_calculation(sample_appointments, sample_location):
    service = AppointmentService(db)
    cost = service.calculate_no_show_cost(sample_appointments, sample_location, "2026-12-14")
    assert cost == 540.00  # 3 no-shows × average fee
```

**Example integration test:**
```python
def test_get_denial_rate_endpoint(client):
    response = client.get("/api/v1/billing/analytics/denial-rate")
    assert response.status_code == 200
    assert "denial_rate" in response.json()
```

**Confirmed requirements:**
- Test coverage for all business calculations (denial rates, no-show costs, CME compliance)
- Test edge cases (empty arrays, boundary dates, division by zero)

**Pending decisions:**
- Minimum coverage threshold (e.g., 80%)
- CI/CD test pipeline

---

## 6. Frontend and Backend Separation

### 6.1 Monorepo Structure Overview

The HealthCore monorepo will be organized as follows:

```
healthcore-monorepo/
├── uis/
│   ├── website/          ← Public-facing web app (landing, patient form)
│   └── backoffice/       ← Internal operations dashboard (Tom, Marcus, Diane)
│
├── services/
│   └── healthcore-api/   ← Central FastAPI backend (this proposal)
│
├── data/
│   ├── raw/              ← Sample claims, appointments, clinicians
│   ├── pipelines/        ← Data imports, ETL jobs
│   └── process/          ← Cleaned data for seeding
│
└── docs/
    └── ARCHITECTURE_PROPOSAL.md  ← This document
```

### 6.2 Frontend Communication with Backend

#### **Frontend URLs (Development)**

Assuming GitHub Codespaces or local Docker Compose:

- **Public website:** `http://localhost:5173` (Vite dev server)
- **Backoffice dashboard:** `http://localhost:5174` (separate Vite dev server)
- **Backend API:** `http://localhost:8000` (FastAPI / Uvicorn)

#### **Frontend URLs (Production)**

After deployment:

- **Public website:** `https://www.healthcore.com/`
- **Backoffice dashboard:** `https://backoffice.healthcore.com/` (internal, requires auth)
- **Backend API:** `https://api.healthcore.com/` (internal service, accessed by frontends and scheduled jobs)

### 6.3 REST API Communication

#### **Patient Enquiry Form (`uis/website`) → Backend**

The public website's patient enquiry form does NOT send data directly to the backend in this phase. Instead:

1. Form is validated client-side (JavaScript)
2. Form data is serialized and stored locally (browser session)
3. On "submit", data is copied/printed for the front desk to enter into the backoffice

**Rationale:** Milestone 1 (website) predates backend availability. Future milestone will add API integration.

#### **Operations Dashboard (`uis/backoffice`) → Backend**

The internal dashboard makes REST API calls to fetch data and trigger actions:

```javascript
// Get denial rate by payer
const response = await fetch("http://localhost:8000/api/v1/billing/analytics/denial-rate-by-payer");
const data = await response.json();
// data = { BlueCross: 7.5, Aetna: 12.3, ... }

// Get CME compliance report
const cmeResponse = await fetch("http://localhost:8000/api/v1/clinicians/cme/report?asOfDate=2026-12-08");
const cmeData = await cmeResponse.json();
// cmeData = [
//   { clinicianId: "CLN-001", fullName: "Dr. Smith", hoursRemaining: 15, ... },
//   ...
// ]
```

### 6.4 JSON Data Exchange

**Request format:**
```json
POST /api/v1/billing/claims
Content-Type: application/json

{
  "patient_id": "HC-A3F291",
  "claim_amount": 250.00,
  "service_type": "primary_care",
  "payer_name": "BlueCross",
  "submission_date": "2026-12-08"
}
```

**Response format:**
```json
200 OK
Content-Type: application/json

{
  "claim_id": "CLM-000042",
  "status": "submitted",
  "patient_id": "HC-A3F291",
  "claim_amount": 250.00,
  "created_at": "2026-12-08T14:30:00Z"
}
```

**Error format:**
```json
400 Bad Request
Content-Type: application/json

{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "claim_amount must be greater than 0",
    "details": {
      "field": "claim_amount",
      "value": -50.0
    }
  }
}
```

### 6.5 Environment Variables for Frontends

Each frontend needs to know the backend API URL:

**Development (`.env.local`):**
```
VITE_API_BASE_URL=http://localhost:8000
```

**Production (`.env.production`):**
```
VITE_API_BASE_URL=https://api.healthcore.com
```

**Usage in frontend:**
```javascript
const apiUrl = import.meta.env.VITE_API_BASE_URL;
const response = await fetch(`${apiUrl}/api/v1/clinicians/cme/report`);
```

### 6.6 CORS Configuration

The backend must allow requests from the frontend origins:

**`services/healthcore-api/app/config.py`:**
```python
class Settings(BaseSettings):
    cors_origins: list[str] = [
        "http://localhost:5173",    # website (dev)
        "http://localhost:5174",    # backoffice (dev)
        "https://www.healthcore.com",
        "https://backoffice.healthcore.com",
    ]
```

**`services/healthcore-api/app/main.py`:**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)
```

### 6.7 Separation of Responsibilities

| Responsibility | Frontend | Backend |
|---|---|---|
| User interface rendering | ✓ | ✗ |
| Form validation (client-side) | ✓ | ✗ |
| Form validation (server-side) | ✗ | ✓ |
| Business logic (calculations) | ✗ | ✓ |
| Data persistence | ✗ | ✓ |
| Access control | ✗ | ✓ |
| Error messages | ✓ | ✓ |
| Localization (English/Spanish) | ✓ | Deferred |

---

### 6.8 Development Workflow in GitHub Codespaces

**Start the entire stack:**
```bash
# Terminal 1: Backend
cd services/healthcore-api
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Terminal 2: Backoffice
cd uis/backoffice
npm install
npm run dev  # Runs on port 5174

# Terminal 3: Website
cd uis/website
npm install
npm run dev  # Runs on port 5173
```

**Using docker-compose (preferred):**
```bash
docker-compose up
# - API: http://localhost:8000
# - Backoffice: http://localhost:5174
# - Website: http://localhost:5173
```

### 6.9 Deployment Architecture

**Production deployment:**

```
GitHub → Docker Image (backend only)
           ↓
       Cloud Registry (AWS ECR, Docker Hub, etc.)
           ↓
       ECS / Kubernetes Cluster (run backend container)
           ↓
       Load Balancer → https://api.healthcore.com
       
Frontend SPA (website, backoffice) → CDN (AWS CloudFront, Netlify, Vercel)
                                    ↓ (API calls)
                                   Load Balancer → API
```

---

## 7. Risks and Points of Attention

### Risk 1: Data Privacy and HIPAA Compliance

**What could go wrong:**
- Patient data (claims, appointment history, clinician notes) contains PII and PHI (Protected Health Information)
- If data is logged to stdout or stored in unsecured logs, it violates HIPAA
- If claims data is transmitted unencrypted, it violates FTC Safeguards Rule
- Unauthorized access to clinical staff data (license dates, CME records) could be misused

**Business/Technical Impact:**
- **Regulatory:** HIPAA fines ($100–$50,000 per violation); FTC Safeguards Rule enforcement
- **Reputational:** Data breach damages patient trust and HealthCore's brand
- **Operational:** Loss of certification (CMS/state boards) would halt operations

**Prevention/Mitigation:**
1. **Encryption in transit:** TLS/SSL for all API endpoints (enforced at load balancer)
2. **Encryption at rest:** PostgreSQL with encrypted tablespaces; backup encryption
3. **Logging controls:** Exclude PII/PHI from application logs; use structured logging with sanitization
   ```python
   def log_claim(claim):
       safe_log = {
           "claim_id": claim.claim_id,
           "status": claim.status,
           # Do NOT log patient_id or claim_amount
       }
       logger.info(safe_log)
   ```
4. **Access control:** Implement role-based access (Milestone 4+); Tom (billing) sees claims but not CME records
5. **Audit logging:** Every access to sensitive data is logged (who, what, when) for compliance audits
6. **Regular security reviews:** Code reviews before deployment; penetration testing before production launch

---

### Risk 2: Data Integrity Under Concurrent Updates

**What could go wrong:**
- Two users simultaneously update the same claim (e.g., both trying to change status from "pending" to "denied")
- One update overwrites the other, causing inconsistent state
- Example: A claim's denial reason is updated, but the status update is lost
- Clinician CME hours are double-counted if two frontend sessions record hours simultaneously

**Business/Technical Impact:**
- **Operational:** Tom (billing) makes decisions on inaccurate denial rates; audit trails don't match reality
- **Compliance:** CME tracking becomes untrustworthy; clinician licenses may appear compliant when they're not
- **Cost:** Revenue loss from billing errors; potential regulatory penalties if CME audit shows discrepancies

**Prevention/Mitigation:**
1. **Optimistic locking:** Add a `version` column to claims and appointments; on update, check that version hasn't changed
   ```python
   # On UPDATE: WHERE id = ? AND version = old_version
   # If 0 rows affected, someone else updated it; return 409 Conflict
   ```
2. **Transactions:** Database transactions ensure all-or-nothing updates
   ```python
   with db.transaction():
       claim.status = "denied"
       claim.denial_reason = "incomplete_documentation"
       db.commit()  # Both succeed or both fail
   ```
3. **Frontend feedback:** Show data refresh intervals; warn users if data is stale ("Last updated 5 minutes ago")
4. **Audit log:** Every state change is logged with timestamp and actor; audits can reconstruct what happened
5. **Testing:** Add concurrent-update tests to the test suite

---

## 8. Research References

This proposal is informed by the following official sources:

### FastAPI Documentation

1. **Bigger Applications – Multiple Files**  
   URL: https://fastapi.tiangolo.com/tutorial/bigger-applications/  
   **How it influenced the proposal:**
   - Demonstrated the `APIRouter` pattern for modular route organization
   - Showed file/folder structure for scaling as the app grows
   - Informed the separation of routers, models, and schemas into distinct folders

2. **CORS (Cross-Origin Resource Sharing)**  
   URL: https://fastapi.tiangolo.com/tutorial/cors/  
   **How it influenced the proposal:**
   - Detailed the `CORSMiddleware` configuration required for frontend-backend communication
   - Clarified the need to specify allowed origins explicitly (not `["*"]` for authenticated APIs)
   - Informed the production CORS config in Section 6.6

3. **Settings and Environment Variables**  
   URL: https://fastapi.tiangolo.com/advanced/settings/  
   **How it influenced the proposal:**
   - Demonstrated Pydantic `BaseSettings` for environment-based configuration
   - Showed best practices for reading secrets from environment (not .env in production)
   - Informed Section 5.4 on configuration management

### Domain-Specific Insights

4. **HealthCore Milestone 2 Context** (`CONTEXT_milestone2.md`)  
   - Defined the business entities (Claim, Appointment, Clinician, Location)
   - Specified validation rules and business logic (denial rate calculation, no-show cost, CME cycles)
   - These requirements shaped the service layer design and endpoint specifications

5. **HealthCore Milestone 1 Context** (`CONTEXT_milstone1.md`)  
   - Described the company's bilingual operations and clinic network
   - Identified stakeholders (Tom Callahan, Marcus Reid, Diane Foster, James Osei)
   - Informed the need for modular architecture supporting independent domain teams

---

## 9. Conclusion

### Recommended Architecture Summary

HealthCore's backend should be implemented as a **modular monolith** using **FastAPI**, with the following characteristics:

1. **Single, organized FastAPI application** deployed as one service
2. **Domain-driven modules** (appointments, billing, clinicians) with clear separation of concerns
3. **SQLAlchemy ORM and PostgreSQL** for reliable, audit-friendly data persistence
4. **REST API** with `/api/v1/` versioning for frontend and scheduled job consumption
5. **Pydantic for validation** and automatic OpenAPI documentation
6. **Environment-based configuration** for seamless dev/staging/production transitions

### Why This Fits HealthCore

- **Organizational alignment:** Three business domains with dedicated team members (Tom, Marcus, Diane) can each own a module without stepping on each other's toes
- **Technical appropriateness:** Modular structure avoids monolithic accidental complexity while deferring microservices overhead
- **Growth path:** As any domain grows (e.g., billing processing scales to 10,000 claims/week), that module can be extracted to its own service without major refactoring
- **Team capacity:** Junior and intermediate engineers can contribute confidently; onboarding is straightforward

### Critical Decisions Requiring CTO Approval

Before implementation in Milestone 4, **James Osei (CTO)** must approve:

1. **Database choice:** PostgreSQL vs. another option (MySQL, etc.)
2. **Deployment target:** Kubernetes, EC2, AppEngine, etc.
3. **Authentication scheme:** API keys vs. OAuth2 vs. mutual TLS for internal services
4. **Sensitive data handling:** Which fields are logged; audit log retention; encryption strategy
5. **Scaling thresholds:** At what load does a domain get extracted to its own microservice?

---

**Document prepared by:** HealthCore Digital Team  
**Date:** December 2026  
**Version:** 1.0 (Proposal)  
**Status:** Awaiting CTO Review and Approval

