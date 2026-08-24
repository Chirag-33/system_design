# ⚡ Infrastructure: Redis In-Memory Data Store & Caching Deep Dive

This guide covers **Redis**: Internal data structures, eviction policies, persistence mechanisms (RDB vs. AOF), distributed locking, and caching strategies.

---

## 🗺️ What This Guide Covers

```
    Redis Architecture & Data Engineering
    ─────────────────────────────────────────────────────────────────────────────────
     1. In-Memory Engine        →  Single-threaded event loop, sub-millisecond latency
     2. Rich Data Structures    →  Strings, Hashes, Lists, Sets, Sorted Sets (ZSet)
     3. Persistence Strategies  →  RDB Snapshots vs. AOF (Append-Only File)
     4. Eviction Policies       →  LRU (Least Recently Used) vs. LFU (Least Frequently Used)
     5. Caching & Distributed   →  Cache-Aside, Write-Through, Redlock Distributed Lock
    ─────────────────────────────────────────────────────────────────────────────────
```

---

## 1. Single-Threaded Event Loop & Data Structures

Redis executes commands on a **single-threaded I/O multiplexed event loop**. Because operations execute in memory without disk seeks or context switching locks, Redis achieves **sub-millisecond latency** (100k+ ops/sec per core).

```
                         REDIS DATA STRUCTURES MATRIX
                         ─────────────────────────────

   Strings    ──► Cache keys, counters (`INCRBY`), session tokens
   Hashes     ──► Object representation (e.g., `user:100` -> {name, email})
   Lists      ──► Message queues (`LPUSH` / `RPOP`), recent activity feeds
   Sets       ──► Unique tags, mutual friends (`SINTER`), IP blacklists
   Sorted Sets──► Leaderboards, rate-limit sliding windows (`ZADD` / `ZRANGE`)
```

---

## 2. Persistence Strategies: RDB vs. AOF

Because RAM is volatile, Redis offers two persistence strategies to prevent data loss upon restarts.

```
                           REDIS PERSISTENCE MECHANISMS
                           ─────────────────────────────

   RDB (Redis Database Backup)                AOF (Append-Only File)
   ───────────────────────────                ───────────────────────
   • Point-in-time snapshot on disk           • Logs every write command sequentially
   • Fast recovery & compact file             • Highly durable (minimal data loss)
   • Risk: Data lost between snapshots        • Larger file size & slower recovery
```

### Production Hybrid Persistence (Recommended)
Modern Redis instances enable **both RDB and AOF combined**. RDB is used for fast startup snapshots, while AOF replays recent write logs missed since the last snapshot.

---

## 3. Memory Eviction Policies (When Redis Runs Out of RAM)

When `maxmemory` limit is reached, Redis evicts keys according to its configured policy:

| Policy | Behavior |
| :--- | :--- |
| **`noeviction` (Default)** | Returns OOM errors for write commands when memory is full |
| **`allkeys-lru`** | Evicts the **Least Recently Used (LRU)** keys across all keys |
| **`volatile-lru`** | Evicts LRU keys ONLY among keys with an **expiration TTL** set |
| **`allkeys-lfu`** | Evicts the **Least Frequently Used (LFU)** keys across all keys |

---

## 4. Caching Patterns & Distributed Locks

### Cache-Aside Pattern (Lazy Loading)

```python
import redis
import json

r = redis.Redis(host='localhost', port=6379, db=0)

def get_user_profile(user_id):
    cache_key = f"user:{user_id}"
    
    # 1. Read from Redis Cache
    cached_data = r.get(cache_key)
    if cached_data:
        return json.loads(cached_data)  # ⚡ Cache Hit!

    # 2. Cache Miss: Fetch from PostgreSQL
    user = db.query("SELECT * FROM users WHERE id = %s", (user_id,))
    
    # 3. Write to Cache with Expiration (TTL = 1 Hour)
    r.setex(cache_key, 3600, json.dumps(user))
    return user
```

---

### Distributed Locking (`SETNX` with TTL)

Prevents race conditions in distributed microservices (e.g., preventing duplicate payments).

```python
# Acquire lock atomically (SET if Not eXists with 10s expiration)
acquired = r.set("lock:order:1024", "worker_1", nx=True, ex=10)

if acquired:
    try:
        # Process order safely without concurrent workers interfering...
        pass
    finally:
        # Release lock using Lua script to verify ownership
        lua_release = """
        if redis.call('get', KEYS[1]) == ARGV[1] then
            return redis.call('del', KEYS[1])
        else
            return 0
        end
        """
        r.eval(lua_release, 1, "lock:order:1024", "worker_1")
```
