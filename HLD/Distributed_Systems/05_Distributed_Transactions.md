# 🔗 Distributed Transactions: Coordinating State Across Decentralized Systems

In a monolithic system with a single database, transaction management is trivial. The database engine leverages a local transaction manager to guarantee **ACID** (Atomicity, Consistency, Isolation, Durability) properties using write-ahead logs and database locks.

However, as systems evolve into microservices or distributed, sharded databases, a single logical business transaction must span multiple physically isolated databases over a network. Since networks are asynchronous, can partition, and delay messages, ensuring that all databases either commit or abort together becomes a complex distributed consensus problem.

This guide is an exhaustive, production-grade deep dive into **Distributed Transactions**, covering **2PC**, **3PC**, **Sagas**, **Transactional Outbox**, and the corresponding trade-offs.

---

## 📑 Table of Contents

1. [The Core Problem: Why Local ACID Fails](#1-the-core-problem-why-local-acid-fails)
   * [The Dual-Write Anti-Pattern](#11-the-dual-write-anti-pattern)
   * [The Fallacy of Distributed ACID](#12-the-fallacy-of-distributed-acid)
2. [Two-Phase Commit (2PC) Protocol](#2-two-phase-commit-2pc-protocol)
   * [The Protocol Mechanics](#21-the-protocol-mechanics)
   * [State Machine & Visual Flow](#22-state-machine--visual-flow)
   * [Failure Modes & The Blocking Problem](#23-failure-modes--the-blocking-problem)
3. [Three-Phase Commit (3PC) Protocol](#3-three-phase-commit-3pc-protocol)
   * [Adding the Pre-Commit Phase](#31-adding-the-pre-commit-phase)
   * [Why 3PC is Rarely Used in Practice](#32-why-3pc-is-rarely-used-in-practice)
4. [The Saga Pattern](#4-the-saga-pattern)
   * [Saga Choreography (Event-Driven)](#41-saga-choreography-event-driven)
   * [Saga Orchestration (Command-Driven)](#42-saga-orchestration-command-driven)
   * [Compensating Transactions & Lack of Isolation](#43-compensating-transactions--lack-of-isolation)
   * [Solving the Dual-Write: Transactional Outbox Pattern](#44-solving-the-dual-write-transactional-outbox-pattern)
5. [Architectural Trade-offs Matrix](#5-architectural-trade-offs-matrix)
6. [System Design Interview Cheat Sheet](#6-system-design-interview-cheat-sheet)

---

## 1. The Core Problem: Why Local ACID Fails

To understand distributed transactions, we must first look at why standard transactional patterns fail in distributed systems.

---

### 1.1 The Dual-Write Anti-Pattern

Consider a typical e-commerce checkout flow:
1. **Order Service** writes an order to the `orders_db` (PostgreSQL).
2. **Payment Service** charges a credit card via Stripe and writes to `payments_db` (MySQL).
3. **Inventory Service** decrements stock in `inventory_db` (DynamoDB).

```
                 [ Checkout Request ]
                          │
         ┌────────────────┼────────────────┐
         ▼                ▼                ▼
   ┌───────────┐    ┌───────────┐    ┌───────────┐
   │ Order Svc │    │Payment Svc│    │Inventory  │
   └─────┬─────┘    └─────┬─────┘    └─────┬─────┘
         │                │                │
      (Write)          (Write)          (Write)
         ▼                ▼                ▼
   ┌───────────┐    ┌───────────┐    ┌───────────┐
   │ orders_db │    │payments_db│    │inventory_db
   └───────────┘    └───────────┘    └───────────┘
```

If the network drops or the payment service crashes after the Order Service commits its write, the system enters an **inconsistent state**: an order exists, but payment was never recorded, and inventory was not reserved. 

An application cannot simply wrap these three calls in a single network-level `try/catch` block. If the third call fails, you cannot easily undo the first call if that database has already committed the transaction and released its locks.

---

### 1.2 The Fallacy of Distributed ACID

A local database transaction guarantees **Isolation** by locking rows. If you attempt to extend local locking across a network:
* **Locks must be held open** while waiting for network round-trips.
* **Latency increases exponentially**, binding database throughput to the slowest network link.
* **Deadlock detection** becomes practically impossible across independent database engines.

Therefore, distributed systems must trade off absolute ACID guarantees for higher throughput, availability, and partition tolerance.

---

## 2. Two-Phase Commit (2PC) Protocol

The **Two-Phase Commit (2PC)** protocol is an atomic commitment protocol that ensures all participating databases (resource managers) commit or abort a transaction together, coordinated by a central agent (the coordinator).

---

### 2.1 The Protocol Mechanics

2PC divides the transaction commit process into two distinct phases:

#### Phase 1: Prepare Phase (Voting Phase)
1. **Initiation:** The Coordinator creates a global transaction ID and writes a start record to its Write-Ahead Log (WAL).
2. **Prepare Request:** The Coordinator sends a `PREPARE` message to all Participants over the network.
3. **Local Action:** Each Participant executes the transaction locally up to the point of committing. It locks the required database rows and writes the changes to its own WAL.
4. **Voting:**
   * If successful, the Participant replies with `VOTE_COMMIT` (promising to commit if asked).
   * If a failure occurs (e.g., lock conflict, constraint violation), the Participant replies with `VOTE_ABORT` and rolls back local locks.

#### Phase 2: Commit/Abort Phase (Decision Phase)
1. **Decision:** 
   * **Commit Decision:** If **all** Participants vote `VOTE_COMMIT`, the Coordinator writes a `COMMIT` record to its WAL and sends a `GLOBAL_COMMIT` message to all Participants.
   * **Abort Decision:** If **any** Participant votes `VOTE_ABORT` (or if a timeout occurs), the Coordinator writes an `ABORT` record to its WAL and sends a `GLOBAL_ABORT` message to all Participants.
2. **Local Commit/Abort:** Each Participant receives the decision:
   * On `GLOBAL_COMMIT`, the Participant commits the local transaction, releases locks, and replies with an `ACK`.
   * On `GLOBAL_ABORT`, the Participant rolls back the local transaction, releases locks, and replies with an `ACK`.
3. **Completion:** Once the Coordinator receives `ACK` from all Participants, it writes a `END` record to its WAL.

---

### 2.2 State Machine & Visual Flow

Here is how the messages flow in a successful 2PC execution:

```mermaid
sequenceDiagram
    autonumber
    Participant Coordinator
    Participant DB_Node_A as Participant A
    Participant DB_Node_B as Participant B

    Note over Coordinator: Phase 1: Prepare Phase
    Coordinator->>DB_Node_A: PREPARE (Txn #101)
    Coordinator->>DB_Node_B: PREPARE (Txn #101)
    
    Note over DB_Node_A: Lock rows & write WAL
    Note over DB_Node_B: Lock rows & write WAL
    
    DB_Node_A-->>Coordinator: VOTE_COMMIT
    DB_Node_B-->>Coordinator: VOTE_COMMIT
    
    Note over Coordinator: Phase 2: Commit Phase
    Note over Coordinator: All voted COMMIT. Write COMMIT to WAL.
    
    Coordinator->>DB_Node_A: GLOBAL_COMMIT
    Coordinator->>DB_Node_B: GLOBAL_COMMIT
    
    Note over DB_Node_A: Commit local data & release locks
    Note over DB_Node_B: Commit local data & release locks
    
    DB_Node_A-->>Coordinator: ACK
    DB_Node_B-->>Coordinator: ACK
    
    Note over Coordinator: Write END to WAL. Transaction completed.
```

---

### 2.3 Failure Modes & The Blocking Problem

While 2PC guarantees atomic updates, it suffers from severe limitations under network partitions and node crashes.

#### 1. Coordinator Crashes during Prepare Phase
If the Coordinator crashes before sending the `GLOBAL_COMMIT` or `GLOBAL_ABORT` messages, the entire system is left in a **blocked state**. 
Participants that voted `VOTE_COMMIT` must wait indefinitely. They cannot unilaterally decide to abort or commit, because they don't know how other participants voted. During this time, **database locks are held open**, causing lock contention cascades and bringing down the database.

> [!WARNING]
> **The Blocking Nature of 2PC:**
> If both the Coordinator and a Participant that voted commit crash simultaneously, the surviving participants cannot safely resolve the transaction state. This blocking issue makes 2PC unsuitable for highly available, low-latency microservices.

#### 2. Participant Crash after Prepare
If a Participant crashes after sending `VOTE_COMMIT`, it must read its WAL upon rebooting. Since it promised to commit, it must contact the coordinator to find out if the global decision was to commit or abort, and then complete the transaction accordingly.

---

## 3. Three-Phase Commit (3PC) Protocol

The **Three-Phase Commit (3PC)** protocol was designed as a non-blocking alternative to 2PC to solve the coordinator failure blocking problem.

---

### 3.1 Adding the Pre-Commit Phase

3PC introduces a third phase between the prepare and commit phases, and uses **timeouts** to transition states:

1. **Can-Commit Phase:** The Coordinator queries if participants can commit. Participants vote.
2. **Pre-Commit Phase:** If all vote yes, the Coordinator sends a `PRE_COMMIT` message. Participants write the changes to their temporary buffers but **do not commit** or release locks yet. They send an `ACK`.
3. **Do-Commit Phase:** Once the Coordinator receives ACKs for the pre-commit, it sends a `DO_COMMIT` message, and the participants finalize the write.

```
┌──────────────┐      All Vote Yes      ┌───────────────┐      All ACK      ┌─────────────┐
│  Can-Commit  │  ───────────────────>  │  Pre-Commit   │  ──────────────>  │  Do-Commit  │
└──────────────┘                        └───────────────┘                   └─────────────┘
```

#### The Timeout Advantage
* If a Participant is in the **Pre-Commit** phase and fails to receive a commit message from the coordinator within a timeout window, it **assumes a commit** and unilaterally commits.
* This is safe because receiving the `PRE_COMMIT` message implies that *every participant successfully voted yes in the first phase*.

---

### 3.2 Why 3PC is Rarely Used in Practice

Despite being theoretically non-blocking, 3PC is rarely used in real-world systems because:
* **Vulnerability to Network Partitions:** If a network partition occurs during the Pre-Commit phase, one partition might timeout and commit the transaction, while the other partition (containing the coordinator) aborts it. This results in **split-brain inconsistency**.
* **High Network Overhead:** 3PC requires three full network round-trips ($3 \times RTT$), which introduces unacceptable latency overhead for database operations.

---

## 4. The Saga Pattern

To build highly scalable, resilient systems, we must abandon synchronous blocking protocols (like 2PC/3PC) and embrace **eventual consistency**. The industry standard for this is the **Saga Pattern**.

A **Saga** is a sequence of local transactions. Each local transaction updates the database of a single service and publishes an event or message. Other services listen to these messages and execute their own local transactions.

---

### 4.1 Saga Choreography (Event-Driven)

In Choreography, there is no central coordinator. Each service performs its transaction and publishes events. Other services react to those events.

```
┌──────────────┐               ┌───────────────┐               ┌─────────────────┐
│  Order Svc   │ ──(Created)─> │  Payment Svc  │ ──(Charged)─> │  Inventory Svc  │
└──────────────┘               └───────────────┘               └─────────────────┘
```

* **Pros:** Simple to implement for small workflows, highly decentralized, no single point of failure.
* **Cons:** Hard to track the state of a complex workflow, prone to cyclic dependencies, and debugging across multiple distributed event listeners is complex.

---

### 4.2 Saga Orchestration (Command-Driven)

In Orchestration, a dedicated service (the **Orchestrator**) coordinates all steps. It sends commands to the participant services and reads their responses to decide the next step.

```
                     ┌──────────────────┐
                     │ Order Orchestrator│
                     └──────┬────▲──────┘
             Command 1:     │    │ Response 1:
             Create Order   │    │ Order Created
                            ▼    │
                     ┌───────────┴──────┐
                     │  Order Service   │
                     └──────────────────┘
```

* **Pros:** Centralized control, easy to define complex workflows, clear separation of concerns, and the orchestrator can act as a single source of truth for the transaction state.
* **Cons:** Risk of putting too much business logic in the orchestrator (creating a monolithic controller), and the orchestrator itself must be made highly available.

---

### 4.3 Compensating Transactions & Lack of Isolation

Because Sagas commit changes to local databases immediately without holding global locks, they do not satisfy the **Isolation** property of ACID. 

If step 3 of a Saga fails, the system must perform **Backward Recovery** by executing **Compensating Transactions** to undo the changes made by the previous successful steps.

```mermaid
sequenceDiagram
    autonumber
    Participant Orchestrator
    Participant OrderService
    Participant PaymentService
    Participant InventoryService

    Orchestrator->>OrderService: Create Order (Txn 1)
    OrderService-->>Orchestrator: Success
    
    Orchestrator->>PaymentService: Charge Card (Txn 2)
    PaymentService-->>Orchestrator: Success
    
    Orchestrator->>InventoryService: Reserve Stock (Txn 3)
    Note over InventoryService: Out of stock! (Failure)
    InventoryService-->>Orchestrator: Fail (OutOfStock)
    
    Note over Orchestrator: Trigger Backward Recovery
    
    Orchestrator->>PaymentService: Refund Payment (Compensating Txn 2)
    PaymentService-->>Orchestrator: Refunded
    
    Orchestrator->>OrderService: Cancel Order (Compensating Txn 1)
    OrderService-->>Orchestrator: Cancelled
```

#### Compensating Transaction Design Rules:
1. **Idempotency:** Compensating actions must be idempotent because network retries can cause them to execute multiple times.
2. **Commutative Execution:** The compensating action must succeed even if other transactions modified the data in the meantime.
3. **Semantic Locks:** To handle the lack of isolation, write data in a pending state (e.g., `OrderState = PENDING_PAYMENT`) to prevent other clients from interacting with dirty data until the Saga completes.

---

### 4.4 Solving the Dual-Write: Transactional Outbox Pattern

A common issue in Saga architectures is the **Dual-Write problem**: how do you write to a database *and* publish an event to a message broker (like Kafka or RabbitMQ) atomically? If the DB commit succeeds but the message broker publish fails, the Saga breaks.

The **Transactional Outbox Pattern** solves this:

1. **Atomic Write:** The application service writes its domain data and a serialized event to an `outbox` table in the *same* database, wrapped in a local database transaction.
2. **Asynchronous Polling/Capture:** A separate process reads the `outbox` table and publishes the messages to the message broker.
3. **Change Data Capture (CDC):** Instead of polling the DB table (which is slow), a log-based CDC tool (like **Debezium**) reads the database transaction logs (WAL) and publishes events to Kafka with minimal latency.

```
┌────────────────────────────────────────┐
│             Payment Database           │
│  ┌────────────────┐  ┌──────────────┐  │
│  │ Payments Table │  │ Outbox Table │  │
│  └───────┬────────┘  └──────┬───────┘  │
│          │ (Local Txn)      │          │
│          └──────────┬───────┘          │
└─────────────────────┼──────────────────┘
                      ▼
             ┌────────────────┐
             │ CDC (Debezium) │ (Reads DB WAL logs)
             └────────┬───────┘
                      ▼
             ┌────────────────┐
             │ Kafka Broker   │
             └────────────────┘
```

---

## 5. Architectural Trade-offs Matrix

| Feature | Two-Phase Commit (2PC) | Three-Phase Commit (3PC) | Saga Choreography | Saga Orchestration |
| :--- | :--- | :--- | :--- | :--- |
| **Consistency** | Strong Consistency (ACID) | Strong Consistency (ACID) | Eventual Consistency (BASE) | Eventual Consistency (BASE) |
| **Isolation** | Guaranteed (locks held) | Guaranteed (locks held) | None (needs semantic locks) | None (needs semantic locks) |
| **Latency** | High (blocking, network bound) | Very High ($3 \times RTT$) | Low (asynchronous messages) | Low-Medium (orchestrator RTTs) |
| **Availability** | Low (coordinator is SPOF) | Medium (timeouts help) | High (fully asynchronous) | High (eventual consistency) |
| **Complexity** | Built into database/drivers | High (complex driver logic) | High (distributed debugging) | Medium (central workflow engine) |
| **Recovery** | Automatic rollback | Automatic rollback | Backward (compensating txn) | Backward (compensating txn) |

---

## 6. System Design Interview Cheat Sheet

#### ❓ When should I choose 2PC over Saga in an interview?
* **Junior Answer:** "Always use Sagas because they are modern and scalable."
* **Senior "Why" Answer:** You should only choose **2PC** when strong consistency, read-isolation, and immediate conflict resolution are hard product constraints (e.g., core ledger banking operations, transferring money between accounts within a database cluster). If a business cannot tolerate intermediate "dirty" states or compensating failure recovery, 2PC is necessary despite its latency costs. Choose **Sagas** when the transaction involves external API dependencies (like Stripe) or demands high availability and horizontal scalability across microservices.

#### ❓ How do you prevent a Saga compensating transaction from failing?
* **Answer:** Compensating transactions **cannot** fail. If a compensating transaction fails due to a bug or network timeout, the orchestrator must retry it indefinitely. If it fails permanently due to a business rule validation issue (which is a design defect), it must be routed to a **Dead Letter Queue (DLQ)** and flagged for manual human intervention or operational scripting. Sagas must be designed so compensating actions are structurally guaranteed to run to completion.

#### ❓ How do you handle out-of-order messages in a Choreography Saga?
* **Answer:** You must enforce idempotency and order validation at the consumer level. This is done by adding **monotonic sequence IDs** or **timestamps** to events. If a service receives a step-completed event before a step-initiated event, it must write it to a buffer or check a state table to discard stale, out-of-order updates. Using **idempotent keys** (e.g., `payment_id_for_order_123`) ensures that processing a duplicate or out-of-order event does not create double charges.
