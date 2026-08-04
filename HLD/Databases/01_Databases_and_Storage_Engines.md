# 🗄️ Databases & Storage Engines: HLD Master Guide

In high-level design, database selection and configuration are among the most critical architectural decisions. Choosing the wrong database, index structure, or isolation level can lead to silent data corruption, high write/read latency, severe scaling bottlenecks, or catastrophic system failure under peak load.

This guide is an exhaustive, production-grade deep dive into the engineering principles of databases, storage engines, indexing internals, replication topologies, sharding, and transactional safety.

---

## 📑 Table of Contents

1. [SQL vs. NoSQL: The Architectural & Storage Divide](#1-sql-vs-nosql-the-architectural--storage-divide)
2. [NoSQL Classification & Deep Dive](#2-nosql-classification--deep-dive)
3. [Database Indexing Internals: B+ Trees vs. LSM Trees](#3-database-indexing-internals-b-trees-vs-lsm-trees)
4. [Replication, Consensus, & Vectors](#4-replication-consensus--vectors)
5. [Partitioning & Horizontal Sharding](#5-partitioning--horizontal-sharding)
6. [ACID vs. BASE & Transaction Isolation Levels](#6-acid-vs-base--transaction-isolation-levels)
7. [High-Level Design Interview Cheat Sheet](#7-high-level-design-interview-cheat-sheet)

---

## 1. SQL vs. NoSQL: The Architectural & Storage Divide

The choice between relational (SQL) and non-relational (NoSQL) databases isn't just about query syntax; it's about structural assumptions regarding **consistency, relational complexity, and scale**, and how data is laid out on physical disk.

```
         RELATIONAL (SQL) SYSTEM                    NON-RELATIONAL (NoSQL) SYSTEM
      
        ┌─────────────────────────┐                  ┌─────────────────────────┐
        │  [Table: Users]         │                  │  {                      │
        │  id  │ name  │ email    │                  │    "id": "usr_99",      │
        │  ────┼───────┼────────  │                  │    "name": "Jane",      │
        │  1   │ Alice │ a@a.com  │                  │    "interests": [       │
        │                         │                  │       "hiking", "golf"  │
        │  [Table: Orders] (FK)   │                  │     ],                  │
        │  id  │ user_id │ total  │                  │    "orders": [...]      │
        │  ────┼─────────┼──────  │                  │  }                      │
        │  501 │ 1       │ $99.99 │                  └─────────────────────────┘
        └───────────┬─────────────┘                   Document/Denormalized Store
                    ▼
          Normalized (Strict Join)
```

### 1.1 Core Differences

| Feature | Relational (SQL) | Non-Relational (NoSQL) |
| :--- | :--- | :--- |
| **Data Model** | Normalized, tabular (rows and columns). | Denormalized, flexible (JSON documents, KV pairs, columns, graphs). |
| **Schema** | Strict, pre-defined schema (`schema-on-write`). | Dynamic, schema-less/flexible (`schema-on-read`). |
| **Relationships** | Strongly supported via Foreign Keys and implicit `JOIN` queries. | Weak/Unsupported. Relationships are handled by nesting or application-level logic. |
| **Primary Scale Model**| **Vertical** (Scale-Up). Horizontal scaling requires sharding/clustering middleware. | **Horizontal** (Scale-Out). Designed to partition naturally across nodes. |
| **Transaction Model** | Strong **ACID** guarantees out-of-the-box. | **BASE** model (Eventual Consistency). Some support ACID within single documents/keys. |
| **Example DBs** | PostgreSQL, MySQL, CockroachDB. | MongoDB, DynamoDB, Cassandra, Neo4j, Redis. |

---

### 1.2 Storage Formats: Row-Oriented vs. Column-Oriented Disk Layouts
How a database organizes bytes on disk dictates its operational performance. There are two primary layouts:

#### 1. Row-Oriented Layout (OLTP - e.g., PostgreSQL, MySQL)
Data is stored row-by-row on disk. All attributes of a single row are kept adjacent to one another.
* **Disk Representation:**
  ```
  [ Row 1: ID, Name, Email, Age ] [ Row 2: ID, Name, Email, Age ] [ Row 3: ID, Name, Email, Age ]
  ```
* **Performance Profile:**
  * **Writes:** Very fast for insertions and updates of individual rows. The database writes the entire row block in a single disk sector seek.
  * **Reads:** Excellent for "point lookups" (`SELECT * WHERE user_id = 42`).
  * **Bottleneck:** Terribly slow for analytical queries. If you run `SELECT AVG(age) FROM users`, the database must load every single row's entire contents (name, email, ID) into memory from disk just to read the `age` field, wasting heavy disk bandwidth.

#### 2. Column-Oriented Layout (OLAP - e.g., ClickHouse, Amazon Redshift, Parquet files)
Data is stored column-by-column on disk. All values for Column A are adjacent, followed by all values for Column B.
* **Disk Representation:**
  ```
  [ IDs: 1, 2, 3 ] [ Names: Alice, Bob, Charlie ] [ Emails: a@a.com, b@b.com, c@c.com ] [ Ages: 25, 30, 35 ]
  ```
* **Performance Profile:**
  * **Reads:** Incredibly fast for analytical queries. To calculate `AVG(age)`, the engine reads *only* the `Ages` block on disk, completely skipping names, emails, and IDs.
  * **Compression:** Since identical data types are adjacent (e.g., thousands of integers or repeated strings), columnar engines achieve extreme compression ratios (often 10x savings) using algorithms like run-length encoding or delta compression.
  * **Writes:** Modifying or inserting a single row is highly expensive. The database must seek and write to separate disk pages for *every single column* in that row.

---

### 1.3 Online Schema Migrations & Zero-Downtime DB Deployments
In a production system serving thousands of queries per second, running a simple `ALTER TABLE users ADD COLUMN phone VARCHAR(255);` can lock the table, queue incoming writes, and trigger a cascading outage.

#### The Problem: Table Locks
* MySQL/PostgreSQL historically lock tables during structural changes to rebuild table files.
* Incoming queries stall waiting for the lock, saturating database connection pools.

#### The Solution: Online Schema Migrations (e.g., Github's `gh-ost` or Percona's `pt-online-schema-change`)
These tools perform migrations without locking the table by following this sequence:
1. **Create Shadow Table:** Create an empty duplicate table with the new schema (e.g., `_users_new`).
2. **Backfill Data:** Copy historical rows from the old table to the new table in small, rate-limited chunks.
3. **Capture Deltas:** Set up database triggers or parse the binary replication logs (`binlog`) to stream any incoming writes (inserts, updates, deletes) targeting the old table to the new table in real-time.
4. **Cutover:** When the shadow table is fully synced, swap the tables within a brief, atomic transaction (`RENAME TABLE users TO users_old, _users_new TO users;`).

```
    Step 1: Create Shadow      Step 2 & 3: Backfill + Binlog Stream      Step 4: Atomic Rename
    
     [ Users (Old) ]            [ Users (Old) ] ──(Binlog/Triggers)──┐    [ Users_old (Locked/Archived) ]
                                      │                              │
                                      ▼ (Backfill historical)        ▼
     [ _users_new ]             [ _users_new ] ◄─────────────────────┘    [ Users (New) ]
```

---

## 2. NoSQL Classification & Deep Dive

NoSQL databases are highly specialized. Choosing "NoSQL" requires choosing a specific subclass optimized for your access patterns.

### 2.1 Key-Value Stores (e.g., Redis, AWS DynamoDB)
* **Concept:** A distributed hash table. Keys map to unstructured blobs or structured values.
* **DynamoDB Internals:**
  * **Partition Key (PK) vs. Sort Key (SK):** DynamoDB uses the PK to hash and route queries to a physical partition. The SK is used to store data sorted within that partition. This enables efficient querying like "Get all orders for user X (PK) ordered by timestamp (SK)".
  * **Secondary Indexes:**
    * **Local Secondary Index (LSI):** Shares the partition key (PK) of the table but uses a different sort key (SK). It is strongly consistent and shares the parent partition's capacity limits.
    * **Global Secondary Index (GSI):** Can define an entirely new PK and SK. GSIs are replicated **asynchronously** from the main table. Replicating updates introduces lag; thus, reads from GSIs are eventually consistent.
  * **WCU/RCU Capacity Math:**
    * **Write Capacity Unit (WCU):** 1 WCU = 1 write per second for a document up to 1 KB.
    * **Read Capacity Unit (RCU):** 1 RCU = 1 **strongly consistent** read per second (or 2 **eventually consistent** reads) for a document up to 4 KB.
    * *Interview Calculation:* If your system requires 100 writes/sec of 3 KB documents, you need:
      $$\text{Capacity} = 100 \times \left\lceil \frac{3 \text{ KB}}{1 \text{ KB}} \right\rceil = 300 \text{ WCUs}$$

---

### 2.2 Document Databases (e.g., MongoDB)
* **Concept:** Stores semi-structured documents (JSON/BSON).
* **Storage Limits:** MongoDB limits document size to **16MB** to prevent query execution from consuming excessive RAM and network bandwidth. For larger files, MongoDB uses **GridFS**, which splits files into smaller chunks (default 255KB) and stores them in separate metadata and chunk collections.
* **Secondary Indexes:** MongoDB builds B-Tree indexes on document keys.
  * **Compound Index:** Indexing multiple fields (`{ user_id: 1, created_at: -1 }`). The order of fields is critical (Equality, Sort, Range rule).
  * **Multikey Index:** Indexing fields that contain arrays. MongoDB creates an index entry for every element in the array.
* **Write Concerns:**
  * `w: 1` — Database acknowledges write after it hits the local node. Fast, but vulnerable to data loss if that node crashes before replicating.
  * `w: majority` — Acknowledges only after the write is committed to a majority of replica set nodes.
  * `j: true` — Guarantees the write is flushed to the on-disk journal file before responding, protecting against power outages.

---

### 2.3 Column-Family Stores (e.g., Apache Cassandra, ScyllaDB)
* **Concept:** A distributed, masterless wide-column store designed for high write throughput.
* **Cassandra Architecture:**
  * **Gossip Protocol:** Peer-to-peer nodes constantly share state metadata (node health, schema updates) without a central coordinator.
  * **Write Path Internals (Append-Only):**
    1. Incoming write is appended to the **CommitLog** (sequential disk file for crash recovery).
    2. Write is inserted into the **MemTable** (in-memory sorted structure).
    3. Once in MemTable, success is returned to the client. No random disk I/O occurred.
    4. When MemTable reaches capacity, it is flushed to disk as an immutable **SSTable**.
  * **Tombstones Pitfall:** Deletions in Cassandra do not remove data immediately. A deletion writes a marker called a **Tombstone**. During reads, Cassandra must read these tombstone records. If an application performs heavy deletes, the read path slows down dramatically, scanning millions of tombstones (resulting in `TombstoneOverwhelmingException`). Tombstones are removed during compaction.
  * **Data Modeling Rule:** **"One Table Per Query Pattern."** Since Cassandra has no joins or subqueries, you model tables around queries. If you need to search users by email and also by phone, you must create two tables: `users_by_email` and `users_by_phone`, and duplicate the data across them.

---

### 2.4 Graph Databases (e.g., Neo4j)
* **Concept:** Entities are stored as **Nodes**, and relationships are stored as **Edges**.
* **Index-Free Adjacency:** Unlike SQL, which joins tables by searching indexes, Neo4j nodes contain memory pointers to their adjacent relationships and neighbor nodes. Traversing a relationship is a pointer dereference operation ($O(1)$ complexity per hop).
* **Cypher Query Example:**
  ```cypher
  MATCH (u:User {id: "101"})-[:FRIEND]->(f:User)-[:LIKES]->(p:Product)
  RETURN f.name, p.title
  ```
  This query traverses the graph from User 101 to their friends, and then to the products they liked, without executing global index joins.

---

## 3. Database Indexing Internals: B+ Trees vs. LSM Trees

Database index structures dictate whether your system is optimized for fast read searches or high-frequency write throughput.

```
         B+ TREE (Random-Access Updates)               LSM TREE (Append-Only Writes)
         
                     [ Root ]                                  [ Write Request ]
                    /   |    \                                         │
               [Internal] [Internal]                                   ▼
               /  |   \    /  |   \                              [ MemTable (RAM) ] ──► [ Commit Log ]
             [Leaf][Leaf][Leaf][Leaf]                                  │
             (Linked lists on disk)                                    ▼ (Flush when full)
                                                                 [ SSTable (Disk) ] (L0)
                                                                       │ (Compaction)
                                                                 [ SSTable (Disk) ] (L1)
```

### 3.1 B+ Tree Indexing: Page Splits & Balancing
Relational databases use B+ Trees. In a B+ Tree, every node represents a physical block on disk (typically 4KB to 16KB).

#### Node Structural Split Operation
When a leaf node page reaches its maximum capacity (fill factor 100%), inserting another key forces a **Page Split**:
1. The database allocates a new empty page on disk.
2. It moves half of the keys from the overflowing page to the new page.
3. It inserts the first key of the new page up into the parent internal page.
4. If the parent page is also full, this split cascades upward towards the root node. If the root page splits, the tree grows by one level.

```
    Page Overflow (Max 3 keys per page):
    [ 10 | 20 | 30 ]  <-- Write Key 25 -> Page overflows!
    
    Split Outcome:
    Step 1: Split keys into two pages:  [ 10 | 20 ] and [ 25 | 30 ]
    Step 2: Copy the boundary key (25) to parent page:
                  [ 25 ] (Parent)
                 /      \
           [ 10 | 20 ]  [ 25 | 30 ] (Leaf Nodes)
```
* **Implication:** Page splits trigger random disk writes across multiple disk blocks, leading to write latency spikes and page fragmentation.

---

### 3.2 LSM Tree Indexing: Compaction & Read Paths
Log-Structured Merge Trees are optimized for writes by avoiding random disk modifications.

#### The LSM Read Path (Multi-Tier Search):
1. Check the in-memory **MemTable**. If the key is found, return it.
2. If not, use the **Bloom Filter** (in-memory bit array) of each SSTable. The Bloom filter will identify if the key is definitely not present in the file.
3. If the Bloom filter yields a hit (meaning the key might be present), consult the SSTable's **Index Block** to find the offset, read the SSTable block from disk, and return the key.

#### Hashing Math of Bloom Filters
A Bloom filter uses $k$ independent hash functions to map keys to a bit array of size $m$. To insert a key, you run it through all $k$ hashes and set those bits to 1. To query, you verify if all those bits are 1.
* **False Positive Probability ($p$):**
  $$p \approx \left( 1 - e^{-kn/m} \right)^k$$
  Where $n$ is the number of keys. By tuning $m$ (bit array size) and $k$ (number of hashes), databases keep false positives low (e.g., 1%), avoiding unnecessary disk reads.

#### Compaction Strategies: STCS vs. LCS
* **Size-Tiered Compaction Strategy (STCS):**
  * When multiple SSTables of similar sizes accumulate, Cassandra merges them into a single larger SSTable.
  * **Pros:** Low CPU write overhead during simple compactions.
  * **Cons:** High space amplification. During compaction, the system must retain both the old SSTables and the new merged SSTable, requiring up to **50% free disk space** for compaction to run.
* **Leveled Compaction Strategy (LCS):**
  * Data is divided into levels ($L1, L2, L3$, etc.). Each level has a strict maximum size (e.g., $L1 = 10\text{MB}, L2 = 100\text{MB}, L3 = 1\text{GB}$). SSTables within a level have non-overlapping key ranges.
  * **Pros:** Fast reads. A key can exist in at most one SSTable per level. Space amplification is low (~10% overhead).
  * **Cons:** High write amplification. Moving data between levels requires reading, sorting, and rewriting SSTables repeatedly.

---

### 3.3 The RUM Conjecture
Database engineers face the RUM Conjecture, which states you can optimize for only two of the following at any time:
1. **R**ead Amplification: Number of disk reads required to satisfy a single query.
2. **U**pdate (Write) Amplification: Number of bytes written to disk relative to the bytes sent by the application.
3. **M**emory (Space) Amplification: Overhead storage occupied by indexes and dead records on disk.

```
                           Read Amplification (B+ Tree)
                                      /\
                                     /  \
                                    /    \
                                   /      \
                                  /________\
         Write Amplification (LSM)          Space Amplification (STCS)
```

---

## 4. Replication, Consensus, & Vectors

Replication protects data against server failure and scales read throughput.

### 4.1 Synchronous, Asynchronous, & Semi-Synchronous Writes
```
  Synchronous Replication                Asynchronous Replication              Semi-Synchronous
  
  Client   Leader   Follower             Client   Leader   Follower            Client   Leader  Follower1 Follower2
    │        │         │                   │        │         │                  │        │         │         │
    │─Write─►│         │                   │─Write─►│         │                  │─Write─►│         │         │
    │        │──Write─►│                   │        │──Write─►│                  │        │──Write─►│         │
    │        │◄─ACK────│                   │◄──ACK──│         │                  │        │◄──ACK───│         │
    │◄──ACK──│         │                   │        │◄──ACK───│                  │◄──ACK──│         │──Write─►│
```

* **Synchronous:** Strong consistency, but write latency is bound by the slowest network hop. If a follower goes offline, the database stops accepting writes.
* **Asynchronous:** Low write latency, but introduces replication lag. If the leader crashes before writes reach the followers, the system suffers data loss.
* **Semi-Synchronous:** A compromises where the leader waits for acknowledgment from a single follower before declaring success.

---

### 4.2 Split-Brain & Fencing Tokens
In a Master-Slave setup, if a network partition isolates the leader from the rest of the cluster:
1. The followers assume the leader is dead and elect a new leader.
2. The old leader, unaware of the partition, continues to accept writes from clients on its side of the network.
3. **Split-Brain Outage:** Two nodes operate as active leaders simultaneously, producing conflicting data.

#### The Solution: Fencing Tokens (Epoch Numbers)
Every time a new leader is elected, the consensus service (e.g., ZooKeeper) increments an **Epoch Number** (fencing token). When write commands target the storage nodes, they must include the epoch number. If a storage node receives a write containing an outdated token (from the partitioned old leader), it rejects the write.

```
       Consensus Service: Epoch = 2
       
       [ Old Leader (Epoch 1) ] ─── Write (Token=1) ───► [ Storage Node ] (Rejected! Current Epoch is 2)
       [ New Leader (Epoch 2) ] ─── Write (Token=2) ───► [ Storage Node ] (Accepted!)
```

---

### 4.3 Consensus Protocols: Paxos vs. Raft
When leader failures occur, distributed systems must agree on a new coordinator. They use consensus algorithms.

#### Paxos (The Classic Protocol)
Paxos operates in two main phases:
1. **Phase 1 (Prepare / Promise):**
   * A Proposer selects a proposal number $N$ and sends a `Prepare(N)` request to a quorum of Acceptors.
   * If an Acceptor receives `Prepare(N)` with $N$ greater than any proposal it has seen, it returns a `Promise(N)` to not accept any future proposals numbered less than $N$.
2. **Phase 2 (Propose / Accept):**
   * If the Proposer receives promises from a majority of Acceptors, it sends an `Accept(N, Value)` request.
   * Acceptors accept the proposal unless they have already promised to ignore it.

#### Raft (Designed for Understandability)
Raft decomposes consensus into explicit, sequential sub-problems:
1. **Leader Election:** If a node's heartbeat timer expires, it enters the *Candidate* state, increments its term, votes for itself, and requests votes from other nodes. It must secure votes from a majority of nodes to become the Leader.
2. **Log Replication:** The Leader accepts client commands, appends them to its log, and broadcasts them via `AppendEntries` RPCs. Once a majority of followers append the entry, the Leader commits it and returns success.
3. **Safety Invariant:** A follower will reject a vote request if the candidate's log is less up-to-date than its own. This guarantees that a newly elected leader contains all committed logs from prior terms.

---

### 4.4 Conflict Resolution: Version Vectors & Vector Clocks
In leaderless databases (like Cassandra or Riak), concurrent updates to the same key on different nodes must be resolved without a single coordinator.

#### Vector Clocks Algorithm:
Each node maintains a vector (list) of counter values representing logical times:
$$\vec{V} = [Node_1: t_1, Node_2: t_2, \dots]$$

#### Vector Clock Rules:
1. A node increments its own counter in its local vector before writing data.
2. When sending a write to another node, the client includes the vector clock.
3. When a node receives a write, it merges the incoming clock with its local clock by taking the maximum value for each node field.
4. **Comparing Clocks:**
   * Clock $A$ dominates clock $B$ (meaning $A$ happened after $B$) if every element in $A$ is greater than or equal to the corresponding element in $B$, and at least one element is strictly greater.
   * If neither clock dominates, a **concurrent write conflict** is detected. The application must resolve the conflict (e.g., Last-Write-Wins or custom merge logic).

#### Vector Clock Conflict Timeline:
```
       Node A (Client 1) writes key "val1" ────► Local Clock: [A: 1]
                                                    │
                                                    ▼ (Syncs to B)
       Node B (Client 2) updates key "val2" ───► Local Clock: [A: 1, B: 1]
       
       Simultaneously:
       Node C (Client 3) updates key "val3" ───► Local Clock: [A: 1, C: 1]
       
       Conflict Detected! [A: 1, B: 1] and [A: 1, C: 1] are concurrent (neither dominates).
```

---

## 5. Partitioning & Horizontal Sharding

When a dataset exceeds the capacity of a single physical machine's storage, memory, or CPU, the data must be divided across multiple nodes.

### 5.1 Consistent Hashing Implementation (Python)
To scale partition groups without triggering full data migrations during rescalings, we use Consistent Hashing. Here is a production-grade Python implementation featuring Virtual Nodes (VNodes).

```python
import hashlib
import bisect
from typing import List, Dict, Optional

class ConsistentHashRing:
    def __init__(self, replica_factor: int = 100):
        """
        replica_factor: Number of virtual nodes (VNodes) per physical node.
        """
        self.replica_factor = replica_factor
        self.ring: List[int] = []  # Sorted list of VNode hashes
        self.vnode_map: Dict[int, str] = {}  # VNode hash -> Physical Node Name

    def _hash(self, key: str) -> int:
        """MD5 Hash function returning an integer value representing the position on the ring."""
        digest = hashlib.md5(key.encode('utf-8')).hexdigest()
        return int(digest, 16)

    def add_node(self, node: str) -> None:
        """Adds a physical node to the ring by placing multiple VNodes."""
        for i in range(self.replica_factor):
            vnode_name = f"{node}-vnode-{i}"
            vnode_hash = self._hash(vnode_name)
            # Find the position to insert while maintaining sorted order
            bisect.insort(self.ring, vnode_hash)
            self.vnode_map[vnode_hash] = node

    def remove_node(self, node: str) -> None:
        """Removes a physical node and all associated VNodes from the ring."""
        for i in range(self.replica_factor):
            vnode_name = f"{node}-vnode-{i}"
            vnode_hash = self._hash(vnode_name)
            # Find index and remove from the list
            idx = bisect.bisect_left(self.ring, vnode_hash)
            if idx < len(self.ring) and self.ring[idx] == vnode_hash:
                del self.ring[idx]
            self.vnode_map.pop(vnode_hash, None)

    def get_node(self, key: str) -> Optional[str]:
        """Routes a key to the nearest physical node clockwise on the ring."""
        if not self.ring:
            return None

        key_hash = self._hash(key)
        # Binary search for the first VNode hash greater than or equal to the key hash
        idx = bisect.bisect_right(self.ring, key_hash)

        # If key hash is larger than all nodes on the ring, wrap around to the first node (index 0)
        if idx == len(self.ring):
            idx = 0

        vnode_hash = self.ring[idx]
        return self.vnode_map[vnode_hash]

# --- Verification Sandbox ---
if __name__ == "__main__":
    ring = ConsistentHashRing(replica_factor=3)
    ring.add_node("DB_Node_A")
    ring.add_node("DB_Node_B")
    ring.add_node("DB_Node_C")

    test_keys = ["user_1024", "order_50332", "session_8819", "cart_9912"]
    print("Initial Mapping:")
    for k in test_keys:
        print(f"  Key '{k}' routes to -> {ring.get_node(k)}")

    print("\nAdding 'DB_Node_D'...")
    ring.add_node("DB_Node_D")
    for k in test_keys:
        print(f"  Key '{k}' routes to -> {ring.get_node(k)}")
```

---

### 5.2 Distributed Transactions: 2-Phase Commit (2PC)
When executing a transaction across multiple sharded databases, we must ensure all database nodes either commit or abort together. We use Two-Phase Commit.

```
       [ Coordinator ]                     [ Shard A ]          [ Shard B ]
              │                                 │                    │
              │───────── Prepare ──────────────►│                    │
              │───────── Prepare ───────────────────────────────────►│  (Phase 1: Voting)
              │◄──────── Promise (Yes/No) ──────│                    │
              │◄──────── Promise (Yes/No) ───────────────────────────│
              │                                 │                    │
        (If all voted YES)                      │                    │
              │───────── Commit ───────────────►│                    │  (Phase 2: Commit)
              │───────── Commit ────────────────────────────────────►│
              │◄──────── ACK ───────────────────│                    │
              │◄──────── ACK ────────────────────────────────────────│
```

#### Detailed 2PC Sequence:
1. **Phase 1 (Prepare Phase):**
   * The Coordinator node writes a start record to its write-ahead log.
   * It sends a `Prepare` message to all participant shards over the network.
   * Each shard executes the transaction locally up to the point of committing, locks the relevant database rows, and writes changes to its undo/redo logs.
   * Each shard votes: `YES` (ready to commit) or `NO` (cannot commit due to resource conflicts or constraint violations).
2. **Phase 2 (Commit Phase):**
   * **If all shards vote YES:**
     * The coordinator writes a commit record to its log and sends a `Commit` command to all shards.
     * Shards commit their local transactions, release locks, and return an `ACK` message.
   * **If any shard votes NO (or a timeout occurs):**
     * The coordinator writes an abort record to its log and sends an `Abort` command to all shards.
     * Shards rollback their changes using their undo logs and release locks.

#### The Failure Point: Blocking Coordination
* If the Coordinator crashes *after* shards vote YES but *before* sending the Commit command, participants are left in a **blocked state**. They cannot abort (since they voted YES and the coordinator might have decided to commit) and they cannot commit (since they haven't received the go-ahead). They continue to hold locks, which can block other transactions and degrade database throughput.

---

### 5.3 Distributed Transactions: The Saga Pattern
Because 2PC is a blocking protocol, it does not scale well in high-volume microservice architectures. The **Saga Pattern** is a non-blocking alternative that manages transactions as a series of local database updates.

* **Concept:** Each step in a Saga is a standard local database transaction. If a step fails, the Saga orchestrator must execute **Compensating Transactions** in reverse order to undo the updates.

```
      SUCCESS PATH:
      [ Create Order (Local Tx) ] ──► [ Process Payment (Local Tx) ] ──► [ Update Inventory (Local Tx) ]
      
      FAILURE PATH (Payment Fails):
      [ Create Order (Local Tx) ] ──► [ Process Payment (FAILS!) ]
                   │
                   ▼ (Compensating Transaction)
      [ Cancel Order (Local Tx) ] (Restores system state to original)
```

#### Saga Implementation Styles:
1. **Choreography (Event-Driven):** Services publish and subscribe to events. If Payment Service fails to process a payment, it publishes a `PaymentFailed` event. The Order Service listens for this event and rolls back the order locally.
   * *Trade-off:* Decoupled, but difficult to trace as the number of services grows.
2. **Orchestration (Centralized):** A central coordinator service explicitly sends commands to services telling them when to execute local transactions or compensation steps.
   * *Trade-off:* Clear execution flow, but introduces the orchestrator as a single point of logic.

---

## 6. ACID vs. BASE & Transaction Isolation Levels

Enforcing strict data consistency in high-concurrency systems requires balancing data isolation against query execution speed.

### 6.1 Transaction Isolation Level Timeline Anomalies

#### 1. Dirty Read Anomaly (Prevented in Read Committed)
```
    Timeline:
    T1: Transaction 1 starts.
    T2: Transaction 2 starts.
    T3: Tx 1 updates User 10's balance from $100 to $200 (Uncommitted).
    T4: Tx 2 reads User 10's balance and sees $200. (Dirty Read!)
    T5: Tx 1 encounters a database error and executes ROLLBACK.
    T6: Tx 2 commits. User 10's balance is reverted to $100 on disk, but Tx 2 processed its logic believing it was $200.
```

#### 2. Non-Repeatable Read / Read Skew Anomaly (Prevented in Repeatable Read)
```
    Timeline:
    T1: Transaction 1 starts.
    T2: Tx 1 reads User 10's balance -> sees $100.
    T3: Transaction 2 starts.
    T4: Tx 2 updates User 10's balance to $150 and executes COMMIT.
    T5: Tx 1 reads User 10's balance again -> sees $150. (Value changed mid-transaction!)
```

#### 3. Phantom Read Anomaly (Prevented in Repeatable Read/Serializable)
```
    Timeline:
    T1: Transaction 1 starts.
    T2: Tx 1 queries: SELECT COUNT(*) WHERE age > 21 -> returns 5.
    T3: Transaction 2 starts.
    T4: Tx 2 inserts a new User (age = 25) and executes COMMIT.
    T5: Tx 1 queries: SELECT COUNT(*) WHERE age > 21 again -> returns 6. (A new phantom record appeared!)
```

#### 4. Write Skew Anomaly (Prevented ONLY in Serializable)
```
    Timeline: Hospital Doctor-on-Call Rule (At least 1 doctor must remain active)
    T1: Active Doctors in DB: Doctor A (Active), Doctor B (Active).
    T2: Tx 1 (Doctor A requesting leave) starts.
    T3: Tx 2 (Doctor B requesting leave) starts.
    T4: Tx 1 queries: SELECT COUNT(Active) -> returns 2.
    T5: Tx 2 queries: SELECT COUNT(Active) -> returns 2.
    T6: Tx 1 updates Doctor A to Inactive and executing COMMIT.
    T7: Tx 2 updates Doctor B to Inactive and executing COMMIT.
    T8: DB state: Both Doctors are Inactive. Hospital rule violated!
```

---

### 6.2 Isolation Enforcement Mechanics: MVCC & 2PL

To enforce these isolation boundaries, databases use locking or versioning.

#### 1. Two-Phase Locking (2PL) - Pessimistic
* **Concept:** Transactions must acquire locks before reading or writing data.
* **The Rule of 2PL:** A transaction cannot acquire any new locks once it has released its first lock. This divides the transaction execution into a **Growing Phase** (acquiring locks) and a **Shrinking Phase** (releasing locks).
* **Strict 2PL:** All exclusive (write) and shared (read) locks must be held until the transaction fully commits or aborts.
  * *Trade-off:* Prevents write-skew and anomalies, but limits read throughput. If a writer locks a row, all readers block.

#### 2. Multi-Version Concurrency Control (MVCC) - Non-Blocking Reads
Most modern databases (PostgreSQL, MySQL InnoDB) use versioning to ensure that **readers do not block writers, and writers do not block readers**.

* **PostgreSQL Implementation Mechanics:**
  * When a row is inserted, PostgreSQL appends two hidden fields to the record:
    * `xmin`: The Transaction ID of the transaction that created the row.
    * `xmax`: The Transaction ID of the transaction that deleted or updated the row (initially empty).
  * **Updates:** Updating a row does not overwrite the existing record. PostgreSQL writes a new version of the row with its `xmin` set to the updating transaction's ID, and sets the old row version's `xmax` to match this ID.
  * **Read Views:** When a transaction starts, the database generates a snapshot of active transaction IDs. A transaction can read a row version only if:
    * The transaction that created the row (`xmin`) has committed.
    * The transaction that deleted/replaced the row (`xmax`) has not committed yet, or is not started.

```
       PostgreSQL Row Version Layout (Table: Accounts)
       
       ┌──────────────────────┬─────────┬─────────┐
       │ Data (Balance)       │ xmin    │ xmax    │
       ├──────────────────────┼─────────┼─────────┤
       │ $100                 │ Tx 101  │ Tx 102  │  <-- Old Version (Visible to transactions starting before Tx 102)
       ├──────────────────────┼─────────┼─────────┤
       │ $150                 │ Tx 102  │ [null]  │  <-- New Version (Visible to transactions starting after Tx 102)
       └──────────────────────┴─────────┴─────────┘
```
  * **Vacuuming:** Since old row versions remain on disk, a background daemon called the **Vacuum process** routinely reclaims space occupied by dead tuples (rows whose `xmax` has committed and are no longer visible to any active transaction).

---

## 7. High-Level Design Interview Cheat Sheet

### 7.1 Database Selection Decision Matrix

```
                          What is your primary data pattern?
                                       │
            ┌──────────────────────────┴──────────────────────────┐
      Structured & Relational?                              Unstructured / Scale-First?
            │                                                     │
    [ Choose SQL ]                                                ▼
  (PostgreSQL, MySQL)                                What is the query pattern?
                                           ┌──────────────────────┼──────────────────────┐
                                     Simple Key-Value?      Complex Hierarchical?   High Write/Telemetry?
                                           │                      │                      │
                                    [ Choose KV ]          [ Choose Document ]     [ Choose Column-Family ]
                                   (Redis, DynamoDB)          (MongoDB)              (Cassandra, Scylla)
```

---

### 7.2 Storage Engine & Database Reference Table

| DB Class | Common Technology | Write Path Cost | Read Path Cost | Ideal Use Cases | Drawbacks |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **SQL (OLTP)** | PostgreSQL, MySQL | Random I/O page writes ($O(\log N)$) | $O(\log N)$ random seeks, index range scans | Financial ledgers, ACID user updates, order systems | Limited write throughput scaling, schema locks |
| **NoSQL (KV)** | Redis, DynamoDB | Append logs/In-memory inserts ($O(1)$) | $O(1)$ point lookups | Cache tables, rate limiters, session stores | Limited querying flexibility (no non-key joins) |
| **NoSQL (Doc)** | MongoDB | B-Tree index updates, BSON writes | B-Tree index seeks, compound scans | Product catalogs, dynamic user profile schemas | Large document overhead, complex multi-document ACID |
| **NoSQL (Wide)**| Cassandra, ScyllaDB | LSM MemTable inserts ($O(1)$ sequential) | Multi-SSTable searches, Bloom Filter lookups | IoT telemetry, clickstreams, chat history logs | High read latency if compactions lag, tombstone pitfalls |
| **NewSQL** | CockroachDB | Distributed consensus (Raft/Paxos writes) | Decoupled regional index traversals | Global transaction ledger, multi-region ACID | Increased network latency overhead on writes |

---

### 7.3 Interview Heuristics Checklist

When asked to select a database during a system design interview, apply these five heuristics to structure your response:

1. **Calculate the Write/Read Ratio:**
   * If writes exceed $10,000/\text{sec}$ (e.g., IoT trackers, high-frequency logging), immediately propose an LSM-based engine (Cassandra/ScyllaDB) to capture writes sequentially.
   * If reads are $95\%$ of the load, choose a relational database (PostgreSQL) paired with an in-memory cache (Redis).

2. **Verify Transaction Boundaries:**
   * If the system requires multi-entity modifications with absolute accuracy (e.g., banking ledger transferring funds between two user rows), choose a relational database. Do not attempt to implement multi-shard distributed transactions in NoSQL unless you are prepared to discuss the details of 2PC or Saga compensation logic.

3. **Analyze Schema Evolution:**
   * If data structures vary (e.g., e-commerce products with different specs like shoes having "size" and phones having "battery_capacity"), select a Document Store (MongoDB) or utilize Postgres `JSONB` column features.

4. **Plan for Horizontal Scaling Limits:**
   * If data volume will grow past 5-10 TBs within 2 years, explain that a standard SQL setup will hit disk size limits, requiring manual sharding. Suggest horizontal scaling native stores like DynamoDB, Cassandra, or CockroachDB.

5. **Acknowledge CAP Theorem Boundaries:**
   * If a network partition occurs, determine if your service must refuse writes to remain consistent (CP - like MongoDB or a relational master setup) or accept writes on all partitions to remain available, resolving inconsistencies later (AP - like Cassandra).
