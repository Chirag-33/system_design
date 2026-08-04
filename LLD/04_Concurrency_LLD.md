# ⚡ Concurrency in Low-Level Design (Python Guide)

> **Concurrency** = Managing multiple tasks making progress at the same time.  
> **Parallelism** = Executing multiple tasks simultaneously on multiple CPU cores.

---

## 📑 Table of Contents

1. [Process vs Thread vs Coroutine (Async/Await)](#1-process-vs-thread-vs-coroutine-asyncawait)
2. [The Python GIL (Global Interpreter Lock)](#2-the-python-gil-global-interpreter-lock)
3. [Core Concurrency Problems](#3-core-concurrency-problems)
   - [Race Conditions](#31-race-conditions)
   - [Deadlocks](#32-deadlocks)
   - [Starvation & Livelock](#33-starvation--livelock)
4. [Python Synchronization Primitives](#4-python-synchronization-primitives)
   - [Lock (Mutex)](#41-lock-mutex)
   - [RLock (Reentrant Lock)](#42-rlock-reentrant-lock)
   - [Semaphore](#43-semaphore)
   - [Condition (Producer-Consumer)](#44-condition-producer-consumer)
   - [Event](#45-event)
5. [Thread-Safe Data Structures](#5-thread-safe-data-structures)
   - [`queue.Queue`](#51-queuequeue)
6. [Executors & Thread Pools](#6-executors--thread-pools)
   - [`ThreadPoolExecutor`](#61-threadpoolexecutor)
   - [`ProcessPoolExecutor`](#62-processpoolexecutor)
7. [Practical Concurrent LLD Designs](#7-practical-concurrent-lld-designs)
   - [Design 1: Thread-Safe Singleton](#design-1-thread-safe-singleton)
   - [Design 2: Thread-Safe Bank Account (Race Condition Fix)](#design-2-thread-safe-bank-account-race-condition-fix)
   - [Design 3: Bounded Connection Pool](#design-3-bounded-connection-pool)
   - [Design 4: Producer-Consumer Task Queue](#design-4-producer-consumer-task-queue)
8. [Deadlock Prevention Strategies](#8-deadlock-prevention-strategies)
9. [Concurrency Interview Cheat Sheet](#9-concurrency-interview-cheat-sheet)

---

## 1. Process vs Thread vs Coroutine (Async/Await)

| Feature | Process | Thread | Coroutine (Asyncio) |
| :--- | :--- | :--- | :--- |
| **Memory** | Isolated memory space | Shared memory within process | Shared memory within single thread |
| **Overhead** | High (Heavyweight) | Medium (Lightweight) | Low (Extremely lightweight) |
| **Creation Time** | Slow | Fast | Blazing Fast |
| **Context Switch** | OS Handles (Expensive) | OS Handles (Medium cost) | User-space / Event loop (Cheap) |
| **Best For** | CPU-bound tasks (Data processing, Math) | I/O-bound tasks (Disk, Network) | High-concurrency I/O (Web scrapers, APIs) |
| **Python Module** | `multiprocessing` | `threading` | `asyncio` |

---

## 2. The Python GIL (Global Interpreter Lock)

### What is the GIL?
The **GIL** is a mutex (lock) that prevents multiple native threads from executing Python bytecode simultaneously in CPython.

```
       Thread 1 [Acquires GIL] ───> Executes Python Code ───> [Releases GIL]
                                                                     │
       Thread 2 ───────────────> Waiting for GIL... ─────────────────┴───> [Acquires GIL]
```

### Key Takeaway for Interviews:
- **I/O-Bound Tasks** (DB queries, API calls, File reading): Python threads **RELEASE the GIL** while waiting for I/O. Therefore, `threading` works great for I/O!
- **CPU-Bound Tasks** (Image processing, heavy math, machine learning): Multi-threading in Python won't speed things up due to the GIL. Use `multiprocessing` instead.

---

## 3. Core Concurrency Problems

### 3.1 Race Conditions

A **Race Condition** occurs when multiple threads read and write shared data concurrently, and the final outcome depends on the timing/order of execution.

#### Unsafe Example (Race Condition):
```python
import threading
import time

class UnsafeBankAccount:
    def __init__(self, balance: int):
        self.balance = balance

    def withdraw(self, amount: int):
        if self.balance >= amount:
            # Context switch simulated during check and update
            time.sleep(0.001) 
            self.balance -= amount
            print(f"Successfully withdrew {amount}. New Balance: {self.balance}")
        else:
            print("Insufficient funds!")

account = UnsafeBankAccount(balance=100)

# Two threads try to withdraw 80 concurrently
t1 = threading.Thread(target=account.withdraw, args=(80,))
t2 = threading.Thread(target=account.withdraw, args=(80,))

t1.start()
t2.start()
t1.join()
t2.join()

print(f"Final Balance: {account.balance}")  # Output can be -60! (CORRUPTED STATE)
```

---

### 3.2 Deadlocks

A **Deadlock** occurs when two or more threads are blocked forever, each waiting for a lock held by the other.

#### The 4 Necessary Conditions for Deadlock (Coffman Conditions):
1. **Mutual Exclusion:** Resources cannot be shared.
2. **Hold and Wait:** A thread holding a resource can request additional resources.
3. **No Preemption:** Resources cannot be forcibly taken away.
4. **Circular Wait:** Thread A waits for Thread B, Thread B waits for Thread A.

#### Deadlock Example in Python:
```python
import threading, time

lock_a = threading.Lock()
lock_b = threading.Lock()

def task1():
    with lock_a:
        print("Task 1 acquired Lock A")
        time.sleep(0.01)
        with lock_b:  # Waiting for Lock B held by Task 2
            print("Task 1 acquired Lock B")

def task2():
    with lock_b:
        print("Task 2 acquired Lock B")
        time.sleep(0.01)
        with lock_a:  # Waiting for Lock A held by Task 1
            print("Task 2 acquired Lock A")

# Running these will cause a DEADLOCK!
```

---

### 3.3 Starvation & Livelock

- **Starvation:** A thread is perpetually denied necessary resources because other threads keep taking priority.
- **Livelock:** Two threads actively respond to each other's actions (e.g., repeatedly relinquishing locks to be polite), but neither makes forward progress.

---

## 4. Python Synchronization Primitives

### 4.1 Lock (Mutex)
A basic mutual exclusion lock. Only one thread can acquire it at a time.

```python
import threading

lock = threading.Lock()

# Preferred usage (Context Manager automatically acquires & releases):
with lock:
    # Critical section (only 1 thread at a time)
    pass
```

---

### 4.2 RLock (Reentrant Lock)
An **RLock** can be acquired **multiple times by the SAME thread** without deadlocking itself. Useful for recursive calls or nested methods.

```python
import threading

rlock = threading.RLock()

def outer():
    with rlock:
        print("Outer acquired lock")
        inner()  # Same thread acquires rlock again!

def inner():
    with rlock:  # Regular Lock would DEADLOCK here! RLock allows it.
        print("Inner acquired lock")

outer()
```

---

### 4.3 Semaphore
Controls access to a resource with a **fixed capacity** (e.g., database connection pool of max 3 connections).

```python
import threading, time

# Allow maximum 3 concurrent threads
semaphore = threading.Semaphore(3)

def worker(thread_id: int):
    with semaphore:
        print(f"Thread {thread_id} acquired connection slot.")
        time.sleep(1)
        print(f"Thread {thread_id} releasing slot.")

threads = [threading.Thread(target=worker, args=(i,)) for i in range(5)]
for t in threads: t.start()
for t in threads: t.join()
```

---

### 4.4 Condition (Producer-Consumer)
Used when threads need to **wait for a specific state change** or signal from another thread.

```python
import threading, time

condition = threading.Condition()
items = []

def consumer():
    with condition:
        while not items:  # Wait until items exist
            print("Consumer waiting for item...")
            condition.wait()  # Releases lock and sleeps until notified
        item = items.pop()
        print(f"Consumed item: {item}")

def producer():
    time.sleep(1)
    with condition:
        items.append("Product A")
        print("Producer produced Product A")
        condition.notify()  # Wakes up waiting consumer

t1 = threading.Thread(target=consumer)
t2 = threading.Thread(target=producer)

t1.start()
t2.start()
t1.join()
t2.join()
```

---

### 4.5 Event
Simple signaling mechanism between threads. One thread signals an event, and other threads wait for it.

```python
import threading, time

event = threading.Event()

def waiter():
    print("Waiter: Waiting for signal...")
    event.wait()  # Blocks until event is set
    print("Waiter: Got signal! Processing...")

def setter():
    time.sleep(1)
    print("Setter: Setting event signal!")
    event.set()  # Unblocks all waiting threads

t1 = threading.Thread(target=waiter)
t2 = threading.Thread(target=setter)
t1.start(); t2.start()
t1.join(); t2.join()
```

---

## 5. Thread-Safe Data Structures

### 5.1 `queue.Queue`
Python's built-in `queue.Queue` is **completely thread-safe**. It uses internal locks so multiple threads can push and pop without race conditions!

```python
from queue import Queue
import threading

task_queue = Queue(maxsize=10)

# Thread 1: Push
task_queue.put("Job 1")

# Thread 2: Pop
job = task_queue.get()
task_queue.task_done()
```

---

## 6. Executors & Thread Pools

Managing individual threads manually (`threading.Thread`) is tedious and inefficient. Use `concurrent.futures`.

### 6.1 `ThreadPoolExecutor` (For I/O Tasks)

```python
from concurrent.futures import ThreadPoolExecutor
import time

def fetch_user_data(user_id: int) -> str:
    time.sleep(0.5)
    return f"User Data for ID: {user_id}"

user_ids = [1, 2, 3, 4, 5]

with ThreadPoolExecutor(max_workers=3) as executor:
    results = list(executor.map(fetch_user_data, user_ids))

print(results)
```

---

### 6.2 `ProcessPoolExecutor` (For CPU Tasks)

```python
from concurrent.futures import ProcessPoolExecutor

def heavy_computation(n: int) -> int:
    return sum(i * i for i in range(n))

if __name__ == "__main__":
    numbers = [10_000_000, 20_000_000, 30_000_000]
    with ProcessPoolExecutor() as executor:
        results = list(executor.map(heavy_computation, numbers))
    print("Computation Results:", results)
```

---

## 7. Practical Concurrent LLD Designs

### Design 1: Thread-Safe Singleton

```python
import threading

class ThreadSafeSingleton:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        # Double-Checked Locking Pattern for performance
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

# Test
s1 = ThreadSafeSingleton()
s2 = ThreadSafeSingleton()
assert s1 is s2  # True! Same instance in memory
```

---

### Design 2: Thread-Safe Bank Account (Race Condition Fix)

```python
import threading

class BankAccount:
    def __init__(self, account_id: str, balance: float):
        self.account_id = account_id
        self.balance = balance
        self._lock = threading.Lock()

    def deposit(self, amount: float) -> None:
        with self._lock:
            self.balance += amount

    def withdraw(self, amount: float) -> bool:
        with self._lock:
            if self.balance >= amount:
                self.balance -= amount
                return True
            return False

    def get_balance(self) -> float:
        with self._lock:
            return self.balance
```

---

### Design 3: Bounded Connection Pool

```python
import threading
from typing import Optional

class Connection:
    def __init__(self, conn_id: int):
        self.conn_id = conn_id

    def execute_query(self, query: str):
        return f"Conn {self.conn_id} executed: {query}"


class ConnectionPool:
    def __init__(self, max_connections: int):
        self._max_connections = max_connections
        self._semaphore = threading.Semaphore(max_connections)
        self._pool = [Connection(i) for i in range(max_connections)]
        self._lock = threading.Lock()

    def acquire(self) -> Connection:
        self._semaphore.acquire()  # Wait if pool is empty
        with self._lock:
            return self._pool.pop()

    def release(self, conn: Connection) -> None:
        with self._lock:
            self._pool.append(conn)
        self._semaphore.release()  # Signal slot available
```

---

### Design 4: Producer-Consumer Task Queue

```python
import threading
from queue import Queue
import time

class TaskQueue:
    def __init__(self):
        self._queue = Queue()

    def add_task(self, task: str):
        self._queue.put(task)
        print(f"Added task: {task}")

    def worker(self, worker_id: int):
        while True:
            task = self._queue.get()
            if task is None:  # Sentinel value to stop worker
                self._queue.task_done()
                break
            print(f"Worker {worker_id} processing {task}...")
            time.sleep(0.5)
            self._queue.task_done()

# Usage Example
q = TaskQueue()

# Start 2 worker threads
threads = []
for i in range(2):
    t = threading.Thread(target=q.worker, args=(i+1,))
    t.start()
    threads.append(t)

# Add tasks
for item in ["Task 1", "Task 2", "Task 3", "Task 4"]:
    q.add_task(item)

# Stop workers using None sentinels
q.add_task(None)
q.add_task(None)

for t in threads:
    t.join()
```

---

## 8. Deadlock Prevention Strategies

1. **Lock Ordering (Hierarchical Locking):** Always acquire locks in a globally defined, consistent order across all threads.
   ```python
   # Always acquire lock_a before lock_b everywhere in the codebase!
   ```
2. **Lock Timeout (`lock.acquire(timeout=2.0)`):** Never wait indefinitely. If lock acquiring times out, release held locks and retry.
3. **Minimize Critical Sections:** Keep the code inside `with lock:` as short as possible. Never perform heavy I/O inside a lock if you can avoid it.

---

## 9. Concurrency Interview Cheat Sheet

| Question | Short Answer for Interviewer |
| :--- | :--- |
| **Does Python multi-threading run on multiple CPU cores?** | No, due to CPython's GIL. Threads run on 1 core sequentially, but are great for I/O tasks. |
| **How do you handle CPU-bound tasks in Python?** | Use `multiprocessing` or `concurrent.futures.ProcessPoolExecutor`. |
| **What is the difference between `Lock` and `RLock`?** | `RLock` can be acquired multiple times by the *same* thread without deadlocking. `Lock` cannot. |
| **How do you avoid race conditions?** | Use mutexes (`threading.Lock`), atomicity, or thread-safe queues (`queue.Queue`). |
| **How do you avoid deadlocks?** | Maintain a strict lock order, use timeouts when acquiring locks, and keep critical sections minimal. |

---

> **Next Up:** `05_LLD_Practice_Problems.md` — Real-World LLD Problems (Parking Lot, Rate Limiter, Library System) implemented in clean Python!
