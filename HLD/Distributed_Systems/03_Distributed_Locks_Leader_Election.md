# 🔒 Distributed Locks & Leader Election: Consensus & Coordination

In a single-instance application, synchronization is straightforward: you use language-level primitives (like Go's `sync.Mutex`, Java's `synchronized`, or C#'s `lock`) to coordinate access to shared memory. 

However, in a distributed system where application instances run on multiple distinct physical servers, language-level locks are useless. If ten instances of an API service try to process the same bank transaction or update the same customer seat reservation simultaneously, they cannot coordinate via local memory. We need a way to enforce mutual exclusion across network boundaries—this is where **Distributed Locks** and **Leader Election** come in.

This guide is an exhaustive, production-grade deep dive into the engineering principles, protocols, trade-offs, and critical edge cases (like clock drift and GC pauses) of distributed synchronization, concluding with a thread-safe implementation in Go.

---

## 📑 Table of Contents

1. [The Distributed Lock Problem: Synchronization at Scale](#1-the-distributed-lock-problem-synchronization-at-scale)
   * [Mutual Exclusion (Safety)](#11-mutual-exclusion-safety)
   * [Deadlock-Free Operations (Liveness A)](#12-deadlock-free-operations-liveness-a)
   * [Fault Tolerance (Liveness B)](#13-fault-tolerance-liveness-b)
2. [Redis-Based Distributed Locks: Speed vs. Safety](#2-redis-based-distributed-locks-speed-vs-safety)
   * [Single-Instance Redis Lock Recipe](#21-single-instance-redis-lock-recipe)
   * [The Redlock Algorithm (Multi-Master Locking)](#22-the-redlock-algorithm-multi-master-locking)
   * [The Martin Kleppmann vs. Salvatore Sanfilippo Debate](#23-the-martin-kleppmann-vs-salvatore-sanfilippo-debate)
3. [ZooKeeper-Based Distributed Locks: Strong Consistency (CP)](#3-zookeeper-based-distributed-locks-strong-consistency-cp)
   * [Ephemeral Nodes & Session State](#31-ephemeral-nodes--session-state)
   * [The Lock Recipe & Herd Effect Mitigation](#32-the-lock-recipe--herd-effect-mitigation)
4. [Relational Database and etcd/Consul Lease Locks](#4-relational-database-and-etcdconsul-lease-locks)
   * [Pessimistic DB Locks & Optimistic Version Checks](#41-pessimistic-db-locks--optimistic-version-checks)
   * [etcd & Consul Lease-Based Locks](#42-etcd--consul-lease-based-locks)
5. [Comparative Trade-offs Matrix](#5-comparative-trade-offs-matrix)
6. [Leader Election: Split-Brain & Consensus](#6-leader-election-split-brain--consensus)
   * [The Split-Brain Scenario](#61-the-split-brain-scenario)
   * [Consensus-Based Leader Election (Raft & Paxos)](#62-consensus-based-leader-election-raft--paxos)
7. [Classical Election Algorithms](#7-classical-election-algorithms)
   * [The Bully Algorithm](#71-the-bully-algorithm)
   * [The Ring-Based Election Algorithm](#72-the-ring-based-election-algorithm)
8. [Production-Grade Go Implementation](#8-production-grade-go-implementation)
9. [System Design Interview Cheat Sheet](#9-system-design-interview-cheat-sheet)

---

## 1. The Distributed Lock Problem: Synchronization at Scale

A distributed lock guarantees that only one node in a cluster can access a critical section or execute a specific task at any given moment. To be considered correct, a distributed lock must satisfy three mathematical properties:

```
                            ┌─────────────────────────────────┐
                            │ Distributed Lock Guarantees     │
                            └────────────────┬────────────────┘
                                             │
             ┌───────────────────────────────┼───────────────────────────────┐
             ▼                               ▼                               ▼
    ┌─────────────────┐             ┌─────────────────┐             ┌─────────────────┐
    │  1. Safety      │             │  2. Liveness A  │             │  3. Liveness B  │
    │(Mutual Exclusion)             │ (Deadlock-Free) │             │ (Fault-Tolerant)│
    └─────────────────┘             └─────────────────┘             └─────────────────┘
```

---

### 1.1 Mutual Exclusion (Safety)
At any point in time, only **one client** can hold the lock. If Client A holds the lock, Client B must not be able to acquire it until Client A releases it or it expires.

---

### 1.2 Deadlock-Free Operations (Liveness A)
Even if a client acquires a lock and subsequently crashes, hangs in a Garbage Collection (GC) pause, or experiences a network partition, the lock **must eventually be released** so that other nodes can acquire it. This is typically achieved via a Time-To-Live (TTL) lease mechanism.

---

### 1.3 Fault Tolerance (Liveness B)
The locking infrastructure must not represent a Single Point of Failure (SPOF). If the locking coordinator or cluster loses some of its nodes, clients must still be able to acquire and release locks. This requires running distributed coordination clusters (such as Redis clusters or ZooKeeper/etcd ensembles) rather than a single database instance.

---

## 2. Redis-Based Distributed Locks: Speed vs. Safety

Redis is frequently used for distributed locks due to its sub-millisecond read/write performance. However, because Redis uses asynchronous replication under the hood, building a highly consistent distributed lock on top of it is complex.

---

### 2.1 Single-Instance Redis Lock Recipe

The most basic distributed lock on a single Redis instance is implemented using atomic key operations:

#### 1. Acquiring the Lock
To acquire the lock, a client sends a `SET` command with the parameters `NX` (Not-Exists, which guarantees key insertion only if it does not already exist) and `PX` (Expiration in milliseconds, which guarantees lock release in case of client crash):

```redis
SET resource_lock "unique_token_uuid" NX PX 30000
```

> [!IMPORTANT]
> The value **must** be a cryptographically secure random token (e.g., a UUID), unique to each client instance. It cannot be static. This prevents a client from accidentally releasing a lock acquired by another client due to execution delays (described below).

#### 2. Releasing the Lock (The Unlock Race Condition)
A naive approach would simply call `DEL resource_lock`. However, this introduces a severe race condition:

```
Client A                          Redis                          Client B
   │                                │                               │
   ├─ SET lock val_A NX PX 100 ────►│                               │
   │  (Acquires Lock)               │                               │
   │                                │                               │
   │  [Client A Pauses / GC]        │                               │
   │  (TTL Expires on Redis)        │                               │
   │                                │◄── SET lock val_B NX PX 100 ──┤
   │                                │    (Acquires Lock)            │
   │                                │                               │
   │  [Client A Resumes]            │                               │
   ├─ DEL lock (Stops GC) ─────────►│                               │
   │  (Accidentally deletes         │                               │
   │   Client B's lock!)            │                               │
   │                                │                               │
   │                                │◄── [Client B is exposed to] ──┤
   │                                │    [concurrent writes!]       │
```

To prevent this, the release operation must verify that the token currently stored in Redis matches the token held by the client trying to release the lock. This check-and-delete must be executed **atomically** using a Redis Lua script:

```lua
-- Lua script to release a lock atomically
if redis.call("get", KEYS[1]) == ARGV[1] then
    return redis.call("del", KEYS[1])
else
    return 0
end
```

Because Redis runs scripts single-threaded, no other command can execute between the verification (`get`) and the deletion (`del`).

---

### 2.2 The Redlock Algorithm (Multi-Master Locking)

A single Redis instance is an SPOF. If it crash-fails, locking ceases. If we introduce replica nodes, replication is asynchronous, which violates **Mutual Exclusion**:

1. Client A acquires the lock on the Redis Primary.
2. The Primary crashes before replicating the lock key to the Replica.
3. The Replica is promoted to Primary.
4. Client B requests the same lock. It is granted because the new Primary has no record of it. Mutual exclusion is violated.

To solve this, Salvatore Sanfilippo (Redis creator) designed **Redlock**. Redlock runs across $N$ (typically 5) fully independent Redis primary nodes (no replication links).

#### Redlock Acquisition Steps:
For a client to acquire a lock:
1. It records the current timestamp $T_1$.
2. It attempts to acquire the lock on all $N$ instances sequentially, using the same key name and unique random value, with a small timeout (e.g., 5-50ms) per node. This prevents the client from blocking too long on a dead node.
3. The client computes the total time spent acquiring the lock: $T_{elapsed} = T_{now} - T_1$.
4. The lock is successfully acquired **if and only if**:
   * The client acquired the lock on a **majority** (at least $\lfloor N/2 \rfloor + 1$, e.g., 3 out of 5) of instances.
   * The total acquisition time $T_{elapsed}$ is less than the lock validity time $TTL$.
5. **Adjusted TTL:** The actual remaining lease time of the lock is set to:
   $$\text{Validity Time} = \text{Initial TTL} - T_{elapsed} - \delta$$
   *(where $\delta$ is a small compensation factor for clock drift, usually a few milliseconds).*
6. If the client fails to acquire the lock (e.g., due to failure to secure a majority or negative validity time), it initiates an immediate release (via Lua unlock) on **all** instances, including the ones it failed to lock.

---

### 2.3 The Martin Kleppmann vs. Salvatore Sanfilippo Debate

The Redlock algorithm was subjected to a thorough safety critique by distributed systems researcher Martin Kleppmann. This debate highlights the challenges of building consistent state on top of AP systems.

```
       [ Client A ]                       [ Redis Cluster ]
            │                                     │
   Acquires Redlock (3/5)                         │
            │                                     │
   ┌────────┴────────┐                            │
   │  Garbage        │                            │
   │  Collection     │                            │
   │  Pause (STW)    │                            │
   └────────┬────────┘                            │
            │ (Lock TTL Expires on Redis)         │
            │                               [ Client B ]
            │                                     │
            │                              Acquires Redlock (3/5)
            │                                     │
   Write to Storage ──────────────────────────────┼─────► (CONCURRENT WRITES!)
            │                                     │
```

#### Kleppmann's Core Arguments:
1. **Clock Drift Vulnerability:** Redlock relies on physical system clocks to expire leases. In distributed environments, clocks do not step uniformly. NTP synchronization can jump clock times backward/forward or drift significantly due to hardware temperature. If Node 3's clock runs too fast, its lock key will expire early, allowing another client to acquire a majority lock while Client A still thinks it holds it.
2. **Process Pauses (GC/STW):** If Client A acquires the lock, and then enters a long Stop-the-World (STW) garbage collection phase or a VM migration pause, its lease will expire on the Redis nodes. During this pause, Client B acquires the lock. When Client A wakes up, it proceeds to write to shared storage, unaware that its lock has expired.
3. **The Solution (Fencing Tokens):** Kleppmann argued that a distributed lock is insufficient for safety unless the downstream database/storage supports **Fencing Tokens**. When a lock is granted, the lock coordinator issues an incrementing token (e.g., ID=83). Every write to storage must include this token. If a write with ID=82 arrives after ID=83, the storage engine rejects it.

#### Sanfilippo's Counter-Arguments:
1. **Monotonic Clocks:** Redlock implementations can utilize monotonic system clocks (which do not jump backward) to track duration.
2. **Fencing is a storage problem, not a lock problem:** If your storage engine supports fencing tokens, you have a strong sequence barrier. But for storage engines that do not, the lock must be as reliable as possible.
3. **System Configuration Tuning:** Process pauses must be monitored. If GC pauses are larger than the lock TTL, the system is misconfigured. You should set the lock TTL significantly higher than expected GC duration and system latency.

---

## 3. ZooKeeper-Based Distributed Locks: Strong Consistency (CP)

Unlike Redis, Apache ZooKeeper is built specifically for distributed coordination. It uses the Paxos-like **Zab (ZooKeeper Atomic Broadcast)** consensus protocol. ZooKeeper is a **CP system** under the CAP theorem, prioritizing Consistency over Availability.

---

### 3.1 Ephemeral Nodes & Session State

ZooKeeper stores data in a hierarchical tree of nodes called **ZNodes**. ZNodes can be:
* **Persistent:** Exist until explicitly deleted.
* **Ephemeral:** Tied to the client session. If the client socket disconnects or fails to send a heartbeat (within a timeout window), ZooKeeper automatically deletes the node.

This ephemeral property is the foundation of ZooKeeper locks. If a client holding a lock crashes, the network session times out, the ephemeral ZNode is automatically cleaned up, and the lock is released—preventing deadlocks.

---

### 3.2 The Lock Recipe & Herd Effect Mitigation

A naive ZooKeeper lock implementation would have all clients try to create the exact same node `_locknode_`. The first one succeeds, and all other clients write a "watch" on `_locknode_` to notify them when it is deleted. 

This causes the **Herd Effect**: when the node is deleted, ZooKeeper broadcasts a notification to *all* waiting clients. Hundreds of clients will simultaneously wake up, execute a read/write storm, and hammer the ZooKeeper cluster to create the node. Only one will succeed, and the rest will go back to sleep. This wastes network bandwidth and CPU.

#### The Correct Recipe (Avoid Herd Effect):
To avoid the Herd Effect, ZooKeeper uses **Ephemeral Sequential** nodes:

```
                  /lock_directory
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
   lock-00000001    lock-00000002    lock-00000003
   (Owner: Client A)(Owner: Client B)(Owner: Client C)
        │                │
        └─────── Watch ──┘
```

1. **Lock Directory:** A persistent parent node is created: `/locks`.
2. **Sequential Creation:** A client wishing to acquire the lock creates an **Ephemeral Sequential** node under the parent: `/locks/lock-`. ZooKeeper automatically appends a monotonically increasing sequence number (e.g., `/locks/lock-0000000001`).
3. **Check Queue:** The client retrieves the list of all children of `/locks`.
4. **Acquisition Check:**
   * If the node created by this client has the **lowest sequence number** in the list, the client successfully holds the lock.
   * If it does **not** have the lowest number, the client does not hold the lock.
5. **Targeted Watch:** Instead of watching the lock holder directly, the client sets a watcher *only* on the node with the **sequence number immediately preceding its own**.
   * *Example:* The client that created `/locks/lock-0000000002` sets a watch exclusively on `/locks/lock-0000000001`.
6. **Execution/Release:** When the preceding node is deleted (either because the process finished and deleted it, or its session crashed), the client gets a ZooKeeper event. It checks the queue again. Since it now has the lowest sequence, it takes the lock.

---

## 4. Relational Database and etcd/Consul Lease Locks

For systems that already run relational databases or lightweight key-value consensus stores, alternative lock designs are viable.

---

### 4.1 Pessimistic DB Locks & Optimistic Version Checks

#### 1. Pessimistic RDBMS Lock
A client inserts a row into a table to act as a lock. To prevent duplicate executions, the table has a unique index constraint:

```sql
-- Acquire Lock
INSERT INTO distributed_locks (lock_name, acquired_at, expires_at) 
VALUES ('payment_processing', NOW(), NOW() + INTERVAL '10 SECOND') 
ON CONFLICT (lock_name) DO NOTHING;
```

If the row is inserted, the lock is acquired. To release it:
```sql
DELETE FROM distributed_locks WHERE lock_name = 'payment_processing';
```
*Deadlock Prevention:* Background workers must poll and prune expired records where `expires_at < NOW()`.

#### 2. RDBMS Row Locking (`SELECT FOR UPDATE`)
If you are modifying a database record inside a transaction:
```sql
BEGIN TRANSACTION;
SELECT balance FROM accounts WHERE account_id = 42 FOR UPDATE;
-- Performs modifications...
COMMIT;
```
This blocks other transactions trying to read/write to account 42. While highly safe, database-level locking holds database connections open for the duration of the external process, which will quickly exhaust connection pools at scale.

---

### 4.2 etcd & Consul Lease-Based Locks

Consul and etcd are CP stores utilizing Raft consensus. They coordinate locks using **Leases** and **TTL Sessions**:

1. **Lease Allocation:** A client creates a lease with a TTL (e.g., 10 seconds). The consensus cluster responds with a Lease ID.
2. **Key Binding:** The client writes a key-value pair tied to that Lease ID: `PUT /locks/process_key "client_uuid" --lease=0f3b201a`.
3. **Heartbeat Keep-Alive:** The client must run a background loop to constantly refresh/extend the lease before the TTL expires.
4. **Fail-Safe Release:** If the client crashes, the heartbeat loop terminates. The lease expires, and etcd automatically deletes the key `/locks/process_key`, allowing other nodes to acquire the lock.

---

## 5. Comparative Trade-offs Matrix

| Criteria | Redis (Single/Redlock) | ZooKeeper (Ensemble) | etcd / Consul | Relational DB (Postgres) |
| :--- | :--- | :--- | :--- | :--- |
| **CAP Classification** | AP / Highly Available | CP / Strongly Consistent | CP / Strongly Consistent | ACID / Consistent |
| **Throughput Speed** | Extremely High (Sub-ms) | Moderate | Moderate to High | Low to Moderate |
| **Consensus Protocol**| None (Async Replication) | Zab (Paxos-like) | Raft | Write-Ahead Log / Raft |
| **Deadlock Safety** | Lease TTL (Time-dependent) | Ephemeral Session (Heartbeat)| Lease TTL & Session | Manual Pruning / Connection Drop |
| **Complexity** | Simple (Single Node) / Complex (Redlock) | High (requires JVM cluster) | Moderate | Very Low (if already in use) |
| **Fencing Support** | No (requires external sequence) | Yes (Txn / Version numbers) | Yes (Mod revision number) | Yes (Auto-increment IDs) |

---

## 6. Leader Election: Split-Brain & Consensus

Leader election is the process of choosing a single coordinator node in a cluster to handle scheduling, balance work, write data, or orchestrate workers.

---

### 6.1 The Split-Brain Scenario

In a distributed cluster, nodes monitor each other via network heartbeats. If a network partition occurs, the cluster can break into two isolated sub-clusters. 

```
               [ Active Leader: Node 1 ]
                          │
               =========================   Network Partition (Split-Brain)
                          │
         ┌────────────────┴────────────────┐
         ▼                                 ▼
   [ Cluster A ]                     [ Cluster B ]
   (Nodes 2 & 3)                     (Nodes 4 & 5)
         │                                 │
   No heartbeats from Node 1.       No heartbeats from Node 1.
   "We need to elect a leader!"     "We need to elect a leader!"
         │                                 │
   Elects Node 2                     Elects Node 4
         ▼                                 ▼
   🚨 Node 2 accepts writes.        🚨 Node 4 accepts writes.
```

If both sub-clusters elect their own leader, the system enters a **Split-Brain** state: two nodes act as the master simultaneously. Both write conflicting data to database backends or external storage, corrupting the system state.

#### Mitigating Split-Brain via Quorum:
To prevent split-brain, election algorithms enforce a **Quorum Rule**: a leader can only be elected—and remain leader—if it has the backing of a **strict majority of the entire cluster**:

$$\text{Quorum} \ge \left\lfloor \frac{N}{2} \right\rfloor + 1$$

In the partition diagram above:
* Total nodes $N = 5 \implies \text{Quorum} = 3$.
* Cluster A has 2 nodes. It cannot form a majority $\implies$ No leader can be elected here.
* Cluster B has 2 nodes. It cannot form a majority $\implies$ No leader can be elected here.
* The system halts modifications rather than allowing partition conflicts, guaranteeing consistency.

---

### 6.2 Consensus-Based Leader Election (Raft & Paxos)

Consensus protocols have leader election baked directly into their state machine flows.

#### The Raft Election Protocol:
Raft divides time into arbitrary length **Terms** (represented by increasing integers). Raft nodes exist in one of three states: **Follower**, **Candidate**, or **Leader**.

```
             ┌─────────────────────────┐
             │        Follower         │
             └───────────┬─────────────┘
                         │ (Times out on heartbeats)
                         ▼
             ┌─────────────────────────┐
             │        Candidate        │◄──────────┐
             └───────────┬─────────────┘           │ (Split vote, term increment)
                         │                         │
            ┌────────────┴────────────┐            │
            ▼                         ▼            │
     Votes from majority?      No votes / Split? ──┘
            │
            ▼
     ┌──────────────┐
     │    Leader    │
     └──────────────┘
```

1. **Heartbeats:** The Leader periodically sends `AppendEntries` RPCs (heartbeats) to all Followers.
2. **Election Timeout:** Followers reset their random election timeout (typically 150ms-300ms) upon receiving a heartbeat.
3. **Transition to Candidate:** If a Follower's election timeout expires without a heartbeat, it assumes the leader has failed. It increments its term counter, transitions to Candidate, votes for itself, and broadcasts `RequestVote` RPCs.
4. **Voting Rules:**
   * Nodes vote on a first-come, first-served basis per term.
   * A node will only vote for a Candidate if the Candidate's log is **at least as up-to-date as its own** (ensuring the leader holds all committed entries).
5. **Winning:** If a Candidate receives votes from a majority of nodes in the cluster, it becomes the Leader and immediately broadcasts heartbeats to stop other elections.
6. **Split Votes Mitigation:** If multiple Followers become Candidates simultaneously, votes may split evenly (e.g., in a 4-node cluster, two nodes get 2 votes each). No candidate gets a majority. The election times out, a new term begins, and the randomized timeouts ensure one node times out first and wins the election.

---

## 7. Classical Election Algorithms

In systems where a full consensus state machine is not required, classic distributed algorithms are used.

---

### 7.1 The Bully Algorithm

The Bully Algorithm assumes that every node in the cluster has a unique, comparable integer ID. The node with the **highest ID** is elected leader. When a node detects that the leader is dead, it "bullies" lower-ID nodes to assert its authority.

#### The Messages:
* **Election Message:** Sent to announce an election.
* **Answer (OK) Message:** Sent to respond to an election message.
* **Coordinator Message:** Sent to announce the winner of the election.

```
       [ Node 1 ]             [ Node 2 ]             [ Node 3 ]             [ Node 4 ]
           │                      │                      │                      │
           │ (Detects Leader dead)│                      │                      │
           ├─ ELECTION ──────────►├─ ELECTION ──────────►├─ ELECTION ──────────►│ (Dead)
           │                      │                      │                      │
           │◄─ OK ────────────────┤                      │                      │
           │                      ├─ ELECTION ──────────►├─ ELECTION ──────────►│ (Dead)
           │                      │                      │                      │
           │                      │◄─ OK ────────────────┤                      │
           │                      │                      ├─ ELECTION (Timeout)─►│ (Dead)
           │                      │                      │                      │
           │                      │                      ├─ COORDINATOR (Node 3)│
           │◄─────────────────────┼──────────────────────┤                      │
           │                      │◄─────────────────────┤                      │
```

#### The Execution Flow:
1. Node $P$ detects the leader has crashed (no heartbeats).
2. Node $P$ broadcasts an **Election** message to all nodes with **higher IDs** ($Q > P$).
3. If no nodes respond within a timeout window, Node $P$ wins and broadcasts a **Coordinator** message to all nodes, declaring itself the leader.
4. If a higher node $Q$ receives the message, it responds with an **OK (Answer)** message to Node $P$. Node $P$ steps down and waits for $Q$ to complete the election.
5. Node $Q$ then initiates its own election by broadcasting to nodes with even higher IDs.
6. This propagates until the highest active node wins and broadcasts the Coordinator message.

---

### 7.2 The Ring-Based Election Algorithm

The Ring-Based Election Algorithm organizes nodes in a logical ring topology. Every node knows its successor node on the ring.

```
           [ Node 1 ] ──► [ Node 2 ] ──► [ Node 3 ] (Dead)
                ▲                               │
                │                               ▼
                └───────────────────────── [ Node 4 ]
```

1. When a node detects the leader is dead, it creates an **Election Message** containing its own ID and sends it to its active successor on the ring.
2. If the successor is unresponsive, it skips to the next node down the ring.
3. As the message circulates, each active node appends its own ID to the message's list and passes it along.
4. When the message returns to the initiator (the node sees its own ID at the start of the list):
   * The initiator identifies the **highest ID** in the list.
   * It replaces the message type with a **Coordinator Message** containing the identity of the new leader.
   * The Coordinator message is circulated around the ring once more to inform all nodes of the new leader.

---

## 8. Production-Grade Go Implementation

Below is a thread-safe, production-grade Go implementation of a **Redis-based Distributed Lock** using the `go-redis` library. It implements:
* Lock acquisition with atomic uniqueness verification (`SET NX PX`).
* Dynamic retry loop with random jitter back-off.
* Lock release utilizing atomic Lua script execution.
* Context propagation for cancellation.

```go
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"fmt"
	"time"

	"github.com/go-redis/redis/v8"
)

var (
	ErrLockAcquisitionTimeout = errors.New("could not acquire lock: timeout reached")
	ErrLockNotHeld            = errors.New("lock cannot be released: token mismatch or lock expired")
)

// RedisLock represents a client-owned distributed lock instance
type RedisLock struct {
	client *redis.Client
	key    string
	token  string
	ttl    time.Duration
}

// NewRedisLock creates a lock structure with a unique token value
func NewRedisLock(client *redis.Client, key string, ttl time.Duration) (*RedisLock, error) {
	token, err := generateRandomToken()
	if err != nil {
		return nil, fmt.Errorf("failed to generate lock token: %w", err)
	}
	return &RedisLock{
		client: client,
		key:    key,
		token:  token,
		ttl:    ttl,
	}, nil
}

// Acquire attempts to gain lock ownership. It blocks and retries using exponential back-off
// with jitter until context deadline is reached.
func (rl *RedisLock) Acquire(ctx context.Context, timeout time.Duration) error {
	deadline := time.Now().Add(timeout)
	baseDelay := 10 * time.Millisecond
	maxDelay := 200 * time.Millisecond

	for {
		// Attempt to acquire lock key with NX (not exist) and TTL (expiration)
		success, err := rl.client.SetNX(ctx, rl.key, rl.token, rl.ttl).Result()
		if err == nil && success {
			return nil // Lock successfully acquired
		}

		if time.Now().After(deadline) {
			return ErrLockAcquisitionTimeout
		}

		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-time.After(sleepDelay(baseDelay, maxDelay)):
			// Exponential back-off propagation
			baseDelay = baseDelay * 2
			if baseDelay > maxDelay {
				baseDelay = maxDelay
			}
		}
	}
}

// Release deletes the lock key from Redis only if the unique token matches
func (rl *RedisLock) Release(ctx context.Context) error {
	// Atomic check-and-delete script
	luaScript := `
		if redis.call("get", KEYS[1]) == ARGV[1] then
			return redis.call("del", KEYS[1])
		else
			return 0
		end
	`

	result, err := rl.client.Eval(ctx, luaScript, []string{rl.key}, rl.token).Result()
	if err != nil {
		return fmt.Errorf("failed to run lock release script: %w", err)
	}

	status, ok := result.(int64)
	if !ok || status != 1 {
		return ErrLockNotHeld
	}

	return nil
}

// helper function to generate random bytes for unique value identification
func generateRandomToken() (string, error) {
	bytes := make([]byte, 16)
	if _, err := rand.Read(bytes); err != nil {
		return "", err
	}
	return hex.EncodeToString(bytes), nil
}

// helper function to generate sleep delay with jitter to prevent herd stampede
func sleepDelay(base, max time.Duration) time.Duration {
	factor := time.Duration(time.Now().UnixNano() % 100)
	jitter := (base * factor) / 100
	delay := base + jitter
	if delay > max {
		return max
	}
	return delay
}
```

---

## 9. System Design Interview Cheat Sheet

When asked to design a system requiring distributed locks or leader election, follow this blueprint:

1. **Clarify Safety Requirements:**
   * Is it a **Strict Correctness (CP)** system (e.g., money transactions, stock count)? Use **ZooKeeper**, **etcd**, or **relational DB transaction locking**.
   * Is it an **Efficiency/Speed (AP)** system (e.g., preventing duplicate heavy report-generation emails)? Use **Redis (Redlock)**.
2. **Handle Client Pause Issues:**
   * Always explain that GC pauses or network delays can make a client proceed *after* their lock has expired.
   * Introduce **Fencing Tokens** (version numbers, transaction IDs) to guarantee downstream databases reject stale client writes.
3. **Address Split-Brain Scenarios:**
   * Never run consensus-based synchronization with an even number of nodes. Always use an odd count ($3, 5, 7$) to ensure clear majority voting.
   * Explain the math: a cluster of size $N$ can tolerate $F$ failures where $N = 2F + 1$.
4. **Herd Effect Prevention:**
   * In ZooKeeper questions, explain why sequential nodes with a pointer to the preceding node is superior to everyone watching a single lock node.
5. **Heartbeat/Session Leases:**
   * Explain how client heartbeats maintain leases, and that timeout configuration represents a trade-off between fast crash recovery and resilience against transient network drops.
