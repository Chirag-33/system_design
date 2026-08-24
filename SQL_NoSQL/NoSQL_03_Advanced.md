# 🔴 NoSQL Advanced: Sharding, Replication, Consistency & Distributed Architecture

This guide covers the NoSQL topics that appear in senior engineering and system design interviews — horizontal sharding, replication protocols, quorum-based consistency (Cassandra), DynamoDB single-table design, multi-document transactions, change data capture, graph databases, and vector databases. These are the concepts that bridge NoSQL querying skill with production-grade distributed systems engineering.

---

## 🗺️ What This Guide Covers

```
    NoSQL Advanced Topics (System Design Focus)
    ─────────────────────────────────────────────────────────────────────
     1. Sharding & Partitioning       →  Hash, Range, Directory-based
     2. Replication & Consensus       →  Replica Sets, Raft, Paxos
     3. Quorum & Tunable Consistency  →  R + W > N, Cassandra model
     4. Advanced Indexing             →  Geospatial, Text Search
     5. Single-Table Design (DynamoDB)→  PK/SK patterns, GSI, LSI
     6. Transactions in NoSQL         →  Multi-document ACID, 2PC
     7. Graph Querying (Neo4j/Cypher) →  Node/edge traversal
     8. Change Streams & Outbox       →  CDC, event-driven microservices
     9. Vector Databases              →  Embeddings, ANN search, RAG
    ─────────────────────────────────────────────────────────────────────
```

---

## 1. Sharding & Partitioning

**Sharding** is the technique of splitting a large dataset horizontally across multiple independent database nodes called **shards**. Each shard holds a distinct subset of the data. Together, all shards hold the complete dataset.

```
    WITHOUT SHARDING (Single Node):     WITH SHARDING (3 Shards):
    ┌─────────────────────────────┐     ┌────────────┐ ┌────────────┐ ┌────────────┐
    │         products            │     │  Shard 1   │ │  Shard 2   │ │  Shard 3   │
    │  10 million documents       │ ──► │  Docs 1-3M │ │  Docs 3-6M │ │  Docs 6-10M│
    │  Single server bottleneck   │     │  Node A    │ │  Node B    │ │  Node C    │
    │  Can't scale horizontally   │     └────────────┘ └────────────┘ └────────────┘
    └─────────────────────────────┘
                                         Reads/Writes distributed across 3 servers
```

A **shard key** is the field (or combination of fields) MongoDB uses to decide which shard a document belongs to. **Choosing the right shard key is the most critical decision in a sharded system.**

---

### Strategy 1: Hash-Based Sharding

MongoDB hashes the shard key value and distributes documents based on the hash. The result is a **uniform, random distribution** across shards.

```
    Document: { user_id: "alice_12345", ... }
    hash("alice_12345") = 0x7A3F...
    hash value → Shard 2

    Document: { user_id: "bob_67890", ... }
    hash("bob_67890") = 0x1B9C...
    hash value → Shard 1
```

```javascript
// Enable sharding on a database
sh.enableSharding("ecommerce")

// Shard the users collection using a hashed shard key on _id
sh.shardCollection("ecommerce.users", { _id: "hashed" })

// Shard the orders collection using a hashed user_id
sh.shardCollection("ecommerce.orders", { user_id: "hashed" })
```

**✅ Pros:** Even data distribution — avoids hot spots. Good for write-heavy workloads.

**❌ Cons:** Range queries across the shard key are **scatter-gather** — must query ALL shards and merge results. No locality for sequential data.

---

### Strategy 2: Range-Based Sharding

Documents are distributed based on **ranges of the shard key value**. Documents with similar shard key values are stored on the same shard (locality).

```
    Shard Key: order_date
    ┌─────────────────────────────────────────────────────────────────────┐
    │  Shard 1: order_date < 2024-01-01   (older orders)                 │
    │  Shard 2: 2024-01-01 ≤ order_date < 2025-01-01  (2024 orders)     │
    │  Shard 3: order_date ≥ 2025-01-01   (recent orders)               │
    └─────────────────────────────────────────────────────────────────────┘
```

**✅ Pros:** Efficient range queries — `find({ order_date: { $gte: start, $lte: end } })` hits only 1 shard.

**❌ Cons:** **Hot spot risk** — all new writes go to the most recent range shard (Shard 3 in the example). One shard becomes overloaded (monotonically increasing keys like timestamps or auto-increment IDs cause this).

---

### Strategy 3: Directory-Based (Zone) Sharding

Documents are assigned to shards based on a **lookup table (directory)** that maps shard key ranges to specific shards. MongoDB's implementation is called **Zone Sharding**.

```javascript
// Tag shards to geographic zones
sh.addShardTag("shard-us-east",  "US")
sh.addShardTag("shard-eu-west",  "EU")
sh.addShardTag("shard-ap-south", "APAC")

// Route documents to zones based on the country field
sh.addTagRange(
  "ecommerce.users",
  { country: "USA" },    { country: "USZ" },  // All US country codes
  "US"
)
sh.addTagRange(
  "ecommerce.users",
  { country: "DEU" },    { country: "GBZ" },  // All EU country codes
  "EU"
)
```

**✅ Pros:** Geographic data locality (GDPR compliance — EU user data stays in EU shards). Compliance-driven routing.

**❌ Cons:** Complex to set up and maintain the directory mapping. Uneven distribution if zones have different traffic volumes.

---

### The Shard Key Selection Rules

```
    ✅ GOOD SHARD KEY PROPERTIES:
    ─────────────────────────────────────────────────────────────────
    • High Cardinality: Many distinct values (not a boolean or status field)
    • Even Distribution: Values occur with roughly equal frequency
    • Not Monotonically Increasing: Avoid auto-increment IDs or timestamps
      as sole shard key (causes write hot spot on last chunk)
    • Matches Query Patterns: Queries should include the shard key
      to be routed to a single shard (targeted query)

    ❌ BAD SHARD KEY CHOICES:
    ─────────────────────────────────────────────────────────────────
    • { is_active: 1 }        — Only 2 values, terrible cardinality
    • { status: 1 }           — Few values: "pending", "shipped", etc.
    • { created_at: 1 }       — Monotonically increasing → write hot spot
    • { _id: 1 } (range)      — ObjectId is monotonically increasing
    • { country: 1 } alone    — Skewed: USA >> all other countries
```

---

### Sharding Architecture: The Query Router (mongos)

In a sharded MongoDB cluster, the **mongos** router sits between the application and the shards. It routes queries to the correct shard(s) using the **config servers** (which store the chunk map).

```
    Application
        │
        ▼
    ┌─────────┐         ┌─────────────────┐
    │  mongos  │ ──────► │  Config Servers │ (stores chunk-to-shard mapping)
    │ (Router) │         └─────────────────┘
    └─────────┘
        │
        ├─────────────────────────────────────┐
        ▼                                     ▼
    ┌─────────┐                          ┌─────────┐
    │ Shard 1 │                          │ Shard 2 │   ...
    │ (Replica│                          │ (Replica│
    │  Set)   │                          │  Set)   │
    └─────────┘                          └─────────┘
```

> [!IMPORTANT]
> **Targeted Query vs. Scatter-Gather:**
> - **Targeted query** (includes shard key in filter): mongos routes to exactly 1 shard. Fast.
> - **Scatter-gather query** (no shard key in filter): mongos broadcasts to ALL shards, collects and merges results. Expensive — performance degrades linearly with shard count.

---

## 2. Replication & Consensus

**Replication** is the process of copying data to multiple nodes (replicas) to achieve:
1. **High Availability** — if the primary node fails, a replica takes over automatically
2. **Read Scalability** — route read traffic to replicas to offload the primary
3. **Disaster Recovery** — replicas in different data centers protect against regional failures

### MongoDB Replica Set

A MongoDB **Replica Set** consists of:
- **1 Primary** — the only node that accepts write operations
- **1–N Secondaries** — replicate data from the primary's oplog (operation log)
- **Optional Arbiter** — votes in elections but holds no data (tie-breaker)

```
    ┌────────────────────────────────────────────────────────────────────┐
    │                    MONGODB REPLICA SET                             │
    │                                                                    │
    │   Application                                                      │
    │       │ Writes                     Reads (optional)                │
    │       ▼                                │                          │
    │  ┌──────────┐  ── oplog ──►  ┌──────────────┐                    │
    │  │ PRIMARY  │  ── oplog ──►  │  SECONDARY 1 │                    │
    │  │          │                │  (async)     │                    │
    │  └──────────┘                └──────────────┘                    │
    │       │                                                            │
    │       └── oplog ──────────►  ┌──────────────┐                    │
    │                              │  SECONDARY 2 │                    │
    │                              │  (async)     │                    │
    │                              └──────────────┘                    │
    └────────────────────────────────────────────────────────────────────┘
```

**Automatic Failover:** If the primary becomes unreachable, the secondaries hold an **election** to choose a new primary. This typically completes in **10-30 seconds**.

---

### Write Concern & Read Preference

MongoDB lets you tune the consistency-availability trade-off per-operation using **Write Concern** and **Read Preference**.

**Write Concern** — how many nodes must acknowledge a write before it's considered successful:

```javascript
// Write concern: w:1 (default) — Acknowledge when primary receives it
db.orders.insertOne({ ... }, { writeConcern: { w: 1 } })

// Write concern: w:"majority" — Wait until >50% of nodes have the write
// Slower but guarantees the write survives a primary failover
db.orders.insertOne({ ... }, { writeConcern: { w: "majority", wtimeout: 5000 } })

// Write concern: w:0 — Fire and forget (no acknowledgment)
// Fastest but no durability guarantee — use only for high-throughput logging
db.analytics_events.insertOne({ ... }, { writeConcern: { w: 0 } })
```

**Read Preference** — which nodes to route read queries to:

```javascript
// primary (default) — Always read from primary (strongly consistent)
db.users.find({ ... }).readPref("primary")

// primaryPreferred — Read from primary, fall back to secondary if primary unavailable
db.users.find({ ... }).readPref("primaryPreferred")

// secondary — Always read from a secondary (may return stale data)
// Use for reporting/analytics that can tolerate slightly old data
db.analytics.find({ ... }).readPref("secondary")

// nearest — Read from the node with the lowest network latency
db.products.find({ ... }).readPref("nearest")
```

---

### Consensus Protocols: Raft & Paxos

When a primary fails, the replicas must agree on which node becomes the new primary. This agreement process is called **consensus** and must work correctly even when some nodes are unreachable.

#### Raft (Used by MongoDB, etcd, CockroachDB)

Raft is designed to be **understandable** — it breaks consensus into three sub-problems:

```
    RAFT LEADER ELECTION:
    ──────────────────────────────────────────────────────────────────
    1. Nodes start as FOLLOWERS. If no heartbeat from leader → CANDIDATE.
    2. Candidate increments its TERM counter and sends RequestVote RPCs.
    3. Each node votes for the first candidate it hears from (per term).
    4. First candidate to get MAJORITY votes becomes the new LEADER.
    5. Leader sends periodic heartbeats to prevent new elections.

    Key property: Only a node with the most up-to-date log can win.
    This prevents a stale node from becoming leader and losing writes.
    ──────────────────────────────────────────────────────────────────
```

**Raft guarantees:**
- **Safety:** At most one leader per term
- **Liveness:** A leader will eventually be elected (given enough non-faulty nodes)
- **Log matching:** All committed entries will eventually be on all nodes

#### Paxos (Used by Google Chubby, Apache Zookeeper historically)

Paxos is the classical consensus algorithm — theoretically elegant but notoriously hard to implement correctly. It has two phases:

```
    PAXOS PHASES:
    ─────────────────────────────────────────────────────────────────
    Phase 1 — PREPARE:
      Proposer sends "Prepare(n)" to majority of Acceptors
      Acceptors respond with their highest seen proposal number
      Proposer picks a value and proceeds to Phase 2

    Phase 2 — ACCEPT:
      Proposer sends "Accept(n, value)" to majority of Acceptors
      Acceptors accept if they haven't promised to a higher n
      If majority accepts → VALUE IS COMMITTED (consensus reached)
    ─────────────────────────────────────────────────────────────────
```

| Property | Raft | Paxos |
| :--- | :--- | :--- |
| **Understandability** | ✅ Designed for clarity | ❌ Notoriously complex |
| **Leader Election** | Explicit, term-based | Implicit (any node can propose) |
| **Log Replication** | Strongly sequential | Less ordered |
| **Used In** | MongoDB, etcd, Consul | ZooKeeper (ZAB), Google Chubby |

> [!NOTE]
> In practice, most modern distributed systems have moved toward Raft over Paxos due to its clarity and easier correct implementation. Multi-Paxos (with a stable leader) and Raft are functionally equivalent in their guarantees — Raft just makes the flow more explicit.

---

## 3. Quorum & Tunable Consistency (Cassandra Model)

Apache Cassandra takes a fundamentally different approach to consistency than MongoDB. Rather than a single primary, Cassandra is **leaderless** — any node can accept reads and writes. Consistency is configured per-request using a **quorum** formula.

### The Quorum Formula: R + W > N

```
    N = Total number of replica nodes for a given piece of data
    W = Number of replicas that must acknowledge a WRITE
    R = Number of replicas that must respond to a READ

    For STRONG CONSISTENCY: R + W > N
    (The read quorum and write quorum overlap → at least 1 node has the latest data)
```

**Example with N=3 (3 replicas):**

```
    ┌────────────────────────────────────────────────────────────────────┐
    │  N=3 Replica Nodes                                                 │
    │  ┌──────────┐   ┌──────────┐   ┌──────────┐                      │
    │  │  Node 1  │   │  Node 2  │   │  Node 3  │                      │
    │  │ value=10 │   │ value=10 │   │ value=9  │  ← not yet updated   │
    │  └──────────┘   └──────────┘   └──────────┘                      │
    │                                                                    │
    │  Write: W=2 → Nodes 1 and 2 acknowledge → Write complete         │
    │  Read:  R=2 → Nodes 1 and 2 respond → Both return 10 ✅          │
    │                                                                    │
    │  R + W = 2 + 2 = 4 > N=3 → STRONG CONSISTENCY ✅                │
    └────────────────────────────────────────────────────────────────────┘
```

### Cassandra Consistency Levels

| Level | W or R | Behavior |
| :--- | :--- | :--- |
| `ANY` | 1 (write) | Write to at least 1 node (even a hinted handoff) — weakest |
| `ONE` | 1 | Read/write from 1 replica — fast, eventual consistency |
| `TWO` | 2 | Read/write from 2 replicas |
| `QUORUM` | ceil(N/2)+1 | Majority of replicas — **strong consistency** (with QUORUM reads) |
| `LOCAL_QUORUM` | ceil(N/2)+1 in DC | Quorum within the local data center only |
| `ALL` | N | All replicas must respond — slowest, strongest consistency |

```
    Common Cassandra tuning patterns for N=3:
    ──────────────────────────────────────────────────────────────────
    Strong Consistency:    W=QUORUM(2), R=QUORUM(2) → 2+2=4>3 ✅
    High Write Throughput: W=ONE(1),   R=ALL(3)    → 1+3=4>3 ✅ (reads slow)
    High Read Throughput:  W=ALL(3),   R=ONE(1)    → 3+1=4>3 ✅ (writes slow)
    Eventual Consistency:  W=ONE(1),   R=ONE(1)    → 1+1=2<3 ❌ (no guarantee)
    ──────────────────────────────────────────────────────────────────
```

> [!IMPORTANT]
> **Hinted Handoff:** If a target node is down during a write, Cassandra writes the data to a healthy node that "hints" it will forward the data to the target when it comes back online. This is how Cassandra achieves high availability for writes even when target nodes are unavailable.

---

### PACELC Extension to CAP

PACELC (2012) extends the CAP theorem to also consider the **latency vs. consistency** trade-off even when there is **no partition**:

```
    If Partition (P):  Choose Availability (A) vs. Consistency (C)  [= CAP]
    Else (E):          Choose Latency (L) vs. Consistency (C)

    Cassandra: PA/EL — Prefers Availability during partition, Latency when healthy
    HBase:     PC/EC — Prefers Consistency in both cases
    MongoDB:   PC/EC — Prefers Consistency (primary reads)
    DynamoDB:  PA/EL — Prefers Availability and Low Latency (eventual reads)
```

---

## 4. Advanced Indexing: Geospatial & Text Search

### Geospatial Indexes — `2dsphere`

MongoDB's `2dsphere` index enables queries on **GeoJSON geometry** — points, lines, polygons. Essential for location-based features: "find all restaurants within 2 km."

```javascript
// Create a 2dsphere index on the location field
db.restaurants.createIndex({ location: "2dsphere" })

// Documents store coordinates as GeoJSON Point [longitude, latitude]
db.restaurants.insertOne({
  name:     "The Pasta House",
  cuisine:  "Italian",
  location: {
    type:        "Point",
    coordinates: [-73.9857, 40.7484]  // [longitude, latitude] — NYC
  }
})
```

**`$near` — Find documents sorted by proximity to a point:**

```javascript
// Find all restaurants within 2km of Times Square, sorted by distance (nearest first)
db.restaurants.find({
  location: {
    $near: {
      $geometry: {
        type:        "Point",
        coordinates: [-73.9851, 40.7580]  // Times Square [lng, lat]
      },
      $maxDistance: 2000  // in meters
    }
  }
})
```

**`$geoWithin` — Find documents within a polygon (e.g., a delivery zone):**

```javascript
// Find all restaurants inside a defined delivery zone polygon
db.restaurants.find({
  location: {
    $geoWithin: {
      $geometry: {
        type: "Polygon",
        coordinates: [[     // Outer ring of the polygon
          [-74.0059, 40.7128],  // SW corner
          [-73.9712, 40.7128],  // SE corner
          [-73.9712, 40.7580],  // NE corner
          [-74.0059, 40.7580],  // NW corner
          [-74.0059, 40.7128]   // Close the ring
        ]]
      }
    }
  }
})
```

---

### Text Search Indexes

A **text index** enables full-text search on string fields — word tokenization, stemming, and stop word removal.

```javascript
// Create a text index on name and description fields
db.products.createIndex({ name: "text", description: "text" })

// Search for documents containing "mechanical" or "keyboard"
db.products.find({ $text: { $search: "mechanical keyboard" } })

// Search for an exact phrase
db.products.find({ $text: { $search: "\"Cherry MX Red\"" } })

// Exclude a word: find "keyboard" but NOT "membrane"
db.products.find({ $text: { $search: "keyboard -membrane" } })

// Sort results by relevance score
db.products.find(
  { $text: { $search: "mechanical keyboard" } },
  { score: { $meta: "textScore" } }
).sort({ score: { $meta: "textScore" } })
```

> [!NOTE]
> MongoDB text search is **basic full-text search** — good for simple use cases. For production-grade search with advanced features like faceted filtering, autocomplete, and ML-based relevance ranking, use dedicated search engines like **Elasticsearch** or **MongoDB Atlas Search** (built on Lucene).

---

## 5. Single-Table Design (DynamoDB)

**DynamoDB** is AWS's managed key-value and document database. Unlike MongoDB, DynamoDB is **schema-free but access-pattern-driven** — you design your data model around your queries, not your entities. The most powerful technique is **Single-Table Design (STD)**: storing all entities (users, orders, products) in **one physical table** using a generic `PK` and `SK`.

### Core DynamoDB Concepts

| Concept | Description |
| :--- | :--- |
| **Table** | A flat collection of items |
| **Item** | A single data record (equivalent to a MongoDB document) |
| **Partition Key (PK)** | The primary key — determines which partition stores the item |
| **Sort Key (SK)** | Optional secondary key — items with the same PK are sorted by SK |
| **GSI** | Global Secondary Index — alternate PK/SK combination for different query patterns |
| **LSI** | Local Secondary Index — alternate SK for the same PK, more restricted |

```
    ┌────────────────────────────────────────────────────────────────────────────────┐
    │                    DynamoDB Single-Table Design                               │
    │  Table: ecommerce                                                             │
    │  ────────────────────────────────────────────────────────────────────────     │
    │  PK                SK              Type    Attributes                         │
    │  USER#alice        PROFILE         user    name, email, country, joined_at    │
    │  USER#alice        ORDER#ORD-001   order   total, status, ordered_at          │
    │  USER#alice        ORDER#ORD-002   order   total, status, ordered_at          │
    │  PRODUCT#KB-001    METADATA        product name, price, stock, category       │
    │  PRODUCT#KB-001    REVIEW#R-001    review  rating, comment, user_id           │
    │  PRODUCT#KB-001    REVIEW#R-002    review  rating, comment, user_id           │
    └────────────────────────────────────────────────────────────────────────────────┘
```

### Modeling Relationships in Single-Table Design

```javascript
// 1:1 — Get a user's profile
// Query: PK = "USER#alice", SK = "PROFILE"
{
  PK:        "USER#alice",
  SK:        "PROFILE",
  type:      "user",
  name:      "Alice Wonder",
  email:     "alice@example.com",
  joined_at: "2025-03-15"
}

// 1:N — Get all orders for a user
// Query: PK = "USER#alice", SK begins_with "ORDER#"
{
  PK:         "USER#alice",
  SK:         "ORDER#ORD-001",
  type:       "order",
  total:      299.98,
  status:     "delivered",
  ordered_at: "2026-01-10"
}

// N:M — Get all reviews for a product
// Query: PK = "PRODUCT#KB-001", SK begins_with "REVIEW#"
{
  PK:      "PRODUCT#KB-001",
  SK:      "REVIEW#R-001",
  type:    "review",
  user_id: "USER#alice",
  rating:  5,
  comment: "Best keyboard ever!"
}
```

---

### DynamoDB Access Patterns

```javascript
// Pattern 1: Get a user profile (point lookup — O(1))
const params = {
  TableName: "ecommerce",
  Key: {
    PK: { S: "USER#alice" },
    SK: { S: "PROFILE" }
  }
}

// Pattern 2: Get all orders for a user (range query on SK)
const params = {
  TableName: "ecommerce",
  KeyConditionExpression: "PK = :pk AND begins_with(SK, :prefix)",
  ExpressionAttributeValues: {
    ":pk":     { S: "USER#alice" },
    ":prefix": { S: "ORDER#" }
  }
}

// Pattern 3: Get orders in a date range (SK is sortable)
// SK format: "ORDER#2026-01-10T14:22:00Z" (ISO date string makes SK sortable)
const params = {
  TableName: "ecommerce",
  KeyConditionExpression: "PK = :pk AND SK BETWEEN :start AND :end",
  ExpressionAttributeValues: {
    ":pk":    { S: "USER#alice" },
    ":start": { S: "ORDER#2026-01-01" },
    ":end":   { S: "ORDER#2026-03-31" }
  }
}
```

---

### Global Secondary Index (GSI)

A GSI creates an alternate PK/SK on the same table, enabling **entirely different access patterns** without needing multiple tables.

```
    Main Table: PK=USER#alice, SK=ORDER#ORD-001
    GSI (StatusIndex): PK=status, SK=ordered_at

    This enables the query: "Get all orders with status='pending', sorted by date"
    → Main table PK cannot answer this (it requires scanning the full table)
    → GSI can answer this efficiently
```

```javascript
// GSI-based query: Get all delivered orders across all users, sorted by date
const params = {
  TableName:              "ecommerce",
  IndexName:              "StatusDateIndex",   // the GSI name
  KeyConditionExpression: "#s = :status",
  ExpressionAttributeNames:  { "#s": "status" },
  ExpressionAttributeValues: { ":status": { S: "delivered" } },
  ScanIndexForward: false  // newest first
}
```

> [!IMPORTANT]
> **The single biggest mistake in DynamoDB design:** designing your data model first and then figuring out queries later (the "SQL mindset"). In DynamoDB, you must **start with your access patterns** and work backwards to the key design. List every query your application needs, then design PKs, SKs, and GSIs to satisfy all of them in O(1) or O(log N).

---

## 6. Transactions in NoSQL

### MongoDB Multi-Document ACID Transactions

MongoDB supports **multi-document ACID transactions** since version 4.0. They work similarly to SQL transactions but come with performance overhead and are best used sparingly.

```javascript
// Start a session for the transaction
const session = await client.startSession()

try {
  session.startTransaction({
    readConcern:  { level: "snapshot" },  // Reads see a consistent snapshot
    writeConcern: { w: "majority" }       // Writes acknowledged by majority
  })

  // Operation 1: Deduct stock from the product
  await db.collection("products").updateOne(
    { _id: productId, stock: { $gte: quantity } },  // check stock atomically
    { $inc: { stock: -quantity } },
    { session }
  )

  // Operation 2: Create the order document
  await db.collection("orders").insertOne(
    {
      user_id:    userId,
      product_id: productId,
      quantity:   quantity,
      total:      NumberDecimal("299.98"),
      status:     "confirmed",
      ordered_at: new Date()
    },
    { session }
  )

  // Operation 3: Update user's order count
  await db.collection("users").updateOne(
    { _id: userId },
    { $inc: { order_count: 1 } },
    { session }
  )

  // All 3 operations succeed → commit
  await session.commitTransaction()
  console.log("Order placed successfully!")

} catch (error) {
  // Any operation fails → rollback ALL 3
  await session.abortTransaction()
  console.error("Transaction failed, rolled back:", error)
} finally {
  await session.endSession()
}
```

> [!WARNING]
> MongoDB multi-document transactions have **significant overhead** compared to single-document operations:
> - They hold write locks across all affected documents for the transaction duration
> - Maximum transaction runtime is **60 seconds** (default)
> - They require a replica set or sharded cluster (not standalone)
> - **Use them sparingly** — if you find yourself needing frequent cross-collection transactions, reconsider your data model (embedding might eliminate the need)

---

### Two-Phase Commit (2PC) — The Manual Approach

Before MongoDB 4.0 transactions, engineers implemented atomicity manually using the **Two-Phase Commit (2PC)** pattern. This is still relevant in distributed systems that span multiple services or databases.

```
    PHASE 1 — PREPARE:
    ──────────────────────────────────────────────────────────────────
    Coordinator → All Participants: "Can you commit this transaction?"
    Each Participant: Persists changes to a write-ahead log, responds "YES" or "NO"
    If ALL respond YES → Proceed to Phase 2
    If ANY respond NO  → Abort

    PHASE 2 — COMMIT / ABORT:
    ──────────────────────────────────────────────────────────────────
    If committed: Coordinator → All: "COMMIT"
    If aborted:   Coordinator → All: "ROLLBACK"
    Participants apply the decision and release locks
    ──────────────────────────────────────────────────────────────────
```

**2PC weakness:** If the coordinator fails after Phase 1 but before Phase 2, participants are left in a **blocking state** — they hold locks and can't decide to commit or abort until the coordinator recovers. This is known as the **blocking problem** in 2PC.

---

## 7. Graph Querying: Neo4j & Cypher

**Neo4j** is a native graph database optimized for **traversing relationships** between entities. It stores data as **nodes** (entities) and **edges** (relationships), each with properties.

### Graph Data Model

```
    ┌───────────────────────────────────────────────────────────────────────┐
    │                   SOCIAL NETWORK GRAPH                                │
    │                                                                       │
    │   (Alice)-[:FOLLOWS]->(Bob)                                          │
    │   (Alice)-[:FOLLOWS]->(Carol)                                        │
    │   (Bob)-[:FOLLOWS]->(Carol)                                          │
    │   (Alice)-[:LIKED {at: "2026-01-10"}]->(Post:123)                   │
    │   (Post:123)-[:HAS_TAG]->(Tag:SystemDesign)                          │
    │                                                                       │
    │   Nodes: Alice, Bob, Carol (Person), Post:123, Tag:SystemDesign      │
    │   Edges: :FOLLOWS, :LIKED (with property), :HAS_TAG                  │
    └───────────────────────────────────────────────────────────────────────┘
```

### Cypher Query Language

Cypher uses an ASCII-art pattern syntax: nodes are `()`, edges are `[]` with `-->` or `<--` for direction.

```cypher
-- CREATE: Create nodes and a relationship
CREATE (alice:Person { name: "Alice", age: 29, country: "USA" })
CREATE (bob:Person   { name: "Bob",   age: 34, country: "UK" })
CREATE (alice)-[:FOLLOWS { since: date("2025-01-15") }]->(bob)

-- MATCH: Find a person by name
MATCH (p:Person { name: "Alice" })
RETURN p

-- Find all people Alice follows
MATCH (alice:Person { name: "Alice" })-[:FOLLOWS]->(friend:Person)
RETURN friend.name, friend.country

-- Find friends-of-friends (2nd degree connections)
MATCH (alice:Person { name: "Alice" })-[:FOLLOWS*2]->(fof:Person)
WHERE NOT (alice)-[:FOLLOWS]->(fof) AND alice <> fof
RETURN DISTINCT fof.name AS recommended_friend

-- Find the SHORTEST PATH between Alice and a target person
MATCH path = shortestPath(
  (alice:Person { name: "Alice" })-[:FOLLOWS*]-(target:Person { name: "Dave" })
)
RETURN path, length(path) AS degrees_of_separation

-- Fraud detection: Find circular transaction patterns
MATCH (a:Account)-[:SENT_MONEY]->(b:Account)-[:SENT_MONEY]->(c:Account)-[:SENT_MONEY]->(a)
RETURN a.id, b.id, c.id

-- Recommendation: Products bought by similar users
MATCH (alice:Person { name: "Alice" })-[:PURCHASED]->(p:Product)<-[:PURCHASED]-(similar:Person)
MATCH (similar)-[:PURCHASED]->(rec:Product)
WHERE NOT (alice)-[:PURCHASED]->(rec)
RETURN rec.name, COUNT(similar) AS recommendation_score
ORDER BY recommendation_score DESC
LIMIT 10
```

### When to Use a Graph Database

| Use Case | Why Graph |
| :--- | :--- |
| **Social networks** | Friend-of-friend queries, degree of separation |
| **Fraud detection** | Circular money flows, shared device/IP patterns |
| **Recommendation engines** | Collaborative filtering via relationship traversal |
| **Knowledge graphs** | Entity relationships in AI/NLP |
| **Access control (IAM)** | Permission inheritance through role hierarchies |

> [!NOTE]
> Graph databases excel at **relationship-heavy traversal queries** that would require many self-joins or recursive CTEs in SQL. For simple CRUD with a few relationships, a document or relational database is more appropriate — reach for a graph DB when your queries are "how are these nodes connected?" rather than "what are the properties of this node?"

---

## 8. Change Streams & Outbox Pattern

### MongoDB Change Streams

**Change Streams** allow applications to subscribe to a real-time stream of all insert, update, delete, and replace operations on a collection (or entire database). Built on MongoDB's internal oplog.

```javascript
// Open a change stream on the orders collection
const changeStream = db.collection("orders").watch([
  { $match: { operationType: { $in: ["insert", "update"] } } }
])

// React to each change event
changeStream.on("change", async (event) => {
  console.log("Change detected:", event.operationType)
  console.log("Document key:", event.documentKey)
  console.log("Full document:", event.fullDocument)

  if (event.operationType === "insert") {
    // New order placed → trigger fulfillment service
    await fulfillmentService.processOrder(event.fullDocument)
  }

  if (event.operationType === "update") {
    // Order status changed → send notification
    const updatedFields = event.updateDescription.updatedFields
    if (updatedFields.status === "shipped") {
      await notificationService.sendShippingAlert(event.documentKey._id)
    }
  }
})

changeStream.on("error", (error) => {
  console.error("Change stream error:", error)
  // Implement reconnect logic
})
```

> [!WARNING]
> Change Streams require a **replica set** (or sharded cluster). They are not available on standalone instances. Also, change streams consume oplog storage — if your consumer falls behind, old oplog entries may be overwritten before consumption, causing gaps. Always implement **resume tokens** to restart from the last processed event after reconnection.

---

### The Transactional Outbox Pattern

**Problem:** In microservices, you often need to atomically update your database AND publish an event to a message queue (Kafka, RabbitMQ). These are two separate systems — if the service crashes between the DB write and the queue publish, you get an inconsistency (DB updated, event never sent; or event sent, DB write failed).

**Solution: The Outbox Pattern.** Write both the business data AND the event to the database in a single atomic transaction, then use a separate process (Change Stream consumer or poller) to forward the event to the message queue.

```
    ┌──────────────────────────────────────────────────────────────────────┐
    │                    TRANSACTIONAL OUTBOX PATTERN                      │
    │                                                                      │
    │  Application Service                                                 │
    │       │                                                              │
    │       ▼ Single Atomic Transaction                                    │
    │  ┌────────────────────────────────────────────────────────────────┐ │
    │  │  MongoDB                                                        │ │
    │  │  ┌────────────────┐      ┌─────────────────────────────────┐  │ │
    │  │  │  orders        │      │  outbox_events                  │  │ │
    │  │  │  { new order } │      │  {                              │  │ │
    │  │  │                │  +   │    event_type: "OrderCreated",  │  │ │
    │  │  │                │      │    payload: { order_id: ... },  │  │ │
    │  │  │                │      │    status: "pending",           │  │ │
    │  │  │                │      │    created_at: ISODate(...)     │  │ │
    │  │  │                │      │  }                              │  │ │
    │  │  └────────────────┘      └─────────────────────────────────┘  │ │
    │  └────────────────────────────────────────────────────────────────┘ │
    │                                                                      │
    │  Outbox Relay Process (Change Stream consumer):                      │
    │       │ Watches outbox_events collection                            │
    │       │ Publishes event to Kafka                                    │
    │       │ Marks event as "published" in outbox_events                │
    │       ▼                                                              │
    │  ┌──────────┐                                                        │
    │  │  Kafka   │ ─── Fulfillment Service, Email Service, etc.          │
    │  └──────────┘                                                        │
    └──────────────────────────────────────────────────────────────────────┘
```

```javascript
// Step 1: Write order + outbox event in one transaction
const session = await client.startSession()
session.startTransaction()

try {
  const orderId = new ObjectId()

  // Business operation
  await db.collection("orders").insertOne(
    { _id: orderId, user_id: userId, total: 299.98, status: "confirmed" },
    { session }
  )

  // Outbox event (guaranteed to be saved with the order)
  await db.collection("outbox_events").insertOne(
    {
      event_type:  "OrderCreated",
      aggregate:   "Order",
      aggregate_id: orderId.toString(),
      payload:     { order_id: orderId, user_id: userId, total: 299.98 },
      status:      "pending",
      created_at:  new Date()
    },
    { session }
  )

  await session.commitTransaction()

} catch (err) {
  await session.abortTransaction()
  throw err
} finally {
  await session.endSession()
}

// Step 2: Outbox relay (separate process) — watches and forwards
const outboxStream = db.collection("outbox_events").watch([
  { $match: { "fullDocument.status": "pending" } }
])

outboxStream.on("change", async (event) => {
  const outboxEvent = event.fullDocument
  await kafka.send({
    topic:     outboxEvent.event_type,
    messages:  [{ value: JSON.stringify(outboxEvent.payload) }]
  })
  // Mark as published
  await db.collection("outbox_events").updateOne(
    { _id: outboxEvent._id },
    { $set: { status: "published", published_at: new Date() } }
  )
})
```

---

## 9. Vector Databases

### What Are Vector Databases?

Traditional databases store structured data and search by **exact match or range**. Vector databases store **embeddings** — high-dimensional numerical vectors generated by ML models — and search by **semantic similarity**.

```
    Text: "How do I scale a database?"
    ML Embedding Model (e.g., OpenAI text-embedding-3)
          │
          ▼
    Vector: [0.021, -0.134, 0.872, 0.042, ..., -0.391]  ← 1536 dimensions
```

Two semantically similar sentences will produce vectors that are **close together** in the vector space, even if they share no exact words.

```
    "How do I scale a database?"      → vector A
    "Database horizontal scaling tips" → vector B
    cosine_similarity(A, B) ≈ 0.94   ← Very similar

    "Best pizza recipe"               → vector C
    cosine_similarity(A, C) ≈ 0.12   ← Very different
```

---

### Approximate Nearest Neighbor (ANN) Search

Finding the exact nearest neighbor in a high-dimensional space requires comparing your query vector against every stored vector — O(N) complexity, unusable at scale. **ANN algorithms** find approximate nearest neighbors in O(log N) using index structures:

**HNSW (Hierarchical Navigable Small World):**
```
    Multi-layer graph structure:
    Layer 2 (sparse):   A ─────────── C ──────────── F
                        │             │              │
    Layer 1 (medium):   A ── B ── C ── D ── E ── F ── G
                        │    │    │    │    │    │    │
    Layer 0 (all):      All vectors with fine-grained connections

    Search: Start at top layer (fast, coarse navigation)
            Drill down to lower layers (fine-grained search)
    Result: Near-optimal neighbors in O(log N) time
```

**IVF-PQ (Inverted File Index + Product Quantization):**
- Clusters vectors into groups (centroids) using k-means
- At query time, search only vectors in the nearest cluster(s)
- Product Quantization compresses vectors for memory efficiency

---

### Vector Database Systems

| Database | Type | Notes |
| :--- | :--- | :--- |
| **Pinecone** | Dedicated vector DB | Fully managed, serverless, easy to use |
| **Milvus** | Dedicated vector DB | Open-source, highly scalable |
| **Weaviate** | Dedicated vector DB | Hybrid vector + keyword search |
| **pgvector** | PostgreSQL extension | Add vector search to existing Postgres |
| **MongoDB Atlas Vector Search** | Integrated | Vector search inside MongoDB |
| **Elasticsearch** | Multi-model | kNN vector search alongside text search |

---

### Retrieval-Augmented Generation (RAG) with Vector DBs

The most important use case for vector databases today is **RAG** — a pattern for building AI applications that answer questions from your private knowledge base:

```
    ┌──────────────────────────────────────────────────────────────────────────┐
    │                         RAG ARCHITECTURE                                │
    │                                                                          │
    │  INDEXING (offline):                                                     │
    │  Documents → Chunk → Embed → Store in Vector DB                         │
    │                                                                          │
    │  RETRIEVAL (online):                                                     │
    │  User Query → Embed Query → ANN Search → Top-K Chunks Retrieved         │
    │                                                                          │
    │  GENERATION:                                                             │
    │  LLM (GPT-4, Claude) + Retrieved Chunks → Grounded Answer               │
    │                                                                          │
    │  ┌──────────────┐    embed     ┌────────────────┐    top-k    ┌────────┐│
    │  │ "What is our │ ──────────►  │  Vector DB     │ ──────────► │  LLM  ││
    │  │  return       │  [0.02,-0.1] │  (Pinecone,   │  (relevant  │ Answer││
    │  │  policy?"     │             │   pgvector)    │   chunks)   │       ││
    │  └──────────────┘             └────────────────┘             └────────┘│
    └──────────────────────────────────────────────────────────────────────────┘
```

```javascript
// RAG Implementation Example (using MongoDB Atlas Vector Search)

// Step 1 (Indexing): Store document chunks with their embeddings
await db.collection("knowledge_base").insertOne({
  text:       "Our return policy allows returns within 30 days of purchase...",
  source:     "return-policy-v2.pdf",
  chunk_id:   "chunk-0042",
  embedding:  await openai.embeddings.create({ input: text, model: "text-embedding-3-small" })
             .then(r => r.data[0].embedding)  // [0.021, -0.134, ...]
})

// Step 2 (Retrieval): Find the most semantically relevant chunks for a query
const queryEmbedding = await openai.embeddings.create({
  input: "What is the return window for products?",
  model: "text-embedding-3-small"
}).then(r => r.data[0].embedding)

const relevantChunks = await db.collection("knowledge_base").aggregate([
  {
    $vectorSearch: {
      index:         "embedding_index",
      path:          "embedding",
      queryVector:   queryEmbedding,
      numCandidates: 100,
      limit:         5              // top 5 most similar chunks
    }
  },
  { $project: { text: 1, source: 1, score: { $meta: "vectorSearchScore" } } }
]).toArray()

// Step 3 (Generation): Feed context to LLM
const context = relevantChunks.map(c => c.text).join("\n\n")
const answer = await openai.chat.completions.create({
  model:    "gpt-4o",
  messages: [
    { role: "system",    content: "Answer using only the provided context." },
    { role: "user",      content: `Context:\n${context}\n\nQuestion: What is the return window?` }
  ]
})
```

---

## 📝 Practice Exercises

### Exercise 1: Sharding Key Selection

**Question:** You're designing a sharded MongoDB cluster for a multi-tenant SaaS platform where each tenant can have millions of event logs. What shard key would you choose for the `event_logs` collection and why?

**Answer:** `{ tenant_id: 1, _id: "hashed" }` or `{ tenant_id: 1, event_timestamp: 1 }`

*Reasoning:* Using `tenant_id` as the first component ensures all logs for a tenant are co-located on the same shard, enabling fast tenant-scoped queries without scatter-gather. Adding `_id` (hashed) or `event_timestamp` as the second component distributes documents within each tenant to prevent a single-tenant hot spot. Avoid `event_timestamp` alone — it's monotonically increasing and would funnel all writes to one shard.

---

### Exercise 2: Replica Set Write Concern

**Question:** Your application is a financial ledger. A customer transfers $10,000 between accounts. Which write concern should you use for the `transactions` collection insert, and why?

**Answer:** `{ w: "majority", j: true, wtimeout: 10000 }`

- `w: "majority"` — The write must be acknowledged by a majority of replica set nodes before returning. If the primary crashes immediately after, the write is safe because secondaries already have it and will elect one of them as primary.
- `j: true` — The write must be journaled to disk (fsync) on the primary before acknowledgment. Protects against data loss in a server power failure.
- `wtimeout: 10000` — Fail the write if it takes more than 10 seconds (prevents hanging operations in case of network issues).

---

### Exercise 3: DynamoDB Single-Table Design

**Question:** Design the PK/SK schema for a ticketing system with these access patterns:
1. Get a user's profile
2. Get all tickets purchased by a user
3. Get all tickets for a specific event

**Answer:**
```
Table: ticketing

PK                   SK                   Type     Attributes
─────────────────────────────────────────────────────────────
USER#alice           PROFILE              user     name, email, joined_at
USER#alice           TICKET#TKT-001       ticket   event_id, seat, price, purchased_at
USER#alice           TICKET#TKT-002       ticket   event_id, seat, price, purchased_at
EVENT#EVT-001        METADATA             event    name, venue, date, capacity
EVENT#EVT-001        TICKET#TKT-001       ticket   user_id, seat, price

GSI (EventIndex): PK=event_id, SK=ticket_id  ← for pattern 3

Access Pattern 1: PK="USER#alice", SK="PROFILE"
Access Pattern 2: PK="USER#alice", SK begins_with "TICKET#"
Access Pattern 3: GSI PK="EVT-001", SK begins_with "TICKET#"
```

---

### Exercise 4: System Design — Change Data Capture

**Question:** Your Order Service (MongoDB) needs to notify the Email Service and Analytics Service every time an order status changes to "shipped." How would you implement this reliably?

**Answer:** Use the **Transactional Outbox Pattern** + MongoDB Change Streams:

1. When an order is updated to "shipped," atomically write to both `orders` and `outbox_events` in a single MongoDB multi-document transaction.
2. A dedicated **Outbox Relay** service watches the `outbox_events` collection via a Change Stream.
3. For each new "pending" event, the relay publishes to a Kafka topic `order.shipped`.
4. The Email Service and Analytics Service each consume from this Kafka topic independently.
5. After successful publish, mark the outbox event as "published."

This guarantees **at-least-once delivery** even if the relay service crashes mid-send (it will re-read from the Change Stream resume token and re-publish). Consumers must be idempotent.

---

## 💡 NoSQL Advanced Interview Tips

1. **Sharding is NOT a performance silver bullet.** Before recommending sharding in an interview, mention you'd try vertical scaling, indexing optimization, and read replicas first. Sharding adds significant operational complexity — mongos, config servers, balancers, scatter-gather — and should only be introduced when a single shard's capacity is genuinely insufficient.

2. **R + W > N is the formula interviewers want.** When discussing Cassandra or distributed consistency, immediately write this formula and explain it. Then show that setting `W=QUORUM, R=QUORUM` gives strong consistency with N=3 replica factor.

3. **The DynamoDB mindset flip.** DynamoDB is the #1 database used in AWS system design interviews. The key insight: "Design for your access patterns, not your entities." Always start by listing queries, then design keys. Interviewers want to see you understand why single-table design beats multi-table for performance (no joins across tables).

4. **Outbox Pattern = "guaranteed event delivery."** Any time an interview involves microservices + a database that needs to emit events, mention the dual-write problem and the Outbox Pattern as the solution. It demonstrates understanding of distributed systems reliability.

5. **Vector databases for AI features.** If the system you're designing has a "search by meaning" or "AI-powered recommendations" requirement, proactively suggest a vector database and RAG. It shows you're aware of modern AI-integrated architecture patterns — a significant differentiator in 2025+ interviews.

6. **Know when NOT to use transactions in MongoDB.** Transactions are the escape hatch, not the default. If a schema redesign (embedding) can eliminate the need for a transaction, that's always the better choice. Interviewers expect you to say: "I'd avoid cross-document transactions by embedding the order items inside the order document, keeping the write atomic by default."
