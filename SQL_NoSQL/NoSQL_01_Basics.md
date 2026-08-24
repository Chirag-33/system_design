# 🔵 NoSQL Basics: MongoDB, Document Stores & Core Concepts

NoSQL ("Not Only SQL") databases abandon the rigid relational model to offer flexible schemas, horizontal scalability, and high-speed reads/writes for modern distributed systems. This guide covers the 4 core NoSQL paradigms and provides a deep dive into **MongoDB**, the most popular document database.

---

## 🗺️ The 4 Core NoSQL Paradigms

NoSQL is not a single technology — it is a **family of database paradigms**, each optimized for a different data shape and access pattern.

```
                   ┌──────────────────────────────────────────────────────────┐
                   │              THE 4 NoSQL PARADIGMS                       │
                   └──────────────────────────────────────────────────────────┘
    ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
    │  📄 DOCUMENT     │  │  🔑 KEY-VALUE     │  │  📊 WIDE-COLUMN  │  │  🕸️  GRAPH        │
    │                  │  │                  │  │                  │  │                  │
    │  MongoDB         │  │  Redis           │  │  Apache          │  │  Neo4j           │
    │  CouchDB         │  │  DynamoDB        │  │  Cassandra       │  │  Amazon Neptune  │
    │  Firestore       │  │  Memcached       │  │  HBase           │  │  ArangoDB        │
    │                  │  │                  │  │  ScyllaDB        │  │                  │
    │  ─────────────── │  │  ─────────────── │  │  ─────────────── │  │  ─────────────── │
    │  Data stored as  │  │  Data stored as  │  │  Data stored as  │  │  Data stored as  │
    │  self-describing │  │  simple key →    │  │  rows with       │  │  nodes, edges,   │
    │  JSON/BSON docs  │  │  value pairs     │  │  dynamic columns │  │  and properties  │
    │                  │  │                  │  │                  │  │                  │
    │  ─────────────── │  │  ─────────────── │  │  ─────────────── │  │  ─────────────── │
    │  Best for:       │  │  Best for:       │  │  Best for:       │  │  Best for:       │
    │  User profiles   │  │  Caching         │  │  Time-series     │  │  Social networks │
    │  Catalogs        │  │  Sessions        │  │  IoT logs        │  │  Fraud detection │
    │  CMS             │  │  Rate limiting   │  │  Analytics       │  │  Recommendation  │
    └──────────────────┘  └──────────────────┘  └──────────────────┘  └──────────────────┘
```

### Paradigm Comparison Table

| Feature | Document (MongoDB) | Key-Value (Redis) | Wide-Column (Cassandra) | Graph (Neo4j) |
| :--- | :--- | :--- | :--- | :--- |
| **Data Model** | Nested JSON/BSON documents | Plain key → value | Rows with sparse columns | Nodes & edges |
| **Schema** | Flexible (schemaless) | None | Partially flexible | Flexible |
| **Query Power** | Rich (filters, aggregations) | Only by key | Limited (primary/sort key) | Cypher (graph traversal) |
| **Scalability** | Horizontal (sharding) | Horizontal (cluster) | Massive horizontal | Vertical (mostly) |
| **Consistency** | Configurable | Configurable | Eventual (tunable) | ACID |
| **Best Access Pattern** | Rich document queries | Low-latency key lookups | Append-heavy writes | Relationship traversal |
| **Write Performance** | Good | Excellent | Excellent | Moderate |

---

## 🆚 NoSQL vs. SQL: The Core Trade-off

```
    ┌──────────────────────────────────┐   ┌──────────────────────────────────┐
    │          SQL (Relational)        │   │        NoSQL (Non-Relational)    │
    ├──────────────────────────────────┤   ├──────────────────────────────────┤
    │  Fixed schema (ALTER TABLE)      │   │  Flexible / schemaless           │
    │  Tables, rows, columns           │   │  Documents, collections, fields  │
    │  JOIN-heavy queries              │   │  Denormalized / embedded data    │
    │  Vertical scaling (scale-up)     │   │  Horizontal scaling (scale-out)  │
    │  Strong ACID guarantees          │   │  BASE (eventual consistency)     │
    │  Complex relationships (FK)      │   │  Flat or nested structures       │
    │  Best for structured data        │   │  Best for semi-structured data   │
    └──────────────────────────────────┘   └──────────────────────────────────┘
```

> [!NOTE]
> The choice is not "SQL **vs** NoSQL" — it is "SQL **or** NoSQL for **this specific** use case." Many production systems use **both**: PostgreSQL for transactional records and MongoDB or Redis for user profiles, sessions, and flexible catalog data.

---

## 🏗️ MongoDB Foundations

### The Conceptual Mapping: MongoDB vs. SQL

| SQL Concept | MongoDB Equivalent | Description |
| :--- | :--- | :--- |
| Database | **Database** | Logical container of collections |
| Table | **Collection** | A group of related documents |
| Row / Record | **Document** | A single JSON/BSON object |
| Column | **Field** | A key-value pair inside a document |
| Primary Key | **`_id`** field | Unique identifier, auto-assigned as `ObjectId` |
| Index | **Index** | Exists in both; same performance purpose |
| `JOIN` | **Embedded document** or `$lookup` | Data is usually embedded, not joined |

### JSON vs. BSON

MongoDB stores data as **BSON** (Binary JSON), which is a binary-encoded superset of JSON.

```
         JSON (Human-Readable)                BSON (MongoDB's Storage Format)
    ┌────────────────────────────┐        ┌────────────────────────────────────┐
    │ {                          │        │  Binary encoded with:              │
    │   "name": "Alice",         │  ───►  │  • Extra data types (ObjectId,     │
    │   "age": 30,               │        │    Date, Decimal128, BinData)      │
    │   "active": true           │        │  • Length-prefixed for fast scan   │
    │ }                          │        │  • Supports int32, int64 natively  │
    └────────────────────────────┘        └────────────────────────────────────┘
```

**Extra BSON Data Types (beyond JSON):**

| BSON Type | Shell Notation | Use Case |
| :--- | :--- | :--- |
| ObjectId | `ObjectId("...")` | Default `_id`, 12 bytes, globally unique + time-sortable |
| Date | `ISODate("2026-01-01")` | Proper timestamp (stored as int64 milliseconds since epoch) |
| Int32 | `NumberInt(42)` | Explicit 32-bit integer |
| Int64 | `NumberLong(9007199)` | Explicit 64-bit integer |
| Decimal128 | `NumberDecimal("19.99")` | High-precision decimal (financial values) |
| Binary | `BinData(...)` | Raw binary data (encrypted fields, images) |

> [!IMPORTANT]
> The **16 MB document size limit** is one of the most critical MongoDB constraints. A single BSON document cannot exceed 16 MB. This hard limit drives key document design decisions — unbounded growing arrays (e.g., appending every event to one document) are a dangerous anti-pattern.

---

## 🛠️ The Sample Schema

To run queries, we will use an e-commerce MongoDB schema with two collections: `users` and `products`. Notice how related data is **embedded** inside the document itself, unlike SQL where it would require separate tables and JOINs.

```javascript
// ── Collection: users ────────────────────────────────────────────────────────
{
  _id: ObjectId("64a8f3b2c1d2e3f4a5b6c7d8"),
  username:    "alice_wonder",
  email:       "alice@example.com",
  age:         29,
  country:     "USA",
  is_premium:  true,
  joined_at:   ISODate("2025-03-15T10:00:00Z"),

  // Embedded sub-document (instead of a SQL foreign key JOIN)
  address: {
    street: "123 Elm St",
    city:   "Springfield",
    zip:    "62701"
  },

  // Array of embedded objects (instead of a SQL order_items table)
  orders: [
    { order_id: "ORD-001", total: 149.99, status: "delivered" },
    { order_id: "ORD-002", total: 89.50,  status: "shipped"   }
  ],

  // Array of scalar values (tags)
  tags: ["loyal", "newsletter", "beta-tester"]
}

// ── Collection: products ─────────────────────────────────────────────────────
{
  _id:      ObjectId("64a8f3b2c1d2e3f4a5b6c7e9"),
  name:     "Mechanical Keyboard Pro",
  sku:      "KB-PRO-001",
  price:    NumberDecimal("149.99"),
  stock:    250,
  category: "Electronics",
  ratings:  [5, 4, 5, 3, 5],
  specs: {
    brand:      "KeyTech",
    switch_type:"Cherry MX Red",
    backlit:    true
  }
}
```

---

## 1. CRUD Operations — Create

### `insertOne()` — Insert a Single Document
Inserts one document into a collection. MongoDB auto-generates `_id` as an `ObjectId` if not provided.

```javascript
// Insert a new user
db.users.insertOne({
  username:   "bob_builder",
  email:      "bob@example.com",
  age:        35,
  country:    "UK",
  is_premium: false,
  joined_at:  new Date(),
  address: {
    street: "10 Downing St",
    city:   "London",
    zip:    "SW1A 2AA"
  },
  orders: [],
  tags:   ["new-user"]
})

// Return value confirms the inserted _id:
// { acknowledged: true, insertedId: ObjectId("64b9...") }
```

### `insertMany()` — Insert Multiple Documents
Inserts an array of documents in one atomic batch operation.

```javascript
// Insert multiple products at once
db.products.insertMany([
  {
    name:     "Wireless Mouse",
    sku:      "MS-W-001",
    price:    NumberDecimal("39.99"),
    stock:    500,
    category: "Electronics",
    ratings:  []
  },
  {
    name:     "USB-C Hub",
    sku:      "HUB-C-004",
    price:    NumberDecimal("59.99"),
    stock:    150,
    category: "Accessories",
    ratings:  [4, 5]
  }
])

// { acknowledged: true, insertedCount: 2, insertedIds: { 0: ObjectId("..."), 1: ObjectId("...") } }
```

> [!NOTE]
> By default, `insertMany()` is **ordered** — it stops at the first error. Pass `{ ordered: false }` to attempt all inserts and collect all errors at the end, maximizing throughput in batch imports.

---

## 2. CRUD Operations — Read

### `find()` — Query Multiple Documents
Returns a cursor of all matching documents. Calling `.toArray()` or iterating the cursor yields the results.

```javascript
// Get ALL users (no filter = match everything — use with caution on large collections)
db.users.find({})

// Get all users from the USA
db.users.find({ country: "USA" })

// Get all premium users from the USA
db.users.find({ country: "USA", is_premium: true })
```

### `findOne()` — Query a Single Document
Returns the **first** document that matches the filter, or `null` if none found.

```javascript
// Find a user by their exact email
db.users.findOne({ email: "alice@example.com" })

// Find a user by their ObjectId (the most common single-document lookup)
db.users.findOne({ _id: ObjectId("64a8f3b2c1d2e3f4a5b6c7d8") })
```

---

## 3. Filtering & Query Operators

MongoDB's query language uses **operator objects** prefixed with `$` to express conditions beyond simple equality.

### Comparison Operators

| Operator | Meaning | SQL Equivalent |
| :--- | :--- | :--- |
| `$eq` | Equal to (default for `field: value`) | `= value` |
| `$ne` | Not equal to | `!= value` |
| `$gt` | Greater than | `> value` |
| `$gte` | Greater than or equal to | `>= value` |
| `$lt` | Less than | `< value` |
| `$lte` | Less than or equal to | `<= value` |
| `$in` | Value is in a list | `IN (val1, val2, ...)` |
| `$nin` | Value is NOT in a list | `NOT IN (val1, val2, ...)` |

```javascript
// Find products priced between $20 and $100 (inclusive)
db.products.find({
  price: { $gte: NumberDecimal("20.00"), $lte: NumberDecimal("100.00") }
})

// Find users older than 25
db.users.find({ age: { $gt: 25 } })

// Find products in the "Electronics" or "Accessories" category
db.products.find({ category: { $in: ["Electronics", "Accessories"] } })

// Find all products NOT in the "Electronics" category
db.products.find({ category: { $nin: ["Electronics"] } })
```

### Logical Operators

```javascript
// $and — all conditions must be true (implicit when multiple fields are listed)
// Find premium users from either USA or Canada
db.users.find({
  $and: [
    { is_premium: true },
    { country: { $in: ["USA", "Canada"] } }
  ]
})

// $or — at least one condition must be true
// Find users who are either premium OR from the UK
db.users.find({
  $or: [
    { is_premium: true },
    { country: "UK" }
  ]
})

// $not — negates a condition (used inside a field expression)
// Find products that are NOT priced above $100
db.products.find({
  price: { $not: { $gt: NumberDecimal("100.00") } }
})

// $nor — none of the conditions are true
// Find users who are neither premium NOR from the USA
db.users.find({
  $nor: [
    { is_premium: true },
    { country: "USA" }
  ]
})
```

> [!NOTE]
> Writing `{ field1: A, field2: B }` is an **implicit** `$and`. You only need an explicit `$and` array when you need to apply **multiple conditions to the same field** (e.g., range checks on the same field, or to combine `$or` groups).

### Element & Type Operators

```javascript
// $exists — check if a field is present in the document
// Find all users who have an "address" field defined
db.users.find({ address: { $exists: true } })

// Find all products that do NOT have a "discount" field
db.products.find({ discount: { $exists: false } })

// $type — filter by BSON data type (by name or number code)
// Find documents where "age" is stored as a number (double or int)
db.users.find({ age: { $type: "number" } })
db.users.find({ age: { $type: ["int", "double"] } })
```

---

## 4. Projections — Selecting Fields

A **projection** controls which fields MongoDB returns in query results — similar to `SELECT col1, col2` in SQL. This reduces network bandwidth and memory usage.

```
    Full Document                    Projection { username: 1, email: 1 }
    ┌──────────────────────────┐     ┌───────────────────────────────┐
    │ _id: ObjectId("64a...")  │     │ _id: ObjectId("64a...")       │
    │ username: "alice_wonder" │ ──► │ username: "alice_wonder"      │
    │ email: "alice@..."       │     │ email: "alice@..."            │
    │ age: 29                  │     └───────────────────────────────┘
    │ country: "USA"           │     (age, country, orders... omitted)
    │ is_premium: true         │
    │ orders: [...]            │
    └──────────────────────────┘
```

### Rules for Projections

*   **Inclusion (`1`):** Specify `field: 1` for fields you **want**. All other fields are excluded (except `_id`).
*   **Exclusion (`0`):** Specify `field: 0` for fields you **don't want**. All other fields are included.
*   **You cannot mix inclusion and exclusion** in the same projection (the one exception: you can always explicitly exclude `_id` alongside inclusions).

```javascript
// INCLUSION projection — only return username and email
// _id is returned by default unless explicitly excluded
db.users.find({ country: "USA" }, { username: 1, email: 1 })
// Result: { _id: ObjectId("..."), username: "alice_wonder", email: "alice@..." }

// Exclude _id explicitly alongside inclusions
db.users.find({ country: "USA" }, { username: 1, email: 1, _id: 0 })
// Result: { username: "alice_wonder", email: "alice@..." }

// EXCLUSION projection — return everything EXCEPT orders and tags
db.users.find({ country: "USA" }, { orders: 0, tags: 0 })
```

> [!WARNING]
> **Never** use `db.collection.find({})` without a projection in production on large collections. Fetching full large documents (especially those with large embedded arrays) massively increases network I/O and slows down your application. Always project only what you need.

---

## 5. Sorting, Limiting & Pagination

### `sort()` — Order Results

*   `1` = Ascending (A → Z, 0 → 9)
*   `-1` = Descending (Z → A, 9 → 0)

```javascript
// Sort products by price ascending (cheapest first)
db.products.find({}).sort({ price: 1 })

// Sort users by age descending, then by username ascending (multi-sort)
db.users.find({}).sort({ age: -1, username: 1 })
```

### `limit()` — Cap Results

```javascript
// Get the top 5 most expensive products
db.products.find({}).sort({ price: -1 }).limit(5)
```

### `skip()` — Offset for Pagination

```javascript
// Page 1 (first 10 results)
db.products.find({}).sort({ price: 1 }).skip(0).limit(10)

// Page 2 (next 10 results)
db.products.find({}).sort({ price: 1 }).skip(10).limit(10)

// Page 3
db.products.find({}).sort({ price: 1 }).skip(20).limit(10)
```

> [!WARNING]
> **The `skip()` Performance Trap:** `skip(N)` forces MongoDB to scan through and discard the first `N` documents before returning results. At large offsets (e.g., `skip(10000)`), this becomes extremely slow even with indexes. For high-traffic paginated APIs, prefer **cursor-based pagination**: record the `_id` or sort field of the last document seen, then filter from that point: `db.products.find({ _id: { $gt: lastSeenId } }).limit(10)`. This is O(1) instead of O(N).

---

## 6. CRUD Operations — Update

Update operations require two arguments: a **filter** (which documents to update) and an **update document** (what to change). Always use **update operators** — never pass a raw document as the second argument (that replaces the whole document).

### Update Operators Reference

| Operator | Action |
| :--- | :--- |
| `$set` | Set a field's value (or create the field if it doesn't exist) |
| `$unset` | Remove a field from the document |
| `$inc` | Increment (or decrement with negative value) a numeric field |
| `$mul` | Multiply a numeric field by a factor |
| `$rename` | Rename a field |
| `$min` | Update field only if the new value is **less than** the current value |
| `$max` | Update field only if the new value is **greater than** the current value |
| `$currentDate` | Set field to the current date/timestamp |

### `updateOne()` — Update First Matching Document

```javascript
// Update Alice's email address
db.users.updateOne(
  { email: "alice@example.com" },       // filter
  { $set: { email: "alice@newdomain.com" } } // update
)

// Make Alice a premium user AND update her country, in one operation
db.users.updateOne(
  { username: "alice_wonder" },
  { $set: { is_premium: true, country: "Canada" } }
)

// Increment a product's stock by 100 units
db.products.updateOne(
  { sku: "KB-PRO-001" },
  { $inc: { stock: 100 } }
)

// Decrement stock by 1 (after a purchase)
db.products.updateOne(
  { sku: "KB-PRO-001" },
  { $inc: { stock: -1 } }
)

// Remove the "discount" field from a specific product
db.products.updateOne(
  { sku: "MS-W-001" },
  { $unset: { discount: "" } }
)
```

### `updateMany()` — Update All Matching Documents

```javascript
// Set all users from the USA to have is_premium: false (batch reset)
db.users.updateMany(
  { country: "USA" },
  { $set: { is_premium: false } }
)

// Add a "loyalty_points" field (starting at 0) to every user that doesn't have it
db.users.updateMany(
  { loyalty_points: { $exists: false } },
  { $set: { loyalty_points: 0 } }
)
```

> [!CAUTION]
> Just like SQL's `UPDATE` without `WHERE`, running `db.collection.updateMany({}, { ... })` with an empty filter `{}` modifies **every document** in the collection. Always double-check your filter before running updates in production.

### `replaceOne()` — Full Document Replacement
Replaces the **entire document** (except `_id`) with a new object. Use only when you intentionally want to swap the whole document.

```javascript
// Replace Bob's entire document (all existing fields are lost and replaced)
db.users.replaceOne(
  { username: "bob_builder" },
  {
    username:   "bob_builder",
    email:      "bob@newplace.com",
    age:        36,
    country:    "UK",
    is_premium: true,
    joined_at:  new Date()
  }
)
```

> [!WARNING]
> `replaceOne()` is a destructive operation. Fields present in the old document but absent in the replacement object will be permanently **deleted**. Almost always prefer `updateOne()` with `$set` unless full replacement is the intent.

### The `upsert` Option
If no document matches the filter, `upsert: true` will **insert** the update document as a new document instead of doing nothing.

```javascript
// If a product with this SKU exists, update its price. If not, insert it.
db.products.updateOne(
  { sku: "HEADSET-X1" },
  { $set: { name: "Gaming Headset X1", price: NumberDecimal("79.99"), stock: 75, category: "Audio" } },
  { upsert: true }
)
```

---

## 7. CRUD Operations — Delete

### `deleteOne()` — Delete First Matching Document

```javascript
// Delete a single user by their ObjectId
db.users.deleteOne({ _id: ObjectId("64a8f3b2c1d2e3f4a5b6c7d8") })

// Delete the first product with zero stock
db.products.deleteOne({ stock: 0 })
```

### `deleteMany()` — Delete All Matching Documents

```javascript
// Delete all non-premium users who haven't placed any orders
db.users.deleteMany({ is_premium: false, orders: { $size: 0 } })

// Danger zone: delete EVERYTHING in a collection
db.products.deleteMany({})
```

> [!CAUTION]
> `db.collection.deleteMany({})` permanently removes all documents from the collection but **leaves the collection and its indexes intact**. To remove the collection entirely (documents + indexes + metadata), use `db.collection.drop()`.

---

## 8. Querying Arrays & Embedded Documents

One of MongoDB's most powerful features is natively querying into **nested arrays and sub-documents** without any JOIN.

### Querying Nested Fields (Dot Notation)

Use `"parent.child"` dot notation to query into embedded sub-documents.

```javascript
// Find all users who live in London (querying the nested address sub-document)
db.users.find({ "address.city": "London" })

// Find all users with a delivered order (querying into the orders array of objects)
db.users.find({ "orders.status": "delivered" })
```

### Array Query Operators

| Operator | Purpose |
| :--- | :--- |
| `$all` | Array must contain **all** specified values |
| `$size` | Array has **exactly** this many elements |
| `$elemMatch` | At least one array element matches **all** specified conditions |

```javascript
// Find users who have BOTH "loyal" AND "beta-tester" tags (array contains all)
db.users.find({ tags: { $all: ["loyal", "beta-tester"] } })

// Find users with exactly 2 orders
db.users.find({ orders: { $size: 2 } })

// $elemMatch — the critical array operator for matching multiple conditions
// against the SAME array element.
// Find users with at least one order that is BOTH "shipped" AND over $100
db.users.find({
  orders: {
    $elemMatch: {
      status: "shipped",
      total:  { $gt: 100 }
    }
  }
})
```

> [!IMPORTANT]
> **`$elemMatch` vs. multiple field conditions on arrays:**
>
> ```javascript
> // WITHOUT $elemMatch — finds users where orders array has SOME element with
> // status = "shipped" AND SOME (possibly different) element with total > 100
> db.users.find({ "orders.status": "shipped", "orders.total": { $gt: 100 } })
>
> // WITH $elemMatch — finds users where THE SAME single order element
> // has BOTH status = "shipped" AND total > 100
> db.users.find({ orders: { $elemMatch: { status: "shipped", total: { $gt: 100 } } } })
> ```
> This distinction is a **classic interview question**. Without `$elemMatch`, conditions on different array element fields are evaluated independently.

---

## 9. Array Modification Operators

These operators are used inside update operations to modify arrays without reading and rewriting the entire array.

| Operator | Action |
| :--- | :--- |
| `$push` | Append an element to an array |
| `$addToSet` | Append only if the element doesn't already exist (like a set) |
| `$pull` | Remove all elements matching a condition |
| `$pullAll` | Remove all elements matching an exact list of values |
| `$pop` | Remove first (`-1`) or last (`1`) element of an array |
| `$` (positional) | Update the **first** array element that matched the query filter |

```javascript
// $push — Add a new order to alice's orders array
db.users.updateOne(
  { username: "alice_wonder" },
  { $push: { orders: { order_id: "ORD-003", total: 215.00, status: "pending" } } }
)

// $push with $each — Push multiple elements at once
db.users.updateOne(
  { username: "alice_wonder" },
  { $push: { tags: { $each: ["vip", "sale-2026"] } } }
)

// $addToSet — Add "newsletter" tag only if it's not already there (prevents duplicates)
db.users.updateOne(
  { username: "alice_wonder" },
  { $addToSet: { tags: "newsletter" } }
)

// $pull — Remove ALL ratings of 1 from a product's ratings array
db.products.updateOne(
  { sku: "KB-PRO-001" },
  { $pull: { ratings: 1 } }
)

// $pullAll — Remove specific exact values from an array
db.users.updateOne(
  { username: "alice_wonder" },
  { $pullAll: { tags: ["new-user", "beta-tester"] } }
)

// $pop — Remove the last element of the orders array (1 = last, -1 = first)
db.users.updateOne(
  { username: "alice_wonder" },
  { $pop: { orders: 1 } }
)

// $ (Positional Operator) — Update a specific matching array element
// Change the status of Alice's "ORD-002" order to "delivered"
db.users.updateOne(
  { username: "alice_wonder", "orders.order_id": "ORD-002" }, // filter must identify the element
  { $set: { "orders.$.status": "delivered" } }               // $ refers to the first matched element
)
```

---

## 10. System Design: When to Use MongoDB?

### ✅ Choose MongoDB When:
*   Data is **hierarchical or has variable structure** (e.g., product catalogs with different specs per category — a keyboard has `switch_type`, a monitor has `resolution_hz`).
*   You need **high write throughput** with horizontal scalability (sharding across commodity hardware).
*   Data that is **read together should be stored together** (e.g., a user profile with their last 10 orders, addresses, and preferences — all in one document fetch, no JOINs).
*   Your **schema evolves frequently** — adding new fields per-document is instant and doesn't require DDL migrations.
*   **Content management systems**, **event logging**, **user profiles**, **IoT sensor data**, **real-time feeds**.

### ❌ Avoid MongoDB When:
*   You need **complex multi-collection transactions** at scale (while MongoDB supports multi-document ACID transactions since v4.0, they are expensive and Mongo is not optimized for them).
*   Data is **highly relational with many cross-entity JOIN queries** — reporting-heavy, analytics systems with `GROUP BY` across many normalized tables are still faster in PostgreSQL.
*   You require **strict schema enforcement** at the database level (financial ledgers, compliance-regulated data).

### ⚠️ Key Anti-Patterns to Avoid

```
    ❌ UNBOUNDED GROWING ARRAY ANTI-PATTERN
    ─────────────────────────────────────────────────────────────────────
    // BAD: Appending every event to a single document's array
    {
      _id: "user-123",
      activity_log: [
        { action: "login",    ts: ISODate("2025-01-01") },
        { action: "purchase", ts: ISODate("2025-01-02") },
        // ... potentially thousands of entries ...  ← Will hit 16 MB limit!
      ]
    }

    ✅ CORRECT APPROACH: Use a separate "activity_logs" collection
    {
      _id: ObjectId("..."),
      user_id:  "user-123",          ← Reference to the user
      action:   "purchase",
      ts:       ISODate("2025-01-02")
    }
    ─────────────────────────────────────────────────────────────────────

    ❌ USING STRINGS FOR MONETARY VALUES
    { price: "149.99" }   ← String: no arithmetic, no range queries

    ✅ CORRECT: Use NumberDecimal for exact monetary precision
    { price: NumberDecimal("149.99") }
    ─────────────────────────────────────────────────────────────────────

    ❌ QUERYING WITHOUT INDEXES ON LARGE COLLECTIONS
    db.users.find({ email: "alice@example.com" })  // Full collection scan (COLLSCAN)

    ✅ CORRECT: Create an index on frequently queried fields
    db.users.createIndex({ email: 1 }, { unique: true })
```

---

## 📝 Practice Exercises

### Exercise 1: CRUD Basics
**Question:** Write a MongoDB query to find all products in the "Electronics" category with a price less than $50, returning only the `name`, `sku`, and `price` fields (no `_id`).

**Answer:**
```javascript
db.products.find(
  { category: "Electronics", price: { $lt: NumberDecimal("50.00") } },
  { name: 1, sku: 1, price: 1, _id: 0 }
)
```

### Exercise 2: Array Query with `$elemMatch`
**Question:** Find all users who have at least one order with status `"delivered"` AND a total greater than `$100`.

**Answer:**
```javascript
db.users.find({
  orders: {
    $elemMatch: {
      status: "delivered",
      total:  { $gt: 100 }
    }
  }
})
```
*Explanation:* Without `$elemMatch`, the two conditions could match on different array elements. `$elemMatch` guarantees both conditions apply to the **same** array element.

### Exercise 3: Updating an Array Element
**Question:** For the user with `username: "alice_wonder"`, update the order with `order_id: "ORD-001"` to have a status of `"archived"`.

**Answer:**
```javascript
db.users.updateOne(
  { username: "alice_wonder", "orders.order_id": "ORD-001" },
  { $set: { "orders.$.status": "archived" } }
)
```

### Exercise 4: Upsert
**Question:** A script receives a product with `sku: "WEBCAM-4K"`. If it exists in the database, update its `stock` to `200`. If it doesn't exist, insert it with `name: "4K Webcam"`, `price: NumberDecimal("89.99")`, `stock: 200`, and `category: "Peripherals"`.

**Answer:**
```javascript
db.products.updateOne(
  { sku: "WEBCAM-4K" },
  {
    $set: {
      name:     "4K Webcam",
      price:    NumberDecimal("89.99"),
      stock:    200,
      category: "Peripherals"
    }
  },
  { upsert: true }
)
```

---

## 💡 MongoDB Interview Tips

1.  **`$elemMatch` is a must-know:** Interviewers regularly test the difference between querying an array without `$elemMatch` (independent field conditions) and with it (co-located field conditions on the same element). Be able to explain it with a concrete example.

2.  **Know the 16 MB limit:** Always mention the document size limit when discussing MongoDB schema design. It is the primary reason you avoid unbounded arrays and why the "Bucket Pattern" (grouping events into monthly/daily documents with a count cap) exists.

3.  **`$set` vs. full replacement:** Explain that `updateOne({ filter }, { field: value })` without an operator key **replaces the whole document** (a common beginner mistake). You must always use `{ $set: { field: value } }`.

4.  **Cursor-based vs. `skip()`-based pagination:** Know why `skip()` is a performance trap for high-page-number pagination and how to implement cursor-based pagination using `_id: { $gt: lastSeenId }`.

5.  **NoSQL vs. SQL choice questions:** Frame your answer around **access patterns, not data shape**. Ask: *"How will this data be read?"* If data is always read together, embed it. If it's queried independently across many records, separate it.

6.  **`insertMany` `ordered: false`:** For bulk inserts where partial success is acceptable (e.g., importing a CSV with some duplicates on a unique index), `{ ordered: false }` prevents one failure from blocking the rest.
