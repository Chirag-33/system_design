# ⚡ Caching Strategies & Systems: HLD Master Guide

In high-level design, caching is the ultimate tool for achieving sub-millisecond latencies, protecting slow databases from query overload, and scaling applications cost-effectively. 

However, introducing a cache adds distributed state and architectural complexity. Poorly designed caching layers suffer from data inconsistency, memory exhaustion, and cascading database crashes during cache failures.

This guide is an exhaustive, production-grade deep dive into the engineering principles of caching topologies, eviction algorithms, write patterns, invalidation mechanics, and system resilience.

---

## 📑 Table of Contents

1. [Caching Topologies: Local vs. Distributed Systems](#1-caching-topologies-local-vs-distributed-systems)
2. [Cache Eviction Policies: Mathematics & Internals](#2-cache-eviction-policies-mathematics--internals)
3. [Cache Read/Write Strategies & Patterns](#3-cache-readwrite-strategies--patterns)
4. [Cache Invalidation, Consistency, & Race Conditions](#4-cache-invalidation-consistency--race-conditions)
5. [Mitigating Production Cache Failures](#5-mitigating-production-cache-failures)
6. [High-Level Design Sizing & Heuristics Cheat Sheet](#6-high-level-design-sizing--heuristics-cheat-sheet)

---

## 1. Caching Topologies: Local vs. Distributed Systems

Caching can be applied at multiple layers of a system's architecture. The first decision is where the cached data physically lives.

```
       [ Client Browser ] ──────► [ CDN / Edge Cache (Cloudflare) ]
                                                │
                                                ▼ (Public Internet)
                                  [ API Gateway / Load Balancer ]
                                                │
                                                ▼
       ┌───────────────────────────────────────────────────────────────────┐
       │ Application Cluster                                               │
       │  [ App Server 1 ]                [ App Server 2 ]                 │
       │  (Local Memory Cache)            (Local Memory Cache)             │
       └───────────────────────────────────┬───────────────────────────────┘
                                           │
                                           ▼ (Private Network)
                                  [ Distributed Cache ]
                                   (Redis / Memcached)
                                           │
                                           ▼
                                    [ Database DB ]
```

### 1.1 Local (In-Process) Caching
Data is stored directly inside the application process's heap memory (e.g., using Java's Guava/Caffeine Cache, or a local Python dictionary).
* **Advantages:**
  * **Zero Network Latency:** Retrieving data is a simple memory-bus pointer dereference (microsecond latency). No network serialization (JSON/Protobuf) or socket connections.
* **Disadvantages & Structural Bottlenecks:**
  * **Memory Overhead:** As you scale horizontally to 50 server instances, each server duplicates the cached data. If your cache size is 10GB, you consume 500GB of RAM across your cluster.
  * **Inconsistency (Cache Drift):** If App Instance 1 updates a record and deletes its local cache, App Instance 2 is unaware and continues serving stale data from its own local heap.
  * **Cold Start on Deployments:** Every time a server restarts during a code deployment, its cache is completely wiped, forcing a sudden wave of queries to hit the database.

---

### 1.2 Distributed Caching
The cache is hosted as an independent, external service shared by all application instances (e.g., a Redis or Memcached cluster).
* **Advantages:**
  * **Shared State:** All application nodes read and write to the same central cache. There is no risk of cache drift between app instances.
  * **Independent Scaling:** The caching layer can be scaled, sharded, and replicated independently of the stateless application layer.
  * **Persistence and Replication:** Some distributed caches support writing data to disk (AOF/RDB in Redis) and replication across read-replicas for high availability.
* **Disadvantages:**
  * **Network Overhead:** Fetching data requires a network round-trip over TCP, introducing serialization/deserialization latency (typically 1–5 milliseconds).

---

### 1.3 Distributed Caches: Redis vs. Memcached
When selecting a distributed cache, system design interviewers expect you to justify choosing Redis over Memcached (or vice versa).

| Feature | Redis | Memcached |
| :--- | :--- | :--- |
| **Data Types** | Rich (Strings, Hashes, Lists, Sets, Sorted Sets, Bitmaps, HyperLogLogs). | Simple (Binary key-value strings only). |
| **Threading Model** | **Single-threaded event loop** (using I/O multiplexing). Prevents concurrency locks. | **Multi-threaded** (scales naturally with multiple CPU cores). |
| **Memory Management** | Custom allocator. Uses Virtual Memory swaps if RAM is exhausted. | Slab Allocator (pre-allocates memory chunks of fixed sizes to prevent fragmentation). |
| **Replication & HA** | Supports Master-Slave replication, Sentinel failovers, and Redis Cluster. | No native replication. Requires client-side hashing (Consistent Hashing) to distribute data. |
| **Persistence** | Supports on-disk snapshots (RDB) and append-only logs (AOF). | Purely in-memory. If a node restarts, all data is lost. |

---

## 2. Cache Eviction Policies: Mathematics & Internals

Since memory (RAM) is expensive and limited, caches eventually fill up. When a cache reaches its capacity limit, it must choose which existing items to delete (evict) to make room for new data.

### 2.1 Least Recently Used (LRU)
* **Concept:** Evicts the item that has not been accessed for the longest duration of time.
* **The $O(1)$ Implementation (Hash Map + Doubly Linked List):**
  To achieve $O(1)$ time complexity for both *reads* and *writes*, we combine two structures:
  1. **Doubly Linked List (DLL):** Maintains the access order. The most recently accessed item is moved to the **head**, and the oldest item sits at the **tail**.
  2. **Hash Map:** Maps keys to specific node pointers in the Doubly Linked List. This allows instant $O(1)$ lookup of any item.

```
       Hash Map:
       [ Key A ] ──────► Node Pointer A
       [ Key B ] ──────► Node Pointer B
       
       Doubly Linked List (Access Order):
       ┌───────┐      ┌───────┐      ┌───────┐
       │Head   │ ◄──► │Node A │ ◄──► │Node B │ (Tail / Evict Target)
       │(Recent)      │       │      │(Oldest)
       └───────┘      └───────┘      └───────┘
```

#### Step-by-Step Operations:
* **Read (Cache Hit):** Locate the node using the Hash Map ($O(1)$). Remove the node from its current position in the Doubly Linked List and splice it at the **head** (marking it as recently used).
* **Write (Insertion / Cache Miss):** 
  * If the cache is *not* full: Create a new node, insert it at the **head**, and add the key-pointer to the Hash Map.
  * If the cache *is* full: Locate the node at the **tail** of the Doubly Linked List. Remove the tail node's key from the Hash Map, delete the node, insert the new node at the head, and add its pointer to the Hash Map.

---

### 2.2 Least Frequently Used (LFU)
* **Concept:** Evicts the item with the lowest access count (frequency), regardless of when it was last accessed.
* **The Implementation:** Each key is associated with an access counter. Caches often maintain a **min-heap** of keys ordered by frequency, or a **doubly linked list of frequency buckets**.
* **LFU Drawback (Frequency Accumulation):** If an item is accessed 1,000 times in 1 minute during a flash sale, and then is never accessed again, its counter remains at 1,000. It will sit in the cache forever, blocking newer, active items.
  * *Solution:* **Decay Factor**. Periodically divide all frequency counters by 2 (or use a time-weighted age multiplier) to decay historic frequency accumulation.

---

### 2.3 Passive vs. Active TTL Expiration
How does a cache delete keys that have expired their Time-To-Live (TTL)?

1. **Passive Expiration (Lazy Expiration):**
   * The cache does not actively watch the key.
   * When a client requests Key X, the cache reads the key's metadata. If the current timestamp is past the expiration timestamp, the cache deletes the key and returns a cache miss.
   * *Problem:* Stale keys that are never queried again will sit in RAM forever, leading to silent memory leaks.
2. **Active Expiration (Periodic Scanner):**
   * A background thread periodically scans random samples of keys (e.g., testing 20 keys 10 times a second).
   * If a key is found expired, it is deleted. If more than 25% of the sampled keys are expired, the thread runs again immediately to clear RAM quickly.

---

## 3. Cache Read/Write Strategies & Patterns

How your application code interacts with the cache and database determines consistency and write latency.

```
       CACHE-ASIDE (Lazy Loading)                  WRITE-THROUGH (Inline Cache)
       
         [ App Code ] ─── Read Key ──► [ Cache ]       [ App Code ] ─── Write ───► [ Cache ]
              │                             │               │                           │
          (Miss)                         (Hit)            Success                    Write
              │                             │               │                           │
              ▼                             ▼               ▼                           ▼
        [ Database ] ◄──────────────────────┘         [ App Code ] ◄───────────── [ Database ]
```

### 3.1 Cache-Aside (Lazy Loading)
The application code coordinates both the cache and the database.

#### Read Path:
1. Application queries the cache.
2. **Cache Hit:** Return the data immediately.
3. **Cache Miss:** Application queries the database, writes the retrieved data to the cache, and returns it.

#### Write Path:
1. Application writes updated data directly to the database.
2. Application deletes the key from the cache.

#### Why delete the cache key instead of updating it during writes?
If two concurrent writes try to update the cache, a race condition can occur:
```
    Timeline:
    T1: Thread 1 writes Update V1 to DB.
    T2: Thread 2 writes Update V2 to DB.
    T3: Thread 2 updates Cache with V2 (arrives first).
    T4: Thread 1 updates Cache with V1 (arrives late due to network latency).
    
    Outcome: DB has V2, but Cache has stale V1 indefinitely.
    Solution: Deleting the cache key ensures the next read triggers a cache miss, pulling the fresh V2 from the DB.
```

---

### 3.2 Read-Through & Write-Through
The application treats the cache as the sole data store. The cache engine itself coordinates writes and reads to the underlying database.
* **Read-Through:** On cache miss, the cache fetches data from the database, stores it, and returns it to the client.
* **Write-Through:** When a write occurs, the application writes directly to the cache. The cache synchronously writes to the database. Success is returned only after both updates finish.
  * *Pros:* No data drift. Very simple application logic.
  * *Cons:* High write latency (writes are bound by slow synchronous DB writes).

---

### 3.3 Write-Around
* **Concept:** Writes go directly to the database, completely bypassing the cache.
* **Pros:** Prevents the cache from being flooded with data that may never be read again (e.g., high-frequency log uploads).
* **Cons:** If a record is written and immediately read, it triggers a cache miss, requiring a slow database round-trip.

---

### 3.4 Write-Back (Write-Behind)
* **Concept:** The application writes directly to the cache, which acknowledges success in microseconds. A background worker periodically aggregates these cached writes and flushes them to the database in bulk.
* **Pros:** Extremely fast write speeds. Ideal for absorbing massive burst traffic (e.g., real-time multiplayer score tracking).
* **Cons:** **High risk of data loss**. If the cache server crashes before the background worker flushes writes to the database, the data is gone forever.

---

## 4. Cache Invalidation, Consistency, & Race Conditions

"There are only two hard things in Computer Science: cache invalidation and naming things." — Phil Karlton.

### 4.1 The Dual-Write Race Condition
In a cache-aside pattern, if a read and a write occur simultaneously, the cache can end up with stale data:

```
    Timeline: Dual-Write Race Condition
    
    T1: Client 1 (Reader) experiences a Cache Miss.
    T2: Client 1 queries DB -> retrieves old value "X".
    T3: Client 2 (Writer) updates DB value to "Y".
    T4: Client 2 deletes Cache key.
    T5: Client 1 writes old value "X" back to Cache (arrives late).
    
    Result: DB has value "Y", but Cache has stale value "X" until TTL expires.
```
* **Mitigation:**
  * **Short TTLs:** Ensure stale data is naturally evicted quickly.
  * **Cache Locks / Mutexes:** Lock the key during backfills.
  * **Single-Writer Pattern:** Stream database changes (CDC - Change Data Capture) using tools like Debezium to invalidate cache keys asynchronously, ensuring sequential processing of updates.

---

## 5. Mitigating Production Cache Failures

Under high traffic, cache failures can propagate downward and crash your entire database infrastructure.

### 5.1 Cache Penetration
* **The Attack/Failure:** A client requests keys that **do not exist** in either the cache or the database (e.g., querying `user_id = -9999` repeatedly). Since the database has no record, the cache remains empty, forcing 100% of these queries to slide straight through the cache and hit the database.

```
       [ Malicious Client ] ──► [ Query user_-9999 ] ──► [ Cache (Miss) ] ──► [ Database (Hit!) ]
```

* **Mitigations:**
  1. **Cache Null Values:** If the DB returns "not found", store a sentinel value (e.g., `{ "value": null, "ttl": 30 }`) in the cache so subsequent queries hit the cache.
  2. **Bloom Filters:** Place an in-memory Bloom filter in front of the cache. The Bloom filter stores a set of all valid user IDs. If a query for `user_-9999` arrives, the Bloom filter detects the key does not exist and rejects it immediately without querying the cache or DB.

---

### 5.2 Cache Avalanche (Cache Collapse)
* **The Failure:** A massive wave of cached keys **expire at the exact same moment**, or the cache server crashes. Suddenly, millions of requests that were handled by memory hit the database simultaneously, causing CPU exhaustion and crashing the database.
* **Mitigations:** 
  1. **TTL Jittering (Randomization):** Instead of setting a strict 1-hour expiration, add a random noise/jitter factor to each key's expiration:
     $$\text{TTL} = 3600\text{s} + \text{Random}(0, 300)\text{s}$$
     This spreads the expiration times uniformly over a 5-minute window, avoiding a single expiration cliff.
  2. **High Availability Clusters:** Run cache nodes in a clustered configuration with automated failover replication (Redis Sentinel).

---

### 5.3 Cache Stampede (Thundering Herd)
* **The Failure:** A highly popular, hot key (e.g., homepage layout config) expires. In the fraction of a second it takes for the first application server to query the DB and write the computed value back to the cache, **thousands of concurrent requests** detect a cache miss and query the database for the exact same key.

``` 
                                          ┌──► [ App Server 1 (Miss) ] ──► [ DB Hit ] ──┐
       [ Hot Key Expires ] ───────────────┼──► [ App Server 2 (Miss) ] ──► [ DB Hit ] ──┼──► (Redundant Computations)
                                          └──► [ App Server 3 (Miss) ] ──► [ DB Hit ] ──┘
```

* **Mitigations:**
  1. **Mutual Exclusion (Mutex Locking):** Use a distributed lock (e.g., Redlock or local mutex). The first app server that experiences a cache miss acquires a lock for that key. Other servers fail to acquire the lock and wait or sleep for a few milliseconds, checking the cache again, while the first server updates the cache.
  2. **Probabilistic Early Expiration (XFetch):** Background workers monitor the hot key's usage. Before the key officially expires, the system uses a probability calculation to fetch and recalculate the data in the background, ensuring the cache is refreshed before a miss ever occurs.
     - *Algorithm Rule:* As a key gets closer to expiration, the probability of a background update increases based on read frequency.

---

### 5.4 Cache Warm-up & Cache Thrashing
* **Cache Warm-up:** If you launch a new server region or deploy a database change, the cache is empty (cold). To prevent database overload, run pre-warming scripts that pull the top 10% most popular items and inject them into the cache before routing live user traffic.
* **Cache Thrashing:** Occurs when your cache memory capacity is too small relative to your active working dataset. The cache repeatedly evicts keys only to read them back immediately, causing high CPU load and constant disk/network reads.
  * *Solution:* Monitor cache hit rates. If cache hit rates fall below 80%, scale out the cache's RAM allocation.

---

## 6. High-Level Design Sizing & Heuristics Cheat Sheet

### 6.1 Sizing Estimation Math (The 80/20 Rule)
During system design interviews, you must estimate the memory size of your cache. Apply the **Pareto Principle**: **20% of your data will drive 80% of your traffic.** You only need to cache this hot 20%.

* **Sizing Example:**
  * Total Database Records: 100 Million Products.
  * Size per Product: 2 KB.
  * Total Data Size: $100\text{M} \times 2\text{ KB} = 200\text{ GB}$.
  * Cache Size Required (20% hot set):
    $$\text{Cache RAM} = 200\text{ GB} \times 0.20 = 40\text{ GB}$$
  * Add a safety overhead of 25% for indexes, metadata, and connection memory buffer:
    $$\text{Total Cache RAM} = 40\text{ GB} \times 1.25 = 50\text{ GB}$$

---

### 6.2 Caching Selection Decision Tree

```
                                  Is read latency sub-millisecond?
                                                 │
                      ┌──────────────────────────┴──────────────────────────┐
                    Yes                                                    No
                      │                                                     │
            [ Cache Required ]                                    [ Standard DB Query ]
                      │
           Is the cache shared across nodes?
                      ├─────────────────────────────────────────────┐
                    Yes                                            No
                      │                                             │
            [ Distributed Cache ]                            [ Local Heap Cache ]
             (Redis / Memcached)                               (Guava / Caffeine)
                      │
           Are data structures complex?
            ┌─────────┴─────────┐
          Yes                  No
            │                   │
       [ Redis ]          [ Memcached ]
```
