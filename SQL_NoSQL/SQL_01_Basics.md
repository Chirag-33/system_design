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
