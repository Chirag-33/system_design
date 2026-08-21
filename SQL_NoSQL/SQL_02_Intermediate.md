# 🟡 SQL Intermediate: Joins, Subqueries, CTEs & Schema Design

Building on the basics, this guide covers the intermediate SQL skills that separate junior from mid-level engineers — advanced join types, nested queries, reusable query structures, conditional logic, and schema design patterns.

---

## 🛠️ The Extended Sample Schema

We expand our e-commerce schema with two more tables for richer query examples.

```
  ┌────────────────────────┐         ┌─────────────────────────────┐
  │      customers         │         │           orders             │
  ├────────────────────────┤         ├─────────────────────────────┤
  │ customer_id (PK: INT)  │ ◄───┐   │ order_id    (PK: INT)       │
  │ first_name  (VARCHAR)  │     │   │ customer_id (FK: INT)       │
  │ last_name   (VARCHAR)  │     └───│ product_id  (FK: INT)       │
  │ email       (VARCHAR)  │         │ order_date  (DATE)          │
  │ country     (VARCHAR)  │         │ quantity    (INT)           │
  └────────────────────────┘         │ total_amount (DECIMAL)      │
                                     └─────────────────────────────┘
  ┌────────────────────────┐         ┌─────────────────────────────┐
  │      products          │         │         categories          │
  ├────────────────────────┤         ├─────────────────────────────┤
  │ product_id  (PK: INT)  │ ◄───┐   │ category_id (PK: INT)       │
  │ name        (VARCHAR)  │     │   │ name        (VARCHAR)       │
  │ price       (DECIMAL)  │     │   │ parent_id   (FK: INT, NULL) │ ◄─ self-ref
  │ category_id (FK: INT)  │─────┘   └─────────────────────────────┘
  │ stock       (INT)      │
  └────────────────────────┘
```

---

## 1. Advanced Joins

SQL Basics covered `INNER JOIN` and `LEFT JOIN`. Here are the remaining join types.

### `RIGHT JOIN`
The mirror of `LEFT JOIN`. Returns **all rows from the right table** and matched rows from the left. If there's no match, the left side shows `NULL`.

> [!NOTE]
> `RIGHT JOIN` is rarely used in practice — you can always rewrite it as a `LEFT JOIN` by swapping the table order. Most engineers prefer `LEFT JOIN` for consistency and readability.

```sql
-- All orders, including those with no matching customer (data integrity issue)
SELECT orders.order_id, customers.first_name
FROM customers
RIGHT JOIN orders ON customers.customer_id = orders.customer_id;

-- Equivalent LEFT JOIN (preferred style):
SELECT orders.order_id, customers.first_name
FROM orders
LEFT JOIN customers ON orders.customer_id = customers.customer_id;
```

---

### `FULL OUTER JOIN`
Returns **all rows from both tables**. Where there is no match on either side, `NULL` is filled in for the missing columns. Think of it as `LEFT JOIN` + `RIGHT JOIN` combined.

```
       FULL OUTER JOIN
  (All rows from both tables)
     ┌───┬───┬───┐
     │ █ │ █ │ █ │
     │ A │ █ │ B │
     │ █ │ █ │ █ │
     └───┴───┴───┘
```

```sql
-- Find all customers and all orders, showing NULLs where there's no match on either side
SELECT customers.customer_id, customers.first_name, orders.order_id
FROM customers
FULL OUTER JOIN orders ON customers.customer_id = orders.customer_id;
```

> [!NOTE]
> MySQL does **not** natively support `FULL OUTER JOIN`. Simulate it by combining a `LEFT JOIN` and `RIGHT JOIN` with `UNION`.

---

### `CROSS JOIN`
Returns the **Cartesian Product** — every row in the left table paired with every row in the right table. If table A has 3 rows and table B has 4 rows, the result has 3 × 4 = 12 rows. **No `ON` clause is used.**

```sql
-- Generate every possible (customer, product) pairing for a recommendation engine
SELECT customers.first_name, products.name AS product_name
FROM customers
CROSS JOIN products;
```

> [!WARNING]
> Use `CROSS JOIN` with extreme care. On large tables, this creates massive result sets instantly (millions of rows). It's primarily useful for generating test data, lookup tables, or scheduled report matrices.

---

### Self Join
A self join is when a table is **joined to itself**. It is not a new keyword — it uses a standard `INNER JOIN` or `LEFT JOIN` with **table aliases** to distinguish the two instances.

**Use case:** Hierarchical data — like an employees table where each employee has a `manager_id` that references another `employee_id` in the same table.

```sql
-- Find each employee and the name of their manager
-- 'e' = the employee, 'm' = their manager (same table, treated as two separate tables)
SELECT
    e.first_name AS employee_name,
    m.first_name AS manager_name
FROM employees e
LEFT JOIN employees m ON e.manager_id = m.employee_id;
```

> [!IMPORTANT]
> Always use a `LEFT JOIN` for self joins on hierarchical data unless you want to exclude rows with no parent (e.g., the CEO who has no manager). `INNER JOIN` would silently drop the top-level row.

---

### Join Summary Table

| Join Type | Rows Returned |
| :--- | :--- |
| `INNER JOIN` | Only rows with a match in **both** tables |
| `LEFT JOIN` | All rows from the **left** table + matched rows from right (NULLs for no match) |
| `RIGHT JOIN` | All rows from the **right** table + matched rows from left (NULLs for no match) |
| `FULL OUTER JOIN` | All rows from **both** tables (NULLs where no match on either side) |
| `CROSS JOIN` | Every combination of rows (Cartesian product) |
| `SELF JOIN` | A table joined to itself (usually for hierarchy or comparison queries) |

---

## 2. Subqueries (Nested Queries)

A subquery is a `SELECT` statement nested inside another SQL statement. The database runs the inner query first, then uses its result in the outer query.

### Scalar Subquery
Returns **exactly one value** (one row, one column). Can be used anywhere a single value is expected — in `SELECT`, `WHERE`, or `HAVING`.

```sql
-- Find all orders where the total_amount is above the overall average order value
SELECT order_id, total_amount
FROM orders
WHERE total_amount > (SELECT AVG(total_amount) FROM orders);
--                   └────────────────────────────────────┘
--                    Scalar subquery: returns a single number
```

---

### Multi-Row Subquery
Returns **multiple rows** (but one column). Used with `IN`, `ANY`, or `ALL`.

```sql
-- Find all customers who have placed at least one order
SELECT first_name, last_name
FROM customers
WHERE customer_id IN (SELECT DISTINCT customer_id FROM orders);

-- Find products that are more expensive than ALL products in category 3
SELECT name, price
FROM products
WHERE price > ALL (SELECT price FROM products WHERE category_id = 3);
```

---

### Correlated Subquery
The most powerful and nuanced type. The inner query **references a column from the outer query**, so it is re-executed for every single row the outer query processes. Think of it as a "nested loop."

```sql
-- For each customer, find their most recent order date
SELECT
    c.first_name,
    c.last_name,
    (SELECT MAX(o.order_date)
     FROM orders o
     WHERE o.customer_id = c.customer_id) AS last_order_date  -- references outer 'c'
FROM customers c;
```

> [!WARNING]
> Correlated subqueries can be a **major performance bottleneck** on large datasets because the inner query runs once per outer row (N+1 problem). Prefer `JOIN` or `CTE` rewrites when possible.

---

### Subquery in `FROM` (Derived Table / Inline View)
A subquery in the `FROM` clause creates a temporary named result set (called a **derived table** or **inline view**) that the outer query can query against.

```sql
-- Find the average of per-customer total spending
-- Step 1 (inner): calculate total spent per customer
-- Step 2 (outer): average those totals
SELECT AVG(customer_totals.total_spent) AS avg_customer_lifetime_value
FROM (
    SELECT customer_id, SUM(total_amount) AS total_spent
    FROM orders
    GROUP BY customer_id
) AS customer_totals;
--  └─────────────┘
--  Must give the derived table an alias
```

---

## 3. CTEs — Common Table Expressions (`WITH` clause)

A CTE is a **named, temporary result set** defined before the main query using the `WITH` keyword. It exists only for the duration of that single query.

CTEs are functionally equivalent to subqueries in `FROM` but are far more readable, especially when you need to reference the same result set multiple times, or chain multiple steps.

### Basic CTE Syntax

```sql
WITH cte_name AS (
    -- The CTE query definition
    SELECT customer_id, SUM(total_amount) AS total_spent
    FROM orders
    GROUP BY customer_id
)
-- Main query references the CTE by name
SELECT c.first_name, c.last_name, ct.total_spent
FROM customers c
JOIN cte_name ct ON c.customer_id = ct.customer_id
WHERE ct.total_spent > 500;
```

---

### Chained (Multiple) CTEs

You can define multiple CTEs in sequence, where later CTEs can reference earlier ones. This lets you build complex logic in clean, readable steps.

```sql
-- Step 1: calculate total spending per customer
WITH customer_spending AS (
    SELECT customer_id, SUM(total_amount) AS total_spent
    FROM orders
    GROUP BY customer_id
),
-- Step 2: classify them into tiers (references the first CTE)
customer_tiers AS (
    SELECT
        customer_id,
        total_spent,
        CASE
            WHEN total_spent >= 1000 THEN 'Gold'
            WHEN total_spent >= 500  THEN 'Silver'
            ELSE                          'Bronze'
        END AS tier
    FROM customer_spending
)
-- Final query: pull names and their tier
SELECT c.first_name, c.last_name, ct.tier, ct.total_spent
FROM customers c
JOIN customer_tiers ct ON c.customer_id = ct.customer_id
ORDER BY ct.total_spent DESC;
```

---

### CTE vs. Subquery: When to Use Which

| | CTE (`WITH`) | Subquery |
| :--- | :--- | :--- |
| **Readability** | ✅ Named, defined at the top, reads like steps | ❌ Inline, can get deeply nested |
| **Reusability** | ✅ Can reference the same CTE multiple times | ❌ Must copy-paste the subquery |
| **Recursion** | ✅ Supports recursive CTEs | ❌ Cannot be recursive |
| **Performance** | Engine-dependent (some materialize, some inline) | Same as CTE in most engines |

> [!TIP]
> As a rule of thumb: use subqueries for simple, one-off filters (`WHERE x IN (SELECT ...)`). Use CTEs for anything requiring multiple steps, reuse, or readability in `FROM` clauses.

---

## 4. Built-in Functions

### String Functions

| Function | Description | Example |
| :--- | :--- | :--- |
| `CONCAT(a, b)` | Joins strings together | `CONCAT(first_name, ' ', last_name)` |
| `LENGTH(s)` / `LEN(s)` | Returns length of string | `LENGTH(email)` |
| `UPPER(s)` / `LOWER(s)` | Changes case | `UPPER(country)` |
| `TRIM(s)` | Removes leading/trailing spaces | `TRIM(first_name)` |
| `SUBSTRING(s, start, len)` | Extracts a portion of a string | `SUBSTRING(email, 1, 5)` |
| `REPLACE(s, old, new)` | Replaces occurrences of a substring | `REPLACE(email, '@old.com', '@new.com')` |
| `POSITION(sub IN s)` | Finds position of a substring | `POSITION('@' IN email)` |

```sql
-- Build a display name column and extract domain from email
SELECT
    CONCAT(first_name, ' ', last_name) AS full_name,
    UPPER(country) AS country_code,
    SUBSTRING(email, POSITION('@' IN email) + 1, LENGTH(email)) AS email_domain
FROM customers;
```

---

### Numeric Functions

| Function | Description | Example |
| :--- | :--- | :--- |
| `ROUND(n, d)` | Rounds to `d` decimal places | `ROUND(total_amount, 2)` |
| `FLOOR(n)` | Rounds down to nearest integer | `FLOOR(9.9)` → `9` |
| `CEIL(n)` / `CEILING(n)` | Rounds up to nearest integer | `CEIL(9.1)` → `10` |
| `ABS(n)` | Absolute value | `ABS(-50)` → `50` |
| `MOD(n, d)` | Modulo (remainder) | `MOD(10, 3)` → `1` |
| `POWER(n, e)` | Raises n to the power e | `POWER(2, 10)` → `1024` |

```sql
-- Round average order value to 2 decimal places
SELECT ROUND(AVG(total_amount), 2) AS avg_order_value
FROM orders;
```

---

### Date & Time Functions

| Function | Description |
| :--- | :--- |
| `NOW()` / `CURRENT_TIMESTAMP` | Returns the current date and time |
| `CURRENT_DATE` | Returns today's date (no time) |
| `EXTRACT(part FROM date)` | Extracts year, month, day, etc. |
| `DATE_ADD(date, INTERVAL n unit)` | Adds a time interval (MySQL) |
| `DATEADD(unit, n, date)` | Adds a time interval (SQL Server) |
| `DATEDIFF(end, start)` | Returns the difference between two dates |
| `DATE_TRUNC('month', date)` | Truncates a date to the start of the month (PostgreSQL) |

```sql
-- Find orders placed in the last 30 days
SELECT order_id, order_date
FROM orders
WHERE order_date >= NOW() - INTERVAL '30 days';  -- PostgreSQL syntax

-- Extract the year and month from each order date
SELECT
    order_id,
    EXTRACT(YEAR FROM order_date)  AS order_year,
    EXTRACT(MONTH FROM order_date) AS order_month
FROM orders;

-- Calculate how many days ago each order was placed
SELECT order_id, DATEDIFF(NOW(), order_date) AS days_ago
FROM orders;  -- MySQL syntax
```

> [!NOTE]
> Date function syntax varies significantly between databases. `DATE_ADD`/`DATEDIFF` are MySQL; `DATEADD`/`DATEDIFF` are SQL Server; `NOW() - INTERVAL '...'` is PostgreSQL. Always check the dialect you're working in.

---

## 5. Conditional Logic (`CASE WHEN`)

`CASE WHEN` is SQL's "if-then-else" expression. It can appear in `SELECT`, `ORDER BY`, `WHERE`, and even aggregate functions.

### Basic Syntax

```sql
CASE
    WHEN condition_1 THEN result_1
    WHEN condition_2 THEN result_2
    ...
    ELSE default_result
END
```

### Example: Bucketing / Tiering

```sql
-- Classify orders by size
SELECT
    order_id,
    total_amount,
    CASE
        WHEN total_amount >= 500  THEN 'Large'
        WHEN total_amount >= 100  THEN 'Medium'
        WHEN total_amount > 0     THEN 'Small'
        ELSE                           'Zero / Refund'
    END AS order_size
FROM orders;
```

### Example: Conditional Aggregation (Pivot)
A powerful pattern — using `CASE WHEN` inside an aggregate function to compute multiple metrics in a single pass.

```sql
-- Count how many orders each customer placed per year, in one row per customer
SELECT
    customer_id,
    COUNT(CASE WHEN EXTRACT(YEAR FROM order_date) = 2024 THEN 1 END) AS orders_2024,
    COUNT(CASE WHEN EXTRACT(YEAR FROM order_date) = 2025 THEN 1 END) AS orders_2025,
    COUNT(CASE WHEN EXTRACT(YEAR FROM order_date) = 2026 THEN 1 END) AS orders_2026
FROM orders
GROUP BY customer_id;
```

> [!TIP]
> Conditional aggregation with `CASE WHEN` inside `COUNT()` or `SUM()` is a very common interview pattern for "pivot" or "cross-tab" style reports. The `CASE` returns `NULL` for rows that don't match, and `COUNT()` ignores `NULL` values — so only matching rows get counted.

---

## 6. Views

A **View** is a **named, stored SQL query** that acts like a virtual table. It doesn't store data itself — it stores the query definition and re-runs it each time you reference the view.

### Creating and Using a View

```sql
-- Create a view that pre-joins customer and order data
CREATE VIEW customer_order_summary AS
SELECT
    c.customer_id,
    c.first_name,
    c.last_name,
    COUNT(o.order_id)       AS total_orders,
    SUM(o.total_amount)     AS lifetime_value
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.first_name, c.last_name;

-- Now query the view just like a table
SELECT first_name, lifetime_value
FROM customer_order_summary
WHERE lifetime_value > 1000
ORDER BY lifetime_value DESC;
```

### Managing Views

```sql
-- Update the view definition (replace it entirely)
CREATE OR REPLACE VIEW customer_order_summary AS
SELECT ... -- new definition

-- Delete the view
DROP VIEW customer_order_summary;

-- Conditional drop (won't error if it doesn't exist)
DROP VIEW IF EXISTS customer_order_summary;
```

### Views vs. CTEs

| | View | CTE |
| :--- | :--- | :--- |
| **Persistence** | ✅ Stored in the DB permanently | ❌ Exists only during one query |
| **Reusability** | ✅ Any query, any user, any time | ❌ Only within the query it's defined |
| **Data Storage** | ❌ Stores only the query, not data | ❌ Stores only the query, not data |
| **Security** | ✅ Can grant access to view, hide base tables | ❌ No access control |
| **Materialized** | ✅ Materialized Views store actual data | ❌ Never materialized |

> [!IMPORTANT]
> A **Materialized View** (supported in PostgreSQL, Oracle) physically caches the query result on disk. Unlike a regular view, reads hit cached data (very fast). The trade-off is that you must manually `REFRESH MATERIALIZED VIEW` to get fresh data — it's a snapshot, not live.

---

## 7. Set Operators (`UNION`, `INTERSECT`, `EXCEPT`)

Set operators **combine the result sets of two or more `SELECT` queries**. The key rule: both queries must return the **same number of columns** with **compatible data types**.

### `UNION` vs. `UNION ALL`

*   `UNION`: Combines results and **removes duplicate rows** (like `DISTINCT`). Slower.
*   `UNION ALL`: Combines results and **keeps all rows including duplicates**. Faster.

```sql
-- Get a combined list of all unique countries from customers and suppliers
SELECT country FROM customers
UNION
SELECT country FROM suppliers;  -- duplicates removed

-- Get all order dates from two separate archive tables (keep all, including duplicates)
SELECT order_date FROM orders_2025
UNION ALL
SELECT order_date FROM orders_2026;  -- duplicates kept, faster
```

> [!TIP]
> Always prefer `UNION ALL` when you know duplicates don't matter (or can't exist), since `UNION` adds an expensive deduplication step.

---

### `INTERSECT`
Returns only rows that appear in **both** result sets.

```sql
-- Find countries that appear in BOTH our customer base AND our supplier network
SELECT country FROM customers
INTERSECT
SELECT country FROM suppliers;
```

---

### `EXCEPT` (or `MINUS` in Oracle)
Returns rows from the first query that do **not** appear in the second query.

```sql
-- Find customers who have NEVER placed an order
-- (customers whose customer_id does NOT exist in the orders table)
SELECT customer_id FROM customers
EXCEPT
SELECT DISTINCT customer_id FROM orders;
```

### Set Operator Summary

| Operator | Returns |
| :--- | :--- |
| `UNION` | All rows from both, **duplicates removed** |
| `UNION ALL` | All rows from both, **duplicates kept** |
| `INTERSECT` | Only rows present in **both** |
| `EXCEPT` / `MINUS` | Rows in first query **not in** second |

---

## 8. Table Management (DDL)

DDL (Data Definition Language) commands modify the **structure** of a database, not the data within it.

### `CREATE TABLE`
Defines a new table with its columns, data types, and constraints.

```sql
CREATE TABLE products (
    product_id   SERIAL PRIMARY KEY,             -- auto-increment PK
    name         VARCHAR(200)   NOT NULL,         -- required field
    price        DECIMAL(10, 2) NOT NULL,
    stock        INT            DEFAULT 0,        -- defaults to 0 if not provided
    category_id  INT,
    created_at   TIMESTAMP      DEFAULT NOW(),
    FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE SET NULL,
    CHECK (price >= 0),
    CHECK (stock >= 0)
);
```

---

### `ALTER TABLE`
Modifies the structure of an **existing** table.

```sql
-- Add a new column
ALTER TABLE products ADD COLUMN description TEXT;

-- Remove a column (data in that column is lost)
ALTER TABLE products DROP COLUMN description;

-- Rename a column
ALTER TABLE products RENAME COLUMN name TO product_name;   -- PostgreSQL

-- Change a column's data type
ALTER TABLE products ALTER COLUMN price TYPE NUMERIC(12, 2);  -- PostgreSQL

-- Add a constraint after table creation
ALTER TABLE products ADD CONSTRAINT chk_positive_price CHECK (price > 0);

-- Drop a constraint
ALTER TABLE products DROP CONSTRAINT chk_positive_price;
```

---

### `DROP TABLE`
**Permanently deletes** a table and all its data.

```sql
DROP TABLE products;

-- Safe version: won't throw an error if the table doesn't exist
DROP TABLE IF EXISTS products;
```

> [!CAUTION]
> `DROP TABLE` is **irreversible** in most production environments. Always take a backup or use `BEGIN TRANSACTION` + `ROLLBACK` in a dev/staging environment before running destructive DDL.

---

### `TRUNCATE TABLE`
Removes **all rows** from a table extremely fast by deallocating data pages, but preserves the table structure.

```sql
TRUNCATE TABLE products;

-- PostgreSQL supports cascade to also truncate dependent tables (foreign keys)
TRUNCATE TABLE categories CASCADE;
```

| | `DELETE (no WHERE)` | `TRUNCATE` | `DROP` |
| :--- | :--- | :--- | :--- |
| **Removes rows** | ✅ Yes | ✅ Yes | ✅ Yes (+ table) |
| **Removes table structure** | ❌ No | ❌ No | ✅ Yes |
| **Speed** | Slow (row-by-row) | Very fast | Instant |
| **Rollback** | ✅ Yes (DML) | Engine-dependent | ❌ Generally no |
| **Resets auto-increment** | ❌ No | ✅ Yes | N/A |

---

## 9. Constraints

Constraints are **rules enforced at the database level** to guarantee data integrity. They are defined at `CREATE TABLE` time or added later with `ALTER TABLE`.

### `PRIMARY KEY`
Uniquely identifies each row. Automatically implies `NOT NULL` + `UNIQUE`. A table can have only **one** primary key (but it can span multiple columns — a composite key).

```sql
-- Single-column primary key
CREATE TABLE customers (
    customer_id INT PRIMARY KEY,
    email       VARCHAR(100) NOT NULL
);

-- Composite primary key (two columns together form the unique identifier)
CREATE TABLE order_items (
    order_id   INT,
    product_id INT,
    quantity   INT,
    PRIMARY KEY (order_id, product_id)  -- combination must be unique
);
```

---

### `FOREIGN KEY` & Referential Integrity

A foreign key links a column in one table to the `PRIMARY KEY` of another, enforcing **referential integrity** — you cannot have a child row that points to a non-existent parent.

The `ON DELETE` action controls what happens to child rows when the parent is deleted:

| Action | Behavior |
| :--- | :--- |
| `ON DELETE RESTRICT` | Prevents deletion of parent row if children exist (default in most DBs) |
| `ON DELETE CASCADE` | Automatically deletes all child rows when parent is deleted |
| `ON DELETE SET NULL` | Sets the FK column to `NULL` in child rows when parent is deleted |
| `ON DELETE SET DEFAULT` | Sets the FK column to its `DEFAULT` value when parent is deleted |

```sql
CREATE TABLE orders (
    order_id    INT PRIMARY KEY,
    customer_id INT NOT NULL,
    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
        ON DELETE RESTRICT   -- cannot delete a customer who has orders
);
```

> [!IMPORTANT]
> Choosing the right `ON DELETE` behavior is a critical data modeling decision. `CASCADE` is powerful but can cause accidental mass deletions. `RESTRICT` is the safest default. Always think about the real-world semantic: "If this parent is deleted, what should happen to all its children?"

---

### `NOT NULL`
Ensures a column always has a value — it cannot be skipped during `INSERT` without providing a `DEFAULT`.

```sql
CREATE TABLE employees (
    emp_id   INT PRIMARY KEY,
    email    VARCHAR(100) NOT NULL,  -- inserting without email will error
    phone    VARCHAR(20)             -- phone is optional (NULLable by default)
);
```

---

### `UNIQUE`
Ensures all values in a column (or combination of columns) are distinct across rows. Unlike `PRIMARY KEY`, a table can have **multiple** `UNIQUE` constraints, and `UNIQUE` columns do allow `NULL` (multiple `NULL`s are treated as distinct in most engines).

```sql
CREATE TABLE customers (
    customer_id INT          PRIMARY KEY,
    email       VARCHAR(100) UNIQUE,   -- each email must be unique
    username    VARCHAR(50)  UNIQUE
);

-- Composite unique constraint (combination of columns must be unique)
ALTER TABLE products
ADD CONSTRAINT uq_product_name_per_category UNIQUE (name, category_id);
```

---

### `DEFAULT`
Sets a fallback value for a column when no value is provided during `INSERT`.

```sql
CREATE TABLE orders (
    order_id     SERIAL      PRIMARY KEY,
    status       VARCHAR(20) DEFAULT 'pending',   -- defaults to 'pending'
    created_at   TIMESTAMP   DEFAULT NOW()         -- auto-timestamps on insert
);

-- Inserting without providing status — it will be 'pending'
INSERT INTO orders (customer_id, total_amount) VALUES (1, 99.99);
```

---

### `CHECK`
Defines a custom validation rule using any boolean expression. The database rejects any insert or update that violates the constraint.

```sql
CREATE TABLE products (
    product_id SERIAL PRIMARY KEY,
    price      DECIMAL(10, 2) CHECK (price >= 0),
    stock      INT            CHECK (stock >= 0),
    rating     DECIMAL(2, 1)  CHECK (rating BETWEEN 1 AND 5)
);

-- Adding a check constraint after creation
ALTER TABLE employees
ADD CONSTRAINT chk_valid_salary CHECK (salary > 0 AND salary < 10000000);
```

---

### Constraints Summary

| Constraint | Purpose | Multiple per table? | Allows NULL? |
| :--- | :--- | :--- | :--- |
| `PRIMARY KEY` | Unique row identifier | ❌ Only one | ❌ No |
| `FOREIGN KEY` | Links to another table's PK | ✅ Yes | ✅ Yes (if column is NULLable) |
| `UNIQUE` | All values must be distinct | ✅ Yes | ✅ Yes (multiple NULLs allowed) |
| `NOT NULL` | Column must always have a value | ✅ Yes | ❌ No |
| `DEFAULT` | Fallback value on INSERT | ✅ Yes | ✅ Yes |
| `CHECK` | Custom boolean validation | ✅ Yes | ✅ Yes (NULL passes CHECK in most engines) |

> [!NOTE]
> `NULL` is special with `CHECK` constraints: if a column is `NULL`, the `CHECK` condition evaluates to `UNKNOWN`, which **passes** (is not rejected). If you want to enforce the rule even for NULLs, combine `CHECK` with `NOT NULL`.

---

## 📝 Practice Exercises

### Schema for Practice
Use these tables: `employees(emp_id, first_name, last_name, department_id, salary, manager_id)`, `departments(department_id, dept_name, location)`

### Exercise 1: FULL OUTER JOIN
*   **Question:** Write a query to find all employees and all departments, showing `NULL` where either side has no match.
*   **Answer:**
    ```sql
    SELECT e.first_name, e.last_name, d.dept_name
    FROM employees e
    FULL OUTER JOIN departments d ON e.department_id = d.department_id;
    ```

### Exercise 2: Self Join for Hierarchy
*   **Question:** List every employee and their direct manager's name. Include employees without a manager (top-level executives).
*   **Answer:**
    ```sql
    SELECT
        e.first_name  AS employee,
        m.first_name  AS manager
    FROM employees e
    LEFT JOIN employees m ON e.manager_id = m.emp_id;
    ```

### Exercise 3: CTE for Above-Average Salary
*   **Question:** Using a CTE, find all employees whose salary is above the average salary of their own department.
*   **Answer:**
    ```sql
    WITH dept_averages AS (
        SELECT department_id, AVG(salary) AS avg_dept_salary
        FROM employees
        GROUP BY department_id
    )
    SELECT e.first_name, e.last_name, e.salary, da.avg_dept_salary
    FROM employees e
    JOIN dept_averages da ON e.department_id = da.department_id
    WHERE e.salary > da.avg_dept_salary;
    ```

### Exercise 4: CASE WHEN Bucketing
*   **Question:** Classify all employees into salary bands: `'Junior'` (< 50k), `'Mid'` (50k–100k), `'Senior'` (> 100k).
*   **Answer:**
    ```sql
    SELECT
        first_name,
        salary,
        CASE
            WHEN salary < 50000   THEN 'Junior'
            WHEN salary <= 100000 THEN 'Mid'
            ELSE                       'Senior'
        END AS salary_band
    FROM employees;
    ```

### Exercise 5: EXCEPT (Set Operator)
*   **Question:** Find all departments that have **no** employees assigned to them (using a set operator, not a JOIN).
*   **Answer:**
    ```sql
    SELECT department_id FROM departments
    EXCEPT
    SELECT DISTINCT department_id FROM employees WHERE department_id IS NOT NULL;
    ```

---

## 💡 SQL Interview Tips

1.  **`UNION ALL` over `UNION`:** Always ask yourself "Can there be duplicates?" If not (or if you don't care), use `UNION ALL` — it's significantly faster because it skips the deduplication step.
2.  **Correlated subquery → JOIN rewrite:** If an interviewer asks you to optimize a slow query, look for correlated subqueries and consider rewriting them as a `JOIN` or a CTE with a `GROUP BY`.
3.  **Know your `ON DELETE` actions:** `ON DELETE CASCADE` vs `ON DELETE RESTRICT` is a very common system design question. Be prepared to justify your choice with a real-world scenario.
4.  **`NULL` in `UNIQUE` columns:** Multiple `NULL` values are allowed in a `UNIQUE` column in most databases (PostgreSQL, MySQL). SQL Server is an exception — only one `NULL` is allowed per unique index.
5.  **Views are not cached (unless Materialized):** A common misconception. Querying a regular view re-runs the underlying query every time. Only a `MATERIALIZED VIEW` stores data physically — and it must be manually refreshed.
6.  **`EXCEPT` vs `NOT IN` vs `LEFT JOIN ... IS NULL`:** All three can find rows in A that are not in B, but they handle `NULL` differently. `NOT IN` with a subquery that returns any `NULL` will return **zero rows** (due to SQL's three-valued logic). `EXCEPT` and `LEFT JOIN ... WHERE key IS NULL` are generally safer.
