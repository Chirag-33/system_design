# Design Patterns — Deep Dive for Backend Engineers

> **What are Design Patterns?**  
> Design patterns are **proven, reusable solutions** to commonly occurring problems in software design.  
> They are not code — they are **blueprints**. You adapt them to your context.  
> Coined by the "Gang of Four" (GoF) in their 1994 book.

---

## 📋 Quick Reference Table

| Category | Pattern | One-line Purpose |
|----------|---------|-----------------|
| **Creational** | Factory Method | Delegate object creation to subclasses |
| **Creational** | Abstract Factory | Create families of related objects |
| **Creational** | Singleton | Ensure only ONE instance exists globally |
| **Creational** | Builder | Build complex objects step-by-step |
| **Creational** | Prototype | Clone existing objects instead of creating new |
| **Structural** | Adapter | Make incompatible interfaces work together |
| **Structural** | Decorator | Add behavior to objects without modifying their class |
| **Structural** | Facade | Provide a simple interface to a complex subsystem |
| **Structural** | Proxy | Control access to another object |
| **Behavioral** | Strategy | Swap algorithms at runtime |
| **Behavioral** | Observer | Notify many objects when one object changes |
| **Behavioral** | Command | Encapsulate a request as an object |
| **Behavioral** | State | Change object behavior based on internal state |
| **Behavioral** | Template Method | Define a skeleton algorithm, let subclasses fill in steps |
| **Behavioral** | Chain of Responsibility | Pass request along a chain of handlers |

---

# 🏗️ CREATIONAL PATTERNS
> *"How objects are created"*

---

## 1️⃣ Factory Method

### 📖 The Story
You run a logistics company. Right now you use **trucks**. Tomorrow you expand to **ships**.  
The delivery code shouldn't care *how* the transport was created — it just needs something that `deliver()`s.

Factory Method lets **subclasses decide** which class to instantiate.

### ❌ Violation — Hardcoded instantiation

```python
class LogisticsApp:
    def plan_delivery(self, type: str):
        if type == "truck":
            transport = Truck()      # ❌ Hardwired
        elif type == "ship":
            transport = Ship()       # ❌ Hardwired
        transport.deliver()
        # Adding "Drone"? Modify this method again — OCP violated
```

### ✅ Pattern — Factory Method

```python
from abc import ABC, abstractmethod

# Product interface
class Transport(ABC):
    @abstractmethod
    def deliver(self) -> str:
        pass

# Concrete products
class Truck(Transport):
    def deliver(self) -> str:
        return "Delivering by road in a truck 🚚"

class Ship(Transport):
    def deliver(self) -> str:
        return "Delivering by sea in a ship 🚢"

class Drone(Transport):
    def deliver(self) -> str:
        return "Delivering by air via drone 🚁"

# Creator (abstract)
class Logistics(ABC):
    @abstractmethod
    def create_transport(self) -> Transport:  # The Factory Method
        pass

    def plan_delivery(self) -> str:
        transport = self.create_transport()   # Delegate creation
        return transport.deliver()

# Concrete Creators
class RoadLogistics(Logistics):
    def create_transport(self) -> Transport:
        return Truck()

class SeaLogistics(Logistics):
    def create_transport(self) -> Transport:
        return Ship()

class AirLogistics(Logistics):
    def create_transport(self) -> Transport:
        return Drone()

# Usage
logistics = SeaLogistics()
print(logistics.plan_delivery())  # "Delivering by sea in a ship 🚢"
```

### 🗺️ Diagram

```
        ┌──────────────────────────────────┐
        │  «abstract» Logistics            │
        │  + create_transport() [Factory]  │
        │  + plan_delivery()               │
        └────────────────┬─────────────────┘
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
  │RoadLogistics │ │ SeaLogistics │ │ AirLogistics │
  │create_truck()│ │create_ship() │ │create_drone()│
  └──────┬───────┘ └──────┬───────┘ └──────┬───────┘
         │                │                │
         ▼                ▼                ▼
      [Truck]          [Ship]           [Drone]
      deliver()        deliver()        deliver()
```

### 🎯 Interview Tip
> *"Factory Method is everywhere — Java's `Calendar.getInstance()`, Python's `logging.getLogger()`. In system design, when you say 'we plug in different DB drivers', that's factory method thinking."*

---

## 2️⃣ Abstract Factory

### 📖 The Story
You're building a cross-platform UI. On **Windows**, buttons look Windows-style; on **Mac**, they look Mac-style.  
You need to create **families of related objects** (Button + Checkbox + TextField) that all match the same theme.

Abstract Factory provides an interface to create **entire families of related objects** without specifying their concrete classes.

### ✅ Pattern

```python
from abc import ABC, abstractmethod

# Abstract Products
class Button(ABC):
    @abstractmethod
    def render(self) -> str: pass

class Checkbox(ABC):
    @abstractmethod
    def render(self) -> str: pass

# Concrete Products — Windows family
class WindowsButton(Button):
    def render(self) -> str:
        return "[ Windows Button ]"

class WindowsCheckbox(Checkbox):
    def render(self) -> str:
        return "[x] Windows Checkbox"

# Concrete Products — Mac family
class MacButton(Button):
    def render(self) -> str:
        return "( Mac Button )"

class MacCheckbox(Checkbox):
    def render(self) -> str:
        return "(✓) Mac Checkbox"

# Abstract Factory
class UIFactory(ABC):
    @abstractmethod
    def create_button(self) -> Button: pass

    @abstractmethod
    def create_checkbox(self) -> Checkbox: pass

# Concrete Factories
class WindowsUIFactory(UIFactory):
    def create_button(self) -> Button:
        return WindowsButton()

    def create_checkbox(self) -> Checkbox:
        return WindowsCheckbox()

class MacUIFactory(UIFactory):
    def create_button(self) -> Button:
        return MacButton()

    def create_checkbox(self) -> Checkbox:
        return MacCheckbox()

# Client code — works with ANY factory
class Application:
    def __init__(self, factory: UIFactory):
        self.button = factory.create_button()
        self.checkbox = factory.create_checkbox()

    def render_ui(self):
        print(self.button.render())
        print(self.checkbox.render())

# Usage
app = Application(MacUIFactory())
app.render_ui()
# ( Mac Button )
# (✓) Mac Checkbox
```

### 🗺️ Diagram

```
          ┌─────────────────────────────┐
          │  «abstract» UIFactory       │
          │  + create_button()          │
          │  + create_checkbox()        │
          └───────────────┬─────────────┘
               ┌──────────┴──────────┐
               ▼                     ▼
     ┌──────────────────┐  ┌──────────────────┐
     │ WindowsUIFactory │  │   MacUIFactory   │
     │  create_button() │  │  create_button() │
     │ create_checkbox()│  │ create_checkbox()│
     └──────┬───────────┘  └──────┬───────────┘
            │                     │
     ┌──────┴──────┐       ┌──────┴──────┐
     │WindowsButton│       │  MacButton  │
     │WindowsCkbox │       │  MacCkbox   │
     └─────────────┘       └─────────────┘
     
  Key difference from Factory Method:
  Factory Method → creates ONE product
  Abstract Factory → creates a FAMILY of related products
```

### 🎯 Interview Tip
> *"Abstract Factory shines when your system has multiple 'themes' or 'providers'. Think: AWS vs GCP cloud resource provisioning, or MySQL vs MongoDB data access layers."*

---

## 3️⃣ Singleton

### 📖 The Story
Your app has a **Database Connection Pool**, a **Logger**, and a **Config Manager**.  
There should only EVER be **one** of each. Creating multiple would waste resources or cause inconsistency.

Singleton ensures **one and only one instance** exists, with a global access point.

### ✅ Pattern — Thread-safe Singleton

```python
import threading

class DatabasePool:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        # Double-checked locking for thread safety
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:   # Check again inside lock
                    cls._instance = super().__new__(cls)
                    cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        print("Initializing DB connection pool... (only once!)")
        self.pool = []  # Simulate pool creation

    def get_connection(self):
        return "DB Connection"


# Usage — both variables point to the SAME object
pool1 = DatabasePool()
pool2 = DatabasePool()
print(pool1 is pool2)  # True — same instance!
```

### ⚠️ Singleton Anti-patterns to Know

```
Common Singleton Problems:
┌─────────────────────────────────────────────────────┐
│  Problem 1: Hard to Unit Test                       │
│  → You can't inject a mock; it's always the real    │
│    instance                                         │
│                                                     │
│  Problem 2: Hidden Global State                     │
│  → State changes in one part affect everything      │
│                                                     │
│  Problem 3: Violates SRP                            │
│  → Class manages its own instantiation + its logic  │
│                                                     │
│  Better alternative: Dependency Injection           │
│  → Create ONE instance at startup, inject it        │
└─────────────────────────────────────────────────────┘
```

### 🎯 Interview Tip
> *"Interviewers love asking: 'What's wrong with Singleton?' Know the thread-safety issue (double-checked locking fixes it) and testability problem. In production, prefer DI containers over raw Singletons."*

---

## 4️⃣ Builder

### 📖 The Story
You're ordering a custom burger. You don't pass 12 constructor arguments — you tell the chef:  
*"Add cheese. Add lettuce. No onions. Large size."*

Builder separates the **construction** of a complex object from its **representation**, allowing step-by-step construction.

### ❌ Violation — Telescoping constructor

```python
# BAD: Which argument is which? Error-prone!
class Pizza:
    def __init__(self, size, crust, sauce, cheese, pepperoni,
                 mushrooms, onions, peppers, olives, ham):
        ...

pizza = Pizza("large", "thin", "tomato", True, True,
              False, False, True, False, False)  # 😱 Good luck reading this
```

### ✅ Pattern — Builder

```python
class Pizza:
    def __init__(self):
        self.size = None
        self.crust = None
        self.sauce = None
        self.toppings = []

    def __str__(self):
        return (f"Pizza: {self.size} size, {self.crust} crust, "
                f"{self.sauce} sauce, toppings: {self.toppings}")


class PizzaBuilder:
    def __init__(self):
        self._pizza = Pizza()

    def size(self, size: str) -> "PizzaBuilder":
        self._pizza.size = size
        return self  # Returns self for chaining

    def crust(self, crust: str) -> "PizzaBuilder":
        self._pizza.crust = crust
        return self

    def sauce(self, sauce: str) -> "PizzaBuilder":
        self._pizza.sauce = sauce
        return self

    def add_topping(self, topping: str) -> "PizzaBuilder":
        self._pizza.toppings.append(topping)
        return self

    def build(self) -> Pizza:
        return self._pizza


# Usage — fluent, readable interface
pizza = (PizzaBuilder()
         .size("large")
         .crust("thin")
         .sauce("tomato")
         .add_topping("cheese")
         .add_topping("pepperoni")
         .build())

print(pizza)
# Pizza: large size, thin crust, tomato sauce, toppings: ['cheese', 'pepperoni']
```

### 🗺️ Diagram

```
  Director (optional)          Builder
  ┌───────────────┐      ┌─────────────────────┐
  │ make_pizza()  │─────►│ PizzaBuilder         │
  │               │      │  .size()             │
  └───────────────┘      │  .crust()            │
                         │  .sauce()            │
                         │  .add_topping()      │
                         │  .build() ──────────►│  Pizza (Product)
                         └─────────────────────┘
  
  Builder Pattern Flow:
  Client → calls Builder methods → Builder assembles → returns Product
```

### 🎯 Interview Tip
> *"Builder is used everywhere in Java (StringBuilder, HttpRequest.Builder) and Python (SQLAlchemy query building). In system design, it's perfect for building complex request/config objects."*

---

## 5️⃣ Prototype

### 📖 The Story
You've configured a complex `DatabaseConfig` object. Now you need 5 slightly different configs.  
Instead of rebuilding each from scratch, you **clone** the original and modify only what's different.

### ✅ Pattern

```python
import copy

class DatabaseConfig:
    def __init__(self, host, port, db_name, pool_size, timeout, ssl):
        self.host = host
        self.port = port
        self.db_name = db_name
        self.pool_size = pool_size
        self.timeout = timeout
        self.ssl = ssl

    def clone(self) -> "DatabaseConfig":
        return copy.deepcopy(self)  # Deep copy = fully independent clone

    def __repr__(self):
        return f"DB({self.host}:{self.port}/{self.db_name})"


# Base config (expensive to create)
base_config = DatabaseConfig("prod-db.example.com", 5432, "main_db", 20, 30, True)

# Clone and tweak for analytics DB
analytics_config = base_config.clone()
analytics_config.db_name = "analytics_db"
analytics_config.pool_size = 5  # Smaller pool

# Clone and tweak for replica
replica_config = base_config.clone()
replica_config.host = "replica-db.example.com"

print(base_config)      # DB(prod-db.example.com:5432/main_db)
print(analytics_config) # DB(prod-db.example.com:5432/analytics_db)
print(replica_config)   # DB(replica-db.example.com:5432/main_db)
```

### 🎯 Interview Tip
> *"Prototype is critical in game development (spawning many enemy clones) and when object construction is expensive (heavy initialization, network calls). Know deep copy vs shallow copy difference!"*

---

# 🔧 STRUCTURAL PATTERNS
> *"How objects are composed and related to each other"*

---

## 6️⃣ Adapter

### 📖 The Story
Your new laptop has **USB-C** ports only. Your old USB-A mouse doesn't fit.  
You use a **USB-A to USB-C adapter** — you didn't change the mouse or the laptop. The adapter bridges them.

Adapter makes **incompatible interfaces** work together.

### ✅ Pattern — Adapting a legacy payment gateway

```python
# Existing new interface your system expects
class PaymentProcessor:
    def pay(self, amount: float, currency: str) -> bool:
        raise NotImplementedError


# Legacy third-party library you can't modify
class LegacyPayPalSDK:
    def make_payment(self, usd_amount: int, order_id: str) -> str:
        print(f"PayPal: Processing ${usd_amount} for order {order_id}")
        return "PAYPAL_SUCCESS"


# The Adapter — bridges LegacyPayPalSDK to PaymentProcessor interface
class PayPalAdapter(PaymentProcessor):
    def __init__(self, legacy_sdk: LegacyPayPalSDK, order_id: str):
        self.sdk = legacy_sdk
        self.order_id = order_id

    def pay(self, amount: float, currency: str) -> bool:
        # Adapt: float → int, add order_id, ignore non-USD currency
        usd_amount = int(amount)
        result = self.sdk.make_payment(usd_amount, self.order_id)
        return result == "PAYPAL_SUCCESS"


# Client code — only knows about PaymentProcessor interface
def checkout(processor: PaymentProcessor, amount: float):
    success = processor.pay(amount, "USD")
    print("Payment successful!" if success else "Payment failed!")

legacy = LegacyPayPalSDK()
adapter = PayPalAdapter(legacy, order_id="ORD-12345")
checkout(adapter, 99.99)
# PayPal: Processing $99 for order ORD-12345
# Payment successful!
```

### 🗺️ Diagram

```
  Client Code                Adapter               Adaptee (Legacy)
  ┌────────────┐            ┌─────────────────┐    ┌─────────────────┐
  │            │            │  PayPalAdapter  │    │ LegacyPayPalSDK │
  │ checkout() │──pay()────►│  pay()          │───►│ make_payment()  │
  │            │            │  (translates)   │    │                 │
  └────────────┘            └─────────────────┘    └─────────────────┘
  
  Client only knows PaymentProcessor interface.
  Adapter translates it to what the legacy SDK expects.
```

### 🎯 Interview Tip
> *"Adapter is common when integrating third-party libraries or legacy systems. In microservices, an Anti-Corruption Layer (ACL) is essentially a system-level adapter."*

---

## 7️⃣ Decorator

### 📖 The Story
You have a plain **coffee**. You can add **milk** (+$0.25), then **sugar** (+$0.10), then **caramel** (+$0.50).  
Each addition wraps the previous. You don't modify the Coffee class — you wrap it.

Decorator **adds behavior to an object dynamically**, without modifying its class.

### ✅ Pattern — Notification system with decorators

```python
from abc import ABC, abstractmethod

# Base component
class Notifier(ABC):
    @abstractmethod
    def send(self, message: str) -> None:
        pass

# Concrete base
class EmailNotifier(Notifier):
    def send(self, message: str) -> None:
        print(f"📧 Email: {message}")

# Base decorator
class NotifierDecorator(Notifier):
    def __init__(self, wrapped: Notifier):
        self._wrapped = wrapped

    def send(self, message: str) -> None:
        self._wrapped.send(message)  # Delegate to wrapped

# Concrete decorators
class SMSDecorator(NotifierDecorator):
    def send(self, message: str) -> None:
        super().send(message)
        print(f"📱 SMS: {message}")    # ADD behavior

class SlackDecorator(NotifierDecorator):
    def send(self, message: str) -> None:
        super().send(message)
        print(f"💬 Slack: {message}")  # ADD behavior

class PushDecorator(NotifierDecorator):
    def send(self, message: str) -> None:
        super().send(message)
        print(f"🔔 Push: {message}")   # ADD behavior

# Usage — build any combination at runtime!
base = EmailNotifier()

# User wants Email + SMS
notifier = SMSDecorator(base)
notifier.send("Server is down!")
# 📧 Email: Server is down!
# 📱 SMS: Server is down!

# VIP user wants ALL channels
notifier = PushDecorator(SlackDecorator(SMSDecorator(base)))
notifier.send("Critical alert!")
# 📧 Email: Critical alert!
# 📱 SMS: Critical alert!
# 💬 Slack: Critical alert!
# 🔔 Push: Critical alert!
```

### 🗺️ Diagram

```
  ┌────────────────────────────────────────────────────┐
  │  PushDecorator                                     │
  │    ┌──────────────────────────────────────────┐    │
  │    │  SlackDecorator                          │    │
  │    │    ┌─────────────────────────────────┐   │    │
  │    │    │  SMSDecorator                   │   │    │
  │    │    │    ┌────────────────────────┐   │   │    │
  │    │    │    │  EmailNotifier (base)  │   │   │    │
  │    │    │    │  send() → Email        │   │   │    │
  │    │    │    └────────────────────────┘   │   │    │
  │    │    │  + SMS                          │   │    │
  │    │    └─────────────────────────────────┘   │    │
  │    │  + Slack                                 │    │
  │    └──────────────────────────────────────────┘    │
  │  + Push                                            │
  └────────────────────────────────────────────────────┘

  Each layer WRAPS the previous, adding behavior without modifying.
```

### 🎯 Interview Tip
> *"Python's `@functools.lru_cache`, Java's `BufferedReader(new FileReader(...))`, middleware in Express/Django — all Decorator pattern. In notification systems, it lets you compose channels at runtime."*

---

## 8️⃣ Facade

### 📖 The Story
To watch Netflix, you: turn on TV, switch to HDMI input, open app, log in, search, play.  
A **one-button "Watch Netflix" remote** (Facade) hides all that complexity behind a single interface.

Facade provides a **simplified interface** to a complex subsystem.

### ✅ Pattern — E-commerce order Facade

```python
# Complex subsystems
class InventoryService:
    def reserve(self, product_id: str, qty: int) -> bool:
        print(f"[Inventory] Reserved {qty}x {product_id}")
        return True

class PaymentService:
    def charge(self, user_id: str, amount: float) -> bool:
        print(f"[Payment] Charged ${amount} from user {user_id}")
        return True

class ShippingService:
    def create_shipment(self, product_id: str, address: str) -> str:
        print(f"[Shipping] Shipment created for {product_id} → {address}")
        return "SHIP-12345"

class NotificationService:
    def send_confirmation(self, user_id: str, shipment_id: str) -> None:
        print(f"[Notify] Order confirmed for {user_id}, shipment: {shipment_id}")


# The Facade — simple interface to the complex subsystem
class OrderFacade:
    def __init__(self):
        self.inventory = InventoryService()
        self.payment = PaymentService()
        self.shipping = ShippingService()
        self.notification = NotificationService()

    def place_order(self, user_id: str, product_id: str,
                    qty: int, amount: float, address: str) -> bool:
        if not self.inventory.reserve(product_id, qty):
            return False
        if not self.payment.charge(user_id, amount):
            return False
        shipment_id = self.shipping.create_shipment(product_id, address)
        self.notification.send_confirmation(user_id, shipment_id)
        return True


# Client code — one simple call
order = OrderFacade()
order.place_order("user123", "LAPTOP-PRO", 1, 999.99, "123 Main St")
```

### 🗺️ Diagram

```
   Client Code
       │
       │  place_order()
       ▼
  ┌─────────────────────────────────────────────┐
  │              OrderFacade                    │  ← Simple interface
  └──────────────────┬──────────────────────────┘
                     │ coordinates internally
    ┌────────────────┼──────────────────┐
    ▼                ▼                  ▼
┌──────────┐  ┌───────────┐  ┌──────────────────┐
│Inventory │  │ Payment   │  │Shipping+Notify   │
│ Service  │  │ Service   │  │  Services        │
└──────────┘  └───────────┘  └──────────────────┘
  (complex subsystems — client doesn't know about them)
```

### 🎯 Interview Tip
> *"API Gateways are system-level Facades. Microservice orchestrators are Facades. When designing complex systems, ask 'what's the simplest interface the client needs?' — that's your Facade."*

---

## 9️⃣ Proxy

### 📖 The Story
A **bouncer at a club** controls who gets in. You don't talk to the club owner (real service) — you talk to the bouncer (proxy) who may let you in, cache your approval, or log your entry.

Proxy **controls access** to another object — same interface, extra behavior added.

### ✅ Pattern — Caching Proxy for a slow DB service

```python
from abc import ABC, abstractmethod
from typing import Optional

class DataService(ABC):
    @abstractmethod
    def fetch_user(self, user_id: str) -> dict:
        pass

# Real service (slow — hits the database)
class DatabaseService(DataService):
    def fetch_user(self, user_id: str) -> dict:
        print(f"[DB] Fetching user {user_id} from database...")
        # Simulate expensive DB call
        return {"id": user_id, "name": "John Doe", "email": "john@example.com"}

# Caching Proxy — same interface, adds caching layer
class CachingProxy(DataService):
    def __init__(self, real_service: DataService):
        self._service = real_service
        self._cache: dict = {}

    def fetch_user(self, user_id: str) -> dict:
        if user_id in self._cache:
            print(f"[Cache HIT] Returning cached user {user_id}")
            return self._cache[user_id]

        print(f"[Cache MISS] Fetching from real service...")
        user = self._service.fetch_user(user_id)
        self._cache[user_id] = user     # Store in cache
        return user

# Usage
real_db = DatabaseService()
proxy = CachingProxy(real_db)

proxy.fetch_user("user-1")  # Cache MISS → hits DB
proxy.fetch_user("user-1")  # Cache HIT → instant return
proxy.fetch_user("user-2")  # Cache MISS → hits DB
proxy.fetch_user("user-1")  # Cache HIT → instant return
```

### Types of Proxies

```
┌──────────────────────────────────────────────────────────┐
│  Proxy Types                                             │
│                                                          │
│  1. Caching Proxy    → Cache expensive results          │
│  2. Access Proxy     → Check permissions before serving  │
│  3. Logging Proxy    → Log all calls (audit trail)      │
│  4. Remote Proxy     → Represent object on a remote host │
│     (gRPC stubs are remote proxies!)                     │
│  5. Lazy Proxy       → Delay initialization until needed │
└──────────────────────────────────────────────────────────┘
```

### 🎯 Interview Tip
> *"Rate limiting at the API Gateway level is a Proxy pattern. Service Mesh sidecars (Envoy in Istio) are proxies that add observability, retries, and auth without touching application code."*

---

# 🔄 BEHAVIORAL PATTERNS
> *"How objects communicate and distribute responsibility"*

---

## 1️⃣0️⃣ Strategy

### 📖 The Story
A navigation app offers routes by **Car**, **Bike**, or **Walking**.  
The routing algorithm changes based on your choice — but the app structure stays the same.

Strategy lets you define a **family of algorithms**, encapsulate each, and **swap them at runtime**.

### ✅ Pattern

```python
from abc import ABC, abstractmethod
from typing import List

class SortStrategy(ABC):
    @abstractmethod
    def sort(self, data: List[int]) -> List[int]:
        pass

class BubbleSortStrategy(SortStrategy):
    def sort(self, data: List[int]) -> List[int]:
        print("Using Bubble Sort (good for nearly sorted data)")
        return sorted(data)  # Simplified

class QuickSortStrategy(SortStrategy):
    def sort(self, data: List[int]) -> List[int]:
        print("Using Quick Sort (good for large random data)")
        return sorted(data)  # Simplified

class MergeSortStrategy(SortStrategy):
    def sort(self, data: List[int]) -> List[int]:
        print("Using Merge Sort (stable, good for linked lists)")
        return sorted(data)  # Simplified


class DataSorter:
    """Context — uses whatever strategy is injected"""
    def __init__(self, strategy: SortStrategy):
        self._strategy = strategy

    def set_strategy(self, strategy: SortStrategy):
        self._strategy = strategy   # Swap at runtime!

    def sort(self, data: List[int]) -> List[int]:
        return self._strategy.sort(data)


# Usage
sorter = DataSorter(QuickSortStrategy())
sorter.sort([5, 2, 8, 1])  # Quick Sort

sorter.set_strategy(MergeSortStrategy())  # Swap at runtime!
sorter.sort([5, 2, 8, 1])  # Merge Sort
```

### 🎯 Interview Tip
> *"Rate limiting algorithms (Token Bucket, Sliding Window) are Strategies. Payment methods are Strategies. Any time you have 'algorithm can change based on user/config' — think Strategy."*

---

## 1️⃣1️⃣ Observer

### 📖 The Story
You subscribe to a YouTube channel. When a new video is posted, **you** (and all other subscribers) are **automatically notified**.  
The YouTuber doesn't know who you are — they just notify all subscribers.

Observer defines a **one-to-many dependency**: when one object changes state, all its dependents are notified automatically.

### ✅ Pattern — Stock price alerts

```python
from abc import ABC, abstractmethod
from typing import List

# Observer interface
class Observer(ABC):
    @abstractmethod
    def update(self, stock: str, price: float) -> None:
        pass

# Subject (Observable)
class StockMarket:
    def __init__(self):
        self._observers: List[Observer] = []
        self._prices: dict = {}

    def subscribe(self, observer: Observer) -> None:
        self._observers.append(observer)

    def unsubscribe(self, observer: Observer) -> None:
        self._observers.remove(observer)

    def set_price(self, stock: str, price: float) -> None:
        self._prices[stock] = price
        self._notify_all(stock, price)   # Auto-notify all observers

    def _notify_all(self, stock: str, price: float) -> None:
        for observer in self._observers:
            observer.update(stock, price)


# Concrete observers
class EmailAlertObserver(Observer):
    def __init__(self, email: str, threshold: float):
        self.email = email
        self.threshold = threshold

    def update(self, stock: str, price: float) -> None:
        if price > self.threshold:
            print(f"📧 Email to {self.email}: {stock} hit ${price}!")

class DashboardObserver(Observer):
    def update(self, stock: str, price: float) -> None:
        print(f"📊 Dashboard updated: {stock} = ${price}")

class TradingBotObserver(Observer):
    def update(self, stock: str, price: float) -> None:
        if price < 100:
            print(f"🤖 Bot: AUTO-BUYING {stock} at ${price}")


# Usage
market = StockMarket()
market.subscribe(EmailAlertObserver("trader@gmail.com", threshold=150))
market.subscribe(DashboardObserver())
market.subscribe(TradingBotObserver())

market.set_price("AAPL", 180.5)
# 📧 Email to trader@gmail.com: AAPL hit $180.5!
# 📊 Dashboard updated: AAPL = $180.5

market.set_price("AAPL", 90.0)
# 📊 Dashboard updated: AAPL = $90.0
# 🤖 Bot: AUTO-BUYING AAPL at $90.0
```

### 🗺️ Diagram

```
  Subject (StockMarket)         Observers
  ┌────────────────────┐       ┌──────────────────────┐
  │ + subscribe()      │──────►│  EmailAlertObserver  │
  │ + unsubscribe()    │       └──────────────────────┘
  │ + set_price()      │──────►┌──────────────────────┐
  │ + _notify_all()    │       │  DashboardObserver   │
  └────────────────────┘──────►└──────────────────────┘
                               ┌──────────────────────┐
                               │  TradingBotObserver  │
                               └──────────────────────┘
  When set_price() → all observers auto-notified
```

### 🎯 Interview Tip
> *"Observer IS event-driven architecture at the code level. Kafka/SQS are Observer at the system level. React state management (useState, useEffect) is Observer. Django signals are Observer."*

---

## 1️⃣2️⃣ Command

### 📖 The Story
A **restaurant order slip** is a Command. It encapsulates: what to do (make a burger), who does it (chef), and can be queued, logged, or undone (void the order).

Command **encapsulates a request as an object**, allowing: queuing, logging, undo/redo, and transactional operations.

### ✅ Pattern — Text editor with undo

```python
from abc import ABC, abstractmethod
from typing import List

class Command(ABC):
    @abstractmethod
    def execute(self) -> None: pass

    @abstractmethod
    def undo(self) -> None: pass

class TextEditor:
    def __init__(self):
        self.text = ""

    def write(self, text: str):
        self.text += text

    def delete(self, n: int):
        self.text = self.text[:-n]

class WriteCommand(Command):
    def __init__(self, editor: TextEditor, text: str):
        self.editor = editor
        self.text = text

    def execute(self) -> None:
        self.editor.write(self.text)
        print(f"Written: '{self.text}' → Text: '{self.editor.text}'")

    def undo(self) -> None:
        self.editor.delete(len(self.text))
        print(f"Undone: '{self.text}' → Text: '{self.editor.text}'")

# Invoker — manages command history
class CommandHistory:
    def __init__(self):
        self._history: List[Command] = []

    def execute(self, cmd: Command) -> None:
        cmd.execute()
        self._history.append(cmd)

    def undo(self) -> None:
        if self._history:
            cmd = self._history.pop()
            cmd.undo()

# Usage
editor = TextEditor()
history = CommandHistory()

history.execute(WriteCommand(editor, "Hello"))
history.execute(WriteCommand(editor, " World"))
history.execute(WriteCommand(editor, "!"))
# Text: "Hello World!"

history.undo()  # Undo "!"
history.undo()  # Undo " World"
# Text: "Hello"
```

### 🎯 Interview Tip
> *"Database transactions use Command pattern. Job queues (Celery tasks, SQS messages) ARE Commands. Undo/Redo in any editor is Command pattern. It's also key to implementing saga pattern in distributed systems."*

---

## 1️⃣3️⃣ State

### 📖 The Story
A **traffic light** behaves differently depending on its current state — Red stops cars, Green moves them, Yellow warns them.  
Same light, different behavior based on state.

State allows an object to **alter its behavior when its internal state changes**. Appears as if the object changes its class.

### ✅ Pattern — Order lifecycle

```python
from abc import ABC, abstractmethod

class OrderState(ABC):
    @abstractmethod
    def confirm(self, order: "Order") -> None: pass

    @abstractmethod
    def ship(self, order: "Order") -> None: pass

    @abstractmethod
    def deliver(self, order: "Order") -> None: pass

class PendingState(OrderState):
    def confirm(self, order: "Order") -> None:
        print("Order confirmed ✅")
        order.set_state(ConfirmedState())

    def ship(self, order: "Order") -> None:
        print("❌ Cannot ship — order not confirmed yet!")

    def deliver(self, order: "Order") -> None:
        print("❌ Cannot deliver — order not shipped yet!")

class ConfirmedState(OrderState):
    def confirm(self, order: "Order") -> None:
        print("❌ Already confirmed!")

    def ship(self, order: "Order") -> None:
        print("Order shipped 📦")
        order.set_state(ShippedState())

    def deliver(self, order: "Order") -> None:
        print("❌ Cannot deliver — order not shipped yet!")

class ShippedState(OrderState):
    def confirm(self, order: "Order") -> None:
        print("❌ Already confirmed!")

    def ship(self, order: "Order") -> None:
        print("❌ Already shipped!")

    def deliver(self, order: "Order") -> None:
        print("Order delivered 🎉")
        order.set_state(DeliveredState())

class DeliveredState(OrderState):
    def confirm(self, order: "Order") -> None:
        print("❌ Order already completed!")

    def ship(self, order: "Order") -> None:
        print("❌ Order already completed!")

    def deliver(self, order: "Order") -> None:
        print("❌ Order already completed!")

class Order:
    def __init__(self):
        self._state: OrderState = PendingState()

    def set_state(self, state: OrderState) -> None:
        self._state = state

    def confirm(self) -> None:
        self._state.confirm(self)

    def ship(self) -> None:
        self._state.ship(self)

    def deliver(self) -> None:
        self._state.deliver(self)

# Usage
order = Order()
order.ship()      # ❌ Cannot ship — not confirmed!
order.confirm()   # ✅ Confirmed
order.ship()      # 📦 Shipped
order.ship()      # ❌ Already shipped!
order.deliver()   # 🎉 Delivered
```

### 🗺️ State Machine Diagram

```
  ┌─────────┐  confirm()  ┌───────────┐  ship()   ┌──────────┐  deliver()  ┌───────────┐
  │ PENDING │────────────►│ CONFIRMED │──────────►│ SHIPPED  │────────────►│ DELIVERED │
  └─────────┘             └───────────┘            └──────────┘             └───────────┘
  
  Invalid transitions are handled gracefully (print error) instead of crashing.
```

### 🎯 Interview Tip
> *"Order management, payment processing (pending→authorized→captured→refunded), user sessions (anonymous→logged_in→premium) — all State machines. In HLD, State machines model complex workflows elegantly."*

---

## 1️⃣4️⃣ Template Method

### 📖 The Story
A data mining app processes reports from Excel, CSV, and PDFs. The process is always:  
**Open file → Parse data → Analyze → Generate report**.  
The skeleton is the same — only parsing differs per file type.

Template Method defines the **skeleton of an algorithm** in a base class, deferring some steps to subclasses.

### ✅ Pattern

```python
from abc import ABC, abstractmethod

class DataMiner(ABC):
    """Template Method defines the algorithm skeleton"""
    def mine(self, file_path: str) -> None:
        data = self.extract_data(file_path)    # Step 1: varies
        parsed = self.parse_data(data)          # Step 2: varies
        analysis = self.analyze_data(parsed)   # Step 3: SAME for all
        self.generate_report(analysis)         # Step 4: SAME for all

    @abstractmethod
    def extract_data(self, path: str) -> str:
        pass

    @abstractmethod
    def parse_data(self, raw: str) -> list:
        pass

    def analyze_data(self, data: list) -> dict:
        print("Analyzing data... (same for all types)")
        return {"count": len(data), "data": data}

    def generate_report(self, analysis: dict) -> None:
        print(f"Report generated: {analysis}")


class CSVMiner(DataMiner):
    def extract_data(self, path: str) -> str:
        print(f"Reading CSV file: {path}")
        return "col1,col2\nval1,val2"

    def parse_data(self, raw: str) -> list:
        print("Parsing CSV rows...")
        return [row.split(",") for row in raw.split("\n")]


class PDFMiner(DataMiner):
    def extract_data(self, path: str) -> str:
        print(f"Extracting text from PDF: {path}")
        return "PDF raw text content"

    def parse_data(self, raw: str) -> list:
        print("Parsing PDF paragraphs...")
        return raw.split(" ")


# Usage
csv_miner = CSVMiner()
csv_miner.mine("sales.csv")  # Same algorithm skeleton, CSV-specific steps
```

### 🎯 Interview Tip
> *"Django's class-based views (ListView, CreateView) use Template Method — they define the skeleton, you override `get_queryset()` or `form_valid()`. Spring's JdbcTemplate is a Template Method pattern."*

---

## 1️⃣5️⃣ Chain of Responsibility

### 📖 The Story
When you raise a support ticket, it goes to **Level 1 support** first. If they can't solve it, it escalates to **Level 2**, then **Level 3** (engineering). Each handler decides: handle it OR pass it up the chain.

Chain of Responsibility passes a request along a **chain of handlers** — each handler decides to process or pass to the next.

### ✅ Pattern — HTTP Middleware / Request pipeline

```python
from abc import ABC, abstractmethod
from typing import Optional

class RequestHandler(ABC):
    def __init__(self):
        self._next: Optional["RequestHandler"] = None

    def set_next(self, handler: "RequestHandler") -> "RequestHandler":
        self._next = handler
        return handler  # Return handler to allow chaining

    @abstractmethod
    def handle(self, request: dict) -> Optional[str]:
        pass

    def pass_to_next(self, request: dict) -> Optional[str]:
        if self._next:
            return self._next.handle(request)
        return None  # End of chain, no one handled it


class AuthMiddleware(RequestHandler):
    def handle(self, request: dict) -> Optional[str]:
        if not request.get("auth_token"):
            return "❌ 401 Unauthorized: No token provided"
        print("✅ Auth: Token valid")
        return self.pass_to_next(request)


class RateLimitMiddleware(RequestHandler):
    def handle(self, request: dict) -> Optional[str]:
        if request.get("requests_per_min", 0) > 100:
            return "❌ 429 Too Many Requests"
        print("✅ Rate Limit: OK")
        return self.pass_to_next(request)


class ValidationMiddleware(RequestHandler):
    def handle(self, request: dict) -> Optional[str]:
        if not request.get("body"):
            return "❌ 400 Bad Request: Empty body"
        print("✅ Validation: Body present")
        return self.pass_to_next(request)


class BusinessLogicHandler(RequestHandler):
    def handle(self, request: dict) -> Optional[str]:
        print("✅ Processing business logic...")
        return "200 OK: Request processed successfully"


# Build the chain
auth = AuthMiddleware()
rate_limit = RateLimitMiddleware()
validation = ValidationMiddleware()
business = BusinessLogicHandler()

auth.set_next(rate_limit).set_next(validation).set_next(business)

# Test cases
print("\n--- Request with no auth ---")
print(auth.handle({"body": "data"}))

print("\n--- Too many requests ---")
print(auth.handle({"auth_token": "abc", "requests_per_min": 200}))

print("\n--- Valid request ---")
print(auth.handle({"auth_token": "abc", "requests_per_min": 10, "body": "data"}))
```

### 🗺️ Diagram

```
  Request
    │
    ▼
  ┌──────────────────┐   pass   ┌─────────────────┐   pass   ┌──────────────────┐
  │  AuthMiddleware  │─────────►│ RateLimitMiddlwr│─────────►│ValidationMiddlwr │
  │  handle()        │          │  handle()        │          │  handle()        │
  └──────────────────┘          └─────────────────┘          └─────────┬────────┘
  (stop if no token)           (stop if rate exceeded)                 │ pass
                                                               ┌───────▼──────────┐
                                                               │ BusinessLogic    │
                                                               │  handle()        │
                                                               └──────────────────┘
  Each handler either: HANDLES the request (stops) OR PASSES to the next
```

### 🎯 Interview Tip
> *"HTTP middleware stacks (Django middleware, Express middleware, Spring interceptors) ARE Chain of Responsibility. In HLD, API Gateway request pipelines use this exact pattern."*

---

## 🔁 Pattern Comparison Cheat Sheet

```
┌─────────────────────────────────────────────────────────────────────────┐
│  Common Interview Confusion — Pattern vs Pattern                        │
├────────────────────┬────────────────────────────────────────────────────┤
│ Factory vs Builder │ Factory: creates in ONE step                       │
│                    │ Builder: creates step-by-step (complex objects)    │
├────────────────────┼────────────────────────────────────────────────────┤
│ Decorator vs Proxy │ Decorator: adds behavior (notification channels)   │
│                    │ Proxy: controls access (caching, auth, logging)    │
├────────────────────┼────────────────────────────────────────────────────┤
│ Facade vs Adapter  │ Facade: simplifies a complex system                │
│                    │ Adapter: makes incompatible interfaces compatible   │
├────────────────────┼────────────────────────────────────────────────────┤
│ Strategy vs State  │ Strategy: client CHOOSES the algorithm             │
│                    │ State: object SELF-TRANSITIONS based on state      │
├────────────────────┼────────────────────────────────────────────────────┤
│ Observer vs        │ Observer: push — subject notifies observers        │
│ Chain of Resp.     │ CoR: pull — request travels a chain until handled  │
└────────────────────┴────────────────────────────────────────────────────┘
```

---

## 🧪 Self-Test Questions

1. You're building a payment system. Each payment method (Stripe, PayPal, Razorpay) has a completely different SDK. Which pattern helps you unify them?
2. Your logger should write to Console, File, and CloudWatch based on environment config. Which pattern lets you compose these at runtime?
3. Your system sends HTTP requests → checks auth → validates input → applies rate limit → processes request. Which pattern?
4. You're building an order system where orders go: Pending → Confirmed → Shipped → Delivered. Invalid transitions should be rejected. Which pattern?
5. You need to build SQL queries step by step (add WHERE, ORDER BY, LIMIT). Which pattern?

> **Answers**: 1-Adapter, 2-Decorator, 3-Chain of Responsibility, 4-State, 5-Builder

---

## 📎 Next Topic

➡️ **[03_UML_Basics.md](./03_UML_Basics.md)** — Class diagrams, Sequence diagrams, and how to sketch them in interviews
