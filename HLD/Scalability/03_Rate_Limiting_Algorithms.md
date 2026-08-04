# 🛡️ Rate Limiting Algorithms: Distributed Traffic Control

In a high-scale system serving millions of users, protecting your backend from exhaustion is just as critical as routing traffic. **Rate Limiting** is the practice of controlling the rate of requests sent by clients to prevent abuse, resource starvation, service degradation, and unexpected costs (e.g., third-party LLM API bills, transactional emails).

This guide is an exhaustive, production-grade deep dive into the engineering principles of **Rate Limiting**, its core algorithms, and the complexities of running it in a distributed environment.

---

## 📑 Table of Contents

1. [Rate Limiting vs. Throttling vs. Traffic Shaping](#1-rate-limiting-vs-throttling-vs-traffic-shaping)
2. [Core Rate Limiting Algorithms](#2-core-rate-limiting-algorithms)
   * [Token Bucket](#21-token-bucket)
   * [Leaky Bucket](#22-leaky-bucket)
   * [Fixed Window Counter](#23-fixed-window-counter)
   * [Sliding Window Log](#24-sliding-window-log)
   * [Sliding Window Counter](#25-sliding-window-counter)
3. [Distributed Rate Limiting: Architecture & Pitfalls](#3-distributed-rate-limiting-architecture--pitfalls)
   * [Race Conditions & Lua Scripting](#31-race-conditions--lua-scripting)
   * [Centralized vs. Local Sync (Consistency vs. Latency)](#32-centralized-vs-local-sync-consistency-vs-latency)
   * [Resilience: Fail-Open vs. Fail-Closed](#33-resilience-fail-open-vs-fail-closed)
4. [Production Implementation (Redis + Lua Script)](#4-production-implementation-redis--lua-script)
5. [Standard HTTP Rate Limit Headers](#5-standard-http-rate-limit-headers)
6. [System Design Interview Cheat Sheet](#6-system-design-interview-cheat-sheet)

---

## 1. Rate Limiting vs. Throttling vs. Traffic Shaping

While often used interchangeably, these three concepts operate at different layers of traffic management:

| Concept | Action | Typical Use Case |
| :--- | :--- | :--- |
| **Rate Limiting** | Hard block (`HTTP 429 Too Many Requests`) when a client exceeds a threshold in a given window. | Protecting public APIs from abuse/DDoS. |
| **Throttling** | Temporarily slows down response times or degrades client access levels instead of outright blocking. | Managing server CPU spikes by delaying non-critical background jobs. |
| **Traffic Shaping** | Buffers bursts of packets in a queue to output a smooth, predictable stream of traffic. | Queueing external API webhooks before sending them to processing nodes. |

```
                       TRAFFIC SHAPING (Buffering)
                       
  Incoming Bursty Traffic                 Outgoing Smooth Traffic
   (10 reqs at once)                       (Constant 1 req/sec)
  ┌───┐┌───┐┌───┐┌───┐                     ┌───┐     ┌───┐     ┌───┐
  │ R ││ R ││ R ││ R │ ───► [ Queue ] ───► │ R │ ──► │ R │ ──► │ R │
  └───┘└───┘└───┘└───┘                     └───┘     └───┘     └───┘
```

---

## 2. Core Rate Limiting Algorithms

To implement rate limiting, you must select an algorithm that matches your traffic profile, memory constraints, and accuracy requirements.

---

### 2.1 Token Bucket

The **Token Bucket** algorithm is the industry standard for general API rate limiting. It is used by major platforms like Stripe, Kong, and AWS API Gateway.

#### 1. Concept:
* A bucket has a maximum capacity $C$.
* The bucket is filled with tokens at a constant rate $r$ tokens per unit of time (e.g., $10$ tokens per second).
* When a request arrives, the system attempts to draw 1 token from the bucket.
* If a token is available, the request is allowed, and the token is removed.
* If the bucket is empty, the request is dropped (`429 Too Many Requests`).

```
                    Token Refill (Rate = r/sec)
                                │
                                ▼
                       ┌─────────────────┐
                       │  Tokens (o o o) │  Capacity (C)
                       │   o   o    o    │
                       └────────┬────────┘
                                │
                        Request │ (Consumes 1 token)
                                ▼
                        [ Allow / Drop ]
```

#### 2. Mathematical Model & Refill Mechanics:
Instead of running a background thread to refill the bucket every fraction of a second (which is highly CPU-inefficient), we calculate the token count dynamically when a request arrives.

Let:
* $T_{\text{last}}$ be the timestamp of the last request.
* $T_{\text{curr}}$ be the timestamp of the current request.
* $Tokens$ be the current number of tokens in the bucket.
* $C$ be the maximum capacity.
* $r$ be the refill rate per second.

$$\Delta t = T_{\text{curr}} - T_{\text{last}}$$
$$Tokens_{\text{refilled}} = \Delta t \times r$$
$$Tokens_{\text{new}} = \min(C, Tokens + Tokens_{\text{refilled}})$$

If $Tokens_{\text{new}} \ge 1$:
* Allow the request.
* $Tokens_{\text{final}} = Tokens_{\text{new}} - 1$.
* Update $T_{\text{last}} = T_{\text{curr}}$.

#### 3. Complexities:
* **Time Complexity:** $O(1)$ (Mathematical formula calculation).
* **Space Complexity:** $O(1)$ (Stores only two variables: `tokens` and `last_updated_timestamp`).

#### 4. Pros & Cons:
* **Pros:** Allows sudden bursts of traffic (up to capacity $C$) which is natural for API users loading pages. Memory footprint is minimal.
* **Cons:** Hard to configure the refill rate $r$ and capacity $C$ accurately without profiling real production traffic.

---

### 2.2 Leaky Bucket

The **Leaky Bucket** algorithm is structurally similar to the Token Bucket, but it smooths out bursts, ensuring a constant, stable outflow of requests. It is commonly used in traffic shaping and data transmission protocols.

#### 1. Concept:
* A bucket is represented as a FIFO (First-In-First-Out) queue with capacity $C$.
* When a request arrives:
  * If the queue has space, it is appended to the queue.
  * If the queue is full, the request is dropped immediately.
* A background worker pulls requests off the queue and processes them at a constant, fixed rate $r$ (e.g., exactly 1 request every 100ms).

```
                        Request Burst In
                         (┌───┐ ┌───┐ ┌───┐)
                          ▼   ▼   ▼
                        ┌───────────┐
                        │ Q1 Q2 Q3  │  Queue Capacity (C)
                        └─────┬─────┘
                              │ Leak Rate (r)
                              ▼
                      Constant Processing
```

#### 2. Complexities:
* **Time Complexity:** $O(1)$ to push/pop from queue.
* **Space Complexity:** $O(C)$ to buffer the requests in the queue.

#### 3. Pros & Cons:
* **Pros:** Guarantees a smooth flow of egress traffic, protecting downstream servers from any packet bursts.
* **Cons:** Increases response latency because bursty requests sit in the queue waiting to leak out. If the queue fills up, new requests are dropped even if the backend is idle.

---

### 2.3 Fixed Window Counter

A simple approach that partitions time into static, equal-sized windows and counts requests within each window.

#### 1. Concept:
* Time is split into windows of length $W$ (e.g., 1-minute blocks: 10:00 to 10:01, 10:01 to 10:02).
* Each client has a counter mapped to the current window.
* If a request's timestamp falls within the current window and the counter is less than limit $L$, the counter increments, and the request is allowed.
* If counter exceeds $L$, the request is dropped.

```
       Window 1 (Limit = 3)          Window 2 (Limit = 3)
     ┌────────────────────────┐    ┌────────────────────────┐
     │  Req1   Req2   Req3    │    │  Req4                  │
     ├────────────────────────┤    ├────────────────────────┤
    10:00                    10:01                        10:02
```

#### 2. The Boundary Reset Spike (Vulnerability):
This algorithm suffers from a major design flaw: a traffic spike can double the allowed limit at the window boundaries.

Consider a limit of $100$ requests per minute.
* A user sends 100 requests at `10:00:59` (allowed, as they fit inside the `10:00 - 10:01` window).
* The window resets at `10:01:00`.
* The user sends another 100 requests at `10:01:01` (allowed, as they fit inside the new `10:01 - 10:02` window).

The client succeeded in making **200 requests within a 2-second period**, bypassing the 100 req/min limit and potentially knocking down your server!

```
                  THE BOUNDARY SPIKE PROBLEM
                  
             Window 1 (10:00 - 10:01)   Window 2 (10:01 - 10:02)
                            ┌───────────┬───────────┐
                            │           │           │
    Requests:               │    100    │    100    │
                            │  requests │  requests │
                            └─────▲─────┴─────▲─────┘
                                  │           │
                             10:00:59       10:01:01
                             
                     [ 200 requests in 2 seconds! ]
```

#### 3. Complexities:
* **Time Complexity:** $O(1)$.
* **Space Complexity:** $O(1)$ per client key.

#### 4. Pros & Cons:
* **Pros:** Extremely simple to implement (e.g., Redis `INCR` with an `EXPIRE` time matching the window duration).
* **Cons:** Unstable boundary performance allows traffic bursts of up to $2 \times L$.

---

### 2.4 Sliding Window Log

To resolve the boundary reset spike, the **Sliding Window Log** tracks the exact timestamp of every single request made by a client.

#### 1. Concept:
* Maintain a sorted set (like Redis ZSET) of request timestamps for each client.
* When a request arrives at $T_{\text{curr}}$:
  1. Remove all timestamps in the set that are older than $T_{\text{curr}} - W$ (sliding window cleanup).
  2. Count the remaining elements in the set.
  3. If the count is less than limit $L$:
     * Allow the request.
     * Add $T_{\text{curr}}$ to the set.
  4. If the count is greater than or equal to $L$, deny the request.

```
      Timestamps: [ 10:00:15, 10:00:45, 10:00:55 ]  (Now = 10:01:10, W = 1 min)
                                            
      1. Prune older than (10:01:10 - 1m = 10:00:10):
         -> Keep all since they are > 10:00:10.
      2. If total count < Limit:
         -> Add current timestamp 10:01:10.
```

#### 2. Complexities:
* **Time Complexity:** $O(\log N)$ where $N$ is the number of requests in the window (for sorting and deletion).
* **Space Complexity:** $O(N)$ because every request timestamp is saved in memory.

#### 3. Pros & Cons:
* **Pros:** Extremely accurate. The rate limit is never bypassed at window boundaries because the window slides dynamically.
* **Cons:** High memory usage. If a client is allowed $10,000$ requests per hour, you must store $10,000$ timestamp integers in memory *per user*. Under millions of users, this will exhaust your cache memory (Redis/RAM) quickly.

---

### 2.5 Sliding Window Counter

This is a hybrid algorithm that combines the low memory usage of the Fixed Window Counter with the accuracy of the Sliding Window Log. It is the algorithm of choice for memory-constrained distributed environments.

#### 1. Concept:
Instead of storing all timestamps, we store only the request counters of the **current window** and the **previous window**.
We assume that the request rate within a window is uniformly distributed.

```
       Previous Window (1 min)          Current Window (1 min)
     ┌────────────────────────┐       ┌────────────────────────┐
     │      Count = 100       │       │       Count = 30       │
     └────────────────────────┘       └────────────────────────┘
     ▲                    ▲           ▲      ▲                 ▲
   10:00                10:00:36    10:01  10:01:18          10:02
                          │                  │
                          └───── 1 minute ───┘
                           (Sliding Window)
```

#### 2. Mathematical Formulation:
Let:
* $W$ be the window size (e.g., 60 seconds).
* $T_{\text{curr\_win}}$ be the start time of the current window.
* $Count_{\text{prev}}$ be the total requests in the previous window.
* $Count_{\text{curr}}$ be the total requests in the current window.
* $t$ be the offset into the current window (i.e., $T_{\text{current\_time}} - T_{\text{curr\_win}}$).

The overlap percentage of the sliding window with the previous window is:

$$\text{Overlap} = 1 - \frac{t}{W}$$

The estimated number of requests in the current sliding window is:

$$\text{Estimated Requests} = (Count_{\text{prev}} \times \text{Overlap}) + Count_{\text{curr}}$$

If $\text{Estimated Requests} < L$:
* Allow the request.
* Increment $Count_{\text{curr}}$.

#### 3. Concrete Example:
Suppose a limit is **100 req/min**.
* In the previous minute (`10:00 - 10:01`), the user made **100 requests** ($Count_{\text{prev}} = 100$).
* In the current minute (`10:01 - 10:02`), the user has made **30 requests** ($Count_{\text{curr}} = 30$).
* A new request arrives at `10:01:18` ($18$ seconds into the current minute).

Let's calculate the sliding window overlap:
* The current window elapsed time is $18$ seconds.
* The remaining window overlap with the previous block is $60 - 18 = 42$ seconds ($70\%$ of the window).
* $\text{Overlap} = 1 - \frac{18}{60} = 0.70$.

$$\text{Estimated Requests} = (100 \times 0.70) + 30 = 70 + 30 = 100$$

Since the estimated count is $100$ (which hits the limit), any request at `10:01:18` is blocked!

#### 4. Complexities:
* **Time Complexity:** $O(1)$ (Only standard mathematical additions and multiplications).
* **Space Complexity:** $O(1)$ (Two counters per client key).

#### 5. Pros & Cons:
* **Pros:** Extremely memory efficient (uses only two numbers). Solves the boundary reset spike because it smooths out the transitions based on history.
* **Cons:** Assumes uniform distribution of requests within the window. If the previous window had all 100 requests in the first 5 seconds, the calculation still assumes they were spread evenly, which can cause a slight margin of error (empirically $< 5\%$).

---

## 3. Distributed Rate Limiting: Architecture & Pitfalls

When scaling out your application servers across regions, rate limiting shifts from a simple in-memory hash map lookup to a complex distributed systems problem.

```
    [ Client A ]      [ Client B ]
          │                 │
          ▼                 ▼
   ┌─────────────┐   ┌─────────────┐
   │ API Gateway │   │ API Gateway │   ◄── Local memory rate limiters are isolated!
   │   Node 1    │   │   Node 2    │       Must sync or query a shared store.
   └──────┬──────┘   └──────┬──────┘
          │                 │
          ▼                 ▼
   ┌───────────────────────────────┐
   │    Distributed Cache Layer    │   ◄── Introducing serialization delay,
   │      (Redis Cluster / DB)     │       race conditions, and network lag.
   └───────────────────────────────┘
```

---

### 3.1 Race Conditions & Lua Scripting

If you run a sliding window or token bucket check across multiple application servers querying a centralized Redis cache, you will encounter the **Read-Modify-Write** race condition.

#### The Race Scenario:
1. Client A sends two requests simultaneously.
2. Request 1 hits API Gateway Node 1; Request 2 hits API Gateway Node 2.
3. Node 1 reads Redis counter (value is $99$, limit is $100$).
4. Node 2 reads Redis counter (value is $99$, limit is $100$).
5. Node 1 increments counter to $100$ and updates Redis. Request is allowed.
6. Node 2 increments counter to $100$ and updates Redis. Request is allowed.

The client successfully bypassed the rate limit ($101$ requests allowed).

#### The Solution: Atomic Execution via Redis Lua Scripts
To prevent race conditions, the check-and-increment operations must occur as a single atomic transaction.
Because Redis executes scripts in a single-threaded event loop, a **Lua Script** sent to Redis runs entirely without interruption from other commands. No locks are required, keeping latency near-zero.

---

### 3.2 Centralized vs. Local Sync (Consistency vs. Latency)

Should you check a central Redis cluster for every single incoming HTTP request, or use local memory rate limiting and synchronize asynchronously?

```
                     Distributed Rate Limiting Topologies
                     
    CENTRALIZED (Strong Consistency)           HYBRID / LOCAL SYNC (Low Latency)
    
     Client                                     Client
       │                                          │
       ▼                                          ▼
  ┌─────────┐                                ┌─────────┐
  │ Gateway │                                │ Gateway │ ◄── Check Local Memory (0ms)
  └────┬────┘                                └────┬────┘
       │ Network hop (2ms)                        │
       ▼                                          │ Sync asynchronously
  ┌─────────┐                                     ▼ (Batched background thread)
  │  Redis  │                                ┌─────────┐
  │         │                                │  Redis  │
  └─────────┘                                └─────────┘
```

#### Topology A: Centralized Database (e.g., Redis Cluster)
* **Design:** The API Gateway intercepts the request, calls Redis (`EVAL script`), gets the decision, and forwards or blocks.
* **Trade-off:**
  * **Pros:** Highly consistent. If a client hits their limit, they are blocked globally across all servers instantly.
  * **Cons:** Adds network latency ($1-3\text{ ms}$ round trip per API call). If the Redis cluster goes down, your API Gateway breaks.

#### Topology B: Local Memory caching with Asynchronous Syncing
* **Design:** Each API Gateway keeps a local token bucket/counter in its RAM. A background thread aggregates counts and flushes them to Redis or propagates updates to other gateways via a **Gossip Protocol** or Redis Pub/Sub.
* **Trade-off:**
  * **Pros:** Blazing fast. Checking local RAM takes microseconds. Resilience is high (if Redis dies, gateways continue rate-limiting locally).
  * **Cons:** Loose consistency. A client can make rapid concurrent requests across different global gateways, temporarily exceeding their limit until the sync background thread converges.

---

### 3.3 Resilience: Fail-Open vs. Fail-Closed

What happens when the rate limiting database (Redis) suffers an outage?

* **Fail-Open (Recommended for standard APIs):** If the rate limiter fails, allow the request to proceed.
  * *Reasoning:* It is better to risk overloading the backend databases than to reject 100% of legitimate client requests, causing a total outage for users.
* **Fail-Closed (Required for billing-sensitive or security APIs):** If the rate limiter fails, block all incoming requests.
  * *Reasoning:* Used for APIs where processing a request costs money (like querying OpenAI GPT-4) or has high security implications (like login/auth endpoints).

---

## 4. Production Implementation (Redis + Lua Script)

Here is a production-grade, thread-safe implementation of a **Token Bucket Rate Limiter** using Redis and a Lua script. It uses dynamic timestamp calculation to compute refills.

### Redis Lua Script (`rate_limiter.lua`)

```lua
-- KEYS[1]: The rate limiter cache key (e.g., "ratelimit:user_12345")
-- ARGV[1]: Bucket capacity (maximum tokens)
-- ARGV[2]: Refill rate (tokens per millisecond)
-- ARGV[3]: Current timestamp (Unix epoch milliseconds)
-- ARGV[4]: Cost of this request (usually 1)

local key = KEYS[1]
local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])
local now = tonumber(ARGV[3])
local cost = tonumber(ARGV[4])

-- Retrieve current state from Redis Hash map
local state = redis.call('HMGET', key, 'tokens', 'last_updated')
local tokens = tonumber(state[1])
local last_updated = tonumber(state[2])

-- If key does not exist, initialize bucket to full capacity
if not tokens or not last_updated then
    tokens = capacity
    last_updated = now
else
    -- Calculate refilled tokens based on elapsed time
    local elapsed = now - last_updated
    if elapsed > 0 then
        local generated = elapsed * refill_rate
        tokens = math.min(capacity, tokens + generated)
        last_updated = now
    end
end

-- Check if bucket has enough tokens to handle the request
if tokens >= cost then
    tokens = tokens - cost
    -- Save the updated state back to Redis
    redis.call('HMSET', key, 'tokens', tokens, 'last_updated', last_updated)
    
    -- Set TTL on the key to prevent memory leaks (TTL = window to refill bucket completely)
    local time_to_fill_bucket = math.ceil(capacity / refill_rate) / 1000
    redis.call('EXPIRE', key, math.max(3600, time_to_fill_bucket))
    
    return {1, tokens} -- Return 1 (Allowed) and remaining tokens
else
    -- Request blocked, return 0 and remaining tokens
    return {0, tokens}
end
```

### Application Middleware Pseudocode (Go/Java style)

```go
func RateLimiterMiddleware(w http.ResponseWriter, r *http.Request) {
    userID := GetClientID(r)
    key := fmt.Sprintf("ratelimit:%s", userID)

    // Configuration parameters
    capacity := 100.0             // Max 100 requests in bucket
    refillRate := 0.0167          // 1 request per minute (~0.0167 req/sec) 
                                  // In milliseconds: 1 / 60000 = 1.67e-5 tokens/ms
    now := time.Now().UnixMilli()
    cost := 1

    // Execute Lua Script atomically
    result, err := redisClient.Eval(ctx, luaScript, []string{key}, capacity, refillRate, now, cost).Result()
    if err != nil {
        // Fall-Open strategy: Log error and allow request
        log.Errorf("Rate limiter error: %v. Failing open.", err)
        NextHandler(w, r)
        return
    }

    allowed := result.([]interface{})[0].(int64)
    remaining := result.([]interface{})[1].(float64)

    // Set standard rate limit headers
    w.Header().Set("X-RateLimit-Limit", fmt.Sprintf("%f", capacity))
    w.Header().Set("X-RateLimit-Remaining", fmt.Sprintf("%f", remaining))

    if allowed == 0 {
        w.Header().Set("Retry-After", "60")
        http.Error(w, "Too Many Requests", http.StatusTooManyRequests)
        return
    }

    NextHandler(w, r)
}
```

---

## 5. Standard HTTP Rate Limit Headers

When a system enforces rate limits, it must communicate this to clients transparently using standard HTTP headers. This allows API clients to throttle their own outgoing requests and avoid getting blocked.

* **`X-RateLimit-Limit`**: The maximum number of requests allowed within the defined period.
* **`X-RateLimit-Remaining`**: The number of requests remaining inside the current window.
* **`X-RateLimit-Reset`**: The Unix timestamp indicating when the current rate limit window resets.
* **`Retry-After`**: Used in combination with `429 Too Many Requests`. Tells the client exactly how many seconds they must wait before sending another request.

```http
HTTP/1.1 429 Too Many Requests
Content-Type: application/json
Retry-After: 35
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1785984035

{
  "status": 429,
  "error": "Too Many Requests",
  "message": "Rate limit exceeded. Please try again in 35 seconds."
}
```

---

## 6. System Design Interview Cheat Sheet

When asked to design a rate limiter in an interview, structure your thoughts with this playbook:

1. **Clarify the Requirements:**
   * *Is it client-side or server-side rate limiting?* (Server-side).
   * *What are the identifiers?* (IP address, JWT User ID, API Key).
   * *What is the scale?* (Millions of active users, low latency is critical).
   * *Fail-open or Fail-closed?* (Fail-open for typical APIs, Fail-closed for billing).

2. **Select the Right Algorithm:**
   * Need to handle **bursty traffic**? Choose **Token Bucket**.
   * Need to **smooth out traffic** flow for downstream processors? Choose **Leaky Bucket**.
   * Running in a **distributed environment with strict memory limits**? Choose **Sliding Window Counter**.
   * Avoid **Fixed Window Counter** due to the boundary double-traffic vulnerability.

3. **Address the Architecture:**
   * Place the rate limiter at the **API Gateway** level (e.g., Kong, Envoy) to shield internal microservices.
   * Address **Race Conditions** by explaining that you would execute check-and-decrement actions atomically using **Redis Lua Scripts**.
   * Propose **Local Caching with Asynchronous Syncing** if the interviewer demands sub-millisecond latencies and accepts eventual consistency.
