# 🟡 NoSQL Intermediate: Data Modeling, Aggregation Pipelines & Distributed Foundations

Building on the basics of CRUD and document structure, this guide tackles the intermediate skills that separate a junior from a mid-level backend engineer: mastering MongoDB's aggregation pipeline, making smart embedding vs. referencing decisions, building strategic indexes, and understanding the distributed theory (CAP, BASE) that governs all NoSQL databases.

---

## 🗺️ What This Guide Covers

```
    NoSQL Intermediate Topics
    ─────────────────────────────────────────────────────────────────────
     1. Data Modeling Patterns    →  Embedding vs. Referencing, 1:N, M:N
     2. Aggregation Pipeline      →  $match, $group, $sort, $unwind, $lookup
     3. Indexing Strategies       →  Single, Compound, Multikey, Partial
     4. CAP Theorem               →  Consistency vs. Availability trade-offs
     5. BASE vs. ACID             →  Eventual Consistency explained
     6. TTL Indexes               →  Automatic document expiration
    ─────────────────────────────────────────────────────────────────────
```

---

## 🛠️ The Extended Sample Schema

We expand our e-commerce schema to introduce `orders` and `reviews` as separate collections, demonstrating referencing patterns alongside the embedded `users` and `products` collections.

```javascript
// ── Collection: users ────────────────────────────────────────────────────────
{
  _id:        ObjectId("64a8f3b2c1d2e3f4a5b6c7d8"),
  username:   "alice_wonder",
  email:      "alice@example.com",
  age:        29,
  country:    "USA",
  is_premium: true,
  joined_at:  ISODate("2025-03-15T10:00:00Z"),
  address: { street: "123 Elm St", city: "Springfield", zip: "62701" },
  tags:       ["loyal", "newsletter"]
}

// ── Collection: products ─────────────────────────────────────────────────────
{
  _id:      ObjectId("64a8f3b2c1d2e3f4a5b6c7e9"),
  name:     "Mechanical Keyboard Pro",
  sku:      "KB-PRO-001",
  price:    NumberDecimal("149.99"),
  stock:    250,
  category: "Electronics",
  tags:     ["keyboard", "mechanical", "gaming"]
}

// ── Collection: orders ───────────────────────────────────────────────────────
{
  _id:        ObjectId("64b0f3b2c1d2e3f4a5b6c7f1"),
  user_id:    ObjectId("64a8f3b2c1d2e3f4a5b6c7d8"),  // ← Reference to users
  product_id: ObjectId("64a8f3b2c1d2e3f4a5b6c7e9"),  // ← Reference to products
  quantity:   2,
  total:      NumberDecimal("299.98"),
  status:     "delivered",
  ordered_at: ISODate("2026-01-10T14:22:00Z")
}

// ── Collection: reviews ──────────────────────────────────────────────────────
{
  _id:        ObjectId("64b1f3b2c1d2e3f4a5b6c800"),
  product_id: ObjectId("64a8f3b2c1d2e3f4a5b6c7e9"),  // ← Reference to products
  user_id:    ObjectId("64a8f3b2c1d2e3f4a5b6c7d8"),
  rating:     5,
  comment:    "Best keyboard I've ever used!",
  created_at: ISODate("2026-01-15T09:00:00Z")
}
```

---

## 1. Data Modeling Patterns: Embedding vs. Referencing

The most critical design decision in MongoDB (and all document databases) is whether to **embed** related data inside a document or **reference** it via an ID in a separate collection. There is no universal "right" answer — it depends entirely on your **read and write access patterns**.

### The Decision Framework

```
    ┌──────────────────────────────────────────────────────────────────────┐
    │              EMBED vs. REFERENCE DECISION TREE                       │
    └──────────────────────────────────────────────────────────────────────┘

    Is the data ALWAYS accessed together with the parent?
          │
          ├── YES → Does the nested data have BOUNDED growth?
          │              │
          │              ├── YES → ✅ EMBED (denormalize)
          │              │         e.g., address inside user, last 5 orders
          │              │
          │              └── NO  → ❌ REFERENCE (separate collection)
          │                        e.g., activity logs, notifications
          │
          └── NO  → Is the nested data shared by MANY parents?
                         │
                         ├── YES → ❌ REFERENCE (avoid data duplication)
                         │         e.g., products referenced from many orders
                         │
                         └── NO  → Either may work — optimize for reads
```

### Embedding (Denormalization)

Embed data inside the parent document when data is small, bounded, and always accessed together.

```javascript
// ✅ GOOD EMBED: Address inside user — always read together, never grows
{
  _id:      ObjectId("64a8..."),
  username: "alice_wonder",
  address: {                        // ← Embedded sub-document
    street: "123 Elm St",
    city:   "Springfield",
    zip:    "62701"
  }
}

// ✅ GOOD EMBED: Bucketed last 3 orders (BOUNDED array)
{
  _id:           ObjectId("64a8..."),
  username:      "alice_wonder",
  recent_orders: [                  // ← Max 3 elements, capped
    { order_id: "ORD-003", total: 215.00, status: "pending" },
    { order_id: "ORD-002", total: 89.50,  status: "delivered" }
  ]
}
```

**Advantages of Embedding:**
- Single document read → **no JOIN equivalent** (`$lookup`) needed
- **Atomic updates** — change parent and child in one operation
- **Faster reads** — everything in one disk seek

**Disadvantages:**
- Data **duplication** if the same data is shared across multiple documents
- **Document size cap** — 16 MB limit; unbounded arrays will hit this
- Updating embedded data is harder when it appears in many documents

---

### Referencing (Normalization)

Store a reference ID (usually an `ObjectId`) to link documents in separate collections — similar to a SQL foreign key.

```javascript
// ── Separate orders collection (referenced from users) ───────────────────────
{
  _id:        ObjectId("64b0f3b2..."),
  user_id:    ObjectId("64a8f3b2..."),   // ← Reference to users._id
  product_id: ObjectId("64a8f3b2..."),   // ← Reference to products._id
  quantity:   2,
  total:      NumberDecimal("299.98"),
  status:     "delivered"
}
```

**Advantages of Referencing:**
- **No data duplication** — one source of truth for the product document
- **Unbounded relationships** — a user can have millions of orders
- **Independent updates** — update a product price once, all orders see it on `$lookup`

**Disadvantages:**
- Requires `$lookup` (aggregation) to join — **extra database round-trip**
- **No atomic cross-collection updates** without multi-document transactions
- More complex queries

---

### 1:1 Relationship (Always Embed)

```javascript
// 1:1 — User and their profile are always read together → Embed
{
  _id:      ObjectId("64a8..."),
  username: "alice_wonder",
  profile: {               // ← Embed the 1:1 relationship
    bio:        "Tech enthusiast and coffee lover",
    avatar_url: "https://cdn.example.com/avatars/alice.jpg",
    website:    "https://alice.dev"
  }
}
```

---

### 1:N Relationship — Embed When Bounded, Reference When Unbounded

```javascript
// 1:N EMBED — A blog post with a small number of tags (bounded array)
{
  _id:   ObjectId("..."),
  title: "10 Tips for System Design Interviews",
  tags:  ["system-design", "career", "interviews"],  // ← Max ~20 tags, safe to embed
}

// 1:N REFERENCE — A user with potentially thousands of orders (unbounded)
// ❌ BAD: Don't embed order_ids as an ever-growing array inside the user document
// ✅ GOOD: Keep orders in their own collection with user_id as a reference field
{
  _id:     ObjectId("64b0..."),
  user_id: ObjectId("64a8..."),  // ← FK-style reference
  total:   NumberDecimal("149.99"),
  status:  "delivered"
}
```

---

### N:M (Many-to-Many) Relationship

N:M relationships can be modeled in two ways in MongoDB:

```javascript
// APPROACH 1: Array of embedded IDs (good when both sides are small)
// A student enrolled in many courses, a course has many students
{
  _id:        ObjectId("..."),
  name:       "Alice",
  course_ids: [                     // ← Array of ObjectIds
    ObjectId("course_001"),
    ObjectId("course_002"),
    ObjectId("course_003")
  ]
}

// APPROACH 2: Junction collection (like a SQL join table — good for scale)
// Allows storing extra metadata on the relationship (e.g., enrollment date, grade)
{
  _id:         ObjectId("..."),
  student_id:  ObjectId("..."),
  course_id:   ObjectId("..."),
  enrolled_at: ISODate("2026-01-05"),
  grade:       "A"
}
```

> [!IMPORTANT]
> The rule of thumb for N:M: if the **relationship itself has attributes** (e.g., enrollment date, grade, order quantity), you MUST use a junction collection. If it's a pure link with no attributes, an array of IDs can work if both sides remain small (<100 elements).

---

### Data Modeling Summary Table

| Relationship | Strategy | When to Use |
| :--- | :--- | :--- |
| **1:1** | Embed | Data is always read together |
| **1:N (bounded)** | Embed | < ~100 items, read together, rarely updated independently |
| **1:N (unbounded)** | Reference | Could grow indefinitely (orders, logs, notifications) |
| **N:M (small)** | Array of IDs in one collection | Simple link, no relationship metadata |
| **N:M (large / rich)** | Junction collection | Needs relationship attributes or either side is large |

---

## 2. Aggregation Pipeline

The **Aggregation Pipeline** is MongoDB's most powerful feature for data transformation and analytics. Data flows through a series of **stages** — each stage transforms the documents and passes them to the next.

```
    Documents → [$match] → [$group] → [$sort] → [$project] → [$limit] → Results
                    ↓           ↓          ↓           ↓           ↓
                 Filter      Group &    Order      Reshape     Cap count
                 early       compute    results    output
```

> [!TIP]
> Always place `$match` (filtering) as early as possible in the pipeline. It reduces the number of documents flowing into expensive stages like `$group` or `$lookup`, dramatically improving performance — especially if the `$match` filter uses an index.

---

### Stage 1: `$match` — Filter Documents

Filters the input documents to only pass those matching the condition. Identical in syntax to the `find()` filter. **Always put this first.**

```javascript
// Filter only delivered orders over $100
db.orders.aggregate([
  {
    $match: {
      status: "delivered",
      total:  { $gt: NumberDecimal("100.00") }
    }
  }
])
```

---

### Stage 2: `$group` — Group and Aggregate

Groups documents by a key and computes aggregated values within each group.

```javascript
// Syntax
{
  $group: {
    _id: "<expression>",         // The grouping key (required). Use null to group ALL docs
    <outputField>: { <accumulator>: <expression> }
  }
}
```

**Accumulator Operators:**

| Accumulator | Purpose |
| :--- | :--- |
| `$sum` | Total sum of a field (or `1` to count documents) |
| `$avg` | Average of a field |
| `$min` / `$max` | Minimum / maximum value |
| `$count` | Count of documents (MongoDB 5.0+) |
| `$push` | Accumulate values into an array |
| `$addToSet` | Accumulate unique values into an array |
| `$first` / `$last` | First / last value in the group (by sort order) |

```javascript
// Total revenue and order count per product
db.orders.aggregate([
  {
    $group: {
      _id:           "$product_id",       // group by product_id
      total_revenue: { $sum: "$total" },  // sum all totals in this group
      order_count:   { $sum: 1 },         // count documents in this group
      avg_order:     { $avg: "$total" }   // average order value
    }
  }
])

// Grand total revenue across ALL orders (null groups everything together)
db.orders.aggregate([
  {
    $group: {
      _id:           null,
      grand_revenue: { $sum: "$total" },
      total_orders:  { $sum: 1 }
    }
  }
])
```

---

### Stage 3: `$project` — Reshape Output Fields

Like a SELECT clause — includes, excludes, renames, and computes new fields.

```javascript
// Return only username and email, suppress _id
db.users.aggregate([
  {
    $project: {
      _id:      0,          // exclude _id
      username: 1,          // include username
      email:    1,          // include email
      // Computed new field: full name
      full_name: { $concat: ["$first_name", " ", "$last_name"] }
    }
  }
])

// Compute a discounted price in the output
db.products.aggregate([
  {
    $project: {
      name:             1,
      price:            1,
      discounted_price: { $multiply: ["$price", 0.9] }  // 10% off
    }
  }
])
```

---

### Stage 4: `$sort` — Order Results

```javascript
// Sort orders by total descending, then by ordered_at ascending
db.orders.aggregate([
  { $sort: { total: -1, ordered_at: 1 } }
])
```

> [!NOTE]
> A `$sort` stage placed **immediately after a `$match`** can use the same index that `$match` used — making it essentially "free." A `$sort` in the middle of a pipeline after `$group` must sort the full intermediate result in memory.

---

### Stage 5: `$limit` and `$skip`

```javascript
db.orders.aggregate([
  { $sort:  { ordered_at: -1 } },  // newest first
  { $skip:  10 },                   // skip first 10 (page 2)
  { $limit: 10 }                    // return only 10
])
```

---

### Stage 6: `$unwind` — Deconstruct an Array

`$unwind` takes a document with an array field and outputs **one document per array element**. Essential before grouping or filtering on array contents.

```javascript
// Before $unwind — one document with an array
// { _id: "p1", tags: ["keyboard", "mechanical", "gaming"] }

// After $unwind on "tags" — THREE documents, one per tag
// { _id: "p1", tags: "keyboard"   }
// { _id: "p1", tags: "mechanical" }
// { _id: "p1", tags: "gaming"     }
```

**Use case: count how many products belong to each tag**

```javascript
db.products.aggregate([
  { $unwind: "$tags" },              // flatten the tags array
  {
    $group: {
      _id:           "$tags",        // group by each individual tag
      product_count: { $sum: 1 }
    }
  },
  { $sort: { product_count: -1 } }  // most popular tags first
])
```

> [!WARNING]
> `$unwind` on a large array multiplies your document count dramatically. A collection of 1M documents each with a 50-element array becomes 50M intermediate documents. Always `$match` first to reduce the input set, and `$project` to remove unnecessary fields before unwinding.

---

### Stage 7: `$lookup` — Join Collections (Left Outer Join)

`$lookup` is MongoDB's equivalent of a SQL `LEFT JOIN`. It pulls matching documents from a foreign collection into an array field on the current document.

```javascript
// Basic $lookup syntax
{
  $lookup: {
    from:         "foreign_collection",  // the collection to join
    localField:   "local_field",         // field in the current document
    foreignField: "foreign_field",       // matching field in the foreign collection
    as:           "output_array_name"    // name of the new array field added
  }
}
```

**Example: Enrich each order with the full product document**

```javascript
db.orders.aggregate([
  // Step 1: Only look at delivered orders
  { $match: { status: "delivered" } },

  // Step 2: Join with the products collection on product_id
  {
    $lookup: {
      from:         "products",    // join from the products collection
      localField:   "product_id",  // orders.product_id
      foreignField: "_id",         // matches products._id
      as:           "product_info" // result stored as an array called product_info
    }
  },

  // Step 3: $lookup always returns an array — unwind it to get the object directly
  { $unwind: "$product_info" },

  // Step 4: Reshape the final output
  {
    $project: {
      _id:          1,
      total:        1,
      status:       1,
      product_name: "$product_info.name",
      product_sku:  "$product_info.sku"
    }
  }
])
```

> [!IMPORTANT]
> `$lookup` is expensive — it performs a collection scan on the `from` collection for each document in the pipeline (unless the `foreignField` is indexed). **Always ensure the `foreignField` has an index** (`_id` already has one by default). For very large datasets, consider whether a denormalized (embedded) design would avoid the join entirely.

---

### Stage 8: `$addFields` — Add or Override Fields

Adds new computed fields to documents without removing existing ones (unlike `$project`).

```javascript
// Add a "total_with_tax" field computed from the existing total
db.orders.aggregate([
  {
    $addFields: {
      total_with_tax: { $multiply: ["$total", 1.1] }  // 10% tax
    }
  }
])
```

---

### Stage 9: `$facet` — Multiple Sub-Pipelines in Parallel

`$facet` runs multiple independent sub-pipelines on the **same input documents** simultaneously, returning all results in a single response. Perfect for "search with facets" — simultaneously getting results AND category counts.

```javascript
// One query: get the filtered products AND their category breakdown AND total count
db.products.aggregate([
  { $match: { price: { $lte: NumberDecimal("200.00") } } },  // shared filter stage

  {
    $facet: {
      // Sub-pipeline 1: The actual product results (paginated)
      results: [
        { $sort:  { price: 1 } },
        { $limit: 10 },
        { $project: { name: 1, price: 1, category: 1 } }
      ],

      // Sub-pipeline 2: Count by category (for filter sidebar)
      by_category: [
        { $group: { _id: "$category", count: { $sum: 1 } } },
        { $sort:  { count: -1 } }
      ],

      // Sub-pipeline 3: Overall count for pagination
      total_count: [
        { $count: "total" }
      ]
    }
  }
])

// Result shape:
// {
//   results:     [ { name: "...", price: ... }, ... ],
//   by_category: [ { _id: "Electronics", count: 12 }, ... ],
//   total_count: [ { total: 47 } ]
// }
```

---

### Complete Pipeline Example: Sales Dashboard Query

```javascript
// Business question: "Show me the top 5 products by revenue in Q1 2026,
// along with each product's name and average rating."

db.orders.aggregate([
  // Stage 1: Filter to Q1 2026 delivered orders only
  {
    $match: {
      ordered_at: {
        $gte: ISODate("2026-01-01T00:00:00Z"),
        $lt:  ISODate("2026-04-01T00:00:00Z")
      },
      status: "delivered"
    }
  },

  // Stage 2: Aggregate revenue per product
  {
    $group: {
      _id:           "$product_id",
      total_revenue: { $sum: "$total" },
      order_count:   { $sum: 1 }
    }
  },

  // Stage 3: Sort by revenue descending, take top 5
  { $sort:  { total_revenue: -1 } },
  { $limit: 5 },

  // Stage 4: Join with products collection to get product name
  {
    $lookup: {
      from:         "products",
      localField:   "_id",
      foreignField: "_id",
      as:           "product"
    }
  },
  { $unwind: "$product" },

  // Stage 5: Join with reviews to compute avg rating
  {
    $lookup: {
      from:         "reviews",
      localField:   "_id",
      foreignField: "product_id",
      as:           "reviews"
    }
  },

  // Stage 6: Final shape
  {
    $project: {
      _id:           0,
      product_name:  "$product.name",
      sku:           "$product.sku",
      total_revenue: 1,
      order_count:   1,
      avg_rating:    { $avg: "$reviews.rating" }
    }
  }
])
```

---

## 3. Indexing Strategies

An **index** is a sorted data structure (B-Tree by default) that allows MongoDB to find documents matching a query without scanning the entire collection. Without an index, every query is a **COLLSCAN** (collection scan) — O(N) in complexity.

```
    WITHOUT INDEX (COLLSCAN):        WITH INDEX (IXSCAN):
    ┌───────────────────────┐        ┌───────────────────────┐
    │ Doc 1: email: a@x.com │        │  Index (sorted B-Tree) │
    │ Doc 2: email: b@y.com │ ───►   │  a@x.com → Doc 1 ptr  │
    │ Doc 3: email: c@z.com │  Scan  │  b@y.com → Doc 2 ptr  │
    │ Doc N: email: z@q.com │  ALL   │  c@z.com → Doc 3 ptr  │
    └───────────────────────┘        └───────────────────────┘
     Read N documents                 Read O(log N) index, jump directly
```

---

### Single-Field Index

The most basic index. Creates a sorted B-Tree on one field.

```javascript
// Create an ascending index on email (for fast lookups by email)
db.users.createIndex({ email: 1 })

// Create a unique index (enforces uniqueness + enables fast lookups)
db.users.createIndex({ email: 1 }, { unique: true })

// List all indexes on a collection
db.users.getIndexes()

// Drop an index (do NOT drop the _id index)
db.users.dropIndex({ email: 1 })
```

---

### Compound Index

An index on **multiple fields**. The order of fields matters — MongoDB can use a compound index for queries on the **leftmost prefix** of the indexed fields.

```javascript
// Create a compound index on (country, age)
db.users.createIndex({ country: 1, age: -1 })

// ✅ This query USES the index (matches leftmost prefix: country)
db.users.find({ country: "USA" })

// ✅ This query USES the index (matches full index: country + age)
db.users.find({ country: "USA", age: { $gt: 25 } })

// ❌ This query CANNOT use the index (skips the leftmost field)
db.users.find({ age: { $gt: 25 } })
```

> [!IMPORTANT]
> **The ESR Rule** for compound index field ordering:
> 1. **E**quality filters first (fields you query with `=`)
> 2. **S**ort fields second (fields used in `sort()`)
> 3. **R**ange filters last (fields with `$gt`, `$lt`, `$in`, etc.)
>
> Example: for a query like `{ country: "USA", age: { $gt: 25 } }` sorted by `username`, the ideal index is `{ country: 1, username: 1, age: 1 }`.

---

### Multikey Index (Array Fields)

When you create an index on a field that contains an **array**, MongoDB automatically creates a **multikey index** — it indexes each element of the array individually.

```javascript
// Index the tags array — MongoDB creates one index entry per tag per document
db.products.createIndex({ tags: 1 })

// ✅ Now this query uses the index efficiently
db.products.find({ tags: "mechanical" })

// ✅ $all also uses the multikey index (checks multiple index entries)
db.products.find({ tags: { $all: ["mechanical", "gaming"] } })
```

> [!NOTE]
> A compound index **cannot** have more than one multikey field. If both `field_a` and `field_b` are arrays, you cannot create a compound index `{ field_a: 1, field_b: 1 }`. MongoDB will throw an error.

---

### Partial Index

An index that only indexes documents meeting a **filter condition**. Smaller and more efficient than a full index when you only ever query a subset of documents.

```javascript
// Only index premium users — saves space if only 10% of users are premium
db.users.createIndex(
  { email: 1 },
  { partialFilterExpression: { is_premium: true } }
)

// Only index products with stock > 0 (no point indexing out-of-stock products)
db.products.createIndex(
  { category: 1, price: 1 },
  { partialFilterExpression: { stock: { $gt: 0 } } }
)
```

---

### Sparse Index

A sparse index only includes documents that **have the indexed field** (skips documents where the field is absent or `null`). Useful for optional fields.

```javascript
// Only index users who have a phone number (many users may not have one)
db.users.createIndex({ phone: 1 }, { sparse: true })
```

---

### Analyzing Query Performance with `explain()`

`explain("executionStats")` is the MongoDB equivalent of SQL's `EXPLAIN ANALYZE` — it shows you the query execution plan and critical performance metrics.

```javascript
// Run explain on a query to see if it uses an index
db.users.find({ country: "USA", age: { $gt: 25 } }).explain("executionStats")
```

**Key fields to look at in the output:**

| Field | What it Means | Good Sign |
| :--- | :--- | :--- |
| `winningPlan.stage` | The final operation type | `IXSCAN` (index scan) |
| `executionStats.totalDocsExamined` | Total documents MongoDB had to read | Should equal `nReturned` |
| `executionStats.nReturned` | Documents returned to the application | — |
| `executionStats.executionTimeMillis` | Total execution time in ms | As low as possible |
| `executionStats.totalKeysExamined` | Total index entries scanned | Should ≈ `nReturned` |

```
    ❌ BAD: stage: "COLLSCAN" → Full collection scan, no index used
       totalDocsExamined: 500,000, nReturned: 3  → Scanned 500k docs to find 3

    ✅ GOOD: stage: "IXSCAN" → Index used
       totalDocsExamined: 3, nReturned: 3  → Perfect, examined only what was needed
```

---

### Indexing Best Practices

```
    ✅ DO:
    ─────────────────────────────────────────────────────────────────
    • Index fields used in query filters, sort, and $lookup foreignField
    • Use compound indexes instead of multiple single-field indexes
    • Follow the ESR rule for compound index field ordering
    • Use partial indexes to reduce index size when only a subset is queried
    • Regularly review unused indexes with db.collection.aggregate([{$indexStats:{}}])

    ❌ DON'T:
    ─────────────────────────────────────────────────────────────────
    • Over-index — every index slows down writes (must be updated on insert/update/delete)
    • Index low-cardinality fields alone (e.g., a boolean is_active — only 2 values,
      index won't help much)
    • Index fields that are rarely queried
    • Forget to add an index to the $lookup foreignField — without it, $lookup
      does a full COLLSCAN on the joined collection for every document
```

---

## 4. CAP Theorem

The **CAP Theorem** (Brewer's Theorem, 2000) states that any distributed data store can provide at most **two** of the following three guarantees simultaneously:

```
                          ┌─────────────────────┐
                          │    CONSISTENCY (C)   │
                          │  Every read receives │
                          │  the most recent     │
                          │  write or an error   │
                          └──────────┬──────────┘
                                     │
                        ┌────────────┴────────────┐
                        │ Pick at most 2 of the 3 │
                        └────────────┬────────────┘
                   ┌─────────────────┴──────────────────┐
                   ▼                                      ▼
    ┌──────────────────────────┐      ┌────────────────────────────────┐
    │   AVAILABILITY (A)       │      │   PARTITION TOLERANCE (P)      │
    │  Every request receives  │      │  System continues to operate   │
    │  a response (no timeout) │      │  even when network messages    │
    │  — may not be latest     │      │  are dropped between nodes     │
    └──────────────────────────┘      └────────────────────────────────┘
```

### The Critical Insight: P is Mandatory

In real distributed systems, **network partitions always happen** — network cables fail, packets get dropped, data centers lose connectivity. Therefore, **Partition Tolerance (P) is not optional** — you must design for it.

This means the real trade-off is:
- **CP (Consistency + Partition Tolerance):** During a partition, the system returns errors or rejects requests rather than serving stale data.
- **AP (Availability + Partition Tolerance):** During a partition, the system continues serving requests but may return stale (outdated) data.

```
    ┌──────────────────────────────────────────────────────────────────────┐
    │  NETWORK PARTITION: Node A and Node B cannot communicate            │
    │                                                                      │
    │    Node A                           Node B                          │
    │  ┌────────┐                       ┌────────┐                        │
    │  │ User=  │  ~~~~ PARTITION ~~~~  │ User=  │                        │
    │  │ Alice  │ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗   │ Alice  │                        │
    │  │ age=30 │                       │ age=29 │  ← stale data          │
    │  └────────┘                       └────────┘                        │
    │                                                                      │
    │  CP Choice: Reject reads from Node B ("System unavailable")         │
    │  AP Choice: Serve stale data from Node B (age=29 instead of 30)     │
    └──────────────────────────────────────────────────────────────────────┘
```

### CP vs. AP System Examples

| System | Type | Behavior During Partition |
| :--- | :--- | :--- |
| **HBase** | CP | Returns errors to maintain consistency |
| **MongoDB** (default) | CP | Primary-only reads; replica reads may be stale |
| **Cassandra** | AP | Serves potentially stale data; prefers availability |
| **DynamoDB** (eventual) | AP | Serves stale data; eventually consistent reads |
| **DynamoDB** (strong) | CP | Consistent reads; higher latency |
| **ZooKeeper** | CP | Rejects requests during partition |
| **Couchbase** | AP | Continues serving, reconciles later |

> [!NOTE]
> Modern systems like **DynamoDB** and **MongoDB** are configurable — you can tune the consistency vs. availability trade-off per-request with settings like read preferences, write concern, and read concern levels. The CAP classification describes their **default** behavior.

### Why CAP Matters in System Design Interviews

```
    "This is a banking system — we need CP. We CANNOT serve stale balances.
     During a network partition, we'd rather reject the transaction than risk
     a double-spend or an incorrect balance being shown."

    "This is a social media feed — we prefer AP. It's fine if a user sees a post
     from 2 seconds ago rather than the absolute latest. Availability is more
     important than perfect consistency. We accept eventual consistency."
```

---

## 5. BASE vs. ACID

Most NoSQL databases follow the **BASE** model rather than the strict **ACID** guarantees of relational databases.

### ACID (SQL / Relational Databases)

| Property | What it Guarantees |
| :--- | :--- |
| **A**tomicity | Every operation in a transaction either fully succeeds or fully rolls back |
| **C**onsistency | Database moves from one valid state to another valid state |
| **I**solation | Concurrent transactions don't see each other's intermediate states |
| **D**urability | Once committed, data is permanently persisted (survives crashes) |

**ACID example — Bank Transfer:**
```sql
BEGIN TRANSACTION;
  UPDATE accounts SET balance = balance - 500 WHERE id = 'alice';  -- debit
  UPDATE accounts SET balance = balance + 500 WHERE id = 'bob';    -- credit
COMMIT;  -- Either BOTH happen, or NEITHER happens (Atomicity)
```

---

### BASE (NoSQL Distributed Databases)

| Property | What it Means |
| :--- | :--- |
| **B**asically **A**vailable | System guarantees availability — every request gets a response |
| **S**oft State | The system's state may change over time, even without new inputs (replication lag) |
| **E**ventual Consistency | Given enough time with no new updates, all replicas will converge to the same value |

**BASE example — Social Media Like Count:**
```
    User A clicks "Like" on Post X:
    → Primary node records: likes = 1001
    → Replica 1: still shows likes = 1000  ← stale for a few ms
    → Replica 2: still shows likes = 1000  ← stale for a few ms
    → After replication propagates (~5-50ms):
    → All replicas: likes = 1001           ← Eventually Consistent ✅
```

---

### ACID vs. BASE Comparison

```
    ┌──────────────────────────────────┐   ┌──────────────────────────────────┐
    │          ACID                    │   │          BASE                    │
    ├──────────────────────────────────┤   ├──────────────────────────────────┤
    │  Strong consistency              │   │  Eventual consistency            │
    │  Transactions roll back on fail  │   │  No automatic rollback           │
    │  Pessimistic locking             │   │  Optimistic, conflict resolution │
    │  Lower write throughput          │   │  Higher write throughput         │
    │  Vertical scaling focus          │   │  Horizontal scaling focus        │
    │  Best for: finance, ERP, orders  │   │  Best for: social, IoT, logging  │
    └──────────────────────────────────┘   └──────────────────────────────────┘
```

### Eventual Consistency Deep Dive

**Eventual Consistency** means that if no new updates are made to a data item, eventually all accesses to that item will return the last updated value.

```
    Timeline for a MongoDB Replica Set write:
    ──────────────────────────────────────────────────────────────────
    t=0ms:  Client writes { username: "alice", score: 100 }
            → PRIMARY receives and acknowledges the write
    t=5ms:  PRIMARY replicates to SECONDARY 1
            → SECONDARY 1 now has score: 100
    t=8ms:  PRIMARY replicates to SECONDARY 2
            → SECONDARY 2 now has score: 100
    ──────────────────────────────────────────────────────────────────
    During t=0 to t=8ms:
    → Reads from PRIMARY:   score = 100 ✅ (immediately consistent)
    → Reads from SECONDARY: score = 99  ⚠️ (stale — eventual consistency window)
    → After t=8ms:          score = 100 ✅ on ALL nodes (eventually consistent)
```

### Conflict Resolution in Eventually Consistent Systems

When two nodes accept conflicting writes during a partition, the system must reconcile them afterward. Common strategies:

| Strategy | How it Works | Example |
| :--- | :--- | :--- |
| **Last Write Wins (LWW)** | The write with the latest timestamp wins | DynamoDB default; simple but risks data loss |
| **Vector Clocks** | Track causality between writes; detect true conflicts | Amazon Dynamo (original paper) |
| **CRDTs** | Data structures that merge automatically without conflicts | Redis counters, collaborative editing |
| **Application Merge** | Application code merges conflicting versions | Shopping cart merging |

---

## 6. TTL (Time-To-Live) Indexes

A **TTL index** is a special single-field index on a **Date** field that automatically deletes documents after a specified duration. The MongoDB TTL monitor thread runs every 60 seconds and removes expired documents.

```
    Document expires when:  document.created_at + expireAfterSeconds < NOW()
```

### Use Cases for TTL Indexes

- **Session tokens** — auto-expire after 24 hours
- **OTP / verification codes** — expire after 10 minutes
- **Cache documents** — expire after 1 hour
- **Password reset tokens** — expire after 1 hour
- **Audit logs** — auto-purge after 90 days
- **Rate limiting buckets** — auto-reset each minute

---

### Creating a TTL Index

**Method 1: Expire documents N seconds after a Date field's value**

```javascript
// Sessions expire 86400 seconds (24 hours) after the "created_at" timestamp
db.sessions.createIndex(
  { created_at: 1 },
  { expireAfterSeconds: 86400 }
)

// Insert a session document
db.sessions.insertOne({
  user_id:    ObjectId("64a8f3b2..."),
  token:      "eyJhbGciOiJIUzI1NiJ9...",
  created_at: new Date()  // TTL clock starts from this value
})
// This document will be automatically deleted after 24 hours
```

**Method 2: Expire documents at a specific absolute time**

```javascript
// Expire documents at exactly the timestamp stored in the "expires_at" field
db.sessions.createIndex(
  { expires_at: 1 },
  { expireAfterSeconds: 0 }   // ← 0 means: expire at the exact date value
)

// Insert a document that expires at a specific time
db.sessions.insertOne({
  user_id:    ObjectId("64a8f3b2..."),
  token:      "abc123",
  expires_at: new Date(Date.now() + 10 * 60 * 1000)  // expires in 10 minutes
})
```

---

### Real-World TTL Patterns

```javascript
// ── OTP Verification Code (expires in 10 minutes) ─────────────────────────
db.otps.createIndex({ created_at: 1 }, { expireAfterSeconds: 600 })

db.otps.insertOne({
  user_id:    ObjectId("64a8f3b2..."),
  email:      "alice@example.com",
  code:       "847291",
  attempts:   0,
  created_at: new Date()
})

// ── Password Reset Token (expires in 1 hour) ─────────────────────────────
db.reset_tokens.createIndex({ created_at: 1 }, { expireAfterSeconds: 3600 })

db.reset_tokens.insertOne({
  user_id:    ObjectId("64a8f3b2..."),
  token:      "secure-random-token-here",
  used:       false,
  created_at: new Date()
})

// ── Rate Limiting Counter (resets every 60 seconds) ─────────────────────
db.rate_limits.createIndex({ window_start: 1 }, { expireAfterSeconds: 60 })

db.rate_limits.findOneAndUpdate(
  { user_id: ObjectId("64a8..."), endpoint: "/api/checkout" },
  {
    $inc:         { request_count: 1 },
    $setOnInsert: { window_start: new Date() }  // only set on first insert
  },
  { upsert: true, returnDocument: "after" }
)
```

> [!WARNING]
> TTL deletion is **not instantaneous**. The TTL monitor thread runs every **60 seconds**, so documents may live up to 60 seconds past their expiry time. Also, heavy replication or disk I/O can delay TTL processing. **Never rely on TTL for security-critical exact-second expiry** — always validate the expiry timestamp in your application code as well.

---

### TTL Index Limitations

| Limitation | Detail |
| :--- | :--- |
| **Single-field only** | TTL indexes cannot be compound indexes |
| **Must be a Date field** | The indexed field must contain a BSON Date (or an array of Dates) |
| **Capped collections** | TTL indexes are not supported on capped collections |
| **~60s delay** | Background thread runs every 60 seconds; deletion is not instant |
| **No conditional TTL** | You cannot set different TTLs per document based on a condition (use `expires_at` pattern instead) |

---

## 📝 Practice Exercises

### Exercise 1: Data Modeling Decision

**Question:** You are designing a blogging platform. Each article has an author (user), comments, and tags. There can be up to 10,000 comments on a popular article. How would you model this in MongoDB?

**Answer:**
```javascript
// articles collection — Tags embedded (bounded, always read with article)
{
  _id:           ObjectId("..."),
  title:         "How to Master System Design",
  content:       "...",
  author_id:     ObjectId("..."),              // ← Reference to users (shared)
  tags:          ["system-design", "backend"], // ← Embed (small, bounded)
  published_at:  ISODate("2026-01-15"),
  comment_count: 847                           // ← Denormalized count for display
}

// comments collection — Separate (unbounded, 10,000+ possible)
{
  _id:        ObjectId("..."),
  article_id: ObjectId("..."),  // ← Reference to articles
  user_id:    ObjectId("..."),  // ← Reference to users
  text:       "Great article!",
  likes:      42,
  created_at: ISODate("2026-01-16")
}
```
*Reasoning:* Author is a shared entity — reference it to avoid duplication. Tags are bounded and always displayed with the article — embed them. Comments are unbounded — separate collection to avoid the 16 MB document limit.

---

### Exercise 2: Aggregation Pipeline

**Question:** Write an aggregation pipeline to find the **top 3 countries by total revenue** from the `orders` collection (join with `users` for country).

**Answer:**
```javascript
db.orders.aggregate([
  { $match: { status: "delivered" } },
  {
    $lookup: {
      from:         "users",
      localField:   "user_id",
      foreignField: "_id",
      as:           "user"
    }
  },
  { $unwind: "$user" },
  {
    $group: {
      _id:           "$user.country",
      total_revenue: { $sum: "$total" },
      order_count:   { $sum: 1 }
    }
  },
  { $sort: { total_revenue: -1 } },
  { $limit: 3 },
  {
    $project: {
      _id:           0,
      country:       "$_id",
      total_revenue: 1,
      order_count:   1
    }
  }
])
```

---

### Exercise 3: Index Strategy

**Question:** Your most common query is: *"Find all in-stock products in a given category, sorted by price ascending."* What index should you create?

```javascript
db.products.find({ category: "Electronics", stock: { $gt: 0 } }).sort({ price: 1 })
```

**Answer:**
```javascript
// ESR Rule: Equality (category) → Sort (price) → Range (stock)
db.products.createIndex({ category: 1, price: 1, stock: 1 })

// Even better — partial index to exclude out-of-stock items entirely:
db.products.createIndex(
  { category: 1, price: 1 },
  { partialFilterExpression: { stock: { $gt: 0 } } }
)
```
*The partial index is smaller and faster because it never indexes out-of-stock products at all.*

---

### Exercise 4: CAP Theorem Application

**Question:** You are building a distributed inventory system for an e-commerce platform during Black Friday. Stock updates happen every second. Should you choose CP or AP?

**Answer:** **CP (Consistency + Partition Tolerance).**

During Black Friday, selling more items than are in stock (overselling) is a critical business problem — it leads to order cancellations and reputational damage. We cannot serve stale stock counts. During a network partition, we'd rather **reject the purchase request** (show "temporarily unavailable") than allow a double-sell. A system with `writeConcern: majority` and `readConcern: majority` in MongoDB would be appropriate here.

---

## 💡 NoSQL Intermediate Interview Tips

1. **Embed vs. Reference is the #1 NoSQL modeling question.** Always frame your answer around *access patterns*: "Will this data always be read together? Is the array bounded? Is the sub-entity shared?" — these three questions resolve 90% of modeling decisions.

2. **Know the aggregation stage order by heart:** `$match` → `$lookup` → `$unwind` → `$group` → `$sort` → `$project` → `$limit`. More importantly, know *why* order matters — early `$match` reduces documents for expensive stages.

3. **The ESR rule for compound indexes** is frequently tested. If asked to optimize a slow query, always check: is the equality field first? Is the sort field before the range field?

4. **CAP in interviews:** Never just recite the acronym — explain the *practical implication*. "In a banking system I'd choose CP because..." shows far more depth than "CP means Consistency and Partition Tolerance."

5. **BASE isn't "eventually wrong"** — clarify that eventual consistency typically resolves within milliseconds to seconds. It's a valid trade-off for high-availability, high-throughput systems, not a design flaw.

6. **TTL gotcha — the 60-second delay:** Interviewers love testing whether you know TTL deletion is not instantaneous. Mention you always validate token/session expiry in application code as well, treating the TTL as a background cleanup mechanism, not a security gate.
