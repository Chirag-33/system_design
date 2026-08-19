  # 📐 Capacity Planning & Back-of-the-Envelope Estimation

In system design interviews, you will almost always be asked to estimate scale before you begin designing. Back-of-the-envelope estimation is the skill of making **quick, rough, but defensible calculations** about a system's resource requirements using only fundamental numbers and arithmetic.

A good estimation doesn't need to be exact — it needs to be **within the right order of magnitude** and reveal the dominant bottleneck of the system.

---

## 📑 Table of Contents

1. [The Estimation Mindset](#1-the-estimation-mindset)
2. [Essential Numbers Every Engineer Must Know](#2-essential-numbers-every-engineer-must-know)
   * [Powers of Two Cheat Sheet](#21-powers-of-two-cheat-sheet)
   * [Latency Numbers](#22-latency-numbers)
   * [Throughput & Bandwidth Benchmarks](#23-throughput--bandwidth-benchmarks)
3. [The 4-Step Estimation Framework](#3-the-4-step-estimation-framework)
4. [Core Formulas for Capacity Planning](#4-core-formulas-for-capacity-planning)
   * [Traffic Estimation (QPS)](#41-traffic-estimation-qps)
   * [Storage Estimation](#42-storage-estimation)
   * [Bandwidth Estimation](#43-bandwidth-estimation)
   * [Memory (Cache) Estimation](#44-memory-cache-estimation)
   * [Server Count Estimation](#45-server-count-estimation)
5. [Worked Example 1: URL Shortener (TinyURL)](#5-worked-example-1-url-shortener-tinyurl)
6. [Worked Example 2: Twitter / News Feed](#6-worked-example-2-twitter--news-feed)
7. [Worked Example 3: WhatsApp / Chat System](#7-worked-example-3-whatsapp--chat-system)
8. [Worked Example 4: YouTube / Video Platform](#8-worked-example-4-youtube--video-platform)
9. [SLA, Availability & Nine Nines](#9-sla-availability--nine-nines)
10. [Common Mistakes & Interview Tips](#10-common-mistakes--interview-tips)

---

## 1. The Estimation Mindset

### Why Estimations Matter
- **Drives architecture decisions:** "Do I need a cache?" depends on whether read QPS is 100 or 1,000,000.
- **Reveals bottlenecks:** "Where will this system break?" — usually CPU, disk I/O, network bandwidth, or memory.
- **Shows system-level thinking:** Interviewers don't expect exact numbers; they want to see **structured reasoning**.

### The Golden Rules
1. **Round aggressively.** Use round numbers (1M instead of 1,023,457). Precision is the enemy of speed.
2. **Separate reads from writes.** Most systems are read-heavy (80/20 or 95/5 read/write ratios).
3. **State your assumptions explicitly.** "Assuming 300M MAU, 10% DAU, 5 writes per user per day..."
4. **Focus on the order of magnitude.** Being off by 2x is fine; being off by 1000x is not.
5. **Identify the bottleneck.** After calculating, explicitly state which resource is the binding constraint.

---

## 2. Essential Numbers Every Engineer Must Know

### 2.1 Powers of Two Cheat Sheet

| Power | Value | Common Name |
|---|---|---|
| 2^10 | 1,024 | ~1 Thousand (KB) |
| 2^20 | 1,048,576 | ~1 Million (MB) |
| 2^30 | 1,073,741,824 | ~1 Billion (GB) |
| 2^40 | ~1 Trillion | ~1 TB |
| 2^50 | ~1 Quadrillion | ~1 PB |

**Useful approximations:**
- 1 KB = 1,000 bytes (or 1,024 bytes — use 1,000 for easy math)
- 1 MB = 10^6 bytes
- 1 GB = 10^9 bytes
- 1 TB = 10^12 bytes

---

### 2.2 Latency Numbers

These are the numbers Jeff Dean made famous ("Latency Numbers Every Programmer Should Know"), updated for modern hardware:

| Operation | Latency | Notes |
|---|---|---|
| L1 cache read | ~1 ns | CPU register speed |
| L2 cache read | ~4 ns | |
| L3 cache read | ~40 ns | |
| RAM read | ~100 ns | ~0.1 µs |
| NVMe SSD sequential read | ~100 µs | 1000x slower than RAM |
| HDD sequential read | ~10 ms | 100,000x slower than RAM |
| Network round-trip (same DC) | ~0.5 ms | |
| Network round-trip (cross-region) | ~150 ms | US East <-> US West ~70ms, US <-> Europe ~100-150ms |
| Network round-trip (cross-continent) | ~300 ms | |
| bcrypt password hash | ~100 ms | Intentionally slow |

**Key Insight from Latency Numbers:**
- Reading from SSD is 1,000x slower than RAM → **always cache hot data in memory**.
- A network call within the same datacenter (~0.5ms) is 5,000x slower than a RAM read → **minimize cross-service calls**.
- Cross-region calls (150ms) dominate all other latencies for user-facing requests.

```
Relative Latency Visualization (log scale):
L1 Cache:        █                                    1ns
L3 Cache:        ████                                 40ns
RAM:             ██████████                           100ns
NVMe SSD:        ███████████████████████████████      100μs
HDD:             ████████████████████████████████████ 10ms
Cross-Region:    ████████████████████████████████████ 150ms
```

---

### 2.3 Throughput & Bandwidth Benchmarks

| Resource | Typical Throughput |
|---|---|
| Commodity web server (simple API) | 10,000 – 50,000 RPS per core |
| Typical load-balanced app server | 5,000 – 10,000 RPS |
| PostgreSQL (indexed reads) | 5,000 – 50,000 QPS |
| Redis (in-memory ops) | 100,000 – 1,000,000 OPS |
| Kafka (throughput) | 1,000,000+ messages/sec per broker |
| CDN throughput | 100s of Gbps |
| Typical HTTP keep-alive connection | 1 MB/s sustained |
| 1 Gbps NIC (network card) | 125 MB/s |
| 10 Gbps NIC (datacenter standard) | 1.25 GB/s |

---

## 3. The 4-Step Estimation Framework

Use this structure in every interview to look organized and thorough:

```
┌─────────────────────────────────────────────────────────────┐
│ STEP 1: CLARIFY SCALE & ASSUMPTIONS                         │
│  - How many users? (MAU vs DAU)                             │
│  - Read-heavy or write-heavy?                               │
│  - Any specific constraints? (latency, cost, geography)     │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│ STEP 2: ESTIMATE TRAFFIC (QPS)                              │
│  - DAU → actions per user per day → QPS (divide by 86,400) │
│  - Separate read QPS and write QPS                          │
│  - Apply peak multiplier (2x–5x for traffic spikes)         │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│ STEP 3: ESTIMATE STORAGE & BANDWIDTH                        │
│  - Per-item size × daily writes × retention period          │
│  - Bandwidth = QPS × avg response size                      │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│ STEP 4: IDENTIFY BOTTLENECK & ARCHITECTURE IMPLICATIONS     │
│  - Which resource is the binding constraint?                │
│  - CPU? Memory? Disk? Network? DB connections?              │
│  - What does this tell us about the architecture?           │
└─────────────────────────────────────────────────────────────┘
```

---

## 4. Core Formulas for Capacity Planning

### 4.1 Traffic Estimation (QPS)

```
DAU = MAU × DAU_ratio          (typical: 10%-20% of MAU are daily active)

Daily requests = DAU × avg_requests_per_user_per_day

Average QPS = Daily requests / 86,400 seconds

Peak QPS = Average QPS × peak_multiplier  (use 2x–5x for typical apps)
```

**Key Numbers:**
- 1 day = 86,400 seconds ≈ **100,000 seconds** (use this for easy math)
- 1 million / 100,000 = **10 QPS per million daily requests**

---

### 4.2 Storage Estimation

```
Daily storage growth = write_QPS × seconds_per_day × avg_record_size

5-Year storage = daily_growth × 365 × 5

With replication = raw_storage × replication_factor  (typically 3x)

With encoding overhead = raw_storage × 1.1–1.5x
```

**Quick Reference — Common Object Sizes:**
| Data Type | Approximate Size |
|---|---|
| User ID (UUID) | 16 bytes |
| Timestamp (Unix int64) | 8 bytes |
| URL (avg) | 100 bytes |
| Tweet / Short text | 300 bytes |
| User profile row | 1 KB |
| Photo (thumbnail) | 100 KB |
| Photo (full HD) | 1–5 MB |
| Video (1 min, 720p) | ~50 MB |
| Video (1 min, 1080p) | ~100–150 MB |

---

### 4.3 Bandwidth Estimation

```
Ingress bandwidth = write_QPS × avg_upload_size

Egress bandwidth = read_QPS × avg_response_size

Total bandwidth = Ingress + Egress  (egress usually dominates for read-heavy systems)
```

---

### 4.4 Memory (Cache) Estimation

```
Hot data set size = total_data × hot_data_ratio  (20% of data gets 80% of reads — Pareto principle)

Cache memory needed = hot_data_set_size

Number of cache nodes = cache_memory / per_node_RAM  (typical Redis nodes: 64–256 GB)
```

---

### 4.5 Server Count Estimation

```
Number of app servers = peak_QPS / requests_per_server_per_second

Add headroom factor = raw_count × 1.5–2x  (for failures, deployments, traffic spikes)

Number of DB servers = peak_DB_QPS / DB_server_throughput
```

---

## 5. Worked Example 1: URL Shortener (TinyURL)

**Requirements:** Design a URL shortener like TinyURL.

### Step 1: Clarify & Assume
- 100M MAU, 10% DAU → **10M DAU**
- Write/Read ratio: **1:100** (mostly reads — people click links far more than they create them)
- Retention: **5 years**

### Step 2: Traffic Estimation

```
Daily URL creations (writes):
  10M DAU × 1 write/day = 10M writes/day
  Write QPS = 10M / 100,000 = 100 write QPS
  Peak write QPS = 100 × 5 = 500 QPS

Daily URL redirects (reads):
  Read/Write ratio = 100:1
  Read QPS = 100 write QPS × 100 = 10,000 read QPS
  Peak read QPS = 10,000 × 5 = 50,000 QPS
```

### Step 3: Storage & Bandwidth

```
Storage per URL record:
  short_url (7 chars) = 7 bytes
  long_url (avg)      = 100 bytes
  user_id             = 8 bytes
  created_at          = 8 bytes
  Total per record    ≈ 200 bytes (round up)

Daily storage growth:
  100 write QPS × 86,400 sec × 200 bytes ≈ 1.7 GB/day

5-year storage:
  1.7 GB × 365 × 5 ≈ 3 TB raw
  With 3x replication = 9 TB

Bandwidth:
  Read: 50,000 QPS × 100 bytes (redirect response) = 5 MB/s egress
  → Easily handled by a CDN or a single 1Gbps NIC (125 MB/s capacity)
```

### Step 4: Architecture Implications

```
Bottleneck Analysis:
  - 50,000 read QPS → Single DB can't handle this → Need Redis cache
  - 500 write QPS   → Single DB can handle this easily
  - 3 TB storage    → Not large — a single PostgreSQL instance works

Architecture Decision:
  - Cache (Redis): Serve 99% of reads from cache (hot URLs expire rarely)
  - DB (PostgreSQL): Only for writes + cache misses
  - Estimated Cache Hit Rate: >99% (URL access is highly skewed)
  - After caching: Effective DB read QPS = 50,000 × 1% = 500 QPS (trivial)
```

---

## 6. Worked Example 2: Twitter / News Feed

**Requirements:** Design Twitter's timeline feed.

### Step 1: Clarify & Assume
- 300M MAU, 20% DAU → **60M DAU**
- Average user follows 200 accounts
- Average user posts 2 tweets/day, reads 5 timelines/day (20 tweets each)
- Retention: **5 years**

### Step 2: Traffic Estimation

```
Write QPS (tweet creation):
  60M DAU × 2 tweets/day = 120M tweets/day
  Write QPS = 120M / 100,000 = 1,200 write QPS

Read QPS (timeline reads):
  60M DAU × 5 reads/day × 20 tweets/page = 6B tweet reads/day
  Read QPS = 6B / 100,000 = 60,000 read QPS
  Peak read QPS = 60,000 × 3 = 180,000 QPS

Fan-out writes (tweet → followers' feeds):
  avg 200 followers per writer
  1,200 write QPS × 200 = 240,000 fan-out write OPS/sec
  → This is the design challenge: fan-out on write vs fan-out on read
```

### Step 3: Storage

```
Per tweet:
  tweet_id (8B) + user_id (8B) + text (300B) + timestamp (8B) = ~350 bytes

Daily storage:
  1,200 QPS × 86,400 × 350 bytes ≈ 36 GB/day

5-year storage:
  36 GB × 365 × 5 = 65 TB raw
  With 3x replication = ~200 TB
```

### Step 4: Architecture Implications

```
Key Design Decisions:
  1. Fan-out on write (pre-compute timelines in Redis):
     - Pro: Read is O(1) — just fetch from Redis list
     - Con: Writing to 240,000 locations/sec is expensive for celebrities (10M followers = 10M writes per tweet!)
     - Solution: Hybrid — fan-out on write for normal users, fan-out on read for celebrities

  2. Cache is mandatory:
     - 180,000 read QPS far exceeds any single DB's capacity
     - Cache each user's home timeline in Redis (sorted list of tweet IDs)
     - Cache tweets themselves (tweet_id → tweet content)

  3. DB Sharding required:
     - 65 TB across 5 years → shard by user_id
```

---

## 7. Worked Example 3: WhatsApp / Chat System

**Requirements:** Design a messaging system like WhatsApp.

### Step 1: Clarify & Assume
- 500M DAU
- Average 40 messages/day per user
- Message size: 100 bytes average
- 1-to-1 chat only (no group chat for simplicity)
- Messages stored for 5 years

### Step 2: Traffic Estimation

```
Total messages/day:
  500M × 40 = 20B messages/day

Write QPS:
  20B / 100,000 = 200,000 write QPS

Read QPS:
  Each message is read by 1 recipient → same as writes
  200,000 read QPS (but very spiky — users batch-read when they open the app)
```

### Step 3: Storage

```
Per message: ~100 bytes
Daily storage: 200,000 QPS × 86,400 × 100 bytes = 1.7 TB/day
5-year storage: 1.7 TB × 365 × 5 ≈ 3 PB raw
With replication (3x): ~9 PB

→ Cassandra or HBase (distributed wide-column store) is the right DB
→ PostgreSQL would never scale to this — sharding would be extremely complex
```

### Step 4: Architecture Implications

```
Key Bottlenecks:
  - 200,000 write QPS → Need distributed DB (Cassandra)
  - 500M concurrent WebSocket connections → Need massive infrastructure
  - Connection Management: 500M × 50KB (WebSocket overhead) = 25 TB RAM just for connections
    → Partition into 10,000 chat servers, each handling 50,000 connections
    → Each server needs ~2.5 GB RAM for connections
  - Presence detection (online/offline) for 500M users → Need efficient pub/sub
```

---

## 8. Worked Example 4: YouTube / Video Platform

**Requirements:** Design a video streaming platform like YouTube.

### Step 1: Clarify & Assume
- 2B MAU, 30% DAU → **600M DAU**
- Upload/View ratio: **1:200** (users watch far more than upload)
- Average video: 5 minutes, 1080p → **~600 MB raw** → encoded to ~150 MB
- Retain all videos indefinitely

### Step 2: Traffic Estimation

```
Daily uploads:
  600M DAU × (1/200) uploads = 3M video uploads/day
  Upload QPS = 3M / 100,000 = 30 upload QPS (small — upload is rare)

Daily views:
  600M × 5 videos/day = 3B video views/day
  Streaming QPS = 3B / 100,000 = 30,000 streaming sessions/sec
```

### Step 3: Storage & Bandwidth

```
Storage:
  Each video stored in multiple resolutions (360p, 720p, 1080p, 4K)
  Total encoded storage per video ≈ 150MB × 4 resolutions = 600 MB
  
  Daily uploads: 30 QPS × 86,400 = 2.6M videos/day
  Daily storage growth: 2.6M × 600 MB = 1.5 PB/day
  
  → Object storage (S3 / Google Cloud Storage) is mandatory — not a DB

Bandwidth (most critical metric for video):
  Average video bitrate: 5 Mbps (1080p)
  Concurrent streams: 30,000 streams/sec
  Total egress bandwidth: 30,000 × 5 Mbps = 150,000 Mbps = 150 Gbps
  
  → No single datacenter handles this → Global CDN is mandatory
  → CDN pre-populates popular videos at edge nodes close to users
```

### Step 4: Architecture Implications

```
Key Decisions:
  1. Object Storage (S3):
     - 1.5 PB/day growth → Only object storage at this scale
     - CDN pulls videos from S3 and caches at edge

  2. Video Processing Pipeline (async):
     - Upload → Store raw → Transcoding queue → FFmpeg workers
     - Process each video into 4+ resolutions asynchronously
     - Store thumbnails separately in object storage

  3. CDN is non-negotiable:
     - 150 Gbps egress → No single datacenter can sustain this
     - Cache top 20% videos (80% of traffic — Pareto) at CDN edge
     - Long-tail videos served from regional origin servers

  4. Metadata DB (PostgreSQL sharded or Cassandra):
     - Only stores metadata: video_id, title, description, creator_id, view_count
     - NOT the video files themselves
```

---

## 9. SLA, Availability & Nine Nines

### Understanding Availability SLAs

| Availability | Downtime per Year | Downtime per Month | Downtime per Week |
|---|---|---|---|
| **99%** (two 9s) | 87.6 hours | 7.3 hours | 1.68 hours |
| **99.9%** (three 9s) | 8.76 hours | 43.8 minutes | 10.1 minutes |
| **99.99%** (four 9s) | 52.6 minutes | 4.38 minutes | 1.01 minutes |
| **99.999%** (five 9s) | 5.26 minutes | 26.3 seconds | 6.05 seconds |
| **99.9999%** (six 9s) | 31.6 seconds | 2.63 seconds | 0.6 seconds |

> 📌 **Interview Tip:** Most commercial SaaS products aim for **three 9s (99.9%)** to **four 9s (99.99%)**. Five 9s (99.999%) requires extreme redundancy and is typically only for financial systems or telecom.

### Calculating Composite Availability

When multiple components are chained, their individual availabilities multiply:

```
System Availability = Component_A × Component_B × Component_C × ...

Example: 3 components each at 99.9%:
  0.999 × 0.999 × 0.999 = 0.997 = 99.7%

→ The more components in your critical path, the lower your overall availability.
→ This is why architecture minimizes the number of synchronous dependencies.
```

### Achieving High Availability

| Technique | Description |
|---|---|
| **Redundancy** | Run N+1 or 2N replicas so single failures don't cause downtime |
| **Health Checks + Auto-failover** | Load balancers detect failures and reroute in <30 seconds |
| **Multi-AZ Deployment** | Deploy across multiple AWS Availability Zones — each AZ is an independent datacenter |
| **Multi-Region Active-Active** | Serve traffic from multiple geographic regions simultaneously |
| **Circuit Breakers** | Prevent cascade failures by failing fast when a dependency is unavailable |
| **Graceful Degradation** | Return cached/stale data or reduced functionality instead of errors |

---

## 10. Common Mistakes & Interview Tips

### Common Estimation Mistakes

| Mistake | Correct Approach |
|---|---|
| Using exact numbers (e.g., 1,024) | Round to 1,000 or 1M for easier math |
| Forgetting replication factor | Always multiply storage by 3x for replication |
| Ignoring peak traffic | Always apply a 2x–5x peak multiplier to average QPS |
| Treating all reads equally | Reads from cache vs. DB have vastly different latencies and costs |
| Forgetting encoding/format overhead | Video/image compression ratios, database index overhead, etc. |
| Not stating assumptions | Always say "I'm assuming X..." |

### The Interviewer's Actual Evaluation Criteria

1. **Does the candidate make reasonable assumptions?** (Not: are the numbers exact?)
2. **Do they separate reads from writes?** (Fundamental scalability insight)
3. **Do they identify the bottleneck resource?** (CPU? Memory? Disk? Network? DB connections?)
4. **Do the numbers drive architecture decisions?** (e.g., "Since read QPS is 50,000, we definitely need a cache")
5. **Are they organized and structured?** (Not rambling — use the 4-step framework)

### Quick Reference Cheat Sheet

```
TRAFFIC:
  1 million requests/day = ~12 QPS
  1 million requests/hour = ~280 QPS
  1 day = 86,400 seconds ≈ 100K seconds

STORAGE:
  1 million rows × 1 KB = 1 GB
  1 billion rows × 1 KB = 1 TB
  Always × 3 for replication

BANDWIDTH:
  1 Gbps NIC = 125 MB/s sustained
  A 100-byte response at 10,000 QPS = 1 MB/s (tiny)
  A 1 MB response at 10,000 QPS = 10 GB/s (CDN required)

PEAK MULTIPLIER:
  Low traffic apps: 2x
  Consumer apps: 3x–5x
  Viral / event-driven: 10x+

CACHE HIT RATE (Pareto Principle):
  20% of data = 80% of reads
  Cache the top 20% → 80% of DB load disappears
```

---

### 💡 Quick Summary for System Design Interviews

1. **Lead with assumptions** — state your inputs clearly before calculating.
2. **Always compute both read and write QPS separately** — they drive different design decisions.
3. **Storage = QPS × record size × seconds per day × days × replication factor**.
4. **Cache whenever read QPS > 10,000** — any single SQL database will struggle beyond this point without indexing perfection and replication.
5. **Apply the Pareto Principle (80/20)** — 20% of content drives 80% of traffic. Cache it aggressively.
6. **Five 9s (99.999%) is exceptionally hard** — be realistic about what 99.9% buys you vs. the engineering cost of 99.999%.
7. **Let the numbers guide your architecture** — high write QPS → Cassandra; large binary objects → object storage; high read QPS → cache; cross-region reads → CDN.
