# 📐 UML Basics — Complete Study Notes

> **UML** = Unified Modeling Language  
> A standardized visual language for designing and documenting software systems.  
> Think of it as a **blueprint** — the way architects draw house plans before construction.

---

## 📑 Table of Contents

1. [Why Learn UML?](#1-why-learn-uml)
2. [Types of UML Diagrams](#2-types-of-uml-diagrams)
3. [Class Diagrams (Most Important)](#3-class-diagrams-most-important)
4. [Relationships in UML](#4-relationships-in-uml)
5. [Object Diagrams](#5-object-diagrams)
6. [Sequence Diagrams](#6-sequence-diagrams)
7. [Activity Diagrams](#7-activity-diagrams)
8. [Use Case Diagrams](#8-use-case-diagrams)
9. [State Machine Diagrams](#9-state-machine-diagrams)
10. [Component and Deployment Diagrams](#10-component-and-deployment-diagrams)
11. [UML in Real Projects](#11-uml-in-real-projects)
12. [UML for Interviews — Quick Cheat Sheet](#12-uml-for-interviews--quick-cheat-sheet)
13. [Full Example — Library Management System](#13-full-example--library-management-system)
14. [Full Example — Parking Lot System](#14-full-example--parking-lot-system)
15. [Common Mistakes to Avoid](#15-common-mistakes-to-avoid)
16. [Interview Tips](#16-interview-tips)

---

## 1. Why Learn UML?

### The Problem UML Solves

Before writing a single line of code, you need to **think about structure**:
- What classes exist?
- How do they relate to each other?
- In what order do operations happen?
- What states can an object be in?

Without a visual tool, explaining this in words is slow and error-prone.

### UML Solves This With Diagrams

```
Without UML:  "So there's a User class and it has... hmm...
               and then it connects to Order... but Order also
               has Product... wait, is Product separate or..."

With UML:     [Shows diagram → everyone understands instantly]
```

### When Is UML Actually Used?

| Context | When UML Helps |
|---------|----------------|
| **Interviews** | Drawing class diagrams when designing systems (LLD rounds) |
| **Team discussions** | Aligning on architecture before coding starts |
| **Documentation** | Explaining existing code to new teammates |
| **Code reviews** | Reviewing design decisions visually |
| **Your projects** | Thinking through design before coding (saves refactoring time) |

### Fresher Interview Reality Check

For 40k–50k roles, you will NOT be asked to draw perfect formal UML.  
But you WILL benefit from knowing:
- **Class Diagrams** — to design OOP problems cleanly
- **Sequence Diagrams** — to explain your project's flow
- **Use Case Diagrams** — barely asked, but good for context

---

## 2. Types of UML Diagrams

UML 2.x defines **14 diagram types**, grouped into two categories:

### Structural Diagrams (The "What" — static structure)

| Diagram | What It Shows | Interview Relevance |
|---------|--------------|---------------------|
| **Class Diagram** | Classes, attributes, methods, relationships | Very High |
| **Object Diagram** | Snapshot of objects at a specific time | Low |
| **Component Diagram** | High-level software components | Medium (HLD) |
| **Deployment Diagram** | Physical deployment of software | Medium (HLD) |
| **Package Diagram** | Grouping of classes into packages | Low |
| **Composite Structure** | Internal structure of a class | Very Low |

### Behavioral Diagrams (The "How" — dynamic behavior)

| Diagram | What It Shows | Interview Relevance |
|---------|--------------|---------------------|
| **Sequence Diagram** | Time-ordered message exchange between objects | High |
| **Activity Diagram** | Workflow / flowchart of logic | Medium |
| **Use Case Diagram** | System features from user's perspective | Medium |
| **State Machine Diagram** | States an object can be in and transitions | Medium |
| **Communication Diagram** | Like sequence but focuses on links | Low |
| **Timing Diagram** | Time constraints on object states | Skip |

> **Focus:** Class Diagrams (master this) + Sequence Diagrams (understand this) + Use Case (basic awareness)

---

## 3. Class Diagrams (Most Important)

### 3.1 What is a Class Diagram?

A Class Diagram shows:
- The **classes** that exist in the system
- Their **attributes** (data/fields)
- Their **methods** (behaviors/functions)
- The **relationships** between classes

### 3.2 Anatomy of a Class Box

A class is represented as a rectangle divided into **3 compartments**:

```
+---------------------------+
|        ClassName          |  <- Compartment 1: Class Name (bold, centered)
+---------------------------+
|  - attribute1 : Type      |  <- Compartment 2: Attributes (fields)
|  # attribute2 : Type      |
|  + attribute3 : Type      |
+---------------------------+
|  + method1() : RetType    |  <- Compartment 3: Methods (operations)
|  - method2(arg : Type)    |
|  # method3() : void       |
+---------------------------+
```

### 3.3 Visibility / Access Modifiers

| Symbol | Meaning | Python Equivalent |
|--------|---------|--------------------|
| `+` | Public | `self.name` (default public) |
| `-` | Private | `self.__name` (name mangling) |
| `#` | Protected | `self._name` (protected convention) |
| `~` | Package | N/A (Module-level visibility) |

### 3.4 Attribute Syntax

```
visibility  name : type [multiplicity] = defaultValue
```

**Examples:**
```
- name : String
+ age : int = 0
# salary : double
- items : List<Item> [0..*]
+ isActive : boolean = true
```

### 3.5 Method Syntax

```
visibility  name(paramName : paramType) : returnType
```

**Examples:**
```
+ getName() : String
- calculateTax(income : double) : double
# sendEmail(to : String, subject : String) : void
+ findById(id : int) : User
```

### 3.6 Static Members

Underlined in UML means static field or method:
```
+ count : int              <- underlined = static field
+ getInstance() : Singleton  <- underlined = static method
```

### 3.7 Abstract Classes and Interfaces

**Abstract Class** — class name written in italics, abstract methods also in italics:

```
+----------------------+
|      <<abstract>>    |
|        Animal        |
+----------------------+
|  # name : String     |
+----------------------+
|  + makeSound() : void|  <- abstract (italics in real UML)
|  + eat() : void      |  <- concrete method
+----------------------+
```

**Interface** — uses stereotype notation `<<interface>>`:

```
+----------------------+
|     <<interface>>    |
|       Flyable        |
+----------------------+
|  (no attributes)     |
+----------------------+
|  + fly() : void      |
|  + land() : void     |
+----------------------+
```

### 3.8 Practical Example — User Class

```
+-----------------------------------+
|              User                 |
+-----------------------------------+
|  - id : int                       |
|  - name : String                  |
|  - email : String                 |
|  - password : String              |
|  - createdAt : Date               |
|  - isActive : boolean = true      |
+-----------------------------------+
|  + User(name: String, email: Str) |
|  + getName() : String             |
|  + setName(name : String) : void  |
|  + login(pass : String) : boolean |
|  + logout() : void                |
|  - hashPassword(pass : String): Str|
+-----------------------------------+
```

**Equivalent Python Code:**
```python
from datetime import datetime

class User:
    def __init__(self, name: str, email: str):
        self.id: int = 0
        self.name: str = name
        self.email: str = email
        self.__password: str = ""       # Private (double underscore)
        self.created_at: datetime = datetime.now()
        self.is_active: bool = True

    def get_name(self) -> str:
        return self.name

    def set_name(self, name: str) -> None:
        self.name = name

    def login(self, password: str) -> bool:
        return self.__hash_password(password) == self.__password

    def logout(self) -> None:
        pass

    def __hash_password(self, password: str) -> str:
        # Private helper method
        return f"hashed_{password}"
```

---

## 4. Relationships in UML

This is the **most critical part** of Class Diagrams. Understanding relationships is what separates good OOP design from bad.

### Overview

```
Weakest <-------------------------------------------------> Strongest

Dependency -> Association -> Aggregation -> Composition -> Inheritance/Realization
```

---

### 4.1 Dependency (Uses-A) — Weakest

**What:** Class A temporarily uses Class B.  
**Code Signal:** B appears as a method parameter or local variable in A — NOT a field.  
**Arrow:** Dashed line with open arrowhead `- - - - ->`

```
+-----------+              +-----------+
| OrderSvc  |  - - - - ->  |  Email    |
|           |   <<uses>>   |  Service  |
+-----------+              +-----------+
```

**Code Example:**
```python
class OrderService:
    def place_order(self, order: Order) -> None:
        # EmailService is used temporarily, NOT stored as a self attribute
        email_svc = EmailService()
        email_svc.send_confirmation(order.get_user_email())
```

> **Key:** Class A does NOT store a reference to Class B as a field.

---

### 4.2 Association (Has-A / Knows-A)

**What:** Class A holds a reference to Class B as a field. Both can exist independently.  
**Code Signal:** B is a stored field in A.  
**Arrow:** Solid line with open arrowhead `---------->`

```
+-----------+              +-----------+
|  Student  |  ----------> |  Course   |
|           |   enrolls    |           |
+-----------+              +-----------+
```

**Multiplicity on Associations:**
```
+----------+  1      *  +----------+
| Teacher  | ---------->| Student  |
+----------+            +----------+
  One Teacher teaches many Students
```

**Multiplicity Notation:**

| Notation | Meaning |
|----------|---------|
| `1` | Exactly one |
| `0..1` | Zero or one (optional) |
| `*` or `0..*` | Zero or more |
| `1..*` | One or more |
| `2..5` | Between 2 and 5 |

**Code Example:**
```python
from typing import List

class Student:
    def __init__(self, name: str):
        self.name = name
        self.courses: List[Course] = []  # stored attribute -> Association

    def enroll(self, course: Course) -> None:
        self.courses.append(course)
```

---

### 4.3 Aggregation (Has-A, Weak Whole-Part)

**What:** A "whole-part" relationship where the **part CAN EXIST without the whole**.  
**Code Signal:** Whole holds a reference to parts, but parts are created externally.  
**Arrow:** Solid line with **hollow diamond** at the "whole" end

```
+----------+   <>----------+  +-----------+
|   Team   |               -> |  Player   |
+----------+                  +-----------+
```

> Team has Players. If Team is dissolved, Players still exist.

**Code Example:**
```python
from typing import List

class Team:
    def __init__(self, name: str):
        self.name = name
        self.players: List[Player] = []  # Players passed in, exist independently

    def add_player(self, player: Player) -> None:
        self.players.append(player)

    def remove_player(self, player: Player) -> None:
        self.players.remove(player)
```

---

### 4.4 Composition (Has-A, Strong Whole-Part)

**What:** A "whole-part" relationship where the **part CANNOT EXIST without the whole**.  
**Code Signal:** Whole creates the parts internally; parts die when whole dies.  
**Arrow:** Solid line with **filled diamond** at the "whole" end

```
+----------+  <*>-----------+  +-----------+
|  House   |                -> |   Room    |
+----------+                   +-----------+
```

> House has Rooms. If House is demolished, Rooms cease to exist.

**More Examples:**
```
Order  <>*-----> OrderItem   (OrderItem can't exist without Order)
Human  <>*-----> Heart       (Heart can't exist without Human)
```

**Code Example:**
```python
from typing import List

class Order:
    def __init__(self, order_id: int):
        self.order_id = order_id
        # OrderItems are created BY Order and destroyed WITH Order
        self.items: List[OrderItem] = []

    def add_item(self, product_id: str, qty: int) -> None:
        # Order creates its own items internally
        self.items.append(OrderItem(product_id, qty))
```

---

### 4.5 Inheritance / Generalization (Is-A)

**What:** Child class inherits from Parent class. The classic "IS-A" relationship.  
**Code Signal:** Class inheritance `class Child(Parent):`.  
**Arrow:** Solid line with **hollow triangle** pointing to parent

```
           +-----------+
           |   Animal  |
           +-----------+
                 |
        +--------+--------+
        |                 |
   +---------+       +---------+
   |   Dog   |       |   Cat   |
   +---------+       +---------+
```

**Code Example:**
```python
class Animal:
    def __init__(self, name: str):
        self._name = name  # Protected convention

    def eat(self) -> None:
        print("Eating...")

class Dog(Animal):
    def make_sound(self) -> None:
        print("Woof!")

    def fetch(self) -> None:
        print("Fetching ball...")
```

---

### 4.6 Realization / Implementation (Implements)

**What:** A class implements an abstract base class or interface.  
**Code Signal:** `abc.ABC` + `@abstractmethod` (or `typing.Protocol`).  
**Arrow:** Dashed line with **hollow triangle**

```
          +-------------+
          | <<interface>>|
          |   Flyable   |
          +-------------+
                |
      +---------+---------+
      |                   |
  +---------+       +-----------+
  |  Bird   |       |  Airplane |
  +---------+       +-----------+
```

**Code Example:**
```python
from abc import ABC, abstractmethod

class Flyable(ABC):
    @abstractmethod
    def fly(self) -> None:
        pass

    @abstractmethod
    def land(self) -> None:
        pass

class Bird(Flyable):
    def fly(self) -> None:
        print("Flapping wings!")

    def land(self) -> None:
        print("Landing on branch!")
```

---

### 4.7 Relationship Summary Table

| Relationship | Arrow | Code Signal | Strength | Real-World Analogy |
|-------------|-------|-------------|----------|--------------------|
| **Dependency** | `- - ->` | Method param / local var | Weakest | You borrow a friend's pen |
| **Association** | `----->` | Field reference | Weak | You own a pen |
| **Aggregation** | `<>---->` | Field, part survives | Medium | Department has Employees |
| **Composition** | `<*>--->` | Field, part dies with whole | Strong | House has Rooms |
| **Inheritance** | `----[>` | `class Child(Parent):` | Very Strong | Dog IS-A Animal |
| **Realization** | `- - [>` | `class Child(ABC):` | Very Strong | Bird implements Flyable |

---

## 5. Object Diagrams

### What is an Object Diagram?

A snapshot of the system **at a specific point in time** showing **actual instances** of classes with real values. Like a class diagram but showing objects, not blueprints.

### Syntax

```
+-------------------------+
|  objectName : ClassName |   <- Note: conventionally underlined
+-------------------------+
|  attribute = value      |   <- Actual values, not types
|  attribute = value      |
+-------------------------+
```

### Example — Class vs Object Diagram

**Class Diagram (abstract blueprint):**
```
+------------------+          +------------------+
|      User        |----------|      Order       |
+------------------+          +------------------+
| - name : String  |          | - orderId : int  |
| - email : String |          | - total : double |
+------------------+          +------------------+
```

**Object Diagram (concrete snapshot):**
```
+------------------------+          +------------------------+
|   chirag : User        |----------|   order1 : Order       |
+------------------------+          +------------------------+
| name = "Chirag"        |          | orderId = 1001         |
| email = "c@gmail.com"  |          | total = 1500.00        |
+------------------------+          +------------------------+
```

### When to Use Object Diagrams
- Explaining a test case or example scenario
- Debugging — "at this point in time, what does state look like?"
- Showing how a recursive or complex structure looks with real data

---

## 6. Sequence Diagrams

### What is a Sequence Diagram?

Shows how objects **interact over time** through messages.  
Focuses on the **order (sequence)** of events.

### Core Elements

```
Actor/Object:   +---------+
                |  User   |
                +---------+
                     |
Lifeline:            |   <- dashed vertical line, shows object "alive" over time
                     |
Sync message:   ------------->   (solid arrow) caller waits for response
Return message: <- - - - - - -   (dashed arrow) response back
Activation box: [===]            object is currently executing
```

### Notation Reference

| Element | Symbol | Meaning |
|---------|--------|---------|
| Synchronous call | `─────>` | Caller waits for response |
| Asynchronous call | `─ ─ ─>` | Caller doesn't wait |
| Return message | `<─ ─ ─ ─` | Response back to caller |
| Self-call | Arrow looping back | Object calls its own method |
| Create | `<<create>>` | Creates a new object |
| Destroy | `X` at bottom of lifeline | Object is destroyed |

### Example — User Login Flow

```
  User       Browser      AuthController    UserService     Database
   |            |               |               |               |
   |--login-->  |               |               |               |
   |            |--POST /login->|               |               |
   |            |               |--findUser()-->|               |
   |            |               |               |--SELECT------>|
   |            |               |               |<---User obj---|
   |            |               |<---user obj---|               |
   |            |               |--verifyPassword()             |
   |            |               |--generateToken()              |
   |            |<--200 + token-|               |               |
   |<-redirect--|               |               |               |
```

### Example — Place Order Flow

```
  Customer    OrderService   PaymentService   Inventory    EmailService
      |             |               |              |              |
      |--placeOrder(cart)---------->|              |              |
      |             |--charge(amt)->|              |              |
      |             |               |--validate()  |              |
      |             |<--success-----|              |              |
      |             |--reduceStock()-------------->|              |
      |             |<--stockReduced---------------|              |
      |             |--sendConfirmation()------------------------>|
      |<--orderId---|               |              |              |
```

### Combined Fragments (Advanced)

These are boxes that wrap parts of a sequence diagram:

| Keyword | Meaning |
|---------|---------|
| `alt` | if-else (alternative) |
| `opt` | optional (if condition, else nothing) |
| `loop` | repeat N times or while condition |
| `par` | parallel execution |
| `ref` | reference to another sequence diagram |
| `break` | exit the loop/sequence |

**Example with alt:**
```
+------------------------------------------+
| alt [payment success]                    |
|    OrderService--sendConfirmation()-->   |
+------------------------------------------+
| [payment failed]                         |
|    OrderService--sendFailureNotice()-->  |
+------------------------------------------+
```

---

## 7. Activity Diagrams

### What is an Activity Diagram?

A flowchart that shows the **workflow or logic** of a system or process step by step.

### Core Symbols

| Symbol | Meaning |
|--------|---------|
| Filled circle (start) | Initial node — start point |
| Filled circle in ring (end) | Final node — end point |
| Rounded rectangle | Action / step |
| Diamond | Decision (if/else) or Merge |
| Thick bar | Fork (start parallel) or Join (wait for all parallel) |
| Arrow | Direction of flow |
| Swimlane | Who is responsible for that part |

### Example — User Registration Flow

```
  (start)
     |
     v
[Fill Registration Form]
     |
     v
  <Valid?>
  /      \
 No      Yes
 |        |
 |        v
 |  [Check Email Uniqueness]
 |        |
 |    <Unique?>
 |    /       \
 |   No       Yes
 |   |         |
 |   |         v
 |   |   [Hash Password]
 |   |         |
 |   |         v
 |   |   [Save to Database]
 |   |         |
 |   |         v
 |   |   [Send Welcome Email]
 |   |         |
[Show Error]   |
     \         |
      \        v
       +---->(end)
```

### Swimlane Example — Order Processing

```
|   Customer    |   Order Service   |  Payment Service  |  Warehouse  |
|               |                   |                   |             |
| [Place Order]-+------------------>|                   |             |
|               | [Validate Order]  |                   |             |
|               +------------------>|                   |             |
|               |                   | [Process Payment] |             |
|               |                   |                   |             |
|               |<------------------| [Payment OK]      |             |
|               | [Update Status]   |                   |             |
|               +---------------------------------------->            |
|               |                   |                   | [Pack Order]|
| [Get Receipt]-|<------------------+                   |             |
|               |                   |                   | [Ship Order]|
```

### When to Use Activity Diagrams
- Explaining a complex business process
- Mapping out algorithm logic
- Showing parallel workflows
- Designing workflows before coding

---

## 8. Use Case Diagrams

### What is a Use Case Diagram?

Shows what a system **does** from the perspective of its **users (actors)**.  
Captures **functional requirements** at a high level.

### Core Elements

| Element | Symbol | Meaning |
|---------|--------|---------|
| Actor | Stick figure | External entity (user, system, role) |
| Use Case | Oval/Ellipse | A feature/action the system provides |
| System Boundary | Rectangle | Defines what's inside/outside the system |
| Association | Line | Actor can perform this use case |
| Include | `<<include>>` dashed arrow | Use case ALWAYS includes another |
| Extend | `<<extend>>` dashed arrow | Optional extension of a use case |
| Generalization | Solid arrow with hollow tip | Inheritance between actors/use cases |

### Example — E-Commerce System

```
+-------------------------------------------------------+
|                   E-Commerce System                   |
|                                                       |
|  +----------+     ( Browse Products    )              |
|  |          |---> ( Search Products    )              |
|  | Customer |---> ( Add to Cart        )              |
|  |          |---> ( Checkout           )              |
|  |          |---> ( Track Order        )              |
|  +----------+                                         |
|                                                       |
|  +----------+     ( Add Product        )              |
|  |  Admin   |---> ( Manage Inventory   )              |
|  |          |---> ( View Reports       )              |
|  +----------+                                         |
|                                                       |
|  +----------+     ( Process Payment    )              |
|  | Payment  |-->  (                    )              |
|  | Gateway  |                                         |
|  +----------+                                         |
+-------------------------------------------------------+
```

### Include vs Extend

**`<<include>>`** — The base use case ALWAYS triggers the included one:
```
(Checkout)  --<<include>>-->  (Validate Cart)
```
> Every time you checkout, the cart is always validated.

**`<<extend>>`** — The base use case OPTIONALLY triggers the extending one:
```
(Checkout)  <--<<extend>>--  (Apply Coupon)
```
> While checking out, you MIGHT apply a coupon, but you don't have to.

### Actor Generalization

```
      (Person)
       /    \
(Customer) (Admin)
```
> Both share base use cases from Person.

---

## 9. State Machine Diagrams

### What is a State Machine Diagram?

Shows the **different states** an object can be in and the **transitions** between states based on events.

### Transition Syntax

```
event [guard] / action

Example: paymentReceived [amount > 0] / sendReceipt
```

### Core Elements

| Element | Meaning |
|---------|---------|
| `(start)` filled circle | Starting state |
| `((end))` | Final state |
| Rounded rectangle | A specific state |
| Labeled arrow | Transition triggered by event |
| `[guard]` | Condition that must be true for transition |
| `/action` | What happens during the transition |

### Example — Order State Machine

```
(start)
   |
   v
[PENDING]
   |  paymentReceived
   v
[CONFIRMED] --cancel--> [CANCELLED] --> (end)
   |
   | warehousePacked
   v
[SHIPPED]
   |
   | deliveryConfirmed
   v
[DELIVERED] --> (end)
```

### Example — User Account State Machine

```
(start)
   |
   v
[INACTIVE] --emailVerified--> [ACTIVE]
                                 |
                      3 failed logins
                                 |
                                 v
                             [LOCKED] --adminUnlocks--> [ACTIVE]
                                                             |
                                                      userDeletes
                                                             |
                                                             v
                                                        [DELETED] --> (end)
```

### Example — Traffic Light

```
(start) --> [RED] --timerExpires--> [GREEN] --timerExpires--> [YELLOW] --timerExpires--> [RED]
```

### When to Use State Machine Diagrams
- Modeling objects with complex lifecycles (Orders, Users, Payments)
- Protocol design
- UI state management (loading, error, success)
- Game states

---

## 10. Component and Deployment Diagrams

### 10.1 Component Diagrams

Shows the **high-level architectural components** of a system and how they connect.  
Used primarily in **HLD** to show major services or modules.

**Example — E-Commerce Components:**

```
+-------------------------------------------------------------+
|                      E-Commerce System                      |
|                                                             |
|  [Frontend]  -->  [API Gateway]  -->  [Auth Service]        |
|     (React)                                                 |
|                        |                                    |
|             +----------+----------+                         |
|             |          |          |                         |
|             v          v          v                         |
|       [Product]    [Order]    [Payment]   [Notification]    |
|       [Service]    [Service]  [Service]   [Service]         |
|             |          |          |            |            |
|  +----------+----------+----------+------------+            |
|  |                   Database                  |            |
|  |           (PostgreSQL / MongoDB)            |            |
|  +---------------------------------------------+            |
+-------------------------------------------------------------+
```

### 10.2 Deployment Diagrams

Shows the **physical deployment** of software on hardware/servers.

**Example — 3-Tier Web Application:**

```
+------------------+  HTTP   +-------------------+
|   Client Device  | ------> |   Web Server      |
|   [Browser]      |         |   [Nginx]         |
+------------------+         +--------+----------+
                                       |  REST API
                             +--------v----------+
                             |   App Server      |
                             | [FastAPI/Django]  |
                             +--------+----------+
                                       |  JDBC/SQL
                             +--------v----------+
                             |   Database Server |
                             |   [PostgreSQL]    |
                             +-------------------+
```

---

## 11. UML in Real Projects

### How Teams Actually Use UML

| Reality | Details |
|---------|---------|
| **Informal sketches** | Most teams draw rough class diagrams on whiteboards, not formal UML |
| **Documentation only** | UML mostly documents existing architecture |
| **Design phase** | Used heavily before coding starts, less so during |
| **Tools vary** | draw.io, Miro, paper — rarely formal UML tools |
| **Not 100% formal** | Minor notational errors are acceptable in practice |

### Common UML Tools

| Tool | Type | Use |
|------|------|-----|
| **draw.io** | Free, Web-based | Most popular for quick diagrams |
| **Lucidchart** | Web-based | Enterprise teams |
| **PlantUML** | Code-based (text) | Developers who prefer text -> diagram |
| **Mermaid** | Markdown-based | GitHub README diagrams |
| **StarUML** | Desktop app | Formal UML modeling |
| **Whiteboard** | Physical | 90% of actual interview usage |

### PlantUML Example (Code → Diagram)

```plantuml
@startuml
class User {
  - id: int
  - name: String
  + login(): boolean
  + logout(): void
}

class Order {
  - orderId: int
  - total: double
  + placeOrder(): void
}

class OrderItem {
  - productId: int
  - quantity: int
  - price: double
}

User "1" --> "0..*" Order : places
Order "1" *-- "1..*" OrderItem : contains
@enduml
```

### Mermaid Class Diagram (GitHub README compatible)

```mermaid
classDiagram
    class Animal {
        +String name
        +makeSound() void
        +eat() void
    }
    class Dog {
        +fetch() void
        +makeSound() void
    }
    class Cat {
        +purr() void
        +makeSound() void
    }
    Animal <|-- Dog
    Animal <|-- Cat
```

---

## 12. UML for Interviews — Quick Cheat Sheet

### Drawing a Class Diagram in an Interview

**Step 1: Identify the classes (nouns)**
> "Design a Library System" → Library, Book, Member, Librarian, Loan

**Step 2: Identify attributes for each class**
> Book: id, title, author, ISBN, isAvailable

**Step 3: Identify methods (behaviors)**
> Book: getDetails(), checkAvailability()

**Step 4: Draw relationships**
> Library has Books (Composition), Member borrows Book (Association)

**Step 5: Add multiplicities**
> Library has 0..* Books, Member can have 0..3 active Loans

### Quick Relationship Decision Guide

```
Is it "IS-A"?
  --> Yes --> Inheritance

Is it "IMPLEMENTS a contract"?
  --> Yes --> Realization

Is it "HAS-A"?
  --> Yes:
      Does part EXIST without whole?
        --> No  --> Composition (strong ownership)
        --> Yes --> Aggregation (weak ownership)

Is it just a temporary usage (method param, local var)?
  --> Yes --> Dependency (weakest)
```

### Multiplicity Quick Reference

```
1      -> exactly one            (one manager per department)
0..1   -> zero or one            (optional address)
*      -> zero or more           (tags on a post)
1..*   -> one or more            (order must have at least 1 item)
2..4   -> between 2 and 4        (car has 2 to 4 doors)
```

---

## 13. Full Example — Library Management System

### Requirements
- Library has Books, each Book can have multiple Copies
- Members borrow BookCopies — each borrow is tracked as a Loan
- Librarian manages members and loans
- Fines are calculated for overdue returns

### Class Diagram (Text Representation)

```
Library
  - name : String
  - address : String
  <>*---> Book (Composition, 1..*)

Book
  - isbn : String
  - title : String
  - author : String
  - totalCopies : int
  - availableCopies : int
  + isAvailable() : boolean
  + getDetails() : String
  <>*---> BookCopy (Composition, 1..*)

BookCopy
  - copyId : int
  - isAvailable : boolean
  - condition : String
  -----> Loan (Association)

Member
  - memberId : int
  - name : String
  - email : String
  - activeLoans : int
  + borrowBook() : Loan
  + returnBook(loan : Loan) : void
  + getLoanHistory() : List<Loan>

Loan
  - loanId : int
  - issueDate : Date
  - dueDate : Date
  - returnDate : Date
  - fine : double
  + calculateFine() : double
  + isOverdue() : boolean

Librarian
  - id : int
  - name : String
  + addBook(book : Book) : void
  + registerMember(member : Member) : void
  + issueLoan(member : Member, copy : BookCopy) : Loan
```

### Relationships Summary

| From | To | Relationship | Reason |
|------|----|-------------|--------|
| Library | Book | Composition | Books belong entirely to the Library |
| Book | BookCopy | Composition | Copies don't exist outside a Book |
| Member | Loan | Association | Member places Loans; both survive independently |
| BookCopy | Loan | Association | Each Loan tracks a specific BookCopy |
| Librarian | Library | Association | Librarian manages the Library |

### Sequence Diagram — Borrow a Book

```
  Member      LibrarySystem     BookCopy     Loan        Database
    |               |               |          |              |
    |--borrowBook(bookId, memberId)->|          |              |
    |               |               |          |              |
    |               |--checkAvailable()-->      |              |
    |               |<--true--------|           |              |
    |               |               |           |              |
    |               |------------------createLoan()-->         |
    |               |               |           |--save()----->|
    |               |               |           |<--loanId-----|
    |               |--markUnavailable()-->      |              |
    |               |               |--save()-------------->   |
    |<--loanId------|               |           |              |
```

### State Machine — BookCopy Status

```
(start)
   |
   v
[AVAILABLE] --borrowBook()--> [ON_LOAN] --returnBook()--> [AVAILABLE]
                                  |
                           reportDamage()
                                  |
                                  v
                             [DAMAGED] --repaired()--> [AVAILABLE]
                                  |
                             discard()
                                  |
                                  v
                            [DISCARDED] --> (end)
```

---

## 14. Full Example — Parking Lot System

### Requirements
- Parking Lot has multiple Floors
- Each Floor has multiple Spots (for Bikes, Cars, Trucks)
- Vehicles enter and get a Ticket
- Vehicle parks in an available Spot
- On exit, fee is calculated and payment processed

### Key Classes

```
ParkingLot
  - name : String
  - address : String
  - floors : List<ParkingFloor>
  + getTicket(vehicle : Vehicle) : Ticket
  + processExit(ticket : Ticket) : void
  <>*---> ParkingFloor (Composition)

ParkingFloor
  - floorNumber : int
  - spots : List<ParkingSpot>
  + getAvailableSpot(type : SpotType) : ParkingSpot
  <>*---> ParkingSpot (Composition)

ParkingSpot
  - spotId : String
  - type : SpotType   [BIKE, COMPACT, LARGE]
  - isOccupied : boolean
  + park(vehicle : Vehicle) : void
  + vacate() : void

Vehicle  <<abstract>>
  - licensePlate : String
  - type : VehicleType
  (extended by: Bike, Car, Truck)

Ticket
  - ticketId : String
  - vehicle : Vehicle
  - spot : ParkingSpot
  - entryTime : Date
  - exitTime : Date
  - amount : double
  + generateFee() : double

PaymentService
  + processPayment(ticket : Ticket) : boolean
  + calculateFee(ticket : Ticket) : double
```

### Enums Used

```python
from enum import Enum, auto

class SpotType(Enum):
    BIKE = auto()
    COMPACT = auto()
    LARGE = auto()

class VehicleType(Enum):
    BIKE = auto()
    CAR = auto()
    TRUCK = auto()

class PaymentStatus(Enum):
    PENDING = auto()
    PAID = auto()
    FAILED = auto()
```

### Sequence Diagram — Vehicle Entry

```
  Driver     EntryGate    ParkingLot    ParkingFloor   ParkingSpot
    |              |            |              |              |
    |--arrives---->|            |              |              |
    |              |--getTicket(vehicle)------>|              |
    |              |            |--getAvailableSpot(type)---->|
    |              |            |              |<--spot-------|
    |              |            |<--spot-------|              |
    |              |            |--createTicket()             |
    |              |<--ticket---|              |              |
    |<--ticket-----|            |              |              |
```

---

## 15. Common Mistakes to Avoid

### Mistake 1 — Confusing Aggregation and Composition

```
Ask: "If I delete the WHOLE, does the PART still make sense?"
  --> Yes --> Aggregation   (Player exists after Team is deleted)
  --> No  --> Composition   (Room doesn't exist after House is demolished)
```

### Mistake 2 — Overusing Inheritance

```
WRONG: Student --> Person --> LivingBeing --> Entity --> Object
         (too deep, rigid)

BETTER: Favor composition over deep inheritance chains.
        Use "HAS-A" when in doubt over "IS-A".
```

### Mistake 3 — Adding Too Many Relationships

```
WRONG: Every class connected to every other class

BETTER: Only draw relationships NECESSARY for the design.
        Less is more in UML diagrams.
```

### Mistake 4 — Wrong Arrow Direction

```
WRONG: Student <---------- Course   (Course doesn't hold a ref to Student)

RIGHT: Student ----------> Course   (Student holds a ref to Course)
```

### Mistake 5 — Mixing Class and Object Notation

```
WRONG (in a Class Diagram):
  +------------------+
  | name = "Chirag"  |   <- This is OBJECT notation (actual value)
  +------------------+

RIGHT (in a Class Diagram):
  +------------------+
  | name : String    |   <- This is CLASS notation (type only)
  +------------------+
```

### Mistake 6 — Over-engineering the Diagram

```
Not every getter/setter needs to be shown.
Not every private helper method needs to be shown.
Focus on the IMPORTANT public interface and KEY relationships.
```

---

## 16. Interview Tips

### Typical LLD Interview Structure (45-60 min)

```
 0-5  min  -> Understand requirements, ask clarifying questions
 5-15 min  -> Identify classes, attributes, methods
15-30 min  -> Draw class diagram, explain relationships
30-45 min  -> Code 1-2 key classes in detail
45-60 min  -> Discuss edge cases and extensibility (SOLID)
```

### Questions to Ask Before Designing

```
1. What is the scope? (Don't over-design)
2. Which features are must-have vs nice-to-have?
3. Who are the actors in this system?
4. Are there constraints? (scale, performance)
5. Should I focus more on design or on implementation?
```

### Phrases That Impress Interviewers

| Phrase | Why It Impresses |
|--------|-----------------|
| "I'll use Composition here because the part can't exist without the whole" | Shows you know the WHY |
| "This follows the Open/Closed Principle — we can add new types without changing this class" | Links UML to SOLID |
| "The Observer pattern works here to notify multiple services" | Links UML to Design Patterns |
| "I'll define an interface here so we can swap implementations easily" | Shows extensible thinking |
| "I'm using Aggregation because Employee should still exist if Department is deleted" | Shows lifecycle thinking |

### Top 5 LLD Problems to Practice Drawing UML For

1. **Library Management System** — covered above
2. **Parking Lot** — covered above
3. **Hotel Booking System** — Rooms, Guests, Bookings, Payments
4. **ATM System** — Cards, Accounts, Transactions, Dispensers
5. **Chess Game** — Board, Pieces, Players, Moves, Rules

---

## Summary

| Diagram | Priority | Key Use |
|---------|----------|---------|
| **Class Diagram** | Must Know | OOP structure, relationships |
| **Sequence Diagram** | Must Know | Flow of operations over time |
| **Use Case Diagram** | Good to Know | System scope, actor-feature mapping |
| **State Machine** | Good to Know | Object lifecycle modeling |
| **Activity Diagram** | Good to Know | Workflow / algorithm flowcharts |
| **Component Diagram** | Awareness | High-level service architecture |
| **Deployment Diagram** | Awareness | Physical infrastructure view |
| **Object Diagram** | Optional | Debug / scenario explanation |

---

> **Next Up:** `04_Concurrency_LLD.md` — Threads, Locks, Deadlocks, and Concurrent Design Patterns
