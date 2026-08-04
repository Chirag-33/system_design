# SOLID Principles — Deep Dive for Backend Engineers

> **What is SOLID?**  
> SOLID is a set of 5 object-oriented design principles introduced by Robert C. Martin ("Uncle Bob").  
> They help you write code that is **maintainable**, **extensible**, and **testable** — exactly what interviewers look for in system design and code design rounds.

---

## 📋 Quick Reference Table

| Letter | Principle | One-line Rule |
|--------|-----------|---------------|
| **S** | Single Responsibility | A class should have only ONE reason to change |
| **O** | Open/Closed | Open for extension, CLOSED for modification |
| **L** | Liskov Substitution | Subclasses must be usable in place of their parent |
| **I** | Interface Segregation | Don't force classes to implement methods they don't need |
| **D** | Dependency Inversion | Depend on abstractions, NOT on concrete implementations |

---

## S — Single Responsibility Principle (SRP)

### 📖 The Story
Imagine you hired one employee and made them the **accountant, HR manager, and IT support** all in one.
Every time the company's tax rules change, the employment contract changes, OR the wifi password changes — you have to bother this one person.

In code: a class with multiple responsibilities is brittle. Every unrelated change is a potential bug.

### ❌ Violation — The God Class

```python
class UserManager:
    def create_user(self, name, email):
        # Responsibility 1: Database
        db.query(f"INSERT INTO users VALUES ('{name}', '{email}')")

        # Responsibility 2: Email
        smtp.send(to=email, subject="Welcome!", body=f"Hello {name}")

        # Responsibility 3: Logging
        with open("app.log", "a") as f:
            f.write(f"User {name} created\n")
```

**Why this breaks:**
- DB changes → modify `UserManager`
- Email template changes → modify `UserManager`
- Switch to cloud logging → modify `UserManager`
- 3 reasons to change = 3 chances to introduce bugs

### ✅ Fix — One Class, One Job

```python
class UserRepository:
    """Handles ONLY persistence/DB operations"""
    def save(self, name: str, email: str) -> None:
        db.query(f"INSERT INTO users VALUES ('{name}', '{email}')")


class EmailService:
    """Handles ONLY email communication"""
    def send_welcome(self, name: str, email: str) -> None:
        smtp.send(to=email, subject="Welcome!", body=f"Hello {name}")


class Logger:
    """Handles ONLY logging"""
    def log(self, message: str) -> None:
        with open("app.log", "a") as f:
            f.write(message + "\n")


class UserManager:
    """Orchestrates user creation — its ONLY job is coordination"""
    def __init__(self, repo: UserRepository, email: EmailService, logger: Logger):
        self.repo = repo
        self.email = email
        self.logger = logger

    def create_user(self, name: str, email: str) -> None:
        self.repo.save(name, email)
        self.email.send_welcome(name, email)
        self.logger.log(f"User {name} created")
```

### 🗺️ Diagram

```
❌ BEFORE (SRP Violation)
┌────────────────────────────────────────────┐
│              UserManager                   │
│  ┌──────────────────────────────────────┐  │
│  │  create_user()                       │  │
│  │    ├── 1. DB Insert  ← DB logic      │  │
│  │    ├── 2. Send Email ← Email logic   │  │
│  │    └── 3. Write Log  ← Log logic     │  │
│  └──────────────────────────────────────┘  │
│       ↑ 3 reasons to change = 3 bugs       │
└────────────────────────────────────────────┘

✅ AFTER (SRP Applied)
┌─────────────────┐  ┌───────────────┐  ┌────────────┐
│ UserRepository  │  │ EmailService  │  │   Logger   │
│  save()         │  │ send_welcome()│  │  log()     │
└────────┬────────┘  └──────┬────────┘  └─────┬──────┘
         │                  │                  │
         └──────────────────┴──────────────────┘
                            │  (injected via constructor)
                   ┌────────▼────────┐
                   │   UserManager   │
                   │  create_user()  │  ← Only coordinates
                   └─────────────────┘
```

### 🎯 Interview Tip
> *"SRP doesn't mean a class has only one method. It means it has only one reason to change — one actor (person/team/role) that would require it to be modified."*

---

## O — Open/Closed Principle (OCP)

### 📖 The Story
You've built a payment gateway integration. It supports **PayPal**. Now the boss wants **Stripe** support too.

The *wrong* way: go into the existing `PaymentProcessor` class and add an `if/elif` block.
The *right* way: extend it without touching the original code.

### ❌ Violation — Modifying existing code to add features

```python
class DiscountCalculator:
    def get_discount(self, customer_type: str, price: float) -> float:
        if customer_type == "regular":
            return price * 0.05
        elif customer_type == "premium":
            return price * 0.10
        elif customer_type == "vip":              # <-- added later
            return price * 0.20
        elif customer_type == "employee":         # <-- added even later
            return price * 0.30
        # Every new type = modify this class = risk breaking existing logic
```

**Why this breaks:**
- Every new customer type → touch this class → risk regression bugs
- This class grows infinitely and becomes impossible to test cleanly

### ✅ Fix — Use abstraction / polymorphism

```python
from abc import ABC, abstractmethod

class DiscountStrategy(ABC):
    """Abstract base — the contract"""
    @abstractmethod
    def get_discount(self, price: float) -> float:
        pass


class RegularDiscount(DiscountStrategy):
    def get_discount(self, price: float) -> float:
        return price * 0.05


class PremiumDiscount(DiscountStrategy):
    def get_discount(self, price: float) -> float:
        return price * 0.10


class VIPDiscount(DiscountStrategy):
    def get_discount(self, price: float) -> float:
        return price * 0.20


# Adding Employee support? Just ADD a new class. Touch NOTHING existing.
class EmployeeDiscount(DiscountStrategy):
    def get_discount(self, price: float) -> float:
        return price * 0.30


class DiscountCalculator:
    """CLOSED for modification, OPEN for extension"""
    def __init__(self, strategy: DiscountStrategy):
        self.strategy = strategy

    def calculate(self, price: float) -> float:
        return price - self.strategy.get_discount(price)


# Usage
calc = DiscountCalculator(VIPDiscount())
print(calc.calculate(1000))  # 800.0
```

### 🗺️ Diagram

```
❌ BEFORE (OCP Violation)
DiscountCalculator
  └── get_discount()
        ├── if "regular"  ──┐
        ├── elif "premium"  │  Every new type
        ├── elif "vip"      │  = MODIFY this class
        └── elif "employee"─┘

✅ AFTER (OCP Applied)
                  ┌──────────────────┐
                  │ «abstract»       │
                  │ DiscountStrategy │
                  │  get_discount()  │
                  └────────┬─────────┘
          ┌────────────────┼──────────────────┐
          ▼                ▼                  ▼
  ┌───────────────┐ ┌──────────────┐ ┌──────────────────┐
  │RegularDiscount│ │PremiumDiscount│ │EmployeeDiscount  │
  │ get_discount()│ │ get_discount()│ │  get_discount()  │
  └───────────────┘ └──────────────┘ └──────────────────┘
                         ▲ NEW type? Just add a new class ▲
                              No existing code touched!
```

### 🎯 Interview Tip
> *"OCP is why we love polymorphism and strategy patterns. When an interviewer says 'how would you add a new payment method without breaking existing ones?' — OCP is the answer."*

---

## L — Liskov Substitution Principle (LSP)

### 📖 The Story
If I told you "this is a Bird, it can fly" and handed you a **Penguin**, you'd be confused when it fails to fly.  
That confusion in code = a bug.

**LSP Rule**: If class `B` extends class `A`, then everywhere you use `A`, you must be able to substitute `B` without the program breaking.

### ❌ Violation — Square extends Rectangle

```python
class Rectangle:
    def __init__(self, width, height):
        self.width = width
        self.height = height

    def set_width(self, w):
        self.width = w

    def set_height(self, h):
        self.height = h

    def area(self):
        return self.width * self.height


class Square(Rectangle):
    """A Square IS-A Rectangle... mathematically. But is it in code?"""
    def set_width(self, w):
        self.width = w
        self.height = w   # Square forces equal sides

    def set_height(self, h):
        self.width = h    # This breaks Rectangle behavior!
        self.height = h


def print_area(rect: Rectangle):
    rect.set_width(5)
    rect.set_height(10)
    print(rect.area())  # Expected: 50

r = Rectangle(0, 0)
print_area(r)   # ✅ prints 50

s = Square(0, 0)
print_area(s)   # ❌ prints 100 (not 50!) — LSP violated!
```

### ✅ Fix — Use composition OR a common abstraction

```python
from abc import ABC, abstractmethod

class Shape(ABC):
    @abstractmethod
    def area(self) -> float:
        pass


class Rectangle(Shape):
    def __init__(self, width: float, height: float):
        self.width = width
        self.height = height

    def area(self) -> float:
        return self.width * self.height


class Square(Shape):
    def __init__(self, side: float):
        self.side = side

    def area(self) -> float:
        return self.side * self.side


def print_area(shape: Shape):
    print(shape.area())  # Works for ANY Shape — LSP satisfied

print_area(Rectangle(5, 10))  # 50
print_area(Square(5))         # 25
```

### 🗺️ Diagram

```
❌ BEFORE (LSP Violation)
Rectangle ◄── Square (inherits, BUT overrides behavior unexpectedly)
  set_width(5)      → width=5, height=5  (NOT what Rectangle promises!)
  set_height(10)    → width=10, height=10 (behavior contract broken)

✅ AFTER (LSP Applied)
         ┌───────────────┐
         │  «abstract»   │
         │    Shape      │
         │   area()      │
         └───────┬───────┘
         ┌───────┴───────┐
         ▼               ▼
   ┌───────────┐   ┌───────────┐
   │ Rectangle │   │  Square   │
   │  area()   │   │  area()   │
   └───────────┘   └───────────┘
   Both honor the "area()" contract — substitutable everywhere
```

### 🎯 Interview Tip
> *"Inheritance should model IS-A relationships in behavior, not just in concept. A Square IS-A Rectangle mathematically, but behaviorally it violates the Rectangle contract — that's LSP."*

---

## I — Interface Segregation Principle (ISP)

### 📖 The Story
Imagine you're a new junior dev. Your manager hands you a 50-page "Job Description" that includes being responsible for DevOps, Marketing, Legal compliance AND coding. Most of it doesn't apply to you, but you're contractually forced to acknowledge it.

In code: a fat interface forces classes to implement methods they don't need.

### ❌ Violation — Fat interface

```python
from abc import ABC, abstractmethod

class Worker(ABC):
    @abstractmethod
    def code(self): pass

    @abstractmethod
    def design_ui(self): pass

    @abstractmethod
    def manage_servers(self): pass


class BackendEngineer(Worker):
    def code(self):
        print("Writing API endpoints")

    def design_ui(self):
        raise NotImplementedError("I don't do UI!")   # ❌ Forced to implement

    def manage_servers(self):
        raise NotImplementedError("I don't do DevOps!") # ❌ Forced to implement
```

### ✅ Fix — Split into focused interfaces

```python
from abc import ABC, abstractmethod

class Coder(ABC):
    @abstractmethod
    def code(self): pass

class UIDesigner(ABC):
    @abstractmethod
    def design_ui(self): pass

class ServerManager(ABC):
    @abstractmethod
    def manage_servers(self): pass


class BackendEngineer(Coder):
    """Only implements what it actually does"""
    def code(self):
        print("Writing API endpoints")


class FullStackEngineer(Coder, UIDesigner):
    """Implements multiple focused interfaces"""
    def code(self):
        print("Writing APIs")
    def design_ui(self):
        print("Designing React components")


class DevOpsEngineer(ServerManager):
    def manage_servers(self):
        print("Managing Kubernetes clusters")
```

### 🗺️ Diagram

```
❌ BEFORE (ISP Violation)
┌────────────────────────────────────┐
│  Worker (Fat Interface)            │
│  code() + design_ui() + servers()  │
└───────────────┬────────────────────┘
                │ implements ALL
        ┌───────▼────────┐
        │ BackendEngineer │
        │  code() ✅      │
        │  design_ui() ❌ │  ← Forced, throws error
        │  servers() ❌   │  ← Forced, throws error
        └─────────────────┘

✅ AFTER (ISP Applied)
┌────────┐  ┌────────────┐  ┌───────────────┐
│ Coder  │  │ UIDesigner │  │ ServerManager │
│ code() │  │ design_ui()│  │manage_servers()│
└───┬────┘  └─────┬──────┘  └───────┬───────┘
    │              │                  │
    ▼              ▼                  ▼
BackendEngineer  FullStackEngineer  DevOpsEngineer
(only Coder)    (Coder+UIDesigner) (only ServerManager)
```

### 🎯 Interview Tip
> *"ISP is why microservices have narrow, focused APIs. A service should expose only what its consumer needs — not a giant blob of endpoints."*

---

## D — Dependency Inversion Principle (DIP)

### 📖 The Story
Your laptop charges via a **USB-C port**. You don't care if the charger is from Apple, Samsung or Anker — as long as it fits the port. The laptop depends on the **USB-C standard (abstraction)**, not on a specific charger brand (concrete class).

**DIP**: High-level modules should not depend on low-level modules. Both should depend on **abstractions**.

### ❌ Violation — High-level module hardwired to low-level

```python
class MySQLDatabase:
    def save(self, data):
        print(f"Saving '{data}' to MySQL")


class OrderService:
    def __init__(self):
        self.db = MySQLDatabase()  # ❌ Hardwired to MySQL!

    def place_order(self, item):
        self.db.save(item)
        print(f"Order placed: {item}")

# Want to switch to PostgreSQL? You have to modify OrderService.
# Want to unit test with a mock DB? You can't inject one.
```

### ✅ Fix — Depend on abstraction, inject the concrete

```python
from abc import ABC, abstractmethod

class Database(ABC):
    """The abstraction — the USB-C port"""
    @abstractmethod
    def save(self, data: str) -> None:
        pass


class MySQLDatabase(Database):
    def save(self, data: str) -> None:
        print(f"Saving '{data}' to MySQL")


class PostgreSQLDatabase(Database):
    def save(self, data: str) -> None:
        print(f"Saving '{data}' to PostgreSQL")


class MockDatabase(Database):
    """Used ONLY in tests — no real DB needed"""
    def save(self, data: str) -> None:
        print(f"[TEST] Mock save: '{data}'")


class OrderService:
    """Depends on Database ABSTRACTION — not on MySQL or Postgres"""
    def __init__(self, db: Database):
        self.db = db

    def place_order(self, item: str) -> None:
        self.db.save(item)
        print(f"Order placed: {item}")


# Production
service = OrderService(MySQLDatabase())
service.place_order("Laptop")

# Testing — no real DB needed!
test_service = OrderService(MockDatabase())
test_service.place_order("Test Item")
```

### 🗺️ Diagram

```
❌ BEFORE (DIP Violation)
OrderService ──────────────────► MySQLDatabase
  (High-level)  DIRECT dependency  (Low-level)
  
  Change DB = Must modify OrderService ❌
  Unit test = Must spin up real MySQL ❌

✅ AFTER (DIP Applied)
                  ┌─────────────┐
                  │  «abstract» │
                  │  Database   │  ← The abstraction
                  │   save()    │
                  └──────┬──────┘
         ┌───────────────┼──────────────────┐
         ▼               ▼                  ▼
  ┌──────────────┐  ┌──────────────┐  ┌────────────┐
  │MySQLDatabase │  │PostgresDB    │  │MockDatabase│
  │  save()      │  │  save()      │  │  save()    │
  └──────────────┘  └──────────────┘  └────────────┘
         ▲
         │ (injected)
  ┌──────┴──────┐
  │OrderService │  ← High-level module
  │place_order()│    depends on abstraction, NOT MySQL
  └─────────────┘
```

### 🎯 Interview Tip
> *"DIP is the foundation of Dependency Injection frameworks like Spring (Java) or FastAPI's Depends(). When an interviewer asks 'how do you make your service testable?' — DIP + constructor injection is the answer."*

---

## 🔁 How SOLID Principles Connect

```
┌─────────────────────────────────────────────────────────────┐
│                    SOLID Principles Map                     │
│                                                             │
│  S (SRP) ──► Each class has ONE job                        │
│      │                                                      │
│      ▼                                                      │
│  O (OCP) ──► Add features via extension, not modification   │
│      │                                                      │
│      ▼                                                      │
│  L (LSP) ──► Subtypes honor parent's behavioral contract   │
│      │                                                      │
│      ▼                                                      │
│  I (ISP) ──► Keep interfaces small and focused             │
│      │                                                      │
│      ▼                                                      │
│  D (DIP) ──► Depend on interfaces, not concrete classes    │
│                                                             │
│  All 5 together = Code that is maintainable, testable,     │
│  extensible, and safe to refactor                          │
└─────────────────────────────────────────────────────────────┘
```

---

## 🧪 Quick Self-Test Questions

Before moving to Design Patterns, try answering these:

1. Your `UserService` saves to DB, sends Slack notifications, AND logs audit trails. Which principle is violated?
2. You have a `Bird` base class with a `fly()` method. `Penguin` extends it. Which principle does this risk violating?
3. A `Notification` interface has `send_email()`, `send_sms()`, `send_push()`. Your `EmailNotifier` class must implement all three. Which principle is violated?
4. Your `ReportGenerator` directly instantiates `PDFExporter` inside its constructor. You want to add `ExcelExporter`. Which principle helps, and how?

---

## 📎 Next Topic

➡️ **[02_Design_Patterns.md](./02_Design_Patterns.md)** — Creational, Structural & Behavioral patterns with code + diagrams
