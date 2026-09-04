# 🗄️ Alembic Database Migrations: Architecture & Complete Workflow

A production-ready cheatsheet and deep dive into **Alembic**, the lightweight database migration tool for **SQLAlchemy** and **FastAPI**.

---

## 🗺️ Mental Model: "Git for Your Database Schema"

Alembic brings version control to relational database schemas, tracking modifications over time through reproducible Python migration scripts.

```
  SQLAlchemy Models               Alembic Version Scripts               Database Catalog
 (Declarative Source)                (Migration Diffs)                   (Actual Schema)
 ┌───────────────────┐             ┌───────────────────┐             ┌───────────────────┐
 │ class User(Base): │             │   versions/       │             │   PostgreSQL /    │
 │   name = ...      │ ──────────► │   f63bc2_add_     │ ──────────► │   MySQL / SQLite  │
 │   email = ...     │ autogenerate│   email.py        │   upgrade   │                   │
 └───────────────────┘             └───────────────────┘             └───────────────────┘
           ▲                                 │                                 │
           │                                 │                                 │
           └─────────────────────────────────┴─────────────────────────────────┘
                             downgrade() rolls back schema
```

| Git Concept | Alembic Equivalent | Meaning |
| :--- | :--- | :--- |
| **Commit ID** | `revision = 'f63bc2a9ae6b'` | Unique alphanumeric hash identifying the migration step |
| **Parent Commit** | `down_revision = 'd95cc7e18b'` | Links this migration to the previous schema state |
| **Git Log / History**| `alembic history` | Shows the chronological directed acyclic graph (DAG) of revisions |
| **HEAD** | `head` | The most recent migration in the repository |
| **Working Tree** | `alembic current` | The current schema revision recorded in the `alembic_version` table |
| **Merge Commit** | `alembic merge` | Resolves multiple concurrent migration heads into a single head |

---

## 1. Setup & Project Initialization

### Installation

```bash
pip install alembic
```

### Initialize Migration Environment

Run inside your project root:

```bash
alembic init alembic
```

This generates the following directory structure:

```
my_fastapi_project/
├── alembic/
│   ├── env.py              # Configuration script executed whenever alembic runs
│   ├── README              # Documentation note
│   ├── script.py.mako      # Template used to generate new migration files
│   └── versions/           # Directory where generated migration scripts live
├── alembic.ini             # Main Alembic CLI configuration file
└── app/
    ├── database.py
    └── models.py
```

---

## 2. Configuration: Wiring SQLAlchemy Models

### Step 1: Set Connection String in `alembic.ini` or dynamically in `env.py`

In `alembic.ini`:
```ini
# Static URL (optional, can be overridden by env var)
sqlalchemy.url = postgresql+psycopg2://postgres:password@localhost:5432/production_db
```

### Step 2: Configure `alembic/env.py` for Autogenerate

To enable `--autogenerate`, Alembic needs access to your application's `Base.metadata`:

```python
# In alembic/env.py
import os
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

# 1. Interpret the config file for Python logging
config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 2. Dynamically load DATABASE_URL from environment variable (Docker/Production)
db_url = os.getenv("DATABASE_URL")
if db_url:
    # Ensure sync driver if using asyncpg in FastAPI
    if db_url.startswith("postgresql+asyncpg://"):
        db_url = db_url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
    config.set_main_option("sqlalchemy.url", db_url)

# 3. Import your SQLAlchemy Declarative Base metadata
from app.database import Base
import app.models  # Crucial: Import all models so they register on Base.metadata

target_metadata = Base.metadata
```

> [!IMPORTANT]
> If you do not import your model modules into `env.py`, `Base.metadata` will be empty and Alembic will mistakenly detect that all tables should be dropped!

---

## 3. Daily Developer Workflow

```
   1. Pull & Upgrade             2. Edit Models            3. Generate Migration
  ┌───────────────────┐        ┌───────────────────┐        ┌──────────────────────┐
  │  alembic upgrade  │ ─────► │   Update Python   │ ─────► │  alembic revision    │
  │       head        │        │   Models in code  │        │   --autogenerate -m  │
  └───────────────────┘        └───────────────────┘        └──────────────────────┘
                                                                       │
                                                                       ▼
   5. Rollback (if test fails)   4. Apply & Test DB        3b. Inspect & Edit Script
  ┌───────────────────┐        ┌───────────────────┐        ┌──────────────────────┐
  │ alembic downgrade │ ◄───── │  alembic upgrade  │ ◄───── │  Review generated    │
  │        -1         │        │       head        │        │  upgrade/downgrade   │
  └───────────────────┘        └───────────────────┘        └──────────────────────┘
```

### Commands in Sequence

```bash
# 1. Always sync local DB to the latest head before creating new migrations
alembic current
alembic upgrade head

# 2. Autogenerate a new migration script based on model diffs
alembic revision --autogenerate -m "add phone_number to users"

# 3. Manually inspect the generated file in alembic/versions/!
# (Check upgrade() and downgrade() functions)

# 4. Apply the migration to your database
alembic upgrade head

# 5. Rollback the last migration (if needed during testing)
alembic downgrade -1
```

---

## 4. Anatomy of a Migration File

Located in `alembic/versions/<revision_hash>_<message>.py`:

```python
"""add phone_number to users

Revision ID: f63bc2a9ae6b
Revises: d95cc7e18b77
Create Date: 2026-09-04 10:30:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# Revision identifiers
revision: str = 'f63bc2a9ae6b'
down_revision: Union[str, None] = 'd95cc7e18b77'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Forward changes applied on 'alembic upgrade head'"""
    op.add_column(
        'users',
        sa.Column('phone_number', sa.String(length=20), nullable=True)
    )
    op.create_index(
        op.f('ix_users_phone_number'),
        'users',
        ['phone_number'],
        unique=True
    )


def downgrade() -> None:
    """Reverse changes applied on 'alembic downgrade -1'"""
    op.drop_index(op.f('ix_users_phone_number'), table_name='users')
    op.drop_column('users', 'phone_number')
```

### Key Elements:
- `revision`: Globally unique ID for this migration step.
- `down_revision`: ID of the previous migration this step depends on.
- `upgrade()`: Executes DDL changes to advance the database schema.
- `downgrade()`: Exact inverse operations to restore previous schema state.
- `op`: Alembic operations gateway (`op.create_table`, `op.add_column`, etc.).
- `sa`: SQLAlchemy type definitions (`sa.String`, `sa.Integer`, etc.).

---

## 5. Operations Reference Matrix

| Goal | Alembic `op` Method | Code Example |
| :--- | :--- | :--- |
| **Add Column** | `op.add_column` | `op.add_column('users', sa.Column('bio', sa.Text(), nullable=True))` |
| **Drop Column** | `op.drop_column` | `op.drop_column('users', 'bio')` |
| **Create Table** | `op.create_table` | `op.create_table('roles', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('name', sa.String(50)))` |
| **Drop Table** | `op.drop_table` | `op.drop_table('roles')` |
| **Alter Column Type / Nullability** | `op.alter_column` | `op.alter_column('users', 'username', existing_type=sa.String(50), type_=sa.String(100), nullable=False)` |
| **Create Index** | `op.create_index` | `op.create_index('ix_users_email', 'users', ['email'], unique=True)` |
| **Drop Index** | `op.drop_index` | `op.drop_index('ix_users_email', table_name='users')` |
| **Create Foreign Key** | `op.create_foreign_key` | `op.create_foreign_key('fk_user_orders', 'orders', 'users', ['user_id'], ['id'], ondelete='CASCADE')` |
| **Raw SQL Execution** | `op.execute` | `op.execute("UPDATE users SET is_active = true WHERE is_active IS NULL")` |

---

### Batch Mode for SQLite / Alter Restrictions

SQLite has limited `ALTER TABLE` support. Alembic provides **Batch Operations** that recreate the table behind the scenes:

```python
with op.batch_alter_table('users', schema=None) as batch_op:
    batch_op.add_column(sa.Column('age', sa.Integer(), nullable=True))
    batch_op.alter_column('username', nullable=False)
    batch_op.drop_column('legacy_field')
```

---

## 6. Team Collaboration & Branch Merging

When two developers generate migrations on separate git branches, their migration files both share the same `down_revision`, creating two divergent heads:

```
             ┌───► Revision A (Developer 1: Add Address) ───► Head 1
             │
Common Base ─┤
             │
             └───► Revision B (Developer 2: Add Orders)  ───► Head 2
```

### Detecting & Resolving Multiple Heads

```bash
# 1. Checking heads
alembic heads
# Output:
# f63bc2a9ae6b (head)
# d95cc7e18b77 (head)

# 2. Merge divergent heads into a single revision script
alembic merge -m "merge dev1 and dev2 heads" f63bc2a9ae6b d95cc7e18b77

# Result: Creates a new merge migration file with:
# depends_on = ('f63bc2a9ae6b', 'd95cc7e18b77')

# 3. Apply merged migrations
alembic upgrade head
```

---

## 7. What Autogenerate Detects (and What It Misses)

> [!WARNING]
> Autogenerate is a powerful diff tool, but it is **not omniscient**. Always inspect generated migration files before applying them.

| Detected Automatically ✅ | Missed / Needs Manual Editing ⚠️ |
| :--- | :--- |
| Table creation and deletion | **Column renames** (detected as DROP old + ADD new → Data Loss!) |
| Column additions and removals | **Table renames** (detected as DROP old + CREATE new) |
| Column nullability changes | Custom CHECK constraints |
| Basic foreign keys and indexes | PostgreSQL ENUM value modifications |
| Unique constraints | Server-side triggers and stored procedures |

### Safe Column Rename Pattern

Instead of dropping and adding:

```python
# In generated migration file:
def upgrade():
    # WRONG (autogenerated):
    # op.drop_column('users', 'full_name')
    # op.add_column('users', sa.Column('name', sa.String()))

    # CORRECT (manual edit):
    op.alter_column('users', 'full_name', new_column_name='name')
```

---

## 8. Command Quick Reference

```bash
alembic init <dir>                 # Initialize new migration environment
alembic current                    # Show current database revision
alembic history --verbose          # List full migration history DAG
alembic heads                      # Show all current leaf migration heads
alembic revision -m "message"      # Create empty migration template
alembic revision --autogenerate -m # Autogenerate migration from model diffs
alembic upgrade head               # Apply all pending migrations to latest
alembic upgrade +1                 # Apply exactly one forward migration
alembic downgrade -1               # Rollback last migration
alembic downgrade base             # Rollback ALL migrations to initial empty state
alembic merge -m "msg" <h1> <h2>   # Merge multiple divergent heads
```

---

## 9. Common Production Mistakes

1. **Editing Committed Migrations**: Once a migration runs on staging/production, **never edit that file**. Always create a new forward migration.
2. **Adding `NOT NULL` Column Without Default**: If a table already has rows, adding a `nullable=False` column without a `server_default` will fail immediately.
   - *Fix*: Add as `nullable=True`, backfill data, then alter to `nullable=False`.
3. **Running Async Drivers in Alembic**: Alembic is fundamentally synchronous. Ensure `env.py` points to a synchronous driver (e.g. `psycopg2` or `asyncpg` wrapped with sync engine).
4. **Vague Revision Messages**: Avoid `-m "update"`. Use descriptive names like `-m "add stripe_customer_id to billing_accounts"`.
