# SLD/LLD Interview Questions & Practice

This document tracks our interview practice questions, key architectural insights, and your solutions. Use it to quickly revise core concepts.

---

## 📌 Q1: The Extensible Notification System (SOLID: SRP & OCP)

### ❓ The Question
Design a notification system that initially sends only **Emails** when a user registers, but must easily support **SMS** and **Push Notifications** in the future. How do you design the classes/interfaces to follow the **Single Responsibility Principle (SRP)** and the **Open/Closed Principle (OCP)**?

### 💡 Core Discussion & Solution
* **Initial approach:** Create a coordinator class (`UserAlert`) and concrete sender classes (like `EmailNotification`).
* **The challenge:** If the coordinator class directly instantiates or checks the notification type (using `if/else` statements for toggled preferences), it violates the Open/Closed Principle. Adding a new channel in the future would require modifying the coordinator class.
* **The SOLID solution:**
  1. Define a common interface/contract: `NotificationChannel` with a `.send()` method.
  2. Implement concrete classes (e.g., `EmailChannel`, `SMSChannel`, `PushChannel`) that implement the interface.
  3. Inject a **list** of active channels (`List[NotificationChannel]`) into the coordinator class (`UserAlert`).
  4. The coordinator simply iterates through the list and calls `.send()`, keeping it completely free of `if/else` statements and independent of concrete implementations.

#### Code Snippet (Python)
```python
from abc import ABC, abstractmethod
from typing import List

# 1. Interface
class NotificationChannel(ABC):
    @abstractmethod
    def send(self, recipient: str, message: str) -> None:
        pass

# 2. Concrete Channels (SRP)
class EmailChannel(NotificationChannel):
    def send(self, recipient: str, message: str):
        # Email sending logic
        pass

class SMSChannel(NotificationChannel):
    def send(self, recipient: str, message: str):
        # SMS sending logic
        pass

# 3. Coordinator (OCP & DIP Compliant)
class UserAlert:
    def __init__(self, active_channels: List[NotificationChannel]):
        self.active_channels = active_channels

    def trigger_alert(self, recipient: str, message: str):
        for channel in self.active_channels:
            channel.send(recipient, message)
```

---

## 📌 Q2: The Thread-Safe Connection Pool (Concurrency: Semaphores & Locks)

### ❓ The Question
Design a database connection pool that is shared among multiple concurrent threads. 
1. What concurrency issues occur if multiple threads acquire/release connections simultaneously?
2. How do you limit the pool to a maximum of 10 connections using synchronization primitives?

### 💡 Core Discussion & Solution
* **The Concurrency Issues:**
  1. **Race Condition on the Queue/List:** If two threads pop a connection from the pool's internal list at the exact same millisecond, they might get the *same* connection, leading to query corruption.
  2. **Over-allocation / Resource Leak:** Without synchronization, if 15 threads check if the pool has space at the same time, all 15 might see "yes" and open new connections, violating the 10-connection limit.
* **The Concurrency Solution:**
  1. **Semaphore:** A Semaphore is initialized with a limit of 10. When a thread wants a connection, it calls `semaphore.acquire()`. If 10 connections are active, the 11th thread blocks until one is released.
  2. **Mutex (Lock):** A Lock protects the internal list/queue holding the connection objects. This ensures only one thread can modify the list structure (pop/append) at a time.

#### Code Snippet (Python)
```python
import threading
import time

class ConnectionPool:
    def __init__(self, max_connections: int = 10):
        self.max_connections = max_connections
        # Mock database connections
        self.connections = [f"DB_Conn_{i}" for i in range(max_connections)]
        
        # 1. Semaphore to limit the number of active connections
        self.semaphore = threading.Semaphore(max_connections)
        # 2. Lock to protect connection list modification (pop/append)
        self.list_lock = threading.Lock()

    def acquire_connection(self) -> str:
        # Blocks if all 10 connections are in use
        self.semaphore.acquire()
        
        # Safely remove a connection from the list
        with self.list_lock:
            connection = self.connections.pop(0)
            return connection

    def release_connection(self, connection: str):
        # Safely return the connection to the list
        with self.list_lock:
            self.connections.append(connection)
            
        # Increment semaphore count, waking up a waiting thread
        self.semaphore.release()
```

---

## 📌 Q3: The Rectangle vs. Square Problem (SOLID: Liskov Substitution Principle - LSP)

### ❓ The Question
Suppose you have a base class `Rectangle` with independent `width` and `height` properties. You create a subclass `Square` that overrides the setters to keep width and height equal. 
1. Why does this violate the **Liskov Substitution Principle (LSP)**?
2. What bug does it introduce?
3. How do you fix the design?

### 💡 Core Discussion & Solution
* **The Violation:** LSP states that a subclass must be substitutable for its parent class without breaking client code behavior. A client function interacting with a `Rectangle` expects that changing its height will *not* change its width (independent dimensions). A `Square` breaks this assumption/invariant, leading to unexpected behavior.
* **The Bug:** If a function resizes a shape expecting rectangle behavior:
  ```python
  def make_wider(rect: Rectangle):
      rect.set_width(10)
      rect.set_height(5)
      assert rect.get_area() == 50  # Fails if rect is a Square! Area is 25 (5*5)
  ```
* **The Solution:** Break the inheritance. Do not inherit just because of a real-world "is-a" relationship. If both shapes must share a type, use a generic abstraction like `Shape` that only defines common, read-only behaviors (e.g., `get_area()`), leaving setters/mutations out of the parent abstraction.

#### Code Snippet (Python)
```python
from abc import ABC, abstractmethod

# Common read-only abstraction
class Shape(ABC):
    @abstractmethod
    def get_area(self) -> float:
        pass

class Rectangle(Shape):
    def __init__(self, width: float, height: float):
        self.width = width
        self.height = height

    def get_area(self) -> float:
        return self.width * self.height

class Square(Shape):
    def __init__(self, side: float):
        self.side = side

    def get_area(self) -> float:
        return self.side * self.side
```

---

## 📌 Q4: The Thread-Safe Singleton (Concurrency: Locks & Double-Checked Locking)

### ❓ The Question
1. Why is a standard Singleton implementation not thread-safe in a multi-threaded application?
2. What performance bottleneck is introduced if you lock the entire initialization method?
3. How does **Double-Checked Locking (DCL)** solve both the safety and performance problems?

### 💡 Core Discussion & Solution
* **The Problem (Race Condition):** In a multi-threaded server (e.g., handling concurrent web requests), two threads running on different CPU cores could simultaneously call `get_instance()` when the instance is `None`. They would both see `None` and instantiate separate objects, violating the Singleton constraint.
* **The Bottleneck (Naive Locking):** Locking the entire `get_instance()` method ensures only one thread runs it at a time. However, acquiring and releasing locks is slow. Once the instance is created (which happens only once at startup), locking is completely unnecessary but still forced on every subsequent call, creating a bottleneck.
* **The Solution (Double-Checked Locking):**
  1. **First Check (No lock):** Check if the instance is initialized. If yes, return it immediately without locking (highly optimized).
  2. **Locking block:** Only acquire the lock if the instance is `None`.
  3. **Second Check (Inside lock):** Check again if the instance is `None`. This prevents a thread that was waiting on the lock from instantiating a second object after the lock-holding thread just created it.

#### Code Snippet (Python)
```python
import threading

class ThreadSafeSingleton:
    _instance = None
    _lock = threading.Lock()

    @classmethod
    def get_instance(cls):
        # 1. First Check (No lock for performance)
        if cls._instance is None:
            # 2. Lock only during the initialization phase
            with cls._lock:
                # 3. Second Check (Inside lock for thread safety)
                if cls._instance is None:
                    cls._instance = ThreadSafeSingleton()
        return cls._instance
```

---

## 📌 Q5: The GIL and CPU-bound vs. I/O-bound Concurrency

### ❓ The Question
1. What is the **Global Interpreter Lock (GIL)** in Python, and how does it affect multi-threaded execution?
2. Will multi-threading speed up an **I/O-bound task** (like fetching 10 public APIs)? Will it speed up a **CPU-bound task** (like heavy matrix math)?
3. How do you achieve true parallelism for CPU-bound tasks in Python?

### 💡 Core Discussion & Solution
* **The GIL:** The GIL is a mutex (lock) in CPython that ensures only one native OS thread executes Python bytecode at any given time. This prevents multiple threads from running Python code in parallel on different CPU cores.
* **I/O-bound Tasks (API/Network/Disk):** **Yes, multi-threading speeds them up.** When a Python thread performs an I/O operation (like calling a web API), the interpreter automatically **releases the GIL** while waiting for the response. This allows other threads to run concurrently.
* **CPU-bound Tasks (Heavy math/calculations):** **No, multi-threading does not speed them up.** Because the CPU is constantly executing calculations, the thread never releases the GIL. You only get single-threaded performance (or worse, due to context-switching overhead).
* **Achieving Parallelism for CPU-bound tasks:** Use Python's `multiprocessing` library instead of `threading`. Spawning separate **processes** means each process gets its own Python interpreter and its own independent GIL, allowing the OS to run them in parallel on multiple physical CPU cores.

---

## 📌 Q6: The Producer-Consumer Pattern (Concurrency: Busy Waiting vs. Condition Variables)

### ❓ The Question
1. If background worker threads (Consumers) check an empty shared task queue using a `while True:` loop, what performance problem does this cause?
2. How do **Condition Variables** (and Python's built-in `queue.Queue`) solve this problem?

### 💡 Core Discussion & Solution
* **The Problem (Busy Waiting / Spinning):** A worker loop like `while queue.is_empty(): pass` consumes **100% of a CPU core** just checking a boolean variable over and over. If you have 3 workers doing this, your server CPU usage will spike to 100% even when the system is completely idle, burning power and slowing down other processes.
* **The Solution (Condition Variables):** 
  * A **Condition Variable** allows threads to wait (sleep) until another thread notifies them of a state change.
  * **Worker Behavior:** If the queue is empty, the worker calls `condition.wait()`. The OS puts the worker thread to sleep, using **0% CPU**.
  * **Producer Behavior:** When a producer adds a task, it calls `condition.notify()`. The OS wakes up one of the sleeping workers to process the task.
* **Python's `queue.Queue`:** This built-in class handles all this synchronization automatically:
  * `queue.get()` is a blocking call: it automatically puts the thread to sleep if the queue is empty.
  * `queue.put()` automatically wakes up a sleeping thread when a new task is added.

#### Code Snippet (Python using `queue.Queue`)
```python
import threading
import queue
import time

# Create a thread-safe FIFO Queue
task_queue = queue.Queue()

def worker(worker_id: int):
    while True:
        # Blocks automatically (0% CPU) until a task is available
        task = task_queue.get()
        
        # Shutdown signal
        if task is None:
            task_queue.task_done()
            break
            
        print(f"Worker {worker_id} processing task: {task}")
        time.sleep(1) # Simulate work
        task_queue.task_done()

# Start worker threads
workers = []
for i in range(3):
    t = threading.Thread(target=worker, args=(i,))
    t.start()
    workers.append(t)

# Producers add tasks
for task in ["Task_A", "Task_B", "Task_C", "Task_D"]:
    task_queue.put(task)

# Wait for tasks to finish
task_queue.join()

# Stop workers
for _ in range(3):
    task_queue.put(None)
```

---

## 📌 Q7: The Deadlock Problem (Concurrency: Coffman Conditions & Prevention)

### ❓ The Question
1. What is a **Deadlock**?
2. What are the **4 Coffman Conditions** required for a deadlock to occur?
3. How can we **prevent** deadlocks in backend applications?

### 💡 Core Discussion & Solution
* **What is a Deadlock:** A deadlock occurs when two or more threads are blocked forever, each waiting for a lock held by the other. Neither can proceed, and the application hangs or times out.
* **The 4 Coffman Conditions (All 4 must happen for a deadlock to exist):**
  1. **Mutual Exclusion:** Only one thread can hold a resource/lock at any time.
  2. **Hold and Wait:** A thread already holding a lock can request/wait for another lock.
  3. **No Preemption:** A lock cannot be forcibly taken away from a thread.
  4. **Circular Wait:** Thread A holds Lock 1 and waits for Lock 2; Thread B holds Lock 2 and waits for Lock 1.
* **Deadlock Prevention Strategies:**
  1. **Lock Ordering (Breaks Circular Wait - Recommended):** Always acquire locks in a strict, predictable order. For example, if transferring money between Account X and Account Y, always lock the account with the smaller ID first (e.g., `min(id_x, id_y)` then `max(id_x, id_y)`). No circular wait can ever form!
  2. **Lock Timeout (Breaks Hold and Wait):** Instead of waiting forever, acquire locks with a timeout (e.g., `lock.acquire(timeout=5.0)`). If the timeout expires, the thread releases its already-held locks, sleeps, and tries again.
  3. **Avoid Nested Locks:** Keep critical sections extremely small and avoid acquiring a lock while already holding another lock.

#### Code Snippet: Lock Ordering Example (Python)
```python
import threading

class BankAccount:
    def __init__(self, account_id: int, balance: int):
        self.account_id = account_id
        self.balance = balance
        self.lock = threading.Lock()

def safe_transfer(from_acc: BankAccount, to_acc: BankAccount, amount: int):
    # Determine lock order based on ID (smallest first)
    first_lock = from_acc if from_acc.account_id < to_acc.account_id else to_acc
    second_lock = to_acc if from_acc.account_id < to_acc.account_id else from_acc

    # Acquire locks in strict sequence
    with first_lock.lock:
        with second_lock.lock:
            if from_acc.balance >= amount:
                from_acc.balance -= amount
                to_acc.balance += amount
                print(f"Transferred {amount} from {from_acc.account_id} to {to_acc.account_id}")
```

---

## 📌 Q8: The Thread-Safe LRU Cache (Concurrency: Fine-Grained vs. Coarse-Grained Locking)

### ❓ The Question
Design an in-memory **LRU Cache** (Hash Map + Doubly Linked List) shared by multiple concurrent threads.
1. What race conditions occur if multiple threads read/write to the cache simultaneously?
2. If we put a single global Lock around `get()` and `put()`, what is the bottleneck?
3. How can we optimize this? Does a standard Read-Write Lock (Shared Lock) work for an LRU cache?

### 💡 Core Discussion & Solution
* **The HLD vs. LLD Connection:** At the high-level system tier, we use **Read Replicas** (replicating databases to handle read-heavy traffic). However, at the low-level code tier (in-memory caching), we must use locking or data structure partitioning to achieve thread safety.
* **The Concurrency Issues (Race Conditions):**
  * **Hash Map corruption:** If two threads write to the hash map at the same time, we get key collision or bucket corruption.
  * **Linked List pointer corruption:** In an LRU Cache, calling `get(key)` **mutates the state** because it must move the accessed node to the head of the Doubly Linked List. If two threads call `get()` at the same time, they will concurrently rewrite `node.next` and `node.prev` pointers, resulting in invalid memory addresses, lost nodes, or infinite loops.
* **The Bottleneck (Coarse Locking):** Locking the entire `get()` and `put()` methods ensures safety, but it means only one thread can access the cache at a time. This defeats the purpose of an in-memory cache under highly concurrent loads.
* **Can we use a Read-Write Lock (Shared Lock) for LRU?**
  * **No, not directly.** In a standard RWLock, multiple threads can read concurrently. But since `get()` modifies the linked list pointers to update recency, **even reads are write-mutations!** If we use a Read Lock on `get()`, concurrent threads will corrupt the list pointers.
* **The Real Solutions:**
  1. **Segmented/Striped Lock (Fine-Grained):** Split the cache into, say, 16 independent segments (stripes), each with its own lock. A key is hashed to a specific segment. Thread A accessing key "user_1" only locks Segment 1; Thread B accessing key "user_2" locks Segment 2. They can run completely in parallel! (This is how Java's `ConcurrentHashMap` works).
  2. **Asynchronous List Updates:** When a thread calls `get()`, it reads the value and appends a "read event" to a high-speed lock-free ring buffer. A single background thread reads this buffer and updates the Doubly Linked List recency asynchronously. This keeps `get()` operations 100% read-only and lock-free for the worker threads.

#### Conceptual Layout of a Segmented Cache
```
                     Incoming Request
                            │
                    Hash(Key) % 16
                            │
         ┌──────────────────┼──────────────────┐
         ▼ (Segment 0)      ▼ (Segment 1)      ▼ (Segment 15)
     [ Lock 0 ]         [ Lock 1 ]         [ Lock 15 ]
     ┌────────┐         ┌────────┐         ┌────────┐
     │ Hash   │         │ Hash   │         │ Hash   │
     │ Map    │         │ Map    │         │ Map    │
     ├────────┤         ├────────┤         ├────────┤
     │ Doubly │         │ Doubly │         │ Doubly │
     │ List   │         │ List   │         │ List   │
```

---

## 📌 Q9: The Print-Scan-Fax Machine (SOLID: Interface Segregation Principle - ISP)

### ❓ The Question
Suppose you have a single main interface `MultiFunctionDevice` that defines `print_doc()`, `scan_doc()`, and `fax_doc()`. You need to create a class `CheapPrinter` that only prints.
1. Why does this violate **Interface Segregation Principle (ISP)**?
2. Why is throwing `NotImplementedError` inside `scan_doc()` and `fax_doc()` bad design? Which other SOLID principle does this violate?
3. How do you redesign this to satisfy ISP?

### 💡 Core Discussion & Solution
* **The Violation:** ISP states that client classes should not be forced to depend on methods/interfaces they do not use. Forcing `CheapPrinter` to implement scanning and faxing operations makes it bloated and brittle.
* **The Dual Violation (ISP + LSP):** 
  * Raising `NotImplementedError` is bad because it creates runtime crashes (bugs).
  * **Liskov Substitution Principle (LSP) Violation:** If a client function expects a `MultiFunctionDevice` and calls `.scan_doc()` assuming all subclasses support it, substituting a `CheapPrinter` will crash the application. Thus, `CheapPrinter` is not safely substitutable for its parent.
* **The Solution (Lean Interfaces):** Split the single heavy interface into multiple, focused interfaces: `Printer`, `Scanner`, and `Fax`. Classes should only implement the interfaces they actually need.

#### Code Snippet (Python)
```python
from abc import ABC, abstractmethod

# 1. Lean, single-purpose interfaces
class Printer(ABC):
    @abstractmethod
    def print_doc(self, doc) -> None:
        pass

class Scanner(ABC):
    @abstractmethod
    def scan_doc(self, doc) -> None:
        pass

class Fax(ABC):
    @abstractmethod
    def fax_doc(self, doc) -> None:
        pass

# 2. Implementations
class CheapPrinter(Printer):
    def print_doc(self, doc):
        print(f"Printing: {doc}")

# A multi-function printer implements multiple interfaces
class ModernPrinter(Printer, Scanner, Fax):
    def print_doc(self, doc):
        print(f"Printing: {doc}")

    def scan_doc(self, doc):
        print(f"Scanning: {doc}")

    def fax_doc(self, doc):
        print(f"Faxing: {doc}")
```

---

## 📌 Q10: The Payment Processor (SOLID: Dependency Inversion Principle - DIP)

### ❓ The Question
Suppose you have a `CheckoutService` that instantiates a concrete `StripeAPIClient` inside its constructor.
1. Why does this violate the **Dependency Inversion Principle (DIP)**?
2. Why is this hardcoded setup a nightmare for writing offline unit tests?
3. How do you redesign this to be DIP-compliant?

### 💡 Core Discussion & Solution
* **The Violation:** DIP states that high-level modules (`CheckoutService`) should not depend on low-level modules (`StripeAPIClient`). Both should depend on **abstractions** (interfaces). Hardcoding the Stripe client creates tight coupling. If you swap Stripe for PayPal or Razorpay, you must rewrite the internal code of `CheckoutService`, violating OCP and risking system-wide bugs.
* **The Testing Nightmare (Mocks):** 
  * In a unit test, you want to test the checkout logic (calculations, database logs) without calling the real Stripe API over the internet.
  * Because `StripeAPIClient` is created *inside* `CheckoutService.__init__()`, you cannot easily intercept it. Running tests will attempt real network requests to Stripe, requiring API keys and internet, which makes tests slow, flaky, and hard to run offline.
* **The Solution (Dependency Injection):**
  1. Define a `PaymentGateway` interface.
  2. Implement concrete gateways (`StripeGateway`, `PayPalGateway`, `MockGateway`).
  3. Inject the interface into the `CheckoutService` constructor. During testing, you inject the `MockGateway`, which simulates success/failure instantly without hitting the internet.

#### Code Snippet (Python)
```python
from abc import ABC, abstractmethod

# 1. Abstraction (Interface)
class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, amount: float) -> bool:
        pass

# 2. Low-level Concrete Implementations
class StripeGateway(PaymentGateway):
    def charge(self, amount: float) -> bool:
        # Calls actual Stripe REST APIs
        print(f"Charging ${amount} via Stripe API")
        return True

class MockGateway(PaymentGateway):
    def charge(self, amount: float) -> bool:
        # Offline test double - returns True instantly without network
        return True

# 3. High-level Module (DIP Compliant)
class CheckoutService:
    def __init__(self, gateway: PaymentGateway):
        # High-level module depends ONLY on the abstraction (interface)
        self.gateway = gateway

    def complete_purchase(self, amount: float):
        success = self.gateway.charge(amount)
        if success:
            print("Purchase completed successfully!")
```

---

## 📌 Q11: Preventing Double Booking (Concurrency: Optimistic vs. Pessimistic Locking)

### ❓ The Question
Multiple users try to book the exact same seat at the exact same millisecond.
1. What concurrency issue occurs here?
2. What is **Pessimistic Locking**, and how does it prevent the issue?
3. What is **Optimistic Locking** (using versions/timestamps), and when is it preferred?

### 💡 Core Discussion & Solution
* **The Concurrency Issue:** A **Race Condition** (specifically, a *Lost Update* or *Double Booking*). Two threads read the seat status as "Available" at the same time. Both write "Booked" for different users. The last writer wins, leaving one user's booking silently overwritten or the seat booked twice.
* **Pessimistic Locking:**
  * **How it works:** We assume conflicts *will* happen. When Thread A reads the row, it locks it immediately (e.g., in SQL: `SELECT * FROM seats WHERE id = 42 FOR UPDATE`).
  * If Thread B tries to read or write to this row, the database **blocks** it. Thread B must wait until Thread A finishes/commits its transaction.
  * **Performance Impact:** Extremely safe, but heavy. It blocks other requests, leading to slow performance under high traffic (low concurrency).
* **Optimistic Locking:**
  * **How it works:** We assume conflicts are rare. We do not lock the database row during reads. Multiple users can view the seat.
  * We add a `version` column to the table. When updating, we check if the version is still the same:
    `UPDATE seats SET status = 'Booked', version = version + 1 WHERE id = 42 AND version = 1`
  * The first thread to update succeeds and increments the version to `2`.
  * The second thread tries to run the query, but since `version` is now `2`, the `WHERE version = 1` condition fails. The update affects `0` rows. The application catches this, rolls back, and tells the user: "Sorry, this seat has already been taken."
  * **When to prefer:** Preferred for read-heavy systems with low write conflicts (low contention). It scales much better because it avoids holding database locks.

#### SQL Update Logic (Optimistic Locking)
```sql
-- Thread A (succeeds):
UPDATE seats SET status = 'Booked', version = version + 1 WHERE id = 42 AND version = 1; -- Affected rows: 1

-- Thread B (fails):
UPDATE seats SET status = 'Booked', version = version + 1 WHERE id = 42 AND version = 1; -- Affected rows: 0
```

---

## 📌 Q12: Thread Pool Tuning (Concurrency: System Resource Limits)

### ❓ The Question
1. What is a **Thread Pool**, and why do we use it?
2. What is the optimal thread count for **CPU-bound tasks**?
3. What is the optimal thread count for **I/O-bound tasks**?

### 💡 Core Discussion & Solution
* **What is a Thread Pool:** A thread pool is a managed collection of pre-allocated, reusable worker threads. Instead of creating and destroying a thread for every single task (which has high overhead and can consume all server RAM), tasks are submitted to a queue, and the pool's threads grab and execute them.
* **Optimal Thread Count for CPU-bound Tasks (Math, Transcoding):**
  * **Rule:** **Equal to the number of CPU cores** (or `N_cores + 1`).
  * **Why:** A physical CPU core can only execute one thread at a time. If you have 8 cores and spawn 100 CPU-bound threads, the OS scheduler will constantly swap threads in and out (context-switching). This wastes CPU cycles on overhead rather than actual work, making the program slower.
* **Optimal Thread Count for I/O-bound Tasks (API Calls, DB Queries):**
  * **Rule:** **Much higher than the number of CPU cores** (typically 50, 100, or more, depending on wait time).
  * **Why:** I/O threads spend 99% of their time sleeping (waiting for the database or network to respond). While a thread is sleeping, it consumes 0% CPU. Therefore, we can spawn many threads so that while 99 threads are waiting on network responses, the CPU can run the active threads.
  * **Formula:** `N_threads = N_cores * (1 + Wait_Time / CPU_Time)`

#### Task Thread Mapping Comparison
```
CPU-BOUND (Max throughput = Cores)
[Task 1] ──> [ Thread 1 ] ──> [ Core 1 ] (100% active)
[Task 2] ──> [ Thread 2 ] ──> [ Core 2 ] (100% active)

I/O-BOUND (High count because threads are mostly sleeping)
[Task 1] ──> [ Thread 1 ] ──> (Waiting on DB - Sleeping 0% CPU)
[Task 2] ──> [ Thread 2 ] ──> (Waiting on API - Sleeping 0% CPU)
[Task 3] ──> [ Thread 3 ] ──> [ Core 1 ] (Processing response - Active)
```

---

## 📌 Q13: The Recursive Locking Trap (Concurrency: Lock vs. RLock)

### ❓ The Question
1. If a thread calls `add_ten()` in the recursive code above, why does it get stuck?
2. What is a **Reentrant Lock (RLock)**, and how does it prevent this?

### 💡 Core Discussion & Solution
* **The Problem (Self-Deadlock):**
  * When a thread calls `add_ten()`, it acquires `self.lock`.
  * While still inside `add_ten()`, it calls `self.increment()`.
  * `increment()` immediately tries to acquire `self.lock` again.
  * Because `self.lock` is a standard `Lock`, it blocks the thread, waiting for the lock to be released.
  * But the lock can only be released when `add_ten()` exits, which cannot happen because the thread is blocked inside `increment()`. The thread has deadlocked itself!
* **The Solution (Reentrant Lock / RLock):**
  * A **Reentrant Lock (RLock)** is a "re-enterable" lock. It remembers **which thread** currently owns the lock and keeps an **acquisition count**.
  * When a thread holding an `RLock` attempts to acquire it again, the lock checks who the owner is. Since the owner is the same thread, the lock does *not* block. Instead, it increments the acquisition count (e.g., from 1 to 2) and allows the thread to continue.
  * Every time the thread releases the lock, the count is decremented. The lock is only fully released for *other* threads when the count returns to `0`.

#### Code Snippet (Python using `threading.RLock`)
```python
import threading

class ThreadSafeCounter:
    def __init__(self):
        self.count = 0
        # RLock allows the holding thread to re-acquire the lock without deadlocking
        self.lock = threading.RLock() 

    def increment(self):
        with self.lock: # Acquires lock (increases count to 2 if called inside add_ten)
            self.count += 1
        # Exits context (decrements count back to 1)

    def add_ten(self):
        with self.lock: # Acquires lock (increases count to 1)
            for _ in range(10):
                self.increment() 
        # Exits context (decrements count to 0 - fully released)
```

---

## 📌 Q14: The Thread-Safe Rate Limiter (LLD: Token Bucket & Lazy Refill Optimization)

### ❓ The Question
Design an in-memory API Rate Limiter using the **Token Bucket** algorithm (max 10 tokens, refill rate of 2 tokens/sec, 1 token per request).
1. What race condition occurs if 5 concurrent threads try to verify token availability and decrement the count at the same millisecond?
2. How do you implement the "token refill" logic efficiently without running a background thread for each user (which would waste CPU)?

### 💡 Core Discussion & Solution
* **The Race Condition:** A **Check-then-Act** race condition. If only 1 token remains in the bucket, and 5 threads hit the server at the exact same millisecond:
  * All 5 threads read the token count and see `1` (which is > 0).
  * All 5 threads allow the request through and decrement the count.
  * The rate limit is breached (5 requests get allowed instead of 1), and the token count drops to `-4`.
* **The Refill Bottleneck:** Running a background timer/thread for every active user to add tokens every second is a **resource leak**. If you have 1 million active users, you would have 1 million background timers sleeping and waking up, crash-loading the CPU.
* **The Lazy Refill Optimization (On-Demand):**
  * Instead of refilling in the background, we refill **only when a user request actually arrives**.
  * We record `tokens` and `last_updated_time`.
  * When a request arrives at `current_time`:
    1. Calculate elapsed time: `elapsed = current_time - last_updated_time`.
    2. Calculate newly generated tokens: `new_tokens = elapsed * refill_rate`.
    3. Update the bucket: `tokens = min(max_tokens, tokens + new_tokens)`.
    4. Set `last_updated_time = current_time`.
  * This uses **zero background threads**.
  * We protect this entire calculation and decrement block using a `Lock` (per user) to make it thread-safe.

#### Code Snippet (Python)
```python
import time
import threading

class TokenBucketRateLimiter:
    def __init__(self, max_tokens: int = 10, refill_rate: float = 2.0):
        self.max_tokens = max_tokens
        self.refill_rate = refill_rate # tokens per second
        
        # User state storage
        self.tokens = float(max_tokens)
        self.last_updated = time.time()
        
        # Lock to prevent race condition during check-and-decrement
        self.lock = threading.Lock()

    def allow_request(self) -> bool:
        with self.lock:
            current_time = time.time()
            # 1. Lazy Refill: calculate tokens earned since last request
            elapsed = current_time - self.last_updated
            new_tokens = elapsed * self.refill_rate
            
            # Update token count (cap at max_tokens)
            self.tokens = min(self.max_tokens, self.tokens + new_tokens)
            self.last_updated = current_time
            
            # 2. Check and Act (atomic due to lock)
            if self.tokens >= 1.0:
                self.tokens -= 1.0
                return True # Allow request
                
            return False # Reject (HTTP 429 Too Many Requests)
```

---

## 📌 Q15: Database Concurrency Anomalies & Isolation Levels (Transactions)

### ❓ The Question
When multiple transactions execute concurrently on a database, what are the following anomalies, and how does the **Serializable** isolation level protect against them?
1. **Dirty Read**
2. **Non-Repeatable Read**
3. **Phantom Read**
4. What is the highest isolation level (**Serializable**), and what is its performance cost?

### 💡 Core Discussion & Solution
* **Dirty Read (Reading Uncommitted Data):**
  * **What it is:** Transaction A updates a row (e.g., balance changes from $100 to $500) but has **not committed** yet. Transaction B reads the balance and sees $500. Transaction A then encounters an error and rolls back (canceling the change). Transaction B just processed decisions based on a "dirty" value ($500) that never actually existed.
* **Non-Repeatable Read (Reading Modified Data):**
  * **What it is:** Transaction A reads a row and sees a balance of $100. Transaction B updates that same row to $500 and **commits**. Transaction A reads the row again inside the same transaction and now sees $500. Reading the exact same record twice within a single transaction yields different values.
* **Phantom Read (Reading Added/Deleted Rows):**
  * **What it is:** Transaction A queries a count: `SELECT COUNT(*) FROM users WHERE status = 'active'` and gets 10. Transaction B inserts a new active user and **commits**. Transaction A runs the count query again and gets 11. A new row appeared out of nowhere like a "phantom". (Unlike non-repeatable read which modifies an existing row, phantom reads involve rows appearing or disappearing).
* **Serializable Isolation Level:**
  * **What it does:** It is the highest ANSI SQL isolation level. It forces transactions to execute in a way that yields the exact same results as if they ran one after another in a strict queue (serially). It completely eliminates all three anomalies.
  * **Performance Cost:** Massive. Because it enforces serialization, the database acquires heavy range locks and table locks. Concurrent throughput drops to near-zero, and transactions will fail or timeout due to deadlock/lock conflicts under heavy load.

#### Summary of Isolation Levels vs. Anomalies
| Isolation Level | Dirty Read | Non-Repeatable Read | Phantom Read | Performance |
| :--- | :--- | :--- | :--- | :--- |
| **Read Uncommitted** | Allowed | Allowed | Allowed | Fast |
| **Read Committed** | Prevented | Allowed | Allowed | Medium-Fast |
| **Repeatable Read** | Prevented | Prevented | Allowed (PG prevents) | Medium |
| **Serializable** | Prevented | Prevented | Prevented | Slow (Heavy locking)|












