# ⚡ FastAPI & Modern Python Web Stack

A structured, production-grade study guide covering **FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Asyncio Concurrency, OAuth2/JWT Security, and Production Deployment**.

---

## 📁 Guide Index

| File | Topic | Core Concepts Covered | Status |
| :--- | :--- | :--- | :--- |
| [01_FastAPI_SQLAlchemy_and_Pydantic.md](./01_FastAPI_SQLAlchemy_and_Pydantic.md) | **SQLAlchemy 2.0 & Pydantic v2** | `Mapped` & `mapped_column`, Session lifecycle (`get_db`), 1:1 / 1:M / M:M relationships, `cascade="all, delete-orphan"`, `lazy="selectin"`, `@hybrid_property`, Composite PKs, Pydantic `Field`, `@field_validator`, `@model_validator`, `@computed_field`, `ConfigDict(from_attributes=True)` | ✅ Done |
| [02_Alembic_Database_Migrations.md](./02_Alembic_Database_Migrations.md) | **Alembic Database Migrations** | Mental model (Git for schemas), `env.py` & `alembic.ini`, Autogenerate workflow, `upgrade head` & `downgrade -1`, `op` operations matrix, `batch_alter_table` for SQLite, merge heads, autogenerate limitations & zero-downtime migrations | ✅ Done |
| [03_FastAPI_Core_Routing_and_Dependency_Injection.md](./03_FastAPI_Core_Routing_and_Dependency_Injection.md) | **Core Routing & Dependency Injection** | `FastAPI()`, modular `APIRouter`, parameter binding (`Path`, `Query`, `Body`, `Header`, `Cookie`, `Form`, `UploadFile`), `response_model` exclusion filters, Function vs Class dependencies, `yield` dependencies (DB session cleanup), nested sub-dependency DAGs, memoization (`use_cache=True`), mock overrides in tests (`dependency_overrides`), custom exception handlers, 422 `RequestValidationError` normalization | ✅ Done |
| [04_FastAPI_Async_Architecture_Security_and_Production.md](./04_FastAPI_Async_Architecture_Security_and_Production.md) | **Async Architecture, Security & Production** | Concurrency mechanics: `async def` (event loop) vs `def` (`anyio.to_thread` pool), the fatal blocking I/O trap, Async SQLAlchemy 2.0 with `asyncpg` (`AsyncSession`, `select()`, `selectinload`), OAuth2 with Password & JWT (`OAuth2PasswordBearer`, bcrypt/argon2 hashing, claims, expiration), RBAC permission dependencies, modern `@asynccontextmanager lifespan(app)`, CORS & Request-ID middleware, `BackgroundTasks` vs Celery/RQ, WebSockets broadcast `ConnectionManager`, `httpx.AsyncClient` testing, Gunicorn + UvicornWorker multi-stage Dockerfile | ✅ Done |

---

## 🗺️ Roadmap & Learning Progress

| Module / Topic | Core Concepts | Level | Status |
| :--- | :--- | :--- | :--- |
| **SQLAlchemy 2.0 Mapped Models** | `Mapped[...]`, `mapped_column()`, constraints, composite keys | 🟡 Intermediate | ✅ Done |
| **ORM Relationships & Cascades** | 1:M, 1:1, M:M, `selectin` eager loading, orphan removal | 🟡 Intermediate | ✅ Done |
| **Pydantic v2 Schemas & Validation** | `BaseModel`, `Field`, `@field_validator`, `@model_validator` | 🟡 Intermediate | ✅ Done |
| **ORM ↔ DTO Serialization** | `ConfigDict(from_attributes=True)`, `@computed_field`, DTO layer | 🟡 Intermediate | ✅ Done |
| **Alembic Database Migrations** | Revision DAG, autogenerate diffs, merge heads, batch operations | 🟡 Intermediate | ✅ Done |
| **FastAPI Core & Modular Routing** | `FastAPI()`, `APIRouter`, Path/Query/Body/Header/Form/UploadFile | 🟢 Beginner | ✅ Done |
| **Dependency Injection (`Depends`)** | Function/Class deps, `yield` context cleanup, caching, test mocks | 🔴 Advanced | ✅ Done |
| **Custom Exception Handlers** | `HTTPException`, custom domain exceptions, 422 error normalization | 🟡 Intermediate | ✅ Done |
| **Concurrency & Async Event Loop** | `async def` vs `def` (thread pool), event loop blocking traps | 🔴 Advanced | ✅ Done |
| **Async SQLAlchemy 2.0 (`asyncpg`)** | `AsyncSession`, `create_async_engine`, async scalars & execution | 🔴 Advanced | ✅ Done |
| **Security, OAuth2 & JWT** | `OAuth2PasswordBearer`, password hashing, JWT tokens, RBAC dependencies | 🔴 Advanced | ✅ Done |
| **Lifespan Context & Background Tasks** | Modern `@asynccontextmanager lifespan(app)`, `BackgroundTasks` | 🟡 Intermediate | ✅ Done |
| **Middleware & Cross-Cutting Concerns** | CORSMiddleware, Request-ID tracing, performance latency analysis | 🟡 Intermediate | ✅ Done |
| **WebSockets & Real-Time Streaming** | `@app.websocket`, connection manager broadcast, `StreamingResponse` | 🔴 Advanced | ✅ Done |
| **Testing with Pytest & AsyncClient** | `TestClient`, `httpx.AsyncClient`, DB fixtures, dependency overrides | 🟡 Intermediate | ✅ Done |
| **Production Deployment & Docker** | Multi-stage Dockerfile, Gunicorn master + UvicornWorker process model | 🔴 Advanced | ✅ Done |

---

## 🏗️ Architecture Stack Diagram

```
                              ┌─────────────────────────────────────────┐
                              │             CLIENT / BROWSER            │
                              └─────────────────────────────────────────┘
                                                   │
                                                   ▼ HTTPS
                              ┌─────────────────────────────────────────┐
                              │            NGINX REVERSE PROXY          │
                              └─────────────────────────────────────────┘
                                                   │
                                                   ▼ UNIX Socket / HTTP
                              ┌─────────────────────────────────────────┐
                              │     GUNICORN (Process Master Supervisor) │
                              │   ┌──────────────────────────────────┐  │
                              │   │ Uvicorn Worker 1 (Asyncio Loop)  │  │
                              │   ├──────────────────────────────────┤  │
                              │   │ Uvicorn Worker 2 (Asyncio Loop)  │  │
                              │   └──────────────────────────────────┘  │
                              └─────────────────────────────────────────┘
                                                   │
                                                   ▼ ASGI Protocol
                              ┌─────────────────────────────────────────┐
                              │              FASTAPI CORE               │
                              │ ┌─────────────────────────────────────┐ │
                              │ │ Middleware: CORS, Auth, Request-ID  │ │
                              │ ├─────────────────────────────────────┤ │
                              │ │ APIRouter: Path/Query/Body Handlers │ │
                              │ ├─────────────────────────────────────┤ │
                              │ │ Dependency Injection (get_db, auth) │ │
                              │ └─────────────────────────────────────┘ │
                              └─────────────────────────────────────────┘
                                        │                     ▲
                                        ▼                     │
               ┌───────────────────────────────────┐ ┌──────────────────────────────────┐
               │    PYDANTIC v2 VALIDATION LAYER   │ │   PYDANTIC v2 SERIALIZATION LAYER│
               │ (Ingress DTOs, Field Constraints) │ │ (Egress DTOs, from_attributes)   │
               └───────────────────────────────────┘ └──────────────────────────────────┘
                                        │                     ▲
                                        ▼                     │
               ┌────────────────────────────────────────────────────────┐
               │              SQLALCHEMY 2.0 ORM LAYER                  │
               │    (Mapped Models, SessionLocal, AsyncSession)         │
               └────────────────────────────────────────────────────────┘
                                        │
                                        ▼
               ┌────────────────────────────────────────────────────────┐
               │                   POSTGRESQL DATABASE                  │
               │            (Tracked via Alembic Revisions)             │
               └────────────────────────────────────────────────────────┘
```
