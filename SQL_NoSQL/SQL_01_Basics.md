# 🟢 SQL Basics: Querying, Filtering, & Data Modification

Relational databases structure data in tables (relations) with strict schemas, where each row represents a unique record (tuple) and columns represent attributes. This guide covers the foundations of SQL querying, filtering, grouping, joining, and data modification.

---

## 🛠️ The Sample Schema
To run queries, we will use a standard e-commerce database schema containing three tables: `customers`, `orders`, and `products`.

```
  ┌────────────────────────┐         ┌────────────────────────┐
  │      customers         │         │        orders          │
  ├────────────────────────┤         ├────────────────────────┤
  │ customer_id (PK: INT)  │ ◄───┐   │ order_id (PK: INT)     │
  │ first_name (VARCHAR)   │     │   │ customer_id (FK: INT)  │
  │ last_name (VARCHAR)    │     └───│ order_date (DATE)      │
  │ email (VARCHAR)        │         │ total_amount (DECIMAL) │
  │ country (VARCHAR)      │         └────────────────────────┘
  └────────────────────────┘
```

---

## 1. Basic Querying (`SELECT`, `FROM`, `DISTINCT`)
A query retrieves data from one or more tables.

### `SELECT` & `FROM`
*   `SELECT` specifies the columns you want to retrieve.
*   `FROM` specifies the table that contains those columns.

```sql
-- Fetch first name, last name, and email of all customers
SELECT first_name, last_name, email 
FROM customers;

-- Fetch all columns from the customers table
SELECT * 
FROM customers;
```
> [!WARNING]
> In production systems, avoid using `SELECT *`. Retrieving unnecessary columns increases disk I/O, network bandwidth, and memory usage. Always specify columns explicitly.

### `DISTINCT`
Removes duplicate rows from the query output, returning only unique values.

```sql
-- Get a unique list of countries where our customers live
SELECT DISTINCT country 
FROM customers;
```

---

## 2. Filtering Data (`WHERE` & Operators)
The `WHERE` clause filters rows based on specific conditions. Only rows that evaluate to `TRUE` are returned.

### Comparison Operators
*   `=` (Equal to), `!=` or `<>` (Not equal to)
*   `<` (Less than), `>` (Greater than), `<=`, `>=`

```sql
-- Find orders where the total amount is greater than $150
SELECT order_id, total_amount 
FROM orders
WHERE total_amount > 150.00;
```

### Logical Operators (`AND`, `OR`, `NOT`)
Combine multiple conditions.

```sql
-- Find customers who live in the USA AND have the first name 'John'
SELECT customer_id, first_name, last_name 
FROM customers
WHERE country = 'USA' AND first_name = 'John';

-- Find customers who live in Canada OR the UK
SELECT customer_id, country 
FROM customers
WHERE country = 'Canada' OR country = 'UK';
```

### Range & Set Filters (`BETWEEN`, `IN`)
*   `BETWEEN` filters values within an inclusive range.
*   `IN` filters values matching any value in a specified list.

```sql
-- Find orders placed between January 1, 2026, and June 30, 2026
SELECT order_id, order_date 
FROM orders
WHERE order_date BETWEEN '2026-01-01' AND '2026-06-30';

-- Find customers living in either Germany, France, or Spain
SELECT customer_id, country 
FROM customers
WHERE country IN ('Germany', 'France', 'Spain');
```

---

## 3. Pattern Matching (`LIKE` & Wildcards)
Use `LIKE` to search for specific text patterns using wildcards:
*   `%`: Represents zero, one, or multiple characters.
*   `_`: Represents exactly one single character.

```sql
-- Find customers whose email ends with '@gmail.com'
SELECT first_name, email 
FROM customers
WHERE email LIKE '%@gmail.com';

-- Find customers whose first name is 4 letters long, starting with 'J' (e.g., John, Jack)
SELECT first_name 
FROM customers
WHERE first_name LIKE 'J___';
```
> [!NOTE]
> `LIKE` is case-insensitive in MySQL but case-sensitive in PostgreSQL (which uses `ILIKE` for case-insensitive matches).

---

## 4. Sorting & Limiting (`ORDER BY`, `LIMIT`)

### `ORDER BY`
Sorts query results in ascending (`ASC`, default) or descending (`DESC`) order based on one or more columns.

```sql
-- Sort customers by country alphabetically, then by last name descending
SELECT country, last_name, first_name 
FROM customers
ORDER BY country ASC, last_name DESC;
```

### `LIMIT` / `TOP`
Restricts the maximum number of rows returned. (Use `LIMIT` in PostgreSQL/MySQL, `TOP` in SQL Server).

```sql
-- Fetch the 5 most expensive orders (highest total amount)
SELECT order_id, total_amount 
FROM orders
ORDER BY total_amount DESC
LIMIT 5;
```

---

## 5. Basic Aggregations (`COUNT`, `SUM`, `AVG`, `MIN`, `MAX`)
Aggregation functions perform mathematical operations on a set of values to return a single summary value.

| Function | Description |
| :--- | :--- |
| `COUNT()` | Returns the number of non-NULL rows matching criteria. |
| `SUM()` | Returns the total sum of a numeric column. |
| `AVG()` | Returns the average value of a numeric column. |
| `MIN()` | Returns the minimum value in a column. |
| `MAX()` | Returns the maximum value in a column. |

```sql
-- Get summary statistics from the orders table
SELECT 
    COUNT(order_id) AS total_orders,
    SUM(total_amount) AS total_revenue,
    AVG(total_amount) AS average_order_value,
    MIN(total_amount) AS cheapest_order,
    MAX(total_amount) AS most_expensive_order
FROM orders;
```

---

## 6. Group Filtering (`GROUP BY` & `HAVING`)
*   `GROUP BY` groups rows that have the same values in specified columns into summary rows (e.g., counting orders per customer).
*   `HAVING` is a filter applied to *aggregated groups*, whereas `WHERE` is applied to *individual rows* before aggregation.

```sql
-- Find customers who have spent more than $500 in total across all their orders
SELECT customer_id, SUM(total_amount) AS total_spent
FROM orders
GROUP BY customer_id
HAVING SUM(total_spent) > 500.00;
```

### ⚠️ Crucial SQL Concept: Query Execution Order
The order in which SQL is written is **not** the order in which the database executes it.

```
WRITTEN ORDER:                    EXECUTION ORDER:
1. SELECT                         1. FROM (and JOINs)
2. FROM & JOIN                    2. WHERE (filters raw rows)
3. WHERE                          3. GROUP BY (groups rows)
4. GROUP BY                       4. HAVING (filters groups)
5. HAVING                         5. SELECT (evaluates column values & aliases)
6. ORDER BY                       6. DISTINCT (removes duplicate rows)
7. LIMIT                          7. ORDER BY (sorts the final set)
                                  8. LIMIT (limits rows returned)
```
> [!IMPORTANT]
> Because `WHERE` runs *before* `GROUP BY` and `SELECT`, you cannot use aggregate functions (like `SUM()`) or column aliases (created in `SELECT`) inside a `WHERE` clause.

---

## 7. Basic Joins (`INNER JOIN`, `LEFT JOIN`)
Joins combine columns from two or more tables based on a related column (usually Primary Key and Foreign Key relations).

```
         INNER JOIN                         LEFT JOIN
    (Only matching rows)             (All left, matching right)
       ┌───┐   ┌───┐                    ┌───┬───┐   ┌───┐
       │   │ █ │   │                    │   │ █ │ █ │   │
       │ A │ █ │ B │                    │ A │ █ │ █ │ B │
       │   │ █ │   │                    │   │ █ │ █ │   │
       └───┘   └───┘                    └───┴───┘   └───┘
```

### `INNER JOIN`
Returns rows only when there is a match in both tables.

```sql
-- Fetch order details along with customer contact information
SELECT orders.order_id, orders.total_amount, customers.first_name, customers.email
FROM orders
INNER JOIN customers 
ON orders.customer_id = customers.customer_id;
```

### `LEFT (OUTER) JOIN`
Returns all rows from the left table (`customers`), and matched rows from the right table (`orders`). If there is no match, the right side returns `NULL`.

```sql
-- Fetch all customers, showing their orders. Customers with no orders will show NULL.
SELECT customers.customer_id, customers.first_name, orders.order_id, orders.total_amount
FROM customers
LEFT JOIN orders 
ON customers.customer_id = orders.customer_id;
```

> [!WARNING]
> ### ⚠️ Interview Trap: The Accidental INNER JOIN (LEFT JOIN + WHERE)
> One of the most important concepts to understand about `LEFT JOIN`: **Adding a `WHERE` filter on the right table turns a `LEFT JOIN` into an `INNER JOIN`!**
> 
> ```sql
> -- ❌ UNINTENDED: Converts LEFT JOIN into an INNER JOIN!
> SELECT customers.customer_id, customers.first_name, orders.order_id
> FROM customers
> LEFT JOIN orders ON customers.customer_id = orders.customer_id
> WHERE orders.total_amount > 100;
> ```
> 
> **Why this happens:** The `WHERE` clause does not literally change the join type in the query planner. However, because `WHERE` executes **after** the join, evaluating `WHERE orders.total_amount > 100` eliminates all rows where `orders.total_amount` is `NULL` (customers without orders). This drops the unmatched left rows that `LEFT JOIN` preserved, making the result identical to an `INNER JOIN`.
> 
> **The Fix:** Place the condition in the `ON` clause instead of `WHERE`:
> ```sql
> -- ✅ CORRECT: Preserves all customers while filtering only matched orders
> SELECT customers.customer_id, customers.first_name, orders.order_id
> FROM customers
> LEFT JOIN orders ON customers.customer_id = orders.customer_id AND orders.total_amount > 100;
> ```

---

## 8. Data Modification / CRUD (`INSERT`, `UPDATE`, `DELETE`)

### `INSERT` (Create)
Adds new rows to a table.

```sql
-- Insert a single customer
INSERT INTO customers (customer_id, first_name, last_name, email, country)
VALUES (101, 'Sarah', 'Connor', 'sarah.connor@sky.net', 'USA');

-- Insert multiple customers in one statement
INSERT INTO customers (customer_id, first_name, last_name, email, country)
VALUES 
    (102, 'John', 'Connor', 'john@sky.net', 'USA'),
    (103, 'Marcus', 'Wright', 'marcus@cybersystems.com', 'Australia');
```

### `UPDATE` (Update)
Modifies existing records in a table.

```sql
-- Update the email of a specific customer
UPDATE customers
SET email = 'sarah.c@sky.net'
WHERE customer_id = 101;
```
> [!CAUTION]
> Always use a `WHERE` clause in your `UPDATE` statement. Omitting `WHERE` will update that field across **every single row** in the table.

### `DELETE` (Delete)
Removes rows from a table.

```sql
-- Delete a customer record
DELETE FROM customers
WHERE customer_id = 103;
```
> [!CAUTION]
> Omitting the `WHERE` clause in a `DELETE` statement will wipe the entire table of all data (`DELETE FROM customers;`), though the table structure will remain.

---

## 9. Fundamental Data Types

Relational databases require every column to have a strict data type. The most common types include:

*   **Character Types:**
    *   `CHAR(N)`: Fixed-length character string of size `N`. Padded with spaces if shorter.
    *   `VARCHAR(N)`: Variable-length character string up to size `N`. Space-efficient.
    *   `TEXT`: Variable-length string with no length limit (engine-dependent).
*   **Numeric Types:**
    *   `INT` / `INTEGER`: Standard integer numbers (4 bytes, handles values up to ~2.14 Billion).
    *   `BIGINT`: Large integers (8 bytes, for high-volume entity IDs).
    *   `DECIMAL(P, S)` / `NUMERIC(P, S)`: Exact precision numbers (e.g., financial values). `P` is total precision digits, `S` is scale digits after decimal (e.g. `DECIMAL(10,2)` fits up to `99999999.99`).
    *   `FLOAT` / `DOUBLE`: Approximate-precision floating-point numbers (used for scientific data, avoid for monetary data due to rounding errors).
*   **Temporal Types:**
    *   `DATE`: Stores calendar dates (`YYYY-MM-DD`).
    *   `TIME`: Stores clock time (`HH:MM:SS`).
    *   `TIMESTAMP` / `DATETIME`: Stores combined date and time with microsecond accuracy.

*   **Binary Types (Raw Bytes & Files):**
    *   `BINARY(N)` / `VARBINARY(N)`: Fixed and variable-length raw byte strings (similar to `CHAR`/`VARCHAR`, but for binary data like cryptographic hashes).
    *   `BLOB` (Binary Large Object): For storing large binary payloads (images, audio, PDF documents, or encrypted blobs).
*   **Extended Temporal Types:**
    *   `YEAR`: 2-digit or 4-digit year format (`YYYY`) supported in MySQL.
    *   `INTERVAL`: Represents an elapsed duration of time (e.g. `'3 days'`, `'2 hours'`), supported natively in PostgreSQL and Oracle.
*   **Semi-Structured & Modern Types:**
    *   `JSON` / `JSONB`: Supported natively across modern databases (PostgreSQL, MySQL, SQL Server) to store and query nested document structures. `JSONB` in Postgres stores decomposed binary JSON with GIN indexing support.
    *   `XML`: Native XML storage and XPath querying supported in SQL Server, Oracle, and PostgreSQL.
    *   `ARRAY`: PostgreSQL feature allowing a column to store multi-dimensional arrays (e.g., `INT[]`, `TEXT[]`).
    *   `ENUM`: Enumerated list of predefined string values (e.g., `ENUM('small', 'medium', 'large')`). Enforces strict value validation at the storage layer.
    *   `SET`: MySQL-specific type; similar to `ENUM`, but allows a single column to store multiple choices from a predefined set.
*   **Special Identifiers & Spatial Types:**
    *   `UUID`: 128-bit Universally Unique Identifier. Natively supported in PostgreSQL (`UUID`); represented as `CHAR(36)` or `BINARY(16)` in MySQL.
    *   `SPATIAL` (`GEOMETRY`, `GEOGRAPHY`, `POINT`): Used for GIS, geographic coordinates, and mapping data (PostGIS in PostgreSQL).
    *   `MONEY`: Fixed-precision currency data type natively supported in PostgreSQL and SQL Server.

---

### 💡 Common Data Type Interview Questions

| Question / Concept | Core Insight | Production Trade-off |
| :--- | :--- | :--- |
| **`VARCHAR` vs `CHAR`** | `CHAR(N)` is fixed length (pads spaces); `VARCHAR(N)` is dynamic. | Use `CHAR` for fixed-length data (country codes `US`, MD5/SHA256 hashes, UUIDs) to prevent length byte overhead; use `VARCHAR` for everything else. |
| **`DECIMAL` vs `FLOAT` for Money** | `DECIMAL(P,S)` stores exact numbers; `FLOAT`/`DOUBLE` uses binary approximation (IEEE 754). | **Never use `FLOAT` for financial data.** Binary representation causes cumulative rounding errors (e.g., `0.1 + 0.2 = 0.30000000000000004`). |
| **String longer than `VARCHAR(N)`** | Depends on SQL mode. | In **Strict Mode** (PostgreSQL default, MySQL `STRICT_TRANS_TABLES`), throws an exception. In non-strict mode, it truncates the string with a warning. |
| **Is `NULL` a data type?** | **No.** `NULL` is a state/marker representing the absence of a value. | `NULL` can be assigned to any nullable data type. Comparisons with `= NULL` always return `UNKNOWN`; always use `IS NULL`. |
| **Auto-Increment vs `SERIAL`** | Creates an integer column tied to a sequence counter. | PostgreSQL uses `SERIAL` or modern `IDENTITY`. MySQL uses `AUTO_INCREMENT`. SQLite uses `AUTOINCREMENT`. |
| **`TEXT` vs `VARCHAR(MAX)`** | Legacy `TEXT` stored data out-of-page with limited string function support. | Modern engines (SQL Server) recommend `VARCHAR(MAX)` over `TEXT`. PostgreSQL handles `TEXT` and `VARCHAR` with identical internal performance (`varlena` structure). |
| **Storage: "Why not use `BIGINT` for everything?"** | `TINYINT` (1B), `SMALLINT` (2B), `INT` (4B), `BIGINT` (8B). | At scale with billions of rows and multi-column indexes, `BIGINT` consumes 2x memory and cache space, causing higher disk I/O and lower buffer pool hit ratios. |
| **`UUID` vs `BIGINT` for Primary Keys** | `UUID` (16B) prevents ID collisions across distributed microservices. | `UUIDv4` causes severe B-Tree index fragmentation and slower inserts due to randomness. `BIGINT` auto-increment is compact and fast, but exposes sequential business volume and collides across shards. |

---

## 10. Database Administration Commands (MySQL vs. PostgreSQL)

| Action | MySQL Syntax | PostgreSQL Syntax (psql / SQL) |
| :--- | :--- | :--- |
| **Create a Database** | `CREATE DATABASE dbname;` | `CREATE DATABASE dbname;` |
| **List All Databases** | `SHOW DATABASES;` | `\l` *(psql CLI)* or `SELECT datname FROM pg_database;` |
| **Switch Database** | `USE dbname;` | `\c dbname` *(psql CLI)* — *Note: standard Postgres SQL has no `USE` statement* |
| **List Tables in Current DB** | `SHOW TABLES;` | `\dt` *(psql CLI)* or `SELECT table_name FROM information_schema.tables;` |
| **Describe Table Schema** | `DESCRIBE employees;` | `\d employees` *(psql CLI)* |

---

## 11. SQL Command Categories: DDL, DML, DCL, & TCL

SQL statements are divided into 4 core functional sub-languages:

```
                            ┌─────────────────────────────────────────┐
                            │           SQL SUB-LANGUAGES             │
                            └─────────────────────────────────────────┘
                                                 │
            ┌──────────────────┬─────────────────┴─────────────────┬──────────────────┐
            ▼                  ▼                                   ▼                  ▼
   ┌─────────────────┐┌─────────────────┐                 ┌─────────────────┐┌─────────────────┐
   │       DDL       ││       DML       │                 │       DCL       ││       TCL       │
   │ Data Definition ││Data Manipulation│                 │  Data Control   ││Transaction Control│
   ├─────────────────┤├─────────────────┤                 ├─────────────────┤├─────────────────┤
   │ CREATE          ││ SELECT          │                 │ GRANT           ││ COMMIT          │
   │ ALTER           ││ INSERT          │                 │ REVOKE          ││ ROLLBACK        │
   │ DROP            ││ UPDATE          │                 └─────────────────┘│ SAVEPOINT       │
   │ TRUNCATE        ││ DELETE          │                                    └─────────────────┘
   └─────────────────┘└─────────────────┘
```

### Production Relevance & Mapping to ACID

In real-world backend applications (e.g. Django, FastAPI with SQLAlchemy):
*   **Transaction Control (TCL):** Essential for business workflows (e.g. transferring money from Account A to Account B). If the server crashes mid-flight, a partial state cannot be committed.
    *   **Atomicity:** `COMMIT` and `ROLLBACK` guarantee all-or-nothing execution.
    *   **Consistency:** Schema rules, foreign keys, and constraints are validated before committing.
    *   **Isolation:** `SAVEPOINT` and isolation levels (`READ COMMITTED`, `REPEATABLE READ`, `SERIALIZABLE`) control inter-transaction visibility.
    *   **Durability:** Once `COMMIT` succeeds, write-ahead logs (WAL) ensure durability across power outages.
*   **Data Control (DCL):** Security segregation. Web services connect with unprivileged service accounts (`GRANT SELECT, INSERT`), analytics tools use read-only roles, and migrations run under elevated DDL roles.

---

### Key Comparison 1: `ALTER` vs. `UPDATE`

> [!NOTE]
> *   **`ALTER` = DDL:** Modifies the **table schema/structure** (columns, data types, constraints).
> *   **`UPDATE` = DML:** Modifies the **data values inside rows**, leaving the table structure unchanged.

```sql
-- DDL: Changes table schema (blueprint)
ALTER TABLE employees ADD COLUMN age INT;
ALTER TABLE employees DROP COLUMN age;
ALTER TABLE employees RENAME COLUMN age TO emp_age;
ALTER TABLE employees ALTER COLUMN emp_age TYPE BIGINT;  -- PostgreSQL

-- DML: Changes data inside existing records
UPDATE employees 
SET salary = salary * 1.10 
WHERE department_id = 4;
```

---

### Key Comparison 2: `DELETE` vs. `TRUNCATE`

A classic interview comparison regarding data removal strategies:

| Feature | `DELETE` | `TRUNCATE` |
| :--- | :--- | :--- |
| **Command Category** | **DML** (Data Manipulation Language) | **DDL** (Data Definition Language) |
| **Target Scope** | Specific rows using a `WHERE` clause, or all rows | **ALL rows in the table** (`WHERE` is not allowed) |
| **Execution Speed** | **Slower** — scans and logs deletion for each individual row in WAL | **Extremely Fast** — deallocates underlying storage data pages |
| **Rollback Support** | **Yes** (fully transactional inside `BEGIN ... ROLLBACK`) | **Engine dependent** (PostgreSQL: Yes; MySQL: No, causes implicit commit) |
| **Auto-Increment Counter**| **Does not reset** identity / auto-increment counter | **Resets** identity counter back to initial seed value |
| **Triggers** | Fires row-level `ON DELETE` triggers | **Bypasses triggers** (does not fire row-level triggers) |

```sql
-- DML: Row-by-row deletion with transaction logging
DELETE FROM employees 
WHERE department_id = 5;

-- DDL: Instant table truncation, resets sequence
TRUNCATE TABLE employees;
```

> [!TIP]
> **Interview Trick Question:** *"Is `TRUNCATE` a DDL or DML statement?"*  
> **Answer:** `TRUNCATE` is **DDL**. It alters table allocation pointers rather than deleting individual rows, which is why it cannot accept a `WHERE` clause and resets auto-increment sequences.

---

## 12. Schema Definition & Table Design (`CREATE TABLE`)

### Standard Production Table Creation

```sql
CREATE TABLE employees (
    id SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE,
    age INT,
    salary DECIMAL(10, 2) NOT NULL,
    department_id INT,
    hired_at TIMESTAMP DEFAULT NOW()
);
```

### Table Constraints Summary

| Constraint | Enforcement Rule | Production Purpose |
| :--- | :--- | :--- |
| **`PRIMARY KEY`** | Uniquely identifies each row (implicitly enforces `NOT NULL` + `UNIQUE`). | Clustered index anchor; entity integrity. |
| **`NOT NULL`** | Rejects `NULL` insertions. | Prevents missing required attributes. |
| **`UNIQUE`** | Disallows duplicate non-null entries. | Enforces uniqueness (e.g. emails, usernames). |
| **`DEFAULT value`** | Provides fallback if attribute is omitted on `INSERT`. | Timestamps (`NOW()`), default status flags (`'PENDING'`). |
| **`CHECK (condition)`**| Validates boolean expression on insert/update. | Domain validation (e.g. `CHECK (age >= 18)`). |
| **`FOREIGN KEY`** | References primary key of another table. | Enforces relational referential integrity. |

---

### Foreign Keys & Referential Integrity Actions

```sql
CREATE TABLE departments (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL
);

CREATE TABLE employees (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    department_id INT,
    CONSTRAINT fk_department
        FOREIGN KEY (department_id) 
        REFERENCES departments(id) 
        ON DELETE CASCADE
);
```

| Referential Action | Behavior on Parent Deletion | When to Use |
| :--- | :--- | :--- |
| **`ON DELETE CASCADE`** | Deletes all matching child rows automatically. | Owned child entities (e.g. Order Items when Order is deleted). |
| **`ON DELETE SET NULL`** | Sets child foreign key column to `NULL`. | Optional associations (e.g. Employee remains, department set to null). |
| **`ON DELETE RESTRICT` / `NO ACTION`** | Rejects parent deletion with an error if child rows exist. | Strict dependencies (e.g. Prevent deleting Customer with active orders). |

---

### Identity & Primary Key Strategies

#### PostgreSQL `SERIAL` vs. Standard `GENERATED AS IDENTITY`

```sql
-- Traditional PostgreSQL auto-increment:
id SERIAL PRIMARY KEY

-- Modern SQL:2003 Standard (Preferred in PostgreSQL 10+):
id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY
```

> [!NOTE]
> `GENERATED ALWAYS AS IDENTITY` adheres to the ANSI SQL standard and prevents accidental manual inserts into the auto-increment column without explicit `OVERRIDING SYSTEM VALUE`.

#### Composite Primary Keys

Used in junction tables for many-to-many relationships:

```sql
CREATE TABLE enrollments (
    student_id INT,
    course_id INT,
    enrolled_at DATE DEFAULT CURRENT_DATE,
    PRIMARY KEY (student_id, course_id),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);
```

---

### Advanced `CREATE TABLE` Patterns

```sql
-- 1. Avoid error if table already exists
CREATE TABLE IF NOT EXISTS customers (...);

-- 2. Create Table As Select (CTAS): copies table structure AND data
CREATE TABLE senior_employees AS
SELECT * FROM employees 
WHERE age >= 50;

-- 3. Copy schema blueprint only (no data copied)
CREATE TABLE employees_backup (LIKE employees INCLUDING ALL);
```

---

## 13. Schema Modification (`ALTER TABLE`)

Once a table is created and contains live production data, use `ALTER TABLE` to evolve the schema without downtime:

```sql
-- Add a new column with constraints
ALTER TABLE employees ADD COLUMN phone VARCHAR(15);

-- Set a default value for future inserts
ALTER TABLE employees ALTER COLUMN salary SET DEFAULT 0.00;

-- Add a business constraint
ALTER TABLE employees ADD CONSTRAINT chk_emp_age CHECK (age >= 18);

-- Rename a column
ALTER TABLE employees RENAME COLUMN phone TO mobile_phone;

-- Drop an obsolete column
ALTER TABLE employees DROP COLUMN mobile_phone;
```

---

## 📝 Practice Exercises

### Schema Setup for Practice (Conceptual)
Consider tables `employees(emp_id, first_name, department_id, salary)` and `departments(department_id, dept_name)`.

### Exercise 1: Grouping and Filtering
*   **Question:** Write a query to find the `department_id` and the average salary of employees in that department, but only for departments where the average salary is greater than $75,000.
*   **Answer:**
    ```sql
    SELECT department_id, AVG(salary) AS avg_salary
    FROM employees
    GROUP BY department_id
    HAVING AVG(salary) > 75000;
    ```

### Exercise 2: Left Join and Null Filtering
*   **Question:** Write a query to find all departments that have **no** employees assigned to them.
*   **Answer:**
    ```sql
    SELECT d.dept_name, d.department_id
    FROM departments d
    LEFT JOIN employees e 
    ON d.department_id = e.department_id
    WHERE e.emp_id IS NULL;
    ```
    *Explanation:* The `LEFT JOIN` returns all departments. If a department has no employees, the `e.emp_id` will be `NULL`. The `WHERE` clause filters for those specific empty records.

---

## 💡 SQL Interview Tips
1.  **Written vs. Execution Order:** Be prepared to explain why you cannot filter on `AS total_spend` inside a `WHERE` clause (because `WHERE` executes before the `SELECT` column alias is defined).
2.  **Explain the NULL behavior:** In SQL, `NULL` represents the absence of value. `NULL = NULL` is actually `UNKNOWN` (evaluates to false/null in filters). Always use `IS NULL` or `IS NOT NULL` instead of `= NULL`.
3.  **Choose LEFT vs INNER JOIN wisely:** Interviewers often watch if you use `INNER JOIN` when you should use `LEFT JOIN` (which would accidentally filter out rows that don't have matching associations).
