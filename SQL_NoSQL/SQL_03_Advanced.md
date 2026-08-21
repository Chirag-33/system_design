# 🔴 SQL Advanced: Performance, Transactions & System Design

This guide covers the SQL topics that appear in senior engineering and system design interviews — window functions, indexing strategy, ACID transactions, isolation levels, concurrency control, stored procedures, normalization, and JSON storage. These are the concepts that bridge SQL querying skill with production-grade database engineering.

---

## 🛠️ Schema Reference

We continue using the extended e-commerce schema from the intermediate guide.

```
  customers(customer_id PK, first_name, last_name, email, country)
  orders(order_id PK, customer_id FK, product_id FK, order_date, quantity, total_amount)
  products(product_id PK, name, price, stock, category_id FK)
  categories(category_id PK, name, parent_id FK → self)
  employees(emp_id PK, first_name, last_name, department_id FK, salary, manager_id FK → self)
```

---

## 1. Window Functions

A **window function** performs a calculation across a set of rows that are related to the current row — the **window** — without collapsing them into a single output row (unlike `GROUP BY`). Every row keeps its identity in the result.

### Core Syntax

```sql
function_name() OVER (
    PARTITION BY column_to_group_by   -- optional: divides rows into groups
    ORDER BY column_to_sort_by        -- optional: defines row order within the window
    ROWS BETWEEN ... AND ...          -- optional: defines the frame (sliding window)
)
```

---

### Ranking Functions

#### `ROW_NUMBER()`
Assigns a unique sequential integer to each row within a partition. No ties — duplicate values get different numbers.

```sql
-- Rank each customer's orders from most recent to oldest
SELECT
    customer_id,
    order_id,
    order_date,
    ROW_NUMBER() OVER (
        PARTITION BY customer_id
        ORDER BY order_date DESC
    ) AS order_rank
FROM orders;
```

#### `RANK()` vs `DENSE_RANK()`
*   `RANK()`: Ties get the same rank, but the next rank **skips** numbers (1, 2, 2, **4**).
*   `DENSE_RANK()`: Ties get the same rank, and the next rank **does not skip** (1, 2, 2, **3**).

```sql
-- Rank employees by salary within their department
SELECT
    first_name,
    department_id,
    salary,
    RANK()       OVER (PARTITION BY department_id ORDER BY salary DESC) AS rank,
    DENSE_RANK() OVER (PARTITION BY department_id ORDER BY salary DESC) AS dense_rank
FROM employees;
```

| first_name | department_id | salary | rank | dense_rank |
| :--- | :--- | :--- | :--- | :--- |
| Alice | 1 | 120k | 1 | 1 |
| Bob | 1 | 90k | 2 | 2 |
| Carol | 1 | 90k | 2 | 2 |
| Dave | 1 | 80k | **4** | **3** |

---

### `LAG()` and `LEAD()`
Access data from a **previous** (`LAG`) or **next** (`LEAD`) row within the same partition — without a self-join.

```sql
-- Calculate month-over-month revenue change
WITH monthly_revenue AS (
    SELECT
        EXTRACT(YEAR FROM order_date)  AS yr,
        EXTRACT(MONTH FROM order_date) AS mo,
        SUM(total_amount)              AS revenue
    FROM orders
    GROUP BY yr, mo
)
SELECT
    yr, mo, revenue,
    LAG(revenue, 1) OVER (ORDER BY yr, mo)             AS prev_month_revenue,
    revenue - LAG(revenue, 1) OVER (ORDER BY yr, mo)   AS month_over_month_change
FROM monthly_revenue;
```

> [!TIP]
> `LAG(col, n, default)` — the third argument sets the fallback value for rows where there is no previous row (e.g., the very first month). Use `0` or `NULL` depending on your needs.

---

### Aggregate Window Functions
Standard aggregates (`SUM`, `AVG`, `COUNT`, `MIN`, `MAX`) can be used as window functions — they calculate the aggregate across the window without collapsing rows.

```sql
-- Show each order alongside the customer's running total and their % of their own total
SELECT
    customer_id,
    order_id,
    total_amount,
    SUM(total_amount) OVER (PARTITION BY customer_id) AS customer_lifetime_total,
    ROUND(
        100.0 * total_amount / SUM(total_amount) OVER (PARTITION BY customer_id),
        2
    ) AS pct_of_customer_total
FROM orders;
```

---

### Running Totals (Frame Clause)
The `ROWS BETWEEN` clause defines which rows constitute the window frame relative to the current row.

```sql
-- Running total of revenue, ordered by date
SELECT
    order_date,
    total_amount,
    SUM(total_amount) OVER (
        ORDER BY order_date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW  -- all rows up to and including this one
    ) AS running_total
FROM orders;
```

Common frame options:
*   `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` — cumulative (running total)
*   `ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING` — 3-row sliding average (previous, current, next)
*   `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING` — entire partition (same as omitting frame)

---

### Window Function vs GROUP BY

| | `GROUP BY` + Aggregate | Window Function |
| :--- | :--- | :--- |
| **Output rows** | One row per group | Same number of rows as input |
| **Row identity preserved** | ❌ Rows collapsed | ✅ Each row kept |
| **Access other columns** | ❌ Only grouped/aggregated columns | ✅ All original columns available |
| **Use case** | Summary reports | Rankings, running totals, comparisons |

---

## 2. Indexes & Query Optimization

An **index** is a separate data structure (typically a B-Tree) that the database maintains alongside a table to allow it to find rows matching a condition without scanning every row.

**Analogy:** An index is like a book's index. Instead of reading every page to find "Transactions," you jump straight to the page number listed.

---

### How a B-Tree Index Works

```
                   [50]
                  /    \
            [25]          [75]
           /    \        /    \
        [10]   [30]   [60]   [90]
```

*   B-Trees keep data sorted and balanced, so finding a value takes **O(log N)** steps instead of **O(N)** for a full table scan.
*   Perfect for equality (`=`), range (`>`, `<`, `BETWEEN`), and sort (`ORDER BY`) operations.

---

### Types of Indexes

#### Single-Column Index
```sql
-- Speed up queries that filter on email
CREATE INDEX idx_customers_email ON customers(email);

-- Speed up queries that filter on order_date
CREATE INDEX idx_orders_date ON orders(order_date);
```

#### Composite (Multi-Column) Index
A single index that covers multiple columns. **Column order matters critically.**

```sql
-- Optimizes queries filtering by BOTH customer_id AND order_date
CREATE INDEX idx_orders_customer_date ON orders(customer_id, order_date);
```

> [!IMPORTANT]
> **The Leftmost Prefix Rule**: A composite index on `(A, B, C)` can be used for queries filtering on `A`, `(A, B)`, or `(A, B, C)` — but NOT queries filtering only on `B` or `C`. Put the most selective column (most unique values) first, and the most commonly filtered column leftmost.

#### Unique Index
Enforces uniqueness while also creating an index (implicitly created by `UNIQUE` and `PRIMARY KEY` constraints).

```sql
CREATE UNIQUE INDEX idx_customers_email_unique ON customers(email);
```

#### Partial Index (PostgreSQL)
An index that only covers a subset of rows matching a `WHERE` condition. Much smaller and faster for selective queries.

```sql
-- Index only active (non-deleted) products — ignores soft-deleted rows
CREATE INDEX idx_active_products ON products(name) WHERE deleted_at IS NULL;
```

---

### `EXPLAIN` / `EXPLAIN ANALYZE`
The most important query optimization tool. Shows the database's **query execution plan** — how it intends to (or actually did) run your query.

```sql
-- Show the plan (estimated, no actual execution)
EXPLAIN SELECT * FROM orders WHERE customer_id = 42;

-- Execute the query AND show actual timing + row counts (PostgreSQL)
EXPLAIN ANALYZE SELECT * FROM orders WHERE customer_id = 42;
```

**Key nodes to understand in the plan output:**

| Node | Meaning |
| :--- | :--- |
| `Seq Scan` | Full table scan — reads every row. Bad on large tables. Needs an index. |
| `Index Scan` | Uses an index to locate rows, then fetches them from the table. Good. |
| `Index Only Scan` | Uses an index without touching the main table (covering index). Best. |
| `Hash Join` / `Merge Join` | Join strategies. Merge Join is better for sorted, indexed columns. |
| `Nested Loop` | Good for small result sets; can be slow for large ones. |

---

### Index Trade-offs

> [!WARNING]
> Indexes are not free. Every index you create must be **maintained on every INSERT, UPDATE, and DELETE** on that table. Over-indexing is a real problem in write-heavy systems (e.g., high-throughput event logging).

**When to index:**
- Columns frequently used in `WHERE`, `JOIN ON`, `ORDER BY`, or `GROUP BY`
- Foreign key columns (most databases do NOT auto-index FKs)
- Columns with high cardinality (many distinct values — e.g., `email`, `user_id`)

**When NOT to index:**
- Columns with very low cardinality (e.g., `status` with 3 values, `boolean` flags)
- Tables with very few rows (full scan is faster)
- Write-heavy tables where index maintenance cost exceeds read benefit

---

### Covering Index
A query is **"covered"** by an index when all the columns it needs are in the index itself — the database never needs to touch the main table.

```sql
-- Query needs: customer_id (filter), order_date, total_amount (SELECT)
-- A covering index includes ALL three columns:
CREATE INDEX idx_orders_covering ON orders(customer_id, order_date, total_amount);

-- Now this query does an Index Only Scan — zero table I/O
SELECT order_date, total_amount
FROM orders
WHERE customer_id = 42
ORDER BY order_date;
```

---

## 3. Transactions & ACID

A **transaction** is a sequence of one or more SQL operations executed as a **single, all-or-nothing unit**. Either all operations succeed and are committed, or if any fails, all are rolled back — as if nothing happened.

### Transaction Control Language (TCL)

```sql
BEGIN;                          -- start the transaction (PostgreSQL / MySQL)
-- or: BEGIN TRANSACTION;       -- SQL Server / explicit style

UPDATE accounts SET balance = balance - 500 WHERE account_id = 1;  -- debit Alice
UPDATE accounts SET balance = balance + 500 WHERE account_id = 2;  -- credit Bob

COMMIT;     -- make all changes permanent
-- or: ROLLBACK;  -- undo all changes since BEGIN if something went wrong
```

---

### ACID Properties

**ACID** is the set of four guarantees that define a reliable transaction system.

#### ⚛️ Atomicity
*"All or nothing."* A transaction either **fully completes** or **fully fails**. There is no partial state. If the server crashes after debiting Alice but before crediting Bob, the entire transaction is rolled back on restart.

#### 🔒 Consistency
*"Valid state to valid state."* A transaction takes the database from one **consistent state** to another. All constraints, foreign keys, and business rules must be satisfied after the transaction commits. A transaction that would violate a constraint is aborted.

#### 🔐 Isolation
*"Concurrent transactions don't see each other's intermediate states."* Each transaction executes as if it's the only one running. The degree of isolation is configurable via **Isolation Levels** (covered next).

#### 💾 Durability
*"Committed data survives failures."* Once a `COMMIT` is confirmed, the data is written to disk (via the Write-Ahead Log / WAL). A server crash immediately after a commit will not lose that data.

---

### `SAVEPOINT`
A savepoint creates a named marker within a transaction, allowing you to roll back to that specific point without abandoning the entire transaction.

```sql
BEGIN;

INSERT INTO orders (customer_id, total_amount) VALUES (1, 99.99);

SAVEPOINT after_insert;

UPDATE products SET stock = stock - 1 WHERE product_id = 5;

-- Something went wrong with the stock update — roll back to the savepoint only
ROLLBACK TO SAVEPOINT after_insert;

-- The INSERT is still intact; only the UPDATE was undone
COMMIT;
```

---

## 4. Concurrency & Isolation Levels

When multiple transactions run concurrently, they can interfere with each other in predictable ways. SQL defines **4 standard isolation levels** that trade off between data consistency and performance (concurrency).

### The 3 Transactional Anomalies

Before understanding isolation levels, understand what they protect against:

#### 👻 Dirty Read
Transaction A reads **uncommitted** data written by Transaction B. If B then rolls back, A has read data that never officially existed.

```
T1: UPDATE accounts SET balance = 1000 WHERE id = 1;  -- not yet committed
T2: SELECT balance FROM accounts WHERE id = 1;         -- reads 1000 (dirty!)
T1: ROLLBACK;  -- balance is actually still 500
```

#### 🔁 Non-Repeatable Read
Transaction A reads the same row twice and gets **different values** because Transaction B committed an update between the two reads.

```
T1: SELECT balance FROM accounts WHERE id = 1;  -- reads 500
T2: UPDATE accounts SET balance = 800 WHERE id = 1; COMMIT;
T1: SELECT balance FROM accounts WHERE id = 1;  -- reads 800 (changed!)
```

#### 👻 Phantom Read
Transaction A runs the same range query twice and gets **different sets of rows** because Transaction B inserted or deleted rows that match the range between the two queries.

```
T1: SELECT COUNT(*) FROM orders WHERE customer_id = 1;  -- returns 3
T2: INSERT INTO orders (customer_id, ...) VALUES (1, ...); COMMIT;
T1: SELECT COUNT(*) FROM orders WHERE customer_id = 1;  -- returns 4 (phantom!)
```

---

### The 4 Isolation Levels

| Isolation Level | Dirty Read | Non-Repeatable Read | Phantom Read | Performance |
| :--- | :---: | :---: | :---: | :--- |
| `READ UNCOMMITTED` | ❌ Possible | ❌ Possible | ❌ Possible | 🚀 Fastest |
| `READ COMMITTED` | ✅ Prevented | ❌ Possible | ❌ Possible | ⚡ Fast (default in most DBs) |
| `REPEATABLE READ` | ✅ Prevented | ✅ Prevented | ❌ Possible | 🐢 Slower |
| `SERIALIZABLE` | ✅ Prevented | ✅ Prevented | ✅ Prevented | 🐌 Slowest |

```sql
-- Set isolation level for the current transaction (PostgreSQL)
BEGIN;
SET TRANSACTION ISOLATION LEVEL REPEATABLE READ;
-- ... your queries ...
COMMIT;

-- Set default isolation level for the session (MySQL)
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
```

> [!IMPORTANT]
> **PostgreSQL default:** `READ COMMITTED`. **MySQL InnoDB default:** `REPEATABLE READ`. These defaults are carefully chosen — in most web apps, `READ COMMITTED` provides the right balance. Only escalate to `SERIALIZABLE` when absolute correctness is required (e.g., financial ledgers, inventory allocation).

---

### Write Skew (Advanced Anomaly)
A subtle anomaly not covered by the standard three. Two transactions each read overlapping data, make decisions based on what they read, and write to **different** rows — but the combined result violates a business constraint.

```
-- Constraint: at least one doctor must be on-call at all times (currently 2 on-call)
T1: SELECT COUNT(*) FROM doctors WHERE on_call = TRUE;  -- sees 2, decides to set self off-call
T2: SELECT COUNT(*) FROM doctors WHERE on_call = TRUE;  -- sees 2, decides to set self off-call
T1: UPDATE doctors SET on_call = FALSE WHERE id = 1; COMMIT;
T2: UPDATE doctors SET on_call = FALSE WHERE id = 2; COMMIT;
-- Result: 0 doctors on call! Constraint violated.
```

**Fix:** Use `SERIALIZABLE` isolation, or use `SELECT ... FOR UPDATE` to lock the rows being read.

---

### Concurrency Control Models

#### Pessimistic Locking (2PL — Two-Phase Locking)
Assumes conflicts will happen. **Locks rows before reading/writing** and holds them until the transaction commits. Prevents anomalies but reduces throughput.

```sql
-- Lock the selected rows for update — other transactions must wait
BEGIN;
SELECT balance FROM accounts WHERE id = 1 FOR UPDATE;  -- acquires an exclusive lock
UPDATE accounts SET balance = balance - 500 WHERE id = 1;
COMMIT;  -- lock released
```

#### Optimistic Locking (MVCC — Multi-Version Concurrency Control)
Assumes conflicts are rare. Each transaction works with a **snapshot** of the data (a version) and checks for conflicts only at commit time. If a conflict is detected, the transaction is retried. **PostgreSQL and MySQL InnoDB use MVCC.**

*   **Benefit:** Readers never block writers; writers never block readers. Much higher concurrency.
*   **Cost:** Transactions can fail at commit time and require retry logic in application code.

---

## 5. Connection Pooling

**The Problem:** Opening a raw database connection is expensive — it involves TCP handshake, authentication, session setup. A web server handling 1000 requests/second cannot open 1000 new DB connections per second without melting.

**The Solution:** A **connection pool** maintains a fixed pool of pre-established, reusable connections. When a request needs a DB connection, it borrows one from the pool; when done, it returns it.

```
  Application Servers        Connection Pool         Database
  ┌─────────────┐           ┌─────────────┐         ┌────────┐
  │  Request 1  │ ──borrow──►│ Connection 1│──────── ► │        │
  │  Request 2  │ ──borrow──►│ Connection 2│──────── ► │  DB    │
  │  Request 3  │ ──wait────►│    (busy)   │         │        │
  │  Request 4  │ ──borrow──►│ Connection 3│──────── ► │        │
  └─────────────┘           └─────────────┘         └────────┘
```

### Pool Sizing
A common rule of thumb (from the HikariCP docs): `pool_size = (num_cpu_cores * 2) + effective_spindle_count`

For a 4-core app server with an SSD: `(4 * 2) + 1 = 9`. This is often surprising — more connections ≠ more throughput. Too many connections create context-switching overhead and memory pressure on the DB server.

### Popular Connection Poolers

| Tool | Level | Use Case |
| :--- | :--- | :--- |
| **HikariCP** | Application-level (Java) | Embedded in Spring Boot; fastest JVM pooler |
| **pgBouncer** | Middleware (PostgreSQL) | Sits between app and DB; supports session/transaction/statement pooling modes |
| **ProxySQL** | Middleware (MySQL) | Read/write splitting, query routing, caching |
| **RDS Proxy** | Managed (AWS) | Serverless-friendly; manages connections for AWS RDS/Aurora |

> [!NOTE]
> **pgBouncer's transaction pooling mode** is powerful — a connection is released back to the pool the moment a transaction commits, not when the client disconnects. This allows 1000 clients to share just 20 DB connections if they're not all transacting simultaneously.

---

## 6. Stored Procedures, Functions & Triggers

### Stored Procedures
A **stored procedure** is a named block of SQL (and procedural logic) stored in the database and called by name. They encapsulate complex business logic at the database level.

```sql
-- PostgreSQL: stored procedure to transfer funds between accounts
CREATE OR REPLACE PROCEDURE transfer_funds(
    p_from_account INT,
    p_to_account   INT,
    p_amount       DECIMAL
)
LANGUAGE plpgsql
AS $$
BEGIN
    -- Validate sufficient balance
    IF (SELECT balance FROM accounts WHERE id = p_from_account) < p_amount THEN
        RAISE EXCEPTION 'Insufficient balance in account %', p_from_account;
    END IF;

    UPDATE accounts SET balance = balance - p_amount WHERE id = p_from_account;
    UPDATE accounts SET balance = balance + p_amount WHERE id = p_to_account;

    -- Implicit commit happens when the procedure exits successfully
END;
$$;

-- Call the procedure
CALL transfer_funds(1, 2, 500.00);
```

### Stored Functions
Similar to procedures but **must return a value** and can be used inside SQL expressions (in `SELECT`, `WHERE`, etc.). They cannot commit transactions.

```sql
-- Function to calculate a customer's tier based on total spending
CREATE OR REPLACE FUNCTION get_customer_tier(p_customer_id INT)
RETURNS VARCHAR
LANGUAGE plpgsql
AS $$
DECLARE
    v_total_spent DECIMAL;
BEGIN
    SELECT SUM(total_amount) INTO v_total_spent
    FROM orders
    WHERE customer_id = p_customer_id;

    RETURN CASE
        WHEN v_total_spent >= 1000 THEN 'Gold'
        WHEN v_total_spent >= 500  THEN 'Silver'
        ELSE                           'Bronze'
    END;
END;
$$;

-- Use the function in a SELECT
SELECT customer_id, get_customer_tier(customer_id) AS tier FROM customers;
```

| | Stored Procedure | Stored Function |
| :--- | :--- | :--- |
| **Returns value** | ❌ Optional (via OUT params) | ✅ Must return a value |
| **Usable in SELECT** | ❌ No | ✅ Yes |
| **Can commit/rollback** | ✅ Yes | ❌ No |
| **Called with** | `CALL proc()` | `SELECT func()` |

---

### Triggers
A **trigger** is a procedure that **automatically fires** before or after a specific DML event (`INSERT`, `UPDATE`, `DELETE`) on a table.

```sql
-- Automatically set updated_at timestamp whenever a product row is updated
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();  -- NEW refers to the row being inserted/updated
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_products_updated_at
BEFORE UPDATE ON products          -- fires BEFORE each UPDATE on the products table
FOR EACH ROW                       -- fires once per affected row
EXECUTE FUNCTION set_updated_at();
```

**Common trigger use cases:**
- Auto-updating `updated_at` / `modified_at` timestamps
- Maintaining audit logs (insert a record into an `audit_log` table on every change)
- Enforcing complex business rules that `CHECK` constraints can't express
- Automatically updating denormalized summary data

> [!WARNING]
> Triggers add hidden complexity. They execute invisibly from the application's perspective, making bugs very hard to trace. Use them sparingly, document them thoroughly, and prefer application-level logic when possible.

---

## 7. Recursive Queries (Recursive CTEs)

A **recursive CTE** queries hierarchical or graph-structured data (e.g., org charts, folder trees, bill of materials) by repeatedly joining a table to itself until no more results are found.

### Syntax

```sql
WITH RECURSIVE cte_name AS (
    -- 1. BASE CASE: the starting point (anchor member)
    SELECT ...
    FROM table
    WHERE <starting condition>

    UNION ALL

    -- 2. RECURSIVE CASE: join back to the CTE itself to go one level deeper
    SELECT ...
    FROM table
    JOIN cte_name ON table.parent_id = cte_name.id
)
SELECT * FROM cte_name;
```

### Example: Org Chart — All Reports Under a Manager

```sql
-- Find all employees who report (directly or indirectly) to the CEO (emp_id = 1)
WITH RECURSIVE org_chart AS (
    -- BASE CASE: start with the CEO
    SELECT emp_id, first_name, manager_id, 0 AS level
    FROM employees
    WHERE emp_id = 1

    UNION ALL

    -- RECURSIVE CASE: find employees whose manager is already in the CTE
    SELECT e.emp_id, e.first_name, e.manager_id, oc.level + 1
    FROM employees e
    JOIN org_chart oc ON e.manager_id = oc.emp_id
)
SELECT emp_id, first_name, level
FROM org_chart
ORDER BY level, emp_id;
```

```
level 0:  CEO (id=1)
level 1:  VP Engineering (id=2), VP Sales (id=3)
level 2:  Senior Dev (id=4), Senior Dev (id=5), Account Exec (id=6)
...
```

### Example: Category Tree (Self-Referencing Table)

```sql
-- Find all subcategories under 'Electronics' (category_id = 1)
WITH RECURSIVE category_tree AS (
    SELECT category_id, name, parent_id, 0 AS depth
    FROM categories
    WHERE category_id = 1  -- root: Electronics

    UNION ALL

    SELECT c.category_id, c.name, c.parent_id, ct.depth + 1
    FROM categories c
    JOIN category_tree ct ON c.parent_id = ct.category_id
)
SELECT category_id, name, depth FROM category_tree ORDER BY depth, name;
```

> [!WARNING]
> Always add a `depth` or iteration counter and a `WHERE depth < N` guard (or use `MAXRECURSION` in SQL Server) to prevent infinite loops from circular references in your data.

---

## 8. Database Normalization

**Normalization** is the process of organizing a relational database to reduce **data redundancy** and **update anomalies** by decomposing tables into well-structured, related forms.

### The Anomaly Problem (Why Normalization Exists)

Consider a denormalized table:

| order_id | customer_name | customer_email | product_name | product_price |
|---|---|---|---|---|
| 1 | Alice | alice@x.com | Laptop | 999 |
| 2 | Alice | **alice@new.com** | Mouse | 25 |
| 3 | Bob | bob@y.com | Laptop | **1099** |

**Problems:**
- **Update anomaly:** Alice changed her email in row 2 but not row 1 — data is inconsistent.
- **Insertion anomaly:** You can't add a new product without also having an order for it.
- **Deletion anomaly:** Deleting order 3 destroys all knowledge that Bob is a customer.

---

### Normal Forms

#### 1NF — First Normal Form
**Rule:** Each column must contain **atomic (indivisible) values**, and each row must be unique.

```
❌ VIOLATES 1NF:
| order_id | products              |
| 1        | "Laptop, Mouse, Cable"|  -- multiple values in one cell

✅ SATISFIES 1NF:
| order_id | product_id |
| 1        | 101        |
| 1        | 102        |
| 1        | 103        |
```

#### 2NF — Second Normal Form
**Rule:** Must be in 1NF + every non-key column must depend on the **entire** primary key (no partial dependencies). This only applies to tables with composite primary keys.

```
❌ VIOLATES 2NF (composite PK: order_id + product_id):
| order_id | product_id | quantity | product_name |
  product_name depends only on product_id (partial dependency!)

✅ SATISFIES 2NF — split into two tables:
orders_items(order_id PK, product_id PK, quantity)
products(product_id PK, product_name)
```

#### 3NF — Third Normal Form
**Rule:** Must be in 2NF + no **transitive dependencies** (non-key columns must not depend on other non-key columns).

```
❌ VIOLATES 3NF:
| emp_id | department_id | department_name |
  department_name depends on department_id, not emp_id (transitive dependency!)

✅ SATISFIES 3NF — split into two tables:
employees(emp_id PK, department_id FK)
departments(department_id PK, department_name)
```

> [!TIP]
> In practice, **3NF is the target for most production OLTP systems**. Going further (BCNF, 4NF, 5NF) is rarely done outside of academic or highly specific contexts. Interviewers almost always mean "normalize to 3NF" when they ask about normalization.

---

### Normalization vs. Denormalization

| | Normalized (3NF) | Denormalized |
| :--- | :--- | :--- |
| **Redundancy** | ❌ None | ✅ Intentional duplication |
| **Write performance** | ✅ Fast (update one place) | ❌ Slower (update multiple places) |
| **Read performance** | ❌ Slower (many JOINs) | ✅ Faster (data in one place) |
| **Use case** | OLTP (transactional systems) | OLAP (analytics, data warehouses) |

> [!NOTE]
> **Denormalization is a valid performance optimization**, not a mistake. When a normalized query requires 5 JOINs and runs 50ms, it's sometimes correct to store a pre-computed copy of the data in one table to bring that to 5ms — as long as you manage the consistency trade-off.

---

## 9. JSON in SQL

Modern relational databases support storing and querying semi-structured JSON data directly in columns. This gives you the flexibility of a document store with the reliability of a relational database.

### PostgreSQL: `JSON` vs `JSONB`

| | `JSON` | `JSONB` (Binary JSON) |
| :--- | :--- | :--- |
| **Storage** | Raw text (preserves whitespace, key order) | Binary (parsed and optimized) |
| **Query speed** | Slower (must re-parse on every query) | ✅ Much faster |
| **Indexing** | ❌ Cannot create GIN indexes | ✅ Supports GIN indexes |
| **Recommendation** | Rarely used | ✅ **Almost always use `JSONB`** |

---

### Storing JSON

```sql
-- Table with a JSONB column for flexible product metadata
CREATE TABLE products (
    product_id  SERIAL PRIMARY KEY,
    name        VARCHAR(200) NOT NULL,
    price       DECIMAL(10, 2),
    attributes  JSONB  -- flexible, schema-less extra data
);

-- Insert a product with JSON attributes
INSERT INTO products (name, price, attributes)
VALUES (
    'Laptop Pro 15',
    1299.99,
    '{"brand": "TechCorp", "specs": {"ram_gb": 16, "storage_gb": 512}, "colors": ["silver", "black"]}'
);
```

---

### Querying JSON (PostgreSQL)

```sql
-- The '->' operator returns a JSON value (as JSON type)
-- The '->>' operator returns the value as TEXT

-- Get the brand as text
SELECT attributes->>'brand' AS brand FROM products;

-- Navigate nested objects: get RAM
SELECT attributes->'specs'->>'ram_gb' AS ram FROM products;

-- Filter by a JSON field value
SELECT name, price
FROM products
WHERE attributes->>'brand' = 'TechCorp';

-- Filter with a numeric comparison on a nested field
SELECT name
FROM products
WHERE (attributes->'specs'->>'ram_gb')::INT >= 16;

-- Check if a JSON key exists (the '?' operator)
SELECT name FROM products WHERE attributes ? 'colors';

-- Check if JSON contains a specific subset ('@@' or '@>' operator)
SELECT name FROM products WHERE attributes @> '{"brand": "TechCorp"}';
```

---

### Indexing JSONB for Performance

```sql
-- GIN index: accelerates @>, ?, ?|, ?& operators (containment and key-existence checks)
CREATE INDEX idx_products_attrs_gin ON products USING GIN (attributes);

-- Expression index: accelerates queries on a specific, known JSON field
CREATE INDEX idx_products_brand ON products ((attributes->>'brand'));
```

> [!TIP]
> Use a **GIN index** when you query many different JSON fields (flexible queries). Use an **expression index** when you always filter on the same known field — it's smaller and faster for that specific case.

---

### JSON in MySQL

MySQL 5.7+ supports a native `JSON` type with similar operators.

```sql
-- MySQL JSON syntax uses JSON_EXTRACT() or the -> / ->> shorthand
SELECT JSON_EXTRACT(attributes, '$.brand') AS brand FROM products;
SELECT attributes->>'$.brand' AS brand FROM products;  -- shorthand (MySQL 5.7.13+)

-- Filter by JSON value
SELECT name FROM products
WHERE JSON_EXTRACT(attributes, '$.specs.ram_gb') >= 16;
```

---

## 📝 Practice Exercises

### Schema for Practice
`orders(order_id, customer_id, product_id, order_date, total_amount)`, `employees(emp_id, first_name, department_id, salary, manager_id)`

### Exercise 1: Window Function — Top N Per Group
*   **Question:** Find the **top 3 highest-spending orders per customer**. Show the customer, order, amount, and rank.
*   **Answer:**
    ```sql
    WITH ranked_orders AS (
        SELECT
            customer_id,
            order_id,
            total_amount,
            RANK() OVER (PARTITION BY customer_id ORDER BY total_amount DESC) AS spending_rank
        FROM orders
    )
    SELECT customer_id, order_id, total_amount, spending_rank
    FROM ranked_orders
    WHERE spending_rank <= 3;
    ```

### Exercise 2: Running Total
*   **Question:** For each order (sorted by date), show a running total of revenue.
*   **Answer:**
    ```sql
    SELECT
        order_id,
        order_date,
        total_amount,
        SUM(total_amount) OVER (
            ORDER BY order_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS cumulative_revenue
    FROM orders;
    ```

### Exercise 3: LAG for Period-over-Period
*   **Question:** Show each employee's current salary and their previous salary (assume a `salary_history` table with `emp_id`, `effective_date`, `salary`). Calculate the change.
*   **Answer:**
    ```sql
    SELECT
        emp_id,
        effective_date,
        salary,
        LAG(salary) OVER (PARTITION BY emp_id ORDER BY effective_date) AS prev_salary,
        salary - LAG(salary) OVER (PARTITION BY emp_id ORDER BY effective_date) AS salary_change
    FROM salary_history;
    ```

### Exercise 4: Recursive CTE
*   **Question:** Find all employees in the chain of command under manager with `emp_id = 5` (all levels deep).
*   **Answer:**
    ```sql
    WITH RECURSIVE reports AS (
        SELECT emp_id, first_name, manager_id, 0 AS depth
        FROM employees
        WHERE emp_id = 5

        UNION ALL

        SELECT e.emp_id, e.first_name, e.manager_id, r.depth + 1
        FROM employees e
        JOIN reports r ON e.manager_id = r.emp_id
        WHERE r.depth < 10  -- safety guard against infinite loops
    )
    SELECT emp_id, first_name, depth FROM reports ORDER BY depth;
    ```

### Exercise 5: Normalization
*   **Question:** The table `order_facts(order_id, customer_name, customer_email, product_name, product_category, unit_price, quantity)` violates 3NF. Decompose it.
*   **Answer:**
    ```
    customers(customer_id PK, customer_name, customer_email)
    categories(category_id PK, category_name)
    products(product_id PK, product_name, unit_price, category_id FK → categories)
    orders(order_id PK, customer_id FK → customers)
    order_items(order_id FK, product_id FK, quantity)
      PRIMARY KEY (order_id, product_id)
    ```
    *Rationale:* `customer_name`/`email` depended only on `customer_id` (removed); `product_name`/`unit_price`/`category` depended only on `product_id` (removed); `category_name` depended on `category_id`, not `product_id` (transitive dependency removed).

---

## 💡 SQL Interview Tips

1.  **Window function is `GROUP BY` without losing rows.** The single most important thing to say when asked "what is a window function?" It keeps all rows while computing aggregates across related sets.
2.  **`ROW_NUMBER()` for deduplication:** A classic pattern to remove duplicates — use `ROW_NUMBER() OVER (PARTITION BY <dup_key> ORDER BY <preference>)` and then filter `WHERE row_num = 1`.
3.  **Indexes don't help with leading wildcards:** `WHERE name LIKE '%phone'` cannot use a B-Tree index on `name` — it must full-scan. `LIKE 'phone%'` (prefix only) CAN use the index.
4.  **ACID vs BASE:** Be ready to contrast ACID (SQL, strong consistency) with BASE (Basically Available, Soft state, Eventually consistent — NoSQL) in system design discussions.
5.  **`READ COMMITTED` vs `REPEATABLE READ`:** The most interview-relevant comparison. `READ COMMITTED` can produce non-repeatable reads (different values if you query the same row twice). `REPEATABLE READ` prevents this but can still get phantom reads (different row counts on range queries).
6.  **3NF in 10 seconds:** "No partial dependencies, no transitive dependencies." That's it. Be able to identify a violation by reading a table schema and explaining which column depends on which other non-key column.
7.  **`JSONB` over `JSON` in Postgres:** Always. The only reason to use `JSON` is if you need to preserve exact whitespace or key ordering in the stored text — which is almost never a real requirement.
