# 🔄 CQRS & Event Sourcing: High-Level Design Master Guide

In traditional applications, data is stored as the "current state." If a user updates their address, the old address is overwritten in the database. 

However, in many critical business domains—such as banking, ledger accounting, healthcare, and e-commerce—storing only the current state is not enough. We need to know **how** we arrived at this state, maintain a perfect audit trail, handle high write throughput, and scale read queries independently. 

To solve this, we pair two architectural patterns: **Command Query Responsibility Segregation (CQRS)** and **Event Sourcing**.

---

## 📑 Table of Contents

1. [State-Based Storage vs. Event Sourcing](#1-state-based-storage-vs-event-sourcing)
2. [Command Query Responsibility Segregation (CQRS)](#2-command-query-responsibility-segregation-cqrs)
   * [The Write Model vs. The Read Model](#21-the-write-model-vs-the-read-model)
   * [Data Synchronization & Projections](#22-data-synchronization--projections)
3. [Event Sourcing Deep Dive](#3-event-sourcing-deep-dive)
   * [The Immutable Event Store](#31-the-immutable-event-store)
   * [Reconstructing State from Scratch](#32-reconstructing-state-from-scratch)
   * [Performance Optimization: Snapshots](#33-performance-optimization-snapshots)
   * [Optimistic Concurrency Control (OCC)](#34-optimistic-concurrency-control-occ)
4. [Advanced Challenges & Edge Cases](#4-advanced-challenges--edge-cases)
   * [Event Schema Evolution (Upcasting)](#41-event-schema-evolution-upcasting)
   * [Eventual Consistency & Read-After-Write Lag](#42-eventual-consistency--read-after-write-lag)
5. [Production-Ready Python Implementation](#5-production-ready-python-implementation)
6. [System Design Interview Cheat Sheet](#6-system-design-interview-cheat-sheet)

---

## 1. State-Based Storage vs. Event Sourcing

Traditional systems represent data as a snapshot of the current state:

```
[Traditional DB - Users Table]
┌────┬─────────┬──────────────┬───────────────┐
│ ID │ Name    │ Address      │ Balance ($)   │
├────┼─────────┼──────────────┼───────────────┤
│ 1  │ Alice   │ 10 Pine Rd   │ 150.00        │
└────┴─────────┴──────────────┴───────────────┘
```
If Alice moves or deposits money, we execute `UPDATE users SET address = '20 Oak St', balance = 150.00 WHERE id = 1`. The history is lost forever.

In **Event Sourcing**, we do not store the current state. Instead, we store a chronological sequence of **immutable events** that represent facts about what happened in the domain:

```
[Event Sourced Store - User Events]
1. AccountCreated      (ID=1, Name="Alice", Balance=100.00, Time=09:00)
2. MoneyDeposited      (ID=1, Amount=50.00, Time=09:05)
3. UserMoved           (ID=1, NewAddress="10 Pine Rd", Time=09:10)
4. MoneyWithdrawn      (ID=1, Amount=30.00, Time=09:15)
5. MoneyDeposited      (ID=1, Amount=30.00, Time=09:20)
```
* **Current Balance** is calculated on-the-fly by replaying the events: $100.00 + 50.00 - 30.00 + 30.00 = 150.00$.
* **Current Address** is the value from the latest `UserMoved` event: `"10 Pine Rd"`.

---

## 2. Command Query Responsibility Segregation (CQRS)

CQRS splits an application's architecture into two distinct pipelines: **Commands** (Writes/Mutations) and **Queries** (Reads).

```
                      ┌───────────────┐
                      │    Client     │
                      └─┬───────────▲─┘
     1. Submit Command  │           │  4. Execute Query
                        ▼           │
              ┌───────────┐       ┌─┴─────────┐
              │ Write API │       │ Read API  │
              └─────┬─────┘       └─────▲─────┘
                    │                   │
             2. Append Event     3. Project Events
                    │                   │
                    ▼                   │
             ┌─────────────┐     ┌──────┴──────┐
             │ Event Store │ ──> │ Read Model  │
             │ (SQL/NoSQL) │     │ (Elastisearch)
             └─────────────┘     └─────────────┘
```

### 2.1 The Write Model vs. The Read Model

* **The Command Side (Write Model)**:
  * Optimizes for **write performance**, correctness, and validation logic.
  * Processes commands (e.g., `WithdrawMoney`), validates business invariants against the aggregate state, and writes events to the **Event Store**.
  * Contains no search indices, complex relationship joins, or reporting logic.
* **The Query Side (Read Model)**:
  * Optimizes for **read performance** and query complexity.
  * Built using read-optimized stores (e.g., Elasticsearch for search, Redis for dashboards, PostgreSQL views for tabular lists).
  * Data in the read model is **denormalized** so queries don't need complex `JOIN`s.

### 2.2 Data Synchronization & Projections
To synchronize the read models with the event store, a background process called a **Projection Engine** (or Event Handler) listens to the event stream and updates the read databases asynchronously.

* **Sync projections**: The write model updates the read model within the same database transaction. (Limits throughput; couples write performance to read DB latency).
* **Async projections**: Events are read from the event log (using Kafka, RabbitMQ, or DB polling) and processed by independent consumer instances. (High throughput, but introduces **eventual consistency**).

---

## 3. Event Sourcing Deep Dive

### 3.1 The Immutable Event Store
An **Event Store** is an append-only database of events. It must support:
1. **Append Events**: Add new events to a specific aggregate stream.
2. **Read Stream**: Load all events for a given aggregate ID in sequential order.

Popular event stores include dedicated engines like **EventStoreDB** or customized tables in SQL databases (PostgreSQL/MySQL) and NoSQL databases (DynamoDB/Cassandra).

### 3.2 Reconstructing State from Scratch
To perform business validation (e.g., checking if a user has sufficient balance before a withdrawal), we must load the current state of the Aggregate:
1. Load all events associated with the aggregate ID from the Event Store.
2. Instantiate a blank Aggregate object.
3. Apply each event in sequence:
   * `AccountCreated` $\rightarrow$ set `balance = initial_balance`.
   * `MoneyDeposited` $\rightarrow$ add `amount` to `balance`.
   * `MoneyWithdrawn` $\rightarrow$ subtract `amount` from `balance`.
4. The aggregate is now in its current state and ready to evaluate new commands.

### 3.3 Performance Optimization: Snapshots
Replaying millions of events to reconstruct a long-lived aggregate's state is slow. To optimize this, we use **Snapshots**.

```
Events:     [E1] -> [E2] -> [E3] -> [E4] -> [E5] -> [E6] -> [E7] -> [E8]
                                     │
                               Snapshot created
                                     ▼
                             ┌───────────────┐
                             │ Snapshot (V5) │
                             └───────┬───────┘
                                     │
Replay Flow: Load Snapshot (V5) ─────┘ + Replay remaining events: [E6] -> [E7] -> [E8]
```

* Periodically (e.g., every 100 events), we save a snapshot of the current state.
* To reconstruct the state, we load the **latest snapshot** and only replay events that occurred **after** that snapshot was taken.

### 3.4 Optimistic Concurrency Control (OCC)
In highly concurrent environments, two threads might load the same aggregate state, validate a command, and attempt to append events simultaneously.

To prevent race conditions, the Event Store uses **Optimistic Concurrency Control** via a version number (sequence number):

```sql
-- PostgreSQL Example schema
CREATE TABLE events (
    aggregate_id UUID NOT NULL,
    version INT NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    payload JSONB NOT NULL,
    PRIMARY KEY (aggregate_id, version) -- Composite primary key enforces concurrency limits
);
```

When appending events, we check if the current aggregate version matches the expected version:
* Thread A loads aggregate (Version 5) and tries to write events for **Version 6**.
* Thread B loads aggregate (Version 5) and tries to write events for **Version 6**.
* The database primary key constraint will allow only one thread to write Version 6. The other fails with a `ConcurrencyException`, prompting it to reload the state and retry.

---

## 4. Advanced Challenges & Edge Cases

### 4.1 Event Schema Evolution (Upcasting)
As business requirements change, event schemas evolve. A `UserRegistered` event might require a new field, or a field name might change. Since event stores are immutable, we cannot alter historic events on disk.

We solve this using **Upcasting**:
* A component (Upcaster) intercept events as they are read from the database, transforming the old schema to the new schema in-memory before it reaches the application.

```
┌──────────────┐      ┌─────────────────┐      ┌─────────────┐
│  Event Store │ ───> │ Upcaster (V1->V2)│ ───> │ Application │
│ (Raw Old JSON)│     │  Adds default   │      │ (Expects V2)│
└──────────────┘      └─────────────────┘      └─────────────┘
```

### 4.2 Eventual Consistency & Read-After-Write Lag
In async CQRS, there is a delay between appending an event and updating the read model. If a user submits a form and immediately refreshes the page, they might see stale data.

**Mitigation Strategies**:
1. **Write ACK Token**: Return the latest event version number to the client in the write response. When querying the read model, the client includes this version. The read API blocks or routes the query to a fallback until the read DB catches up to that version.
2. **Session Consistency**: Force queries for the current user's profile to read from a cached "write-side" model, while using the async read models for directories, listings, and search.

---

## 5. Production-Ready Python Implementation

This code simulates a bank account system utilizing CQRS & Event Sourcing. It demonstrates:
1. An **Append-only Event Store** with **Optimistic Concurrency Control**.
2. **State Reconstruction** from events.
3. **Snapshotting** optimization.
4. An **Asynchronous Projection Engine** updating a denormalized read-optimized View.

```python
import uuid
import json
import logging
from typing import List, Dict, Any, Optional

# Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("cqrs_eventsourcing")

# --- EXCEPTIONS ---
class ConcurrencyException(Exception):
    """Raised when an aggregate version mismatch occurs in the Event Store (Optimistic Locking)."""
    pass

class BusinessRuleViolationException(Exception):
    """Raised when a command violates aggregate invariants (e.g. insufficient funds)."""
    pass


# --- EVENTS ---
class Event:
    def __init__(self, aggregate_id: str, version: int, event_type: str, data: dict):
        self.aggregate_id = aggregate_id
        self.version = version
        self.event_type = event_type
        self.data = data

    def to_json(self) -> str:
        return json.dumps(self.__dict__)


# --- EVENT STORE ---
class EventStore:
    def __init__(self):
        self._store: Dict[str, List[Event]] = {}
        self._snapshots: Dict[str, Dict[str, Any]] = {}
        self._event_bus: List[Any] = [] # Simulates messaging queue (e.g., Kafka / RabbitMQ)

    def register_projection(self, projection_handler):
        self._event_bus.append(projection_handler)

    def append_events(self, aggregate_id: str, new_events: List[Event], expected_version: int):
        """
        Appends events to the aggregate stream. 
        Enforces Optimistic Concurrency Control (OCC).
        """
        if aggregate_id not in self._store:
            self._store[aggregate_id] = []
        
        current_stream = self._store[aggregate_id]
        actual_version = len(current_stream) # Version is 0-indexed count of events

        if actual_version != expected_version:
            raise ConcurrencyException(
                f"Concurrency conflict on aggregate {aggregate_id}. "
                f"Expected Version: {expected_version}, Actual Version: {actual_version}"
            )

        for event in new_events:
            current_stream.append(event)
            # Dispatch to subscribers asynchronously (Projections)
            for subscriber in self._event_bus:
                subscriber.handle(event)
        
        logger.info(f"Appended {len(new_events)} event(s) to aggregate {aggregate_id}. New Version: {len(current_stream)}")

    def get_events(self, aggregate_id: str, starting_version: int = 0) -> List[Event]:
        return self._store.get(aggregate_id, [])[starting_version:]

    def save_snapshot(self, aggregate_id: str, snapshot_state: dict, version: int):
        self._snapshots[aggregate_id] = {
            "state": snapshot_state,
            "version": version
        }
        logger.info(f"Snapshot saved for aggregate {aggregate_id} at Version {version}")

    def get_snapshot(self, aggregate_id: str) -> Optional[dict]:
        return self._snapshots.get(aggregate_id)


# --- WRITE MODEL / AGGREGATE ---
class BankAccountAggregate:
    """
    The Write Model. Holds minimal state required to validate domain invariants.
    """
    def __init__(self, account_id: str):
        self.account_id = account_id
        self.balance: float = 0.0
        self.owner: str = ""
        self.version: int = 0

    def apply(self, event: Event):
        """
        Updates the aggregate state based on the event.
        Must contain NO business logic or validation (only state mapping).
        """
        if event.event_type == "AccountOpened":
            self.owner = event.data["owner"]
            self.balance = event.data["initial_balance"]
        elif event.event_type == "MoneyDeposited":
            self.balance += event.data["amount"]
        elif event.event_type == "MoneyWithdrawn":
            self.balance -= event.data["amount"]
        
        self.version = event.version

    @classmethod
    def rebuild_state(cls, account_id: str, event_store: EventStore) -> 'BankAccountAggregate':
        """
        Reconstructs the aggregate state using snapshots and historical events.
        """
        aggregate = cls(account_id)
        snapshot = event_store.get_snapshot(account_id)
        
        starting_version = 0
        if snapshot:
            aggregate.balance = snapshot["state"]["balance"]
            aggregate.owner = snapshot["state"]["owner"]
            aggregate.version = snapshot["version"]
            starting_version = snapshot["version"] # Replay events starting after snapshot version
            logger.info(f"Rebuilding state starting from Snapshot (Version {starting_version})")

        events = event_store.get_events(account_id, starting_version)
        for event in events:
            aggregate.apply(event)
            
        return aggregate

    # --- COMMANDS (Business logic & invariant validations) ---
    def open_account(self, owner: str, initial_balance: float) -> List[Event]:
        if initial_balance < 0:
            raise BusinessRuleViolationException("Initial balance cannot be negative.")
        return [Event(self.account_id, self.version + 1, "AccountOpened", {
            "owner": owner,
            "initial_balance": initial_balance
        })]

    def deposit_money(self, amount: float) -> List[Event]:
        if amount <= 0:
            raise BusinessRuleViolationException("Deposit amount must be positive.")
        return [Event(self.account_id, self.version + 1, "MoneyDeposited", {
            "amount": amount
        })]

    def withdraw_money(self, amount: float) -> List[Event]:
        if amount <= 0:
            raise BusinessRuleViolationException("Withdrawal amount must be positive.")
        if self.balance - amount < 0:
            raise BusinessRuleViolationException("Insufficient funds.")
        return [Event(self.account_id, self.version + 1, "MoneyWithdrawn", {
            "amount": amount
        })]


# --- READ MODEL / PROJECTIONS ---
class AccountBalancesProjection:
    """
    Asynchronously listens to events to maintain a denormalized read-optimized View.
    """
    def __init__(self):
        # Denormalized Read DB (e.g. DynamoDB, Elasticsearch, or a Redis cache)
        self.read_database: Dict[str, Dict[str, Any]] = {}

    def handle(self, event: Event):
        acc_id = event.aggregate_id
        if event.event_type == "AccountOpened":
            self.read_database[acc_id] = {
                "owner": event.data["owner"],
                "balance": event.data["initial_balance"],
                "last_transaction": "Account Opened",
                "version": event.version
            }
        elif event.event_type == "MoneyDeposited":
            self.read_database[acc_id]["balance"] += event.data["amount"]
            self.read_database[acc_id]["last_transaction"] = f"Deposited ${event.data['amount']}"
            self.read_database[acc_id]["version"] = event.version
        elif event.event_type == "MoneyWithdrawn":
            self.read_database[acc_id]["balance"] -= event.data["amount"]
            self.read_database[acc_id]["last_transaction"] = f"Withdrew ${event.data['amount']}"
            self.read_database[acc_id]["version"] = event.version

    def query_account_details(self, account_id: str) -> Optional[dict]:
        """Provides fast, JOIN-free query performance."""
        return self.read_database.get(account_id)


# --- SIMULATION ---
if __name__ == "__main__":
    # 1. Initialize System Components
    store = EventStore()
    balance_projection = AccountBalancesProjection()
    store.register_projection(balance_projection)

    account_id = str(uuid.uuid4())
    logger.info(f"--- 1. Creating Bank Account for Alice ({account_id}) ---")
    
    # 2. Open Account
    # Rebuild aggregate (version 0, new account)
    account = BankAccountAggregate.rebuild_state(account_id, store)
    events = account.open_account(owner="Alice", initial_balance=500.0)
    store.append_events(account_id, events, expected_version=0)

    # 3. Apply multiple mutations (Deposits and Withdrawals)
    # Perform transaction 1: Deposit $100
    account = BankAccountAggregate.rebuild_state(account_id, store)
    events = account.deposit_money(100.0)
    store.append_events(account_id, events, expected_version=1)

    # Perform transaction 2: Withdraw $50
    account = BankAccountAggregate.rebuild_state(account_id, store)
    events = account.withdraw_money(50.0)
    store.append_events(account_id, events, expected_version=2)

    # 4. Save a state snapshot at Version 3
    account = BankAccountAggregate.rebuild_state(account_id, store)
    snapshot_state = {"owner": account.owner, "balance": account.balance}
    store.save_snapshot(account_id, snapshot_state, version=3)

    # Perform transaction 3: Deposit $200 (occurring after snapshot)
    account = BankAccountAggregate.rebuild_state(account_id, store)
    events = account.deposit_money(200.0)
    store.append_events(account_id, events, expected_version=3)

    # 5. Rebuild state (should utilize the snapshot to avoid replaying older events)
    logger.info("--- 2. Reconstructing Aggregate State ---")
    final_account = BankAccountAggregate.rebuild_state(account_id, store)
    logger.info(f"Reconstructed balance: ${final_account.balance} (Expected: $750.0)")

    # 6. Query the Read Model (CQRS)
    logger.info("--- 3. Querying the Denormalized Read View ---")
    read_details = balance_projection.query_account_details(account_id)
    logger.info(f"Read DB Response: {read_details}")

    # 7. Validate Business Rules (Invariant Violations)
    logger.info("--- 4. Validation Testing ---")
    try:
        final_account.withdraw_money(100000.0) # Insufficient balance
    except BusinessRuleViolationException as e:
        logger.error(f"Failed to withdraw: {e}")

    # 8. Simulate Concurrency Exception (OCC)
    logger.info("--- 5. Concurrency Testing ---")
    # Thread A and Thread B load the same state at version 4
    thread_a_account = BankAccountAggregate.rebuild_state(account_id, store)
    thread_b_account = BankAccountAggregate.rebuild_state(account_id, store)

    # Thread A updates first
    events_a = thread_a_account.deposit_money(50.0)
    store.append_events(account_id, events_a, expected_version=4)

    # Thread B tries to write at version 4 as well, which should crash
    try:
        events_b = thread_b_account.withdraw_money(10.0)
        store.append_events(account_id, events_b, expected_version=4)
    except ConcurrencyException as e:
        logger.error(f"Thread B conflict caught: {e}")
```

---

## 6. System Design Interview Cheat Sheet

* **When should you recommend CQRS & Event Sourcing?**
  * **Audit Trails & Compliance**: High-security fields like banking ledger entries where data can never be silently mutated or deleted.
  * **High Write Throughput**: Systems that require zero database read operations during writes, resulting in simple append-only operations.
  * **Asymmetric Load scaling**: Systems where read query complexity and traffic are much higher than write operations.

* **What are the primary disadvantages of CQRS & Event Sourcing?**
  * **Complexity**: Introduces multiple databases, projections, event handlers, and data sync topologies.
  * **Eventual Consistency**: The query side lag means readers must handle stale data.
  * **Event Upcasting**: Maintenance overhead of handling historic schemas.

* **How does Event Sourcing handle data deletion (e.g. GDPR Right to Be Forgotten)?**
  * You cannot rewrite historic events due to append-only logs. Two strategies exist:
    1. **Cryptographic Erasure (Crypto-Shredding)**: Encrypt sensitive aggregate payloads with a unique key. To delete the user, delete the key. The event history remains but becomes unreadable garbage.
    2. **Tombstone Events**: Append a `UserForgotten` event to the stream. The projection engine intercepts this and scrubs the user's data from the Read models.

* **How do you query data across aggregates?**
  * You **never query the Event Store directly** for reports or listings.
  * All multi-aggregate searches (e.g. *"Show top 10 accounts with highest deposits in California"*) are queried against the denormalized **Read Database** (Elasticsearch/SQL indexing), which is populated by projections.
