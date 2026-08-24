# 🟢 Django Core: CBV Lifecycle, Request–Response, Middleware & Async ASGI/WSGI

This guide covers the internal mechanics of Django's class-based view (CBV) lifecycle, the full request–response pipeline, DRF inner lifecycle, and a deep dive into **Async Django, ASGI vs. WSGI, Async ORM, and Django Channels**.

---

## 🗺️ What This Guide Covers

```
    Django Core Architecture & Async Pipeline
    ─────────────────────────────────────────────────────────────────────────────────
     1. CBV Lifecycle           →  as_view(), setup(), dispatch(), handlers
     2. Full Request–Response   →  Nginx → App Server → Middleware → View
     3. DRF Inner Lifecycle     →  initialize_request → auth → throttle → handler
     4. WSGI vs. ASGI           →  PEP 3333 sync worker threads vs. asyncio event loops
     5. Async Views & Adapters  →  async def, sync_to_async, async_to_sync, thread safety
     6. Async ORM & Caveats     →  aget(), async for, SynchronousOnlyOperation trap
     7. Django Channels        →  WebSockets, ProtocolTypeRouter, Channel Layers (Redis)
    ─────────────────────────────────────────────────────────────────────────────────
```

---

## 1. Class-Based View (CBV) Lifecycle

### The 4 Hook Methods

Every Django CBV processes a request through exactly 4 stages, executed in order:

```
    HTTP Request
        │
        ▼
    as_view()          ← Class method; creates view instance; entry point in urls.py
        │
        ▼
    setup()            ← Prepares view instance (binds request, args, kwargs)
        │
        ▼
    dispatch()         ← Routes to correct handler based on HTTP method
        │
        ├──GET──────► get(request)
        ├──POST─────► post(request)
        ├──PUT──────► put(request)
        ├──DELETE───► delete(request)
        └──UNKNOWN──► http_method_not_allowed() → HTTP 405
        │
        ▼
    HttpResponse       ← Returned to middleware → client
```

---

### `setup()` — View Instance Preparation

`setup()` is called **before** `dispatch()`. Its only job is to bind the request and URL parameters to the view instance so they are accessible via `self.request`, `self.args`, and `self.kwargs`.

```python
# Simplified internal implementation
def setup(self, request, *args, **kwargs):
    self.request = request
    self.args = args
    self.kwargs = kwargs
```

**When to override `setup()`:**
Rarely — only when you need access to `self.request` very early, before `dispatch()` runs (e.g., setting up context based on the user agent).

```python
class MyView(View):
    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)  # ⚠️ Always call super() first!
        self.is_mobile = "Mobile" in request.META.get("HTTP_USER_AGENT", "")
```

> [!WARNING]
> Always call `super().setup(request, *args, **kwargs)` when overriding `setup()`. Forgetting this means `self.request`, `self.args`, and `self.kwargs` will **never be set**, and your view will crash.

---

### `dispatch()` — HTTP Method Router

`dispatch()` is the **traffic controller** of a CBV. It inspects the HTTP method of the incoming request and routes it to the corresponding handler (`get`, `post`, `put`, `delete`, etc.).

```python
# Simplified internal implementation
def dispatch(self, request, *args, **kwargs):
    if request.method.lower() in self.http_method_names:
        # Dynamically get the method: self.get, self.post, etc.
        handler = getattr(self, request.method.lower())
        return handler(request, *args, **kwargs)
    else:
        return self.http_method_not_allowed(request, *args, **kwargs)
```

**Why override `dispatch()`?**
To run logic that applies to **all HTTP methods** before any handler is called — this is where cross-cutting concerns live.

```python
class MyView(View):
    def dispatch(self, request, *args, **kwargs):
        # Runs for GET, POST, PUT, DELETE — everything
        if not request.user.is_authenticated:
            return redirect("login")

        # Optional: add logging, rate limiting, request timing here
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        return HttpResponse("GET handler")

    def post(self, request):
        return HttpResponse("POST handler")
```

---

### `http_method_not_allowed()` — Unsupported Method Handler

Called when the incoming HTTP method is not implemented in your view. Returns `HTTP 405 Method Not Allowed` by default.

```python
class MyView(View):
    def get(self, request):
        return HttpResponse("Hello")

    # If a POST comes in → dispatch() cannot find post() → calls:
    def http_method_not_allowed(self, request, *args, **kwargs):
        return HttpResponse("This endpoint is GET-only.", status=405)
```

---

### Full CBV Hook Comparison Table

| Method | Purpose | Runs Before | Override Frequency |
| :--- | :--- | :--- | :--- |
| `setup()` | Bind request, args, kwargs to view instance | `dispatch()` | Rarely |
| `dispatch()` | Route to correct HTTP method handler | `get()`/`post()` etc. | Common — for pre-handler logic |
| `get()` / `post()` / etc. | Handle the specific HTTP method | Response | Every view |
| `http_method_not_allowed()` | Return HTTP 405 for unsupported methods | Response | Rarely |

---

### Complete Real-World CBV Example

```python
from django.views import View
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator

class OrderDetailView(View):

    def setup(self, request, *args, **kwargs):
        """Early setup — runs before dispatch"""
        super().setup(request, *args, **kwargs)
        # Pre-fetch the order once, available to all handlers
        self.order = Order.objects.get(pk=kwargs["order_id"])

    def dispatch(self, request, *args, **kwargs):
        """Cross-cutting concerns for all HTTP methods"""
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Login required"}, status=401)

        # Authorization check
        if self.order.user != request.user:
            return JsonResponse({"error": "Forbidden"}, status=403)

        return super().dispatch(request, *args, **kwargs)

    def get(self, request, order_id):
        """Return order details"""
        return JsonResponse({"id": self.order.id, "status": self.order.status})

    def delete(self, request, order_id):
        """Cancel the order"""
        self.order.cancel()
        return HttpResponse(status=204)
```

---

## 2. Full Django Request–Response Lifecycle

```
    ┌──────────────────────────────────────────────────────────────────────┐
    │               FULL DJANGO REQUEST–RESPONSE FLOW                     │
    │                                                                      │
    │   Browser / API Client                                               │
    │       │  HTTP Request (Headers, Cookies, Body)                      │
    │       ▼                                                              │
    │   Nginx (Reverse Proxy)                                              │
    │       │  SSL termination, static file serving, load balancing        │
    │       │  ⚠️ Django NEVER sees static files in production             │
    │       ▼                                                              │
    │   Application Server (Gunicorn / Uvicorn / Daphne)                  │
    │       │  Manages workers, converts HTTP → Python callable            │
    │       ▼                                                              │
    │   WSGI callable (wsgi.py) / ASGI callable (asgi.py)                │
    │       │  Bootstraps Django: loads settings, initializes apps         │
    │       │  Runs ONCE per worker — not per request                      │
    │       ▼                                                              │
    │   Middleware Stack (Request Phase — top → bottom)                   │
    │       │  SecurityMiddleware, SessionMiddleware, CsrfViewMiddleware,  │
    │       │  AuthenticationMiddleware, MessageMiddleware, ...            │
    │       ▼                                                              │
    │   URL Resolver (urls.py)                                             │
    │       │  Pattern matching → view selection → URL param extraction    │
    │       ▼                                                              │
    │   View Execution (Django CBV/FBV — or DRF APIView)                 │
    │       │  Business logic, DB queries, serialization                   │
    │       ▼                                                              │
    │   Middleware Stack (Response Phase — bottom → top)                  │
    │       │  Add headers, GZip, CORS, exception handling                 │
    │       ▼                                                              │
    │   Application Server → Nginx → Browser / API Client                │
    └──────────────────────────────────────────────────────────────────────┘
```

---

### Each Step Explained

**1. Browser / API Client**
Sends an HTTP request with headers (Accept, Content-Type, Authorization), cookies (session ID, CSRF token), and optionally a body (JSON/form data).

**2. Nginx (Reverse Proxy)**
- SSL/TLS termination (decrypts HTTPS)
- Serves `static/` and `media/` files directly — Django never sees these in production
- Optionally load balances across multiple Gunicorn workers

**3. Application Server (Gunicorn/Uvicorn)**
- **Gunicorn:** WSGI server — synchronous, uses multiple worker processes
- **Uvicorn/Daphne:** ASGI server — supports `async/await`, WebSockets, and HTTP/2
- Converts the raw HTTP socket data into a Python dict-like `environ` (WSGI) or `scope` (ASGI)

**4. `wsgi.py` / `asgi.py`**
- Bootstraps Django once per worker: reads `settings.py`, registers apps, initializes the ORM connection pool
- Exposes the `application` callable that Gunicorn calls for every request

**5. Middleware (Request Phase — top to bottom)**
Django's middleware stack is defined in `settings.MIDDLEWARE`. Each middleware's `process_request()` runs in order before the view.

```python
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",     # HSTS, XSS headers
    "django.contrib.sessions.middleware.SessionMiddleware", # session loading
    "django.middleware.csrf.CsrfViewMiddleware",         # CSRF protection
    "django.contrib.auth.middleware.AuthenticationMiddleware", # sets request.user
    "corsheaders.middleware.CorsMiddleware",             # CORS headers
    # Your custom middleware here
]
```

**6. URL Resolver**
`URLconf` (`urls.py`) matches the request path against defined URL patterns, selects the view callable, and extracts named URL parameters (passed to the view as `kwargs`).

**7. View Execution**
- **Django CBV:** `setup()` → `dispatch()` → `get()`/`post()`
- **DRF APIView:** Full inner lifecycle (see below)

**8. Middleware (Response Phase — bottom to top)**
The same middleware list executes `process_response()` in reverse order — this is where response headers, GZip compression, and CORS headers are added.

---

### Important Distinction: App Server ≠ WSGI/ASGI

| Layer | Examples |
| :--- | :--- |
| **Application Server** | Gunicorn, Uvicorn, uWSGI, Daphne |
| **Interface Protocol** | WSGI (sync), ASGI (async) |
| **Framework** | Django, FastAPI, Flask |

These are 3 separate layers. Gunicorn *speaks* WSGI; Uvicorn *speaks* ASGI. Your Django app is called through whichever interface the server uses.

---

## 3. Django REST Framework (DRF) Inner Lifecycle

DRF lives entirely **inside step 7** (View Execution). It adds its own lifecycle on top of Django's CBV:

```
    Django's dispatch()
        │
        ▼
    DRF: APIView.dispatch()
        │
        ▼
    initialize_request()      ← Wraps Django request into DRF Request object
        │
        ▼
    initial()                 ← Runs authentication, permissions, throttling
        │
        ├── perform_authentication()  ← Who is this? (JWT, session, token)
        ├── check_permissions()       ← Are they allowed? (IsAuthenticated, IsAdmin)
        └── check_throttles()         ← Have they exceeded rate limit?
        │
        ▼
    get() / post() / put() / delete()  ← Your actual view handler code
        │
        ▼
    finalize_response()       ← Content negotiation, renderer selection
        │
        ▼
    HttpResponse              ← Back to Django middleware → client
```

> [!IMPORTANT]
> DRF's authentication, permissions, and throttling all run **inside the view**, not in middleware. This means they run **after** Django's own `AuthenticationMiddleware`. The `request.user` set by Django middleware is available, but DRF's `request.user` may be different — DRF can authenticate via Bearer token even when Django's session has no user.

---

## 📝 Quick Reference: The Mental Model to Memorize

```
    Client
     ↓
    Nginx
     ↓
    App Server (Gunicorn / Uvicorn)
     ↓
    WSGI / ASGI
     ↓
    Middleware (request phase: top → bottom)
     ↓
    URL Resolver
     ↓
    View → [if DRF: auth → permissions → throttling → handler]
     ↓
    Middleware (response phase: bottom → top)
     ↓
    Response → App Server → Nginx → Client
```

---

## 4. WSGI vs. ASGI Deep Dive

```
                   WSGI vs. ASGI ARCHITECTURE COMPARISON
                   ─────────────────────────────────────

   WSGI (Web Server Gateway Interface)        ASGI (Asynchronous Server Gateway Interface)
   ───────────────────────────────────        ───────────────────────────────────────────
   • Spec: PEP 3333                           • Spec: Django Async / ASGI Spec
   • Model: Synchronous, Request–Response     • Model: Asynchronous Event Loop (asyncio)
   • Signature: application(environ, start)   • Signature: application(scope, receive, send)
   • Concurrency: Thread/Process Pool          • Concurrency: Thousands of coroutines / loop
   • Use Case: Standard CRUD, REST APIs       • Use Case: WebSockets, Long polling, SSE, Async APIs
```

### Protocol Comparison

| Feature | WSGI (PEP 3333) | ASGI (Asynchronous Specification) |
| :--- | :--- | :--- |
| **Interface Signature** | `application(environ, start_response)` | `async def application(scope, receive, send)` |
| **Concurrency Model** | 1 process/thread per active HTTP connection | 1 single-threaded event loop handling thousands of coroutines |
| **Long-Lived Connections** | Bad (holds a dedicated thread open for idle clients) | Excellent (idle connections consume minimal RAM & no threads) |
| **WebSockets Support** | ❌ Native WSGI cannot handle WebSockets | ✅ Native ASGI support via protocol specification |
| **Primary Servers** | Gunicorn (`gthread`/`sync`), uWSGI | Uvicorn, Daphne, Hypercorn |

---

## 5. Async Views (`async def`) & Adapters

### Writing Async Views

Starting in Django 3.1+, Django supports asynchronous view handlers (`async def`).

```python
import asyncio
import httpx
from django.http import JsonResponse
from django.views import View

# Function-Based Async View
async def fetch_external_user_data(request):
    async with httpx.AsyncClient() as client:
        # Non-blocking external HTTP call
        res = await client.get("https://api.thirdparty.com/user")
        data = res.json()
    return JsonResponse(data)

# Class-Based Async View (Django 5.0+)
class AsyncDashboardView(View):
    async def get(self, request, *args, **kwargs):
        # Fire multiple non-blocking async tasks concurrently
        results = await asyncio.gather(
            self.fetch_user_profile(),
            self.fetch_notifications(),
        )
        return JsonResponse({"profile": results[0], "notifications": results[1]})

    async def fetch_user_profile(self):
        await asyncio.sleep(0.1)  # Simulating async I/O
        return {"name": "Alice"}

    async def fetch_notifications(self):
        await asyncio.sleep(0.05)
        return ["New message", "System update"]
```

> [!WARNING]
> **Async views DO NOT magically make slow database queries faster!** If your view performs CPU-heavy tasks or synchronous blocking I/O (like calling `requests.get()`), it will **block the entire ASGI event loop**, degrading application performance for all clients.

---

### Sync-to-Async (`sync_to_async`) & Async-to-Sync (`async_to_sync`) Adapters

Django provides thread-safe adapters in `asgiref.sync` to bridge synchronous and asynchronous execution contexts.

```
       ┌─────────────────────────────────────────────────────────────┐
       │                   ASGIREF ADAPTER FLOW                      │
       └─────────────────────────────────────────────────────────────┘

     Async Context (ASGI / Event Loop)       Sync Context (WSGI / Worker Thread)
       │                                       │
       │─── sync_to_async(sync_fn) ───────────►│ (Runs sync code safely in thread pool)
       │                                       │
       │◄── async_to_sync(async_fn) ───────────│ (Runs async coroutine inside sync thread)
```

```python
from asgiref.sync import sync_to_async, async_to_sync
from django.contrib.auth.models import User

# 1. Calling Sync ORM from Async View using sync_to_async
@sync_to_async(thread_sensitive=True)
def get_user_by_id(user_id):
    return User.objects.get(pk=user_id)

async def my_async_view(request, user_id):
    # Safely await the synchronous Django ORM call
    user = await get_user_by_id(user_id)
    return JsonResponse({"username": user.username})


# 2. Calling Async Coroutine from Sync View using async_to_sync
def sync_view_calling_async(request):
    # Converts async coroutine into a synchronous blocking call
    result = async_to_sync(my_async_coroutine_function)(param="test")
    return JsonResponse({"result": result})
```

> [!IMPORTANT]
> **Why `thread_sensitive=True` Matters:** By default, `sync_to_async` sets `thread_sensitive=True`. This ensures that synchronous code (like Django's ORM) executes inside the main thread (or a single dedicated thread per connection), preserving Django's thread-local storage (database connection pools, transaction locks, and language context).

---

## 6. Async ORM & The `SynchronousOnlyOperation` Trap

### Async QuerySet Interface (Django 4.2+ / 5.0+)

Django's ORM supports asynchronous operations on querysets using `a` prefix methods:

```python
# Async CRUD Operations
user = await User.objects.aget(username="alice")
new_user = await User.objects.acreate(username="bob", email="bob@example.com")
count = await User.objects.filter(is_active=True).acount()
exists = await User.objects.filter(email="alice@example.com").aexists()

# Async QuerySet Iteration
async for order in Order.objects.filter(status="PAID"):
    print(order.id, order.total_amount)
```

---

### The `SynchronousOnlyOperation` Exception Trap

In Django, accessing relational fields (Foreign Keys, OneToOne, ManyToMany) triggers **lazy loading**. In an `async` function, triggering implicit lazy loading raises a runtime error:

```python
# ❌ FAILS with SynchronousOnlyOperation error:
async def BadAsyncView(request, order_id):
    order = await Order.objects.aget(pk=order_id)
    # Lazy loading user via order.user triggers a SYNCHRONOUS database query!
    username = order.user.username  # 💥 Raises SynchronousOnlyOperation!
    return JsonResponse({"user": username})
```

### How to Fix the Lazy Loading Trap

#### Fix 1: Use `select_related()` or `prefetch_related()` (Recommended)

Eagerly fetch relationships in the initial query so no lazy loading occurs in async code:

```python
# ✅ FIX 1: Pre-fetch relation eagerly
async def GoodAsyncView(request, order_id):
    order = await Order.objects.select_related("user").aget(pk=order_id)
    username = order.user.username  # Safe! Already loaded in memory.
    return JsonResponse({"user": username})
```

#### Fix 2: Wrap Lazy Field Access with `sync_to_async`

```python
# ✅ FIX 2: Explicitly fetch lazy property in sync adapter
@sync_to_async
def get_order_username(order):
    return order.user.username

async def GoodAsyncView2(request, order_id):
    order = await Order.objects.aget(pk=order_id)
    username = await get_order_username(order)
    return JsonResponse({"user": username})
```

---

## 7. Real-Time WebSockets & Django Channels

Standard HTTP is request–response based. For persistent full-duplex communication (chat apps, live notifications, real-time dashboards), Django uses **Django Channels**.

```
                           DJANGO CHANNELS ARCHITECTURE
                           ────────────────────────────

    Browser / Client (WebSocket)
            │
            │  ws:// / wss:// Persistent Connection
            ▼
    ASGI Server (Uvicorn / Daphne)
            │
            ▼
    ProtocolTypeRouter (asgi.py)
            │
            ├── http    ────────► Django Standard Views / Middleware
            └── websocket ──────► URLRouter → WebsocketConsumer / AsyncWebsocketConsumer
                                       │
                                       ▼
                                Channel Layer (Redis Backend)
                                (Broadcast messages across workers)
```

### Configuring `asgi.py` with Protocol Router

```python
# mysite/asgi.py
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
import chat.routing

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mysite.settings")

django_asgi_app = get_asgi_application()

application = ProtocolTypeRouter({
    "http": django_asgi_app,  # Standard HTTP Django views
    "websocket": AuthMiddlewareStack(
        URLRouter(
            chat.routing.websocket_urlpatterns
        )
    ),
})
```

---

### Writing an `AsyncWebsocketConsumer`

```python
# chat/consumers.py
import json
from channels.generic.websocket import AsyncWebsocketConsumer

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_name = self.scope["url_route"]["kwargs"]["room_name"]
        self.room_group_name = f"chat_{self.room_name}"

        # Join room group via Redis Channel Layer
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    # Receive message from WebSocket client
    async def receive(self, text_data):
        data = json.loads(text_data)
        message = data["message"]

        # Send message to room group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "message": message
            }
        )

    # Receive message from room group broadcast
    async def chat_message(self, event):
        message = event["message"]

        # Send message to WebSocket client
        await self.send(text_data=json.dumps({"message": message}))
```

---

## 💡 Summary Comparison: WSGI vs ASGI vs Channels

| Metric | WSGI (Sync) | ASGI Async Views (`async def`) | Django Channels (WebSockets) |
| :--- | :--- | :--- | :--- |
| **Protocol** | HTTP 1.1 | HTTP 1.1 / HTTP 2 | WebSockets (`ws://`, `wss://`) & HTTP |
| **Execution** | Sync blocking thread pool | Single-thread Event Loop (`asyncio`) | Event Loop + Redis Channel Layer |
| **Best For** | CRUD DB applications, HTML templates | Calling external HTTP microservices | Real-time chat, live feeds, push updates |
| **ORM Access** | Standard ORM (`save()`, `get()`) | Async ORM (`aget()`, `select_related`) | `database_sync_to_async` adapter |

