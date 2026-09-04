# ⚡ FastAPI Core: Routing, Parameter Validation & Dependency Injection

A comprehensive guide to FastAPI's core architecture — covering the request lifecycle, modular `APIRouter` design, parameter validation, custom exception pipelines, and the **Dependency Injection (`Depends`) engine**.

---

## 🗺️ Request Lifecycle Pipeline

When an incoming HTTP request hits a FastAPI application, it traverses through an orchestrated multi-stage pipeline:

```
                      ┌─────────────────────────────────────────────────────────┐
                      │              FASTAPI REQUEST PIPELINE                   │
                      └─────────────────────────────────────────────────────────┘

   Client HTTP Request
           │
           ▼
  ┌─────────────────┐       Global middlewares (CORS, GZip, Request ID,
  │ Middleware Flow │ ────► timing headers). Executes before routing.
  └─────────────────┘
           │
           ▼
  ┌─────────────────┐       Matches URL pattern & HTTP verb against registered
  │ Routing Engine  │ ────► routes in FastAPI app and APIRouters.
  └─────────────────┘
           │
           ▼
  ┌─────────────────┐       Resolves dependency trees (auth, database sessions,
  │ Dependency (DI) │ ────► permissions). Caches shared dependencies per request.
  │ Resolution Tree │       Executes code up to the 'yield' statement.
  └─────────────────┘
           │
           ▼
  ┌─────────────────┐       Extracts & validates Path, Query, Body, Headers,
  │ Parameter Input │ ────► and Cookies against Pydantic models. Raises
  │ Validation      │       RequestValidationError (HTTP 422) if invalid.
  └─────────────────┘
           │
           ▼
  ┌─────────────────┐       Executes business logic. Dispatched to anyio threadpool
  │ Endpoint Handler│ ────► if sync 'def', or run on asyncio event loop if 'async def'.
  └─────────────────┘
           │
           ▼
  ┌─────────────────┐       Filters private fields (passwords, salts), formats
  │ Response Model  │ ────► output JSON using Pydantic 'response_model', applies
  │ Serialization   │       HTTP status codes and headers.
  └─────────────────┘
           │
           ▼
  ┌─────────────────┐       Executes code after 'yield' in dependencies
  │ Dependency Exit │ ────► (closes DB sessions, commits/rollbacks, releases locks).
  │ & Cleanup       │
  └─────────────────┘
           │
           ▼
   Client JSON Response
```

---

## 1. FastAPI App Initialization & OpenAPI Configuration

A production FastAPI instance should configure interactive documentation, security schemes, and metadata cleanly:

```python
from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html

app = FastAPI(
    title="Core Enterprise Platform API",
    description="High-throughput distributed backend services built with FastAPI & SQLAlchemy 2.0",
    version="2.4.0",
    docs_url="/docs",              # Swagger UI endpoint (set None to disable in prod)
    redoc_url="/redoc",            # ReDoc endpoint (set None to disable in prod)
    openapi_url="/api/v1/openapi.json",
    openapi_tags=[
        {"name": "Auth", "description": "Authentication, JWT tokens, and OAuth2 flows"},
        {"name": "Users", "description": "User lifecycle and profile management"},
        {"name": "Billing", "description": "Invoicing and payment processing"}
    ],
    swagger_ui_parameters={
        "persistAuthorization": True,   # Retains Auth token across browser reloads
        "docExpansion": "none",          # Keeps endpoint groups collapsed by default
        "filter": True                   # Enables search/filter bar in Swagger UI
    }
)
```

---

## 2. Modular Architecture with `APIRouter`

Enterprise applications should never place all endpoints in `main.py`. Instead, decouple route logic into dedicated domain modules:

### Production Folder Layout

```
app/
├── main.py                     # App factory & router registration
├── core/
│   ├── config.py               # Pydantic BaseSettings
│   └── database.py             # SQLAlchemy engine & sessionmaker
├── dependencies/
│   ├── auth.py                 # Token validation & current user injection
│   └── database.py             # get_db yield dependency
├── routers/
│   ├── auth.py                 # APIRouter for login / refresh
│   └── users.py                # APIRouter for user management
└── schemas/
    └── user.py                 # Ingress & Egress Pydantic models
```

### Defining and Mounting `APIRouter`

```python
# app/routers/users.py
from typing import List
from fastapi import APIRouter, Depends, status
from app.dependencies.auth import get_current_active_user
from app.schemas.user import UserResponse, UserUpdate

# Router-level configuration applies to all contained routes
router = APIRouter(
    prefix="/users",
    tags=["Users"],
    dependencies=[Depends(get_current_active_user)]  # Secures all endpoints in this router
)

@router.get("/me", response_model=UserResponse)
async def get_my_profile(current_user: UserResponse = Depends(get_current_active_user)):
    return current_user

@router.patch("/me", response_model=UserResponse)
async def update_my_profile(payload: UserUpdate, current_user=Depends(get_current_active_user)):
    # Business logic here
    return current_user
```

```python
# app/main.py
from fastapi import FastAPI
from app.routers import auth, users

app = FastAPI()

# Include sub-routers under a unified API version prefix
app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
```

---

## 3. Parameter Binding & Type Validation

FastAPI automatically inspects function parameter types and binds HTTP request components:

```
  ┌──────────────────────────────────────────────────────────┐
  │ Parameter Origin    FastAPI Declaration                  │
  ├──────────────────────────────────────────────────────────┤
  │ URL Path (/users/{id}) ──► id: int = Path(...)           │
  │ Query (?page=2&size=10) ──► page: int = Query(...)       │
  │ Request JSON Body   ─────► payload: UserCreate (Pydantic)│
  │ Form Post Body      ─────► username: str = Form(...)     │
  │ File Upload         ─────► file: UploadFile = File(...)  │
  │ HTTP Headers        ─────► x_token: str = Header(...)    │
  │ Browser Cookies     ─────► session: str = Cookie(...)    │
  └──────────────────────────────────────────────────────────┘
```

### 1. `Path(...)` & `Query(...)` Constraints

```python
from typing import List, Optional
from fastapi import APIRouter, Path, Query

router = APIRouter()

@router.get("/products/{category_id}")
async def list_products(
    # Path parameter with numeric boundary validation
    category_id: int = Path(
        ..., 
        ge=1, 
        le=10_000, 
        title="Category ID", 
        description="Database identifier for product category"
    ),
    # Query parameter with defaults and character validation
    search: Optional[str] = Query(
        default=None,
        min_length=2,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_\- ]+$"
    ),
    # Multi-value query: ?tags=python&tags=fastapi
    tags: List[str] = Query(default=[], alias="tag"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100)
):
    return {"category": category_id, "search": search, "tags": tags, "page": page}
```

---

### 2. Request Body (`Body(...)`)

```python
from fastapi import Body
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    price: float

class User(BaseModel):
    username: str

@router.post("/orders")
async def create_order(
    item: Item,                                      # Ingress JSON object #1
    user: User,                                      # Ingress JSON object #2
    urgency: int = Body(default=1, ge=1, le=5),      # Singular body field
    embed_token: str = Body(..., embed=True)         # Wrapped: {"embed_token": "xyz"}
):
    return {"item": item, "user": user, "urgency": urgency}
```

---

### 3. File Uploads: `bytes` vs. `UploadFile`

> [!WARNING]
> Never use `file: bytes = File(...)` for large uploads. It loads the entire file into server RAM, risking immediate Out-Of-Memory (OOM) crashes under concurrent traffic.

```python
import shutil
from pathlib import Path
from fastapi import File, HTTPException, UploadFile, status

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB limit
ALLOWED_TYPES = {"image/jpeg", "image/png", "application/pdf"}

@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    # 1. Validate MIME type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported media type: {file.content_type}"
        )

    # 2. Spooled temp file streaming (safe for memory)
    destination = Path(f"./storage/{file.filename}")
    destination.parent.mkdir(parents=True, exist_ok=True)

    with destination.open("wb") as buffer:
        # Shutil streams data in chunks from SpooledTemporaryFile
        shutil.copyfileobj(file.file, buffer)

    # 3. Always close file descriptor
    await file.close()

    return {"filename": file.filename, "size_bytes": destination.stat().st_size}
```

| Feature | `file: bytes = File(...)` | `file: UploadFile = File(...)` |
| :--- | :--- | :--- |
| **Storage Mechanism** | Entirely in RAM | Spooled in RAM up to 1MB, then spilled to disk temp file |
| **Memory Consumption** | Severe (File Size × Active Requests) | Extremely Low (~1MB per request buffer) |
| **File Attributes** | Pure bytes only | Exposes `filename`, `content_type`, `headers`, `file` handle |
| **Methods Available** | N/A | Async `read()`, `write()`, `seek()`, `close()` |

---

### 4. Headers (`Header(...)`) & Cookies (`Cookie(...)`)

FastAPI automatically converts HTTP kebab-case headers (`X-Trace-ID`) to Python snake_case (`x_trace_id`):

```python
from typing import Optional
from fastapi import Cookie, Header

@router.get("/trace")
async def trace_request(
    # Header extraction with automatic dash-to-underscore translation
    user_agent: Optional[str] = Header(default=None),
    x_correlation_id: str = Header(..., description="Distributed tracing identifier"),
    session_id: Optional[str] = Cookie(default=None)
):
    return {
        "user_agent": user_agent,
        "correlation_id": x_correlation_id,
        "has_session": session_id is not None
    }
```

---

## 4. Response Models & Serialization Control

### `response_model` & Exclusion Filters

The `response_model` parameter ensures that your API responses conform to a strict schema and never leak sensitive internal fields:

```python
from typing import Optional
from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, EmailStr

router = APIRouter()

class UserDB(BaseModel):
    id: int
    email: EmailStr
    hashed_password: str       # Internal field (must never reach clients)
    stripe_customer_id: str    # Internal billing ID
    nickname: Optional[str] = None

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    nickname: Optional[str] = None

@router.get(
    "/users/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    # Omit fields that were not explicitly set (reduces bandwidth for sparse objects)
    response_model_exclude_unset=True
)
async def get_user(user_id: int):
    # Simulated DB object
    user = UserDB(
        id=user_id,
        email="dev@example.com",
        hashed_password="$argon2id$v=19$m=65536...",
        stripe_customer_id="cus_987654",
        nickname=None
    )
    # FastAPI automatically filters out 'hashed_password' and 'stripe_customer_id'
    # and drops 'nickname' because response_model_exclude_unset=True
    return user
```

---

## 5. Dependency Injection (`Depends`) — The Core Engine

Dependency Injection (DI) is FastAPI's most powerful architectural pattern. It facilitates **composition over inheritance**, modular security, database connection lifecycles, and painless unit testing.

### 1. Function-Based vs. Class-Based Dependencies

```python
# A. Function Dependency
def common_pagination(skip: int = Query(default=0, ge=0), limit: int = Query(default=20, ge=1, le=100)):
    return {"skip": skip, "limit": limit}

# B. Class-Based Dependency (Encapsulates state & validation)
class QueryFilter:
    def __init__(
        self,
        sort_by: str = Query(default="created_at", pattern="^(created_at|id|price)$"),
        ascending: bool = Query(default=False)
    ):
        self.sort_by = sort_by
        self.ascending = ascending

@router.get("/items")
def read_items(
    # Injected function dependency
    pagination: dict = Depends(common_pagination),
    # Injected class dependency (FastAPI instantiates QueryFilter automatically)
    filter_params: QueryFilter = Depends(QueryFilter)
):
    return {"pagination": pagination, "sort": filter_params.sort_by}
```

---

### 2. Yield Dependencies: Resource Setup & Teardown

Yield dependencies operate as **Request Context Managers**. Code before `yield` runs *before* the route; code after `yield` runs *after* the response is generated:

```python
from typing import Generator
from sqlalchemy.orm import Session
from app.core.database import SessionLocal

def get_db() -> Generator[Session, None, None]:
    """
    Guarantees that database connections are returned to the pool
    even if route handlers throw unhandled exceptions.
    """
    db = SessionLocal()
    try:
        yield db
        # Optional: Auto-commit successful transactions
        db.commit()
    except Exception:
        # Rollback on any failure
        db.rollback()
        raise
    finally:
        # Release connection back to connection pool
        db.close()
```

---

### 3. Hierarchical / Nested Sub-Dependencies

Dependencies can depend on other dependencies, forming a **Directed Acyclic Graph (DAG)**:

```python
from fastapi import Depends, Header, HTTPException, status

def get_api_key(x_api_key: str = Header(...)) -> str:
    if x_api_key != "secret-internal-key":
        raise HTTPException(status_code=401, detail="Invalid API Key")
    return x_api_key

def get_tenant_id(
    api_key: str = Depends(get_api_key),          # Sub-dependency 1
    x_tenant_id: str = Header(...)
) -> str:
    return x_tenant_id

@router.get("/tenant/data")
def read_tenant_data(tenant: str = Depends(get_tenant_id)):
    # get_api_key is evaluated first, then get_tenant_id, then this handler
    return {"tenant": tenant}
```

---

### 4. Dependency Memoization (`use_cache=True`)

By default, if multiple parameters or sub-dependencies request the exact same dependency within a single HTTP request, FastAPI evaluates it **only once** and caches the result:

```python
def get_settings():
    # Expensive computation or disk read
    return load_heavy_config()

@router.get("/status")
def status_endpoint(
    cfg1 = Depends(get_settings, use_cache=True),  # Runs computation
    cfg2 = Depends(get_settings, use_cache=True)   # Reuses cached result instantly!
):
    assert cfg1 is cfg2
    return {"status": "ok"}
```

> [!TIP]
> Set `use_cache=False` only when you explicitly need a fresh instance every time (e.g. generating unique request tracking UUIDs or per-operation nonce tokens).

---

### 5. Mocking Dependencies in Unit Tests (`dependency_overrides`)

FastAPI allows test runners to swap out production dependencies (like databases or auth providers) with mocks without changing application source code:

```python
from fastapi.testclient import TestClient
from app.main import app
from app.dependencies.database import get_db

client = TestClient(app)

# Test fixture mock database session
def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

# Apply the override
app.dependency_overrides[get_db] = override_get_db

def test_read_users():
    response = client.get("/api/v1/users/me")
    assert response.status_code == 200

# Clean up override after test run
app.dependency_overrides.clear()
```

---

## 6. Error Handling & Validation Overrides

### 1. `HTTPException` vs. Custom Domain Exceptions

```python
# app/core/exceptions.py
class ResourceNotFoundException(Exception):
    def __init__(self, resource: str, identifier: int):
        self.resource = resource
        self.identifier = identifier
```

### 2. Registering Custom Global Exception Handlers

```python
# app/main.py
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from app.core.exceptions import ResourceNotFoundException

app = FastAPI()

@app.exception_handler(ResourceNotFoundException)
async def resource_not_found_handler(request: Request, exc: ResourceNotFoundException):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "success": False,
            "error_code": "RESOURCE_NOT_FOUND",
            "message": f"{exc.resource} with ID {exc.identifier} does not exist.",
            "path": str(request.url.path)
        }
    )
```

---

### 3. Overriding Pydantic's 422 `RequestValidationError`

Standard Pydantic validation errors can be verbose. Production APIs often normalize them into clean, human-readable payloads:

```python
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for err in exc.errors():
        field = " -> ".join(str(loc) for loc in err["loc"] if loc != "body")
        errors.append({
            "field": field,
            "message": err["msg"],
            "type": err["type"]
        })

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "error_code": "VALIDATION_ERROR",
            "errors": errors
        }
    )
```

---

## 7. Common Anti-Patterns & Interview Traps

| Anti-Pattern | Why It Fails | Correct Solution |
| :--- | :--- | :--- |
| **`file: bytes = File(...)` for large uploads** | Consumes full file size in RAM, crashing under concurrent traffic. | Use `file: UploadFile = File(...)` for buffered streaming to temp disk. |
| **Forgetting `use_cache=False` for unique tokens** | Multiple dependencies generate identical IDs within the same request. | Explicitly pass `Depends(generate_nonce, use_cache=False)`. |
| **Putting DB commit inside route handler instead of dependency** | Incomplete exception safety and repeated boilerplate across routes. | Implement `try ... yield db; db.commit() except: db.rollback()` in `get_db`. |
| **Manual Pydantic dict serialization (`.dict()`)** | Deprecated in Pydantic v2; fails to handle complex custom serializers. | Use `.model_dump()` for Python dictionaries or `.model_dump_json()` for JSON strings. |
