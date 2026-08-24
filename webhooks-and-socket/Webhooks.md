# 🔌 WebSockets & Webhooks: Real-Time Communication Patterns

This guide covers the three real-time communication strategies (Polling, WebSockets, SSE), the internal mechanics of WebSocket connections, how Webhooks work with security and idempotency, FastAPI code examples, and production-grade scaling patterns.

---

## 🗺️ What This Guide Covers

```
    Real-Time Communication Topics
    ─────────────────────────────────────────────────────────────────────
     1. Polling vs WebSockets vs SSE  →  The 3 real-time strategies
     2. WebSocket Internals           →  Handshake, lifecycle, frames
     3. Webhook Internals             →  Delivery, HMAC, idempotency
     4. FastAPI Implementation        →  WebSocket + Webhook code examples
     5. Architecture Patterns         →  Webhook → Queue → WebSocket push
     6. Scaling & Failure Points      →  What breaks first at high load
    ─────────────────────────────────────────────────────────────────────
```

---

## 1. The 3 Real-Time Communication Strategies

Modern applications need to deliver data to clients in real-time. There are three main approaches, each with different trade-offs.

```
    ┌──────────────────────────────────────────────────────────────────────┐
    │                THE 3 REAL-TIME STRATEGIES                           │
    │                                                                      │
    │  CLIENT          SERVER         CLIENT          SERVER               │
    │    │ ──request──► │               │ ──request──► │                  │
    │    │ ◄──no data── │               │ ......wait..... │               │
    │    │              │               │ ◄──response─ │                  │
    │    │ ──request──► │               │ ──request──► │                  │
    │    │ ◄──no data── │               │ ......wait..... │               │
    │    │              │               │ ◄──response─ │                  │
    │  SHORT POLLING               LONG POLLING                           │
    │  (Repeated requests)         (Server holds open until data)         │
    │                                                                      │
    │  CLIENT          SERVER                                              │
    │    │ ──HTTP Upgrade──► │                                            │
    │    │ ◄──101 Switching──│                                            │
    │    │ ═══════════════════ (Persistent Full-Duplex Tunnel) ══════════ │
    │    │ ◄──push data────  │                                            │
    │    │ ──send message──► │                                            │
    │  WEBSOCKET                                                           │
    │  (Persistent bidirectional connection)                              │
    └──────────────────────────────────────────────────────────────────────┘
```

### Comparison Table

| Feature | Short Polling | Long Polling | WebSocket | SSE |
| :--- | :--- | :--- | :--- | :--- |
| **Direction** | Client → Server | Client → Server | Bidirectional | Server → Client only |
| **Connection** | New HTTP per request | New HTTP per response | Single persistent | Single persistent |
| **Latency** | High (polling interval) | Medium | Very Low | Very Low |
| **Server Load** | ❌ Very High | ⚠️ Medium | ✅ Low | ✅ Low |
| **Complexity** | ✅ Simple | ⚠️ Medium | ❌ Complex | ✅ Simple |
| **Use Case** | Legacy systems | Chat, notifications | Live games, collaboration | Stock tickers, feeds |

---

### Short Polling

Client sends a request every N seconds regardless of whether there is new data.

```python
# Client-side simulation (JavaScript fetch)
setInterval(async () => {
    const res = await fetch('/api/notifications')
    const data = await res.json()
    renderNotifications(data)
}, 3000)  # Every 3 seconds

# ❌ Problems:
# - 95% of requests return empty {"notifications": []}
# - 1 million users × 20 requests/min = 20 million req/min on your server
# - Wastes bandwidth, CPU, and database queries
```

---

### Long Polling

Client sends a request; server **holds it open** until data is available (or timeout).

```python
# FastAPI long polling endpoint
from fastapi import FastAPI
import asyncio

app = FastAPI()

@app.get("/api/notifications/poll")
async def long_poll(user_id: str, timeout: int = 30):
    deadline = asyncio.get_event_loop().time() + timeout
    while asyncio.get_event_loop().time() < deadline:
        notifications = await get_pending_notifications(user_id)
        if notifications:
            return {"notifications": notifications}
        await asyncio.sleep(1)  # Check every 1 second
    return {"notifications": []}  # Timeout — client re-requests

# ⚠️ Better than short polling, but:
# - Still creates repeated HTTP connections on timeout/response
# - Holds server connections open (limits horizontal scalability)
# - Harder to implement correctly (timeouts, reconnects)
```

---

### Server-Sent Events (SSE) — The Simpler One-Way Alternative

SSE is a one-directional persistent connection (Server → Client only) over standard HTTP. Much simpler than WebSockets when you only need to push data from server to client.

```python
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
import asyncio

app = FastAPI()

async def event_stream(user_id: str):
    """Generator that yields SSE-formatted messages"""
    while True:
        notifications = await get_new_notifications(user_id)
        if notifications:
            for notif in notifications:
                # SSE format: "data: <json>\n\n"
                yield f"data: {notif.json()}\n\n"
        await asyncio.sleep(1)

@app.get("/api/events/{user_id}")
async def sse_endpoint(user_id: str):
    return StreamingResponse(
        event_stream(user_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive"
        }
    )

# ✅ Use SSE when:
# - You only need server → client push (notifications, live feeds, progress bars)
# - You want auto-reconnect (browsers handle SSE reconnection natively)
# - You want simplicity over WebSocket's bidirectional complexity
```

---

## 2. WebSocket Internals: Connection Lifecycle

### The HTTP Upgrade Handshake

A WebSocket connection always starts as an HTTP/1.1 request. The client requests an upgrade, and the server either accepts (101 Switching Protocols) or rejects.

```
    CLIENT                                           SERVER
      │                                               │
      │  GET /ws HTTP/1.1                             │
      │  Host: api.example.com                        │
      │  Upgrade: websocket                           │
      │  Connection: Upgrade                          │
      │  Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ== │
      │  Sec-WebSocket-Version: 13                   │
      │ ──────────────────────────────────────────► │
      │                                               │
      │  HTTP/1.1 101 Switching Protocols             │
      │  Upgrade: websocket                           │
      │  Connection: Upgrade                          │
      │  Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZR │
      │ ◄────────────────────────────────────────── │
      │                                               │
      │ ══════════ Persistent Full-Duplex Tunnel ═══ │
      │ ──── Text / Binary Frame ──────────────────► │
      │ ◄─── Text / Binary Frame ─────────────────── │
      │ ──── Ping Frame ────────────────────────────► │
      │ ◄─── Pong Frame ─────────────────────────── │
      │                                               │
      │  Close Frame (code: 1000 Normal Closure)     │
      │ ──────────────────────────────────────────► │
      │ ◄─── Close Frame ─────────────────────────── │
      │                                               │
```

### WebSocket Frame Types

| Frame Type | Purpose |
| :--- | :--- |
| **Text** | UTF-8 text data (JSON payloads) |
| **Binary** | Raw binary data (images, audio) |
| **Ping** | Server/Client heartbeat — "are you alive?" |
| **Pong** | Reply to Ping — "yes, still here" |
| **Close** | Initiates graceful connection shutdown |

### Close Codes (Important for Debugging)

| Code | Meaning |
| :--- | :--- |
| `1000` | Normal Closure — clean shutdown |
| `1001` | Going Away — server shutting down |
| `1006` | Abnormal Closure — connection dropped unexpectedly |
| `1008` | Policy Violation — e.g., failed authentication |
| `1011` | Internal Server Error |

---

## 3. Webhook Internals: Delivery, Security & Idempotency

### What is a Webhook?

A Webhook is a **server-to-server HTTP POST** that an external service sends to your backend when a specific event occurs. It is the opposite of an API call — instead of you polling them, **they push the event to you**.

```
    WEBHOOK FLOW (Stripe payment example):
    ──────────────────────────────────────────────────────────────────
    Customer pays on Stripe
        ↓
    Stripe detects "payment_intent.succeeded" event
        ↓
    Stripe sends HTTP POST to your webhook endpoint:
    POST https://api.yourdomain.com/webhooks/stripe
    Headers: { Stripe-Signature: t=1234...,v1=abc... }
    Body: { "type": "payment_intent.succeeded", "data": { ... } }
        ↓
    YOUR BACKEND:
    1. Verifies the Stripe-Signature header (HMAC-SHA256)
    2. Returns HTTP 200 immediately (within 5 seconds!)
    3. Processes the event asynchronously (queue/background task)
        ↓
    Stripe marks webhook as "delivered" — stops retrying
    ──────────────────────────────────────────────────────────────────
```

---

### Webhook Security: HMAC-SHA256 Signature Verification

**Critical:** Never trust a webhook payload without verifying it came from the genuine sender. Stripe (and most providers) sign every webhook with an **HMAC-SHA256 signature** using a shared secret.

```python
import hmac
import hashlib
from fastapi import FastAPI, Request, HTTPException, Header

app = FastAPI()
STRIPE_WEBHOOK_SECRET = "whsec_your_secret_key_here"  # From Stripe Dashboard

@app.post("/webhooks/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(None, alias="stripe-signature")
):
    # Step 1: Get raw request body (MUST be raw bytes, not parsed JSON)
    payload = await request.body()

    # Step 2: Verify the HMAC-SHA256 signature
    try:
        verified_event = verify_stripe_signature(payload, stripe_signature)
    except ValueError as e:
        # Signature mismatch = reject immediately
        raise HTTPException(status_code=400, detail=f"Invalid signature: {e}")

    # Step 3: Return 200 IMMEDIATELY — NEVER do slow work here!
    # Stripe will retry if you don't respond within 5 seconds
    event_type = verified_event.get("type")
    event_id   = verified_event.get("id")

    # Step 4: Enqueue for async processing
    await task_queue.enqueue("process_stripe_event", {
        "event_id":   event_id,
        "event_type": event_type,
        "data":       verified_event.get("data")
    })

    return {"status": "received"}  # Always return 200 quickly


def verify_stripe_signature(payload: bytes, sig_header: str) -> dict:
    """Verify Stripe webhook signature using HMAC-SHA256"""
    import time, json

    # Stripe-Signature header format: "t=<timestamp>,v1=<signature>"
    parts = dict(item.split("=", 1) for item in sig_header.split(","))
    timestamp = parts.get("t")
    signature = parts.get("v1")

    if not timestamp or not signature:
        raise ValueError("Missing signature components")

    # Reject webhooks older than 5 minutes (replay attack protection)
    if abs(time.time() - int(timestamp)) > 300:
        raise ValueError("Webhook timestamp too old — possible replay attack")

    # Compute expected signature: HMAC-SHA256(secret, "timestamp.payload")
    signed_payload = f"{timestamp}.{payload.decode('utf-8')}"
    expected_sig = hmac.new(
        STRIPE_WEBHOOK_SECRET.encode("utf-8"),
        signed_payload.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    # Timing-safe comparison (prevents timing attacks)
    if not hmac.compare_digest(expected_sig, signature):
        raise ValueError("Signature mismatch")

    return json.loads(payload)
```

---

### Idempotency: Handling Duplicate Webhook Deliveries

Stripe and all major providers **retry webhooks** if they don't receive a 200 response. Your handler may receive the same event **multiple times**. Your code must be idempotent — processing the same event twice should have the same result as processing it once.

```python
import redis

redis_client = redis.Redis(host='localhost', port=6379)

async def process_stripe_event(event_id: str, event_type: str, data: dict):
    """Idempotent event processor — safe to call multiple times"""

    # Step 1: Check if we've already processed this event_id
    cache_key = f"webhook:processed:{event_id}"
    already_processed = redis_client.get(cache_key)

    if already_processed:
        print(f"Skipping duplicate event: {event_id}")
        return  # Idempotency: silently skip duplicates

    # Step 2: Process the event based on type
    if event_type == "payment_intent.succeeded":
        await activate_user_subscription(data["object"]["customer"])
    elif event_type == "customer.subscription.deleted":
        await deactivate_user_subscription(data["object"]["customer"])

    # Step 3: Mark as processed in Redis with 24h TTL
    # (prevents reprocessing, but eventually cleans up)
    redis_client.setex(cache_key, 86400, "1")
```

---

## 4. FastAPI WebSocket Implementation

### Basic WebSocket Endpoint

```python
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import json

app = FastAPI()

@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    # Step 1: Accept the connection (completes the handshake)
    await websocket.accept()
    print(f"User {user_id} connected")

    try:
        while True:
            # Step 2: Receive a message from the client
            raw = await websocket.receive_text()
            message = json.loads(raw)

            # Step 3: Process and respond
            response = {"echo": message, "from": "server"}
            await websocket.send_text(json.dumps(response))

    except WebSocketDisconnect as e:
        print(f"User {user_id} disconnected. Code: {e.code}")
```

---

### Connection Manager: Broadcasting to Multiple Clients

In production, you need a **Connection Manager** to track all active WebSocket connections and broadcast messages selectively.

```python
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import Dict, List
import json

class ConnectionManager:
    """Manages all active WebSocket connections"""

    def __init__(self):
        # user_id → list of WebSocket connections (user may have multiple tabs)
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
        print(f"User {user_id} connected. Total users: {len(self.active_connections)}")

    def disconnect(self, user_id: str, websocket: WebSocket):
        if user_id in self.active_connections:
            self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]

    async def send_to_user(self, user_id: str, message: dict):
        """Send a message to ALL connections of a specific user"""
        connections = self.active_connections.get(user_id, [])
        disconnected = []

        for ws in connections:
            try:
                await ws.send_text(json.dumps(message))
            except Exception:
                disconnected.append(ws)

        # Clean up dead connections
        for ws in disconnected:
            self.disconnect(user_id, ws)

    async def broadcast(self, message: dict):
        """Send to ALL connected users (e.g., system announcements)"""
        for user_id in list(self.active_connections.keys()):
            await self.send_to_user(user_id, message)


manager = ConnectionManager()
app = FastAPI()

@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await manager.connect(user_id, websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Echo back to sender
            await manager.send_to_user(user_id, {"msg": data, "type": "echo"})
    except WebSocketDisconnect:
        manager.disconnect(user_id, websocket)
```

---

## 5. The Full Architecture: Webhook → Queue → WebSocket Push

This is the correct production pattern for notifying specific users after an external event (e.g., Stripe payment success).

```
    ┌─────────────────────────────────────────────────────────────────────┐
    │             CORRECT PRODUCTION ARCHITECTURE                         │
    │                                                                     │
    │  Stripe / GitHub / Twilio                                           │
    │    │ HTTP POST (signed webhook)                                     │
    │    ▼                                                                │
    │  FastAPI Webhook Endpoint                                           │
    │    │ 1. Verify HMAC signature                                       │
    │    │ 2. Return HTTP 200 immediately                                 │
    │    │ 3. Enqueue event to task queue                                 │
    │    ▼                                                                │
    │  ┌────────────────────┐                                             │
    │  │ Task Queue (Redis/ │                                             │
    │  │ Celery / RQ)       │                                             │
    │  └────────────────────┘                                             │
    │    │                                                                │
    │    │ Background Worker picks up event                               │
    │    ▼                                                                │
    │  Business Logic (update DB, check user, etc.)                      │
    │    │                                                                │
    │    │ Notify relevant user(s) via WebSocket                          │
    │    ▼                                                                │
    │  ConnectionManager.send_to_user(user_id, notification)             │
    │    │                                                                │
    │    ▼                                                                │
    │  Connected WebSocket Clients (only the relevant ones)              │
    │    ├── User's Browser Tab 1                                         │
    │    └── User's Mobile App                                            │
    └─────────────────────────────────────────────────────────────────────┘
```

**Why Stripe should NEVER talk directly to user WebSockets:**
- Stripe only knows your server — it has no concept of which WebSocket belongs to which user
- Exposing user WebSocket endpoints to third parties is a critical security vulnerability
- WebSockets are **server ↔ client**; Webhooks are **server → server** — they operate at different layers

```python
# Complete example: Stripe webhook → WebSocket push
@app.post("/webhooks/stripe")
async def stripe_webhook(request: Request, stripe_signature: str = Header(None, alias="stripe-signature")):
    payload = await request.body()
    event = verify_stripe_signature(payload, stripe_signature)

    # Enqueue to background worker immediately (don't block!)
    await task_queue.enqueue("handle_payment_event", event)
    return {"status": "received"}  # Return 200 within milliseconds


# Background worker (runs separately)
async def handle_payment_event(event: dict):
    """Runs asynchronously — can be slow, no timeout pressure"""
    if event["type"] == "payment_intent.succeeded":
        payment_intent = event["data"]["object"]

        # 1. Update database
        await db.subscriptions.update_one(
            {"stripe_customer_id": payment_intent["customer"]},
            {"$set": {"status": "active", "paid_at": datetime.utcnow()}}
        )

        # 2. Find which user this belongs to
        user = await db.users.find_one({"stripe_customer_id": payment_intent["customer"]})

        # 3. Push real-time notification to that specific user's WebSocket(s)
        if user:
            await manager.send_to_user(str(user["_id"]), {
                "type":    "payment_success",
                "message": "Your payment was successful! Your subscription is now active.",
                "amount":  payment_intent["amount"] / 100
            })
```

---

## 6. Scaling & Failure Points

### Q: What breaks first if you receive 1,000 webhooks per minute?

This tests your **scaling instincts**. Here are the failure points in order of likelihood:

```
    1️⃣  DATABASE (Most Common Failure)
    ─────────────────────────────────────────────────────────────────
    • Too many concurrent writes
    • Lock contention on the same rows (e.g., updating user records)
    • Slow queries under high load
    • Duplicate webhook retries hitting the DB repeatedly
    Fix: Index the lookup fields, use Redis for idempotency check first

    2️⃣  WEBHOOK ENDPOINT ITSELF
    ─────────────────────────────────────────────────────────────────
    • Too many concurrent requests saturating the async event loop
    • Synchronous blocking code inside an async endpoint (FATAL)
    • Running out of worker processes
    Fix: Keep endpoint code to: verify → enqueue → return 200
         Never do DB writes or HTTP calls inside the webhook handler

    3️⃣  TASK QUEUE BACKLOG
    ─────────────────────────────────────────────────────────────────
    • If workers are slower than 1,000/min, queue grows infinitely
    • Memory pressure on the queue server
    • Delayed processing → business logic runs minutes/hours late
    Fix: Scale workers horizontally; add queue depth alerts

    4️⃣  WEBSOCKET BROADCASTING
    ─────────────────────────────────────────────────────────────────
    • Sending to thousands of connections simultaneously
    • Slow clients blocking the send loop
    • Memory pressure from holding all connection objects
    Fix: Use Redis Pub/Sub to distribute across multiple WebSocket server nodes
```

### The N+1 WebSocket Problem at Scale

A single FastAPI server's `ConnectionManager` is in-memory. When you scale to multiple servers, **Server A has no knowledge of connections on Server B**.

```
    ❌ SINGLE-SERVER PROBLEM:
    ────────────────────────────────────────────────────────
    Background Worker → ConnectionManager.send_to_user("alice")
    → Alice is connected to Server B, not Server A
    → Server A's ConnectionManager has no "alice" → message LOST

    ✅ SOLUTION: Redis Pub/Sub as a message bus
    ────────────────────────────────────────────────────────
    Background Worker → Redis PUBLISH "user:alice" → payload
        │
        ├── Server A: SUBSCRIBED to "user:alice" → not found, skip
        └── Server B: SUBSCRIBED to "user:alice" → found! → send via WebSocket
```

```python
import aioredis
import json

redis = aioredis.from_url("redis://localhost:6379")

# Publisher (background worker side)
async def push_to_user_via_redis(user_id: str, message: dict):
    channel = f"user:{user_id}"
    await redis.publish(channel, json.dumps(message))


# Subscriber (inside each WebSocket server instance)
async def subscribe_and_forward():
    pubsub = redis.pubsub()
    await pubsub.psubscribe("user:*")  # Subscribe to all user channels

    async for message in pubsub.listen():
        if message["type"] == "pmessage":
            # Extract user_id from channel name "user:<user_id>"
            user_id = message["channel"].decode().split(":", 1)[1]
            data = json.loads(message["data"])
            # Forward to local WebSocket connections on THIS server
            await manager.send_to_user(user_id, data)
```

---

## 📝 Key Interview Questions & Model Answers

### Q1: Why are WebSockets better than long polling and short polling?

**Answer:**
WebSockets are better because they establish a **persistent, full-duplex connection** using a single HTTP Upgrade handshake. Unlike short polling (which creates a new HTTP request every N seconds wasting bandwidth when there's no data) and long polling (which holds a connection open until data arrives but still requires a new connection on each response), WebSockets maintain one TCP connection for the entire session. The server can **push data instantly** without waiting for a client request, resulting in lower latency, less network overhead, and reduced server load.

> **Key words:** persistent connection, full-duplex, server push, lower latency, single handshake

---

### Q2: Should Stripe send webhooks directly to user WebSockets?

**Answer:**
**No.** Stripe should only send a single webhook to our backend server. The correct architecture is: Stripe → Backend (verify + enqueue) → Background Worker → ConnectionManager (push only to relevant users via WebSocket). Webhooks are **server-to-server** (HTTP POST); WebSockets are **server-to-client** (persistent). Stripe has no knowledge of user WebSocket connections, and exposing client endpoints to external services is a security risk.

---

### Q3: What might break first at 1,000 webhooks/minute?

**Answer:**
The database or downstream processing would likely break first. At 1,000 webhooks/minute, synchronous processing overloads the app. The correct approach is to acknowledge the webhook quickly (return 200 within 5 seconds) and process it asynchronously using a queue (Celery + Redis) with background workers.

---

### Q4: Webhooks vs WebSockets vs SSE — when do you use each?

| Scenario | Recommendation |
| :--- | :--- |
| External service notifying your backend (Stripe, GitHub) | **Webhook** |
| Live chat, multiplayer game, collaborative editing | **WebSocket** |
| Live feed, notifications, progress bars (one-way) | **SSE** |
| Dashboard that refreshes every 30 seconds | **Short Polling** (simple enough) |

---

## 📋 Webhooks vs WebSockets Summary

| Property | Webhooks | WebSockets |
| :--- | :--- | :--- |
| **Direction** | Server → Server | Server ↔ Client |
| **Protocol** | HTTP POST (one-time) | TCP (persistent) |
| **Initiated by** | External service (Stripe, GitHub) | Client browser/app |
| **Connection type** | Stateless (one request per event) | Stateful (persistent tunnel) |
| **Security** | HMAC signature verification | Token-based authentication |
| **Retry logic** | Provider retries with backoff | Client reconnects |
| **Use for** | Event delivery, system integration | Real-time streaming |
