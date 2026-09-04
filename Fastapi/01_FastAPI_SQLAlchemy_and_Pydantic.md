# ⚡ FastAPI Data Layer: SQLAlchemy 2.0 ORM & Pydantic v2 Schemas

A comprehensive reference and deep dive into building production-grade data pipelines in FastAPI — combining **SQLAlchemy 2.0 Declarative Mapped Models** with **Pydantic v2 Data Transfer Objects (DTOs)**.

---

## 🗺️ Architectural Overview: The FastAPI Data Flow

In a robust FastAPI application, the data layer separates **database persistence** from **API contract validation**:

```
                       ┌─────────────────────────────────────────────────────────┐
                       │                   FASTAPI DATA LIFECYCLE                │
                       └─────────────────────────────────────────────────────────┘

   Client HTTP Request
           │
           ▼
  ┌─────────────────┐       Validates schema, types,
  │  Pydantic Input │ ────► constraints, and custom
  │  DTO (Schema)   │       field/model validators
  └─────────────────┘
           │ (Valid payload)
           ▼
  ┌─────────────────┐       Business logic, transaction
  │ Route Handler / │ ────► control, dependency injection
  │ Service Layer   │       (db: Session = Depends(get_db))
  └─────────────────┘
           │
           ▼
  ┌─────────────────┐       SQLAlchemy 2.0 Mapped Models,
  │ SQLAlchemy 2.0  │ ────► unit-of-work Session, query
  │ ORM Model       │       execution, commit/rollback
  └─────────────────┘
           │
           ▼
  ┌─────────────────┐
  │ SQL Database    │ (PostgreSQL, MySQL, SQLite)
  └─────────────────┘
           │ (Fetched rows / ORM instances)
           ▼
  ┌─────────────────┐       Serialization via ConfigDict(from_attributes=True)
  │ Pydantic Output │ ────► Filters private attributes (passwords, salts)
  │ DTO (Response)  │       Computes dynamic fields (@computed_field)
  └─────────────────┘
           │
           ▼
   Client JSON Response
```

---

## 1. Database Connection & Session Architecture

### Engine & SessionFactory Setup

```python
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, DeclarativeBase

# 1. Database Connection URL
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/dbname")

# 2. Engine: Connection pool & dialect manager
# Note: For SQLite, pass connect_args={"check_same_thread": False}
engine = create_engine(
    DATABASE_URL,
    echo=False,             # Set to True for debugging SQL queries
    pool_size=10,           # Max steady-state connections in pool
    max_overflow=20,        # Burst connections beyond pool_size
    pool_recycle=1800,      # Recycle connections after 30 mins to prevent drops
    pool_pre_ping=True      # Check connection liveness before checkout
)

# 3. Sessionmaker: Factory for database sessions
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# 4. Modern SQLAlchemy 2.0 Declarative Base Class
class Base(DeclarativeBase):
    pass
```

### Dependency Injection Pattern (`get_db`)

FastAPI uses Python generators with `yield` to manage database transaction scopes per request:

```python
from typing import Generator
from fastapi import Depends
from sqlalchemy.orm import Session

def get_db() -> Generator[Session, None, None]:
    """
    Creates a new SQLAlchemy session for each incoming request.
    Ensures connection teardown and cleanup even if exceptions occur.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

> [!TIP]
> The `yield` statement pauses execution while your route handler runs. The code in `finally:` is guaranteed to execute after the response is returned to the client, preventing database connection leaks.

---

## 2. SQLAlchemy 2.0 Declarative Models (`Mapped` & `mapped_column`)

SQLAlchemy 2.0 introduces fully type-hinted column mappings via `Mapped[...]` and `mapped_column(...)`, replacing legacy 1.4 `Column(...)` definitions.

### Supported Data Types & Column Annotations

```python
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

class Item(Base):
    __tablename__ = "items"

    # Primary key (auto-incrementing integer)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # String with maximum length and index for search performance
    title: Mapped[str] = mapped_column(String(150), nullable=False, index=True)

    # Long text without character cap
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # High-precision financial decimal (10 digits total, 2 decimal places)
    price: Mapped[Decimal] = mapped_column(Numeric(precision=10, scale=2), nullable=False)

    # Boolean flag with default value
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Semi-structured document storage
    extra_metadata: Mapped[dict] = mapped_column(JSON, default=dict)

    # Server-generated timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
```

### Common Column Constraints & Flags

| Flag | Type | Description |
| :--- | :--- | :--- |
| `primary_key=True` | `bool` | Marks the column as the primary key of the table |
| `index=True` | `bool` | Creates a B-Tree index on the column for fast lookups |
| `unique=True` | `bool` | Enforces a unique constraint across all rows |
| `nullable=False` | `bool` | Prevents storing `NULL` values (`NOT NULL` in DDL) |
| `default=value` | `Callable / Any` | Client-side (Python) default value upon creation |
| `server_default="..."` | `str / ClauseElement` | Database-level default (`DEFAULT ...` in DDL) |

---

## 3. Relationships & Foreign Keys

### 1. One-to-Many / Many-to-One

A single `User` owns multiple `Product` entries:

```python
from typing import List
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)

    # Parent relationship: one user has many products
    products: Mapped[List["Product"]] = relationship(
        back_populates="owner",
        cascade="all, delete-orphan",
        lazy="selectin"
    )


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Foreign key referencing users.id
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Child relationship: points back to single owner User
    owner: Mapped["User"] = relationship(back_populates="products")
```

---

### 2. One-to-One

A `User` has exactly one `Profile`:

```python
class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    bio: Mapped[Optional[str]] = mapped_column(String(500))
    avatar_url: Mapped[Optional[str]] = mapped_column(String(255))

    # Unique constraint on foreign key enforces strict 1:1 cardinality
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="profile")


# In User model:
# profile: Mapped[Optional["Profile"]] = relationship(back_populates="user", uselist=False)
```

---

### 3. Many-to-Many (Association Table)

Products can have multiple Tags, and Tags belong to multiple Products:

```python
from sqlalchemy import Column, ForeignKey, Table

# Association Table (Pure Junction Table)
product_tags = Table(
    "product_tags",
    Base.metadata,
    Column("product_id", ForeignKey("products.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)

class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)

    # Many-to-many relationship using secondary table
    products: Mapped[List["Product"]] = relationship(
        secondary=product_tags,
        back_populates="tags"
    )

# In Product model:
# tags: Mapped[List["Tag"]] = relationship(secondary=product_tags, back_populates="products")
```

---

## 4. Advanced SQLAlchemy 2.0 ORM Features

### Cascade Delete & Orphan Removal

```python
products: Mapped[List["Product"]] = relationship(
    back_populates="owner",
    # "all": save-update, merge, refresh-expire, expunge, delete
    # "delete-orphan": deletes child when removed from collection (e.g. user.products.remove(p))
    cascade="all, delete-orphan"
)
```

> [!WARNING]
> Python ORM cascades (`cascade="all, delete-orphan"`) operate in memory when loading objects through SQLAlchemy. Database-level cascades (`ForeignKey(..., ondelete="CASCADE")`) run directly in PostgreSQL/MySQL. For production reliability, **always configure both**.

### Loading Strategies: Preventing N+1 Queries

```python
# lazy="selectin" executes a secondary query: SELECT ... WHERE id IN (...)
# Ideal for 1-to-many relationships in async and high-concurrency environments.
products = relationship(back_populates="owner", lazy="selectin")
```

| Strategy | Syntax | When to Use |
| :--- | :--- | :--- |
| **Lazy Loading** (Default) | `lazy="select"` | Fires a query upon first attribute access. Risky in async or after session close (`DetachedInstanceError`). |
| **SelectIN Loading** | `lazy="selectin"` | Loads related collections using `IN (...)`. Fast, reliable, recommended for 1:M relationships. |
| **Joined Loading** | `lazy="joined"` | Performs SQL `LEFT OUTER JOIN`. Best for 1:1 or M:1 relationships. Avoid for large collections. |

### Hybrid Properties (`@hybrid_property`)

Hybrid properties execute both as **Python class attributes** on in-memory instances and as **SQL expressions** inside database queries:

```python
from sqlalchemy.ext.hybrid import hybrid_property

class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    price: Mapped[float] = mapped_column(nullable=False)

    @hybrid_property
    def price_with_tax(self) -> float:
        """Calculates 18% tax in Python memory or SQL query."""
        return self.price * 1.18

# Python usage:
# product.price_with_tax -> 118.0

# SQL query filter:
# session.query(Product).filter(Product.price_with_tax > 100.0).all()
```

### Composite Primary Keys

Used in join tables, order line items, or multi-tenant partition schemas:

```python
class OrderItem(Base):
    __tablename__ = "order_items"

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"),
        primary_key=True
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="RESTRICT"),
        primary_key=True
    )
    quantity: Mapped[int] = mapped_column(default=1, nullable=False)
```

---

## 5. Pydantic v2 Schema Modeling & Validation

Pydantic v2 is rebuilt in Rust (`pydantic-core`), offering 5x–20x faster validation and serialization compared to v1.

### Field Constraints (`Field(...)`)

```python
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field

class ProductCreate(BaseModel):
    name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        title="Product Name",
        description="Public display name of the item",
        examples=["Mechanical Keyboard"]
    )
    price: Decimal = Field(
        ...,
        gt=0,                   # Greater than 0
        max_digits=10,          # Maximum digits
        decimal_places=2,       # Two fractional digits
        examples=[99.99]
    )
    sku: str = Field(
        ...,
        pattern=r"^[A-Z]{3}-\d{4}$", # Regex constraint: ABC-1234
        description="Stock Keeping Unit code"
    )
    in_stock: bool = Field(default=True)
```

### Validation Constraints Summary

| Data Type | Available Constraints |
| :--- | :--- |
| `str` | `min_length`, `max_length`, `pattern` (regex) |
| `int`, `float`, `Decimal` | `gt` (>), `ge` (>=), `lt` (<), `le` (<=) |
| `Decimal` | `max_digits`, `decimal_places` |
| `list`, `set` | `min_length`, `max_length` |

---

### Custom Field Validators (`@field_validator`)

Pydantic v2 replaces `@validator` with `@field_validator`. Validators are `@classmethod` by default:

```python
from pydantic import BaseModel, field_validator

class UserRegister(BaseModel):
    username: str
    email: str

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        if value.strip().lower() in {"admin", "root", "superuser"}:
            raise ValueError("Restricted username cannot be registered")
        if not value.isalnum():
            raise ValueError("Username must be alphanumeric without spaces")
        return value.strip()
```

---

### Whole-Model Cross-Field Validators (`@model_validator`)

Used when one field depends on the value of another field:

```python
from pydantic import BaseModel, model_validator

class PromotionSchema(BaseModel):
    regular_price: float
    sale_price: float

    @model_validator(mode="after")
    def verify_sale_discount(self) -> "PromotionSchema":
        if self.sale_price >= self.regular_price:
            raise ValueError("Sale price must be strictly lower than regular price")
        return self
```

---

### Computed Fields (`@computed_field`)

Exposes calculated or derived fields directly in API JSON responses:

```python
from pydantic import BaseModel, computed_field

class UserResponse(BaseModel):
    first_name: str
    last_name: str
    hourly_rate: float
    hours_worked: float

    @computed_field
    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @computed_field
    @property
    def total_earnings(self) -> float:
        return round(self.hourly_rate * self.hours_worked, 2)
```

JSON Output:
```json
{
  "first_name": "Rahul",
  "last_name": "Sharma",
  "hourly_rate": 50.0,
  "hours_worked": 40.0,
  "full_name": "Rahul Sharma",
  "total_earnings": 2000.0
}
```

---

### Schema Configuration (`model_config = ConfigDict(...)`)

Pydantic v2 uses `ConfigDict` instead of inner `class Config`:

```python
from pydantic import BaseModel, ConfigDict, Field

class ItemDTO(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,       # Essential: Reads SQLAlchemy ORM instances
        str_strip_whitespace=True,  # Automatically trims leading/trailing spaces
        extra="forbid",             # Rejects unexpected extra payload fields (HTTP 422)
        validate_assignment=True,   # Validates types when mutating model attributes
        frozen=False,               # If True, makes instances immutable/hashable
        populate_by_name=True       # Allows initializing by field name OR alias
    )

    item_id: int = Field(alias="id")
    name: str
```

---

## 6. Real-World Integration: ORM Models & Pydantic DTOs

### The DTO Pattern in FastAPI Routes

```python
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict

router = APIRouter(prefix="/products", tags=["Products"])

# 1. Ingress Request Schema (What the client sends)
class ProductCreate(BaseModel):
    title: str
    price: float

# 2. Egress Response Schema (What the API returns)
class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    price: float
    owner_id: int

# 3. Route Handlers
@router.post("/", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    # Convert Pydantic model to SQLAlchemy ORM model
    new_product = Product(**payload.model_dump(), owner_id=1)
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return new_product  # FastAPI + Pydantic serializes via from_attributes=True

@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
```

---

## 7. Common Pitfalls & Production Traps

| Trap | Root Cause | Solution |
| :--- | :--- | :--- |
| **`DetachedInstanceError`** | Accessing lazy-loaded relationships after `db.close()` runs. | Use `lazy="selectin"` or eagerly load using `.options(selectinload(User.products))`. |
| **Uncommitted Changes** | Modifying an ORM object but forgetting `db.commit()`. | Always commit transactions before the session terminates or use an explicit unit-of-work context manager. |
| **Leaking Password Hashes** | Returning raw ORM model in `response_model` without excluding secret fields. | Create a dedicated `UserResponse` DTO that strictly omits `hashed_password` and salts. |
| **Unchecked Foreign Key Deletions** | Deleting a parent row causing foreign key constraint violations. | Define `ondelete="CASCADE"` at DB level and `cascade="all, delete-orphan"` at ORM level. |
