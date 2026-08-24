# 📊 SQL & NoSQL Database Mastery Roadmap

Welcome to the **SQL & NoSQL Database Mastery Roadmap**! This section of the study notes is dedicated to mastering both relational and non-relational database fundamentals, SQL querying, advanced transactional logic, and NoSQL distributed architectures for backend and system design interviews.

---

## 🗺️ Learning Path at a Glance

```
           DATABASE MASTERY ROADMAP
                      │
         ┌────────────┴────────────┐
         ▼                         ▼
   🟢 PART 1: SQL           🔵 PART 2: NoSQL
   ├─ Basics                ├─ Basics
   ├─ Intermediate          ├─ Intermediate
   └─ Advanced              └─ Advanced
```

---

## 🟢 Part 1: The Complete SQL Roadmap
SQL (Structured Query Language) databases are relational, storing data in rigid, structured tables. They are optimal for transaction-heavy systems (OLTP) and complex relationship querying.

### 1. SQL Basic Topics (File: [SQL_01_Basics.md](file:///d:/system_design/SQL_NoSQL/SQL_01_Basics.md))
*   **Basic Querying:** Master `SELECT` to fetch columns, `FROM` to choose tables, and `DISTINCT` to filter duplicates.
*   **Filtering Data:** Write precise filter conditions using `WHERE` with `=`, `>`, `<`, `AND`, `OR`, `NOT`, `IN`, and `BETWEEN`.
*   **Pattern Matching:** Search text patterns using `LIKE` with wildcards (`%` for multi-character, `_` for single-character).
*   **Sorting & Limiting:** Order results using `ORDER BY (ASC/DESC)` and restrict returned rows using `LIMIT` or `TOP`.
*   **Basic Aggregation:** Perform mathematical summary operations using `COUNT()`, `SUM()`, `AVG()`, `MIN()`, and `MAX()`.
*   **Group Filtering:** Group rows together using `GROUP BY` and filter aggregated groups using `HAVING`.
*   **Basic Joins:** Combine related datasets using `INNER JOIN` and `LEFT JOIN` on foreign/primary keys.
*   **Data Modification (CRUD):** Insert records (`INSERT`), update fields (`UPDATE`), and remove rows (`DELETE`).
*   **Data Types:** Work with text (`VARCHAR`, `TEXT`), numbers (`INT`, `DECIMAL`), and dates (`DATE`, `TIMESTAMP`).

### 2. SQL Intermediate Topics
*   **Advanced Joins:** Connect tables using `RIGHT JOIN`, `FULL OUTER JOIN`, `CROSS JOIN`, and `Self Joins`.
*   **Subqueries:** Write nested queries inside other queries (Scalar, Multi-row, and Correlated subqueries).
*   **CTEs (Common Table Expressions):** Define temporary result sets using the `WITH` clause to make complex queries readable and modular.
*   **Built-in Functions:** Manipulate strings (`CONCAT`, `SUBSTRING`), numbers (`ROUND`), and date arithmetic (`DATEADD`/`DATEDIFF`, `NOW`).
*   **Conditional Logic:** Implement "if-then" logic inside queries using `CASE WHEN ... THEN ... ELSE END`.
*   **Views:** Store complex queries as virtual tables for clean, simplified query access.
*   **Set Operators:** Combine results from multiple queries using `UNION`, `UNION ALL`, `INTERSECT`, and `EXCEPT`.
*   **Table Management (DDL):** Define and modify schemas using `CREATE TABLE`, `ALTER TABLE`, and `DROP TABLE`.
*   **Constraints:** Enforce data integrity rules using `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `NOT NULL`, and `CHECK`.

### 3. SQL Advanced Topics (System Design focus)
*   **Window Functions:** Run analytics across sliding row frames using `ROW_NUMBER()`, `RANK()`, `DENSE_RANK()`, `LEAD()`, and `LAG()`.
*   **Indexes & Optimization:** Analyze Query Execution Plans (`EXPLAIN ANALYZE`), build B-Tree and Composite indexes, and optimize query latency.
*   **Transactions & ACID:** Group operations into atomic units using `BEGIN TRANSACTION`, `COMMIT`, and `ROLLBACK`.
*   **Concurrency & Isolation Levels:** Master the 4 standard SQL isolation levels (`Read Uncommitted`, `Read Committed`, `Repeatable Read`, `Serializable`), understand transactional anomalies (Dirty Reads, Non-repeatable Reads, Phantom Reads, Write Skew), and learn concurrency models (`MVCC`, `2-Phase Locking`).
*   **Connection Pooling:** Optimize backend performance via connection pools (sizing, lifecycle, middleware like `PgBouncer` or `ProxySQL`).
*   **Stored Procedures, Functions, & Triggers:** Encapsulate database logic and automate actions when rows change.
*   **Recursive Queries:** Query hierarchical structures (e.g., org charts, folder hierarchies) using recursive CTEs.
*   **Database Normalization:** Standardize tables up to 3NF (Third Form) to eliminate data redundancy and anomalies.
*   **JSON in SQL:** Read, query, and index semi-structured JSON documents stored directly inside relational tables (e.g., PostgreSQL `jsonb`).

---

## 🔵 Part 2: The Complete NoSQL Roadmap
NoSQL databases offer schemaless data models optimized for horizontal scaling, low latency, and unstructured/semi-structured data.

### 1. NoSQL Basic Topics
*   **NoSQL Core Types:** Master the four paradigms: Document (MongoDB), Key-Value (Redis), Wide-Column (Cassandra), and Graph (Neo4j).
*   **Document Structures:** Understand JSON/BSON structures, nested objects, and arrays.
*   **Basic CRUD Operations:** Work with syntax equivalent to MongoDB's `insertOne()`, `find()`, `updateOne()`, and `deleteOne()`.
*   **Collections vs. Tables:** Learn why NoSQL maps collections to tables, and documents/keys to rows.
*   **Schemaless & Projections:** Leverage dynamic schemas and limit returned payloads using projection parameters.

### 2. NoSQL Intermediate Topics
*   **Embedded Documents vs. DB References:** Decide when to nest objects (denormalization) vs. referencing them via IDs (normalization).
*   **Aggregation Pipelines:** Run complex, multi-stage filtering, grouping, and transformations (e.g., `$match`, `$group`, `$sort`, `$unwind`).
*   **Basic Indexing:** Speed up document queries using Single-Field, Compound, and Multikey (array) indexes.
*   **CAP Theorem:** Understand the trade-offs between Consistency, Availability, and Partition Tolerance in distributed systems.
*   **BASE vs. ACID:** Explore Eventual Consistency models compared to strict ACID properties.
*   **TTL (Time-to-Live):** Auto-expire data (e.g., sessions, cache entries) using TTL indexes.

### 3. NoSQL Advanced Topics (System Design focus)
*   **Sharding & Partitioning:** Distribute data horizontally across clusters using range-based, hash-based, or directory-based sharding.
*   **Replication & Consensus:** Configure replica sets, understand primary-secondary failover, and learn consensus protocols (Raft, Paxos).
*   **Quorum & Tunable Consistency:** Tune consistency versus latency in distributed databases using Read/Write Quorums ($R + W > N$, e.g., Cassandra).
*   **Advanced Indexing:** Create Geospatial indexes (for location-based features) and Text search indexes.
*   **Single-Table Design (DynamoDB):** Master advanced DynamoDB modeling, modeling one-to-many and many-to-many relationships in a single physical table using Partition Keys (PK) and Sort Keys (SK).
*   **Transactions in NoSQL:** Perform ACID transactions across multiple documents/keys in modern NoSQL databases.
*   **Graph Querying:** Query deep networks of connected nodes using Cypher (Neo4j).
*   **Change Streams & Outbox Pattern:** Track database changes in real-time to trigger event-driven microservices.
*   **Vector Databases:** Learn how vector databases (e.g., Pinecone, Milvus, pgvector) store and search embeddings for modern AI search and RAG applications.

---

## 📈 Learning Progress Tracker

| Topic Level | SQL Files | NoSQL Files | Status |
| :--- | :--- | :--- | :--- |
| **🟢 Basics** | [SQL_01_Basics.md](file:///d:/system_design/SQL_NoSQL/SQL_01_Basics.md) | [NoSQL_01_Basics.md](file:///d:/system_design/SQL_NoSQL/NoSQL_01_Basics.md) | ✅ Done |
| **🟡 Intermediate** | [SQL_02_Intermediate.md](file:///d:/system_design/SQL_NoSQL/SQL_02_Intermediate.md) | [NoSQL_02_Intermediate.md](file:///d:/system_design/SQL_NoSQL/NoSQL_02_Intermediate.md) | ✅ Done |
| **🔴 Advanced** | [SQL_03_Advanced.md](file:///d:/system_design/SQL_NoSQL/SQL_03_Advanced.md) | [NoSQL_03_Advanced.md](file:///d:/system_design/SQL_NoSQL/NoSQL_03_Advanced.md) | ✅ Done |
