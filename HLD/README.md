# 🌐 High-Level Design (HLD) Master Roadmap

Welcome to the HLD section of your system design journey! While LLD was about writing clean, thread-safe, and object-oriented code, HLD is about stitching independent systems together to scale, tolerate failures, and perform under heavy load.

---

## 📑 HLD Core Pillars & Syllabus

We will cover HLD by dividing it into key architectural pillars. Here is the recommended sequence:

### 1. [x] Scale & Load Balancing (`HLD/Scalability/`)
* **Vertical vs. Horizontal Scaling**
* **Load Balancers:** Algorithms (Round Robin, Least Connections, IP Hash), Layer 4 vs. Layer 7.
* **Reverse Proxies vs. API Gateways:** Rate limiting, authentication, SSL termination.
* **Resource:** [Scalability & Load Balancing Master Guide](file:///d:/system_design/HLD/Scalability/01_Scalability_and_Load_Balancing.md)

### 2. [x] Networking & Communication Protocols (`HLD/Networking/`)
* **HTTP/1.1 vs HTTP/2 vs HTTP/3**
* **WebSockets vs. SSE (Server-Sent Events) vs. Long Polling**
* **gRPC vs. REST vs. GraphQL**
* **Resource:** [Networking & Communication Protocols Master Guide](file:///d:/system_design/HLD/Networking/01_HTTP_APIs_DNS_LoadBalancing.md)

### 3. [x] Databases & Storage Engines (`HLD/Databases/`)
* **SQL vs. NoSQL**: Concepts & classification.
* **Database Indexing**: B+ Trees vs. LSM Trees.
* **Replication & Consensus**: Master-Slave, Quorum, lag anomalies.
* **Partitioning & Sharding**: Sharding keys, Consistent Hashing.
* **ACID vs. BASE**: Concurrency anomalies & transactions.
* **Object Storage vs. Block/File Storage**: AWS S3 vs. EBS.
* **Resources:**
  * [Databases & Storage Engines Master Guide](file:///d:/system_design/HLD/Databases/01_Databases_and_Storage_Engines.md)
  * [Object Storage vs. Block/File Storage Deep Dive](file:///d:/system_design/HLD/Databases/06_Object_Storage_vs_Block_Storage.md)

### 4. [x] Caching Strategies (`HLD/Caching/`)
* **Eviction Policies**: LRU, LFU, FIFO, TTL.
* **Write Policies**: Write-Through, Write-Around, Write-Back.
* **Failure Mitigations**: Cache Penetration, Avalanche, Stampede.
* **Resource:** [Caching Strategies Master Guide](file:///d:/system_design/HLD/Caching/01_Caching_Strategies.md)

### 5. [x] Asynchronous Messaging & Event-Driven Architecture (`HLD/Async_Messaging/`)
* [x] **Message Queues vs. Event Streams:** RabbitMQ vs. Apache Kafka.
* [x] **Pub-Sub Pattern**
* [x] **Backpressure, Delivery Guarantees:** At-least-once, At-most-once, Exactly-once.
* [x] **CQRS & Event Sourcing:** Command Query Responsibility Segregation, read/write segregation, event store replaying.
* **Resources:**
  * [Message Queues, Pub/Sub & Log-Based Event Streams Master Guide](file:///d:/system_design/HLD/Async_Messaging/01_Queues_PubSub_Streams.md)
  * [Delivery Guarantees & Dead Letter Queue (DLQ) Master Guide](file:///d:/system_design/HLD/Async_Messaging/02_Delivery_Guarantees_DLQ.md)
  * [CQRS & Event Sourcing Master Guide](file:///d:/system_design/HLD/Async_Messaging/03_CQRS_Event_Sourcing.md)

### 6. [x] Distributed System Fundamentals (`HLD/Distributed_Systems/`)
* **CAP Theorem & Consistency Models**
  * **Resource:** [CAP Theorem & Consistency Models Master Guide](file:///d:/system_design/HLD/Distributed_Systems/01_CAP_Theorem_Consistency.md)
* **Consistent Hashing** (The math behind horizontal scaling).
* **Distributed Transactions:** 2-Phase Commit (2PC), Saga Pattern.
  * **Resource:** [Distributed Transactions Master Guide](file:///d:/system_design/HLD/Distributed_Systems/05_Distributed_Transactions.md)
* **Rate Limiters:** Token Bucket, Leaky Bucket, Sliding Window.
  * **Resource:** [Rate Limiting Algorithms Master Guide](file:///d:/system_design/HLD/Scalability/03_Rate_Limiting_Algorithms.md)
* **Distributed Unique ID Generators:** Snowflake ID, UUID.
  * **Resource:** [Distributed Unique ID Generators Master Guide](file:///d:/system_design/HLD/Distributed_Systems/04_Distributed_Unique_ID_Generators.md)
* **Distributed Locks & Leader Election:** Mutual exclusion, Redlock algorithm, ZooKeeper ephemeral sequential nodes, and consensus-based election.
  * **Resource:** [Distributed Locks & Leader Election Master Guide](file:///d:/system_design/HLD/Distributed_Systems/03_Distributed_Locks_Leader_Election.md)
* **Distributed Search & Indexing**: Inverted indexes, document storage, Elasticsearch basics.
  * **Resource:** [Distributed Search & Indexing Master Guide](file:///d:/system_design/HLD/Distributed_Systems/06_Distributed_Search_Indexing.md)
* **Bloom Filters**: Probabilistic data structure, false positive calculations, and database/cache optimizations.
  * **Resource:** [Bloom Filters Master Guide](file:///d:/system_design/HLD/Distributed_Systems/07_Bloom_Filters.md)

### 7. [ ] Capacity Planning & Math (`HLD/Capacity_Planning/`)
* **Back-of-the-envelope estimation:** QPS, Bandwidth, Storage, Memory math.
  * **Resource:** [Capacity Planning Master Guide](file:///d:/system_design/HLD/Capacity_Planning/01_Back_of_Envelope_Math.md)

### 8. [ ] Security (`HLD/Security/`)
* **Authentication & Authorization**: Session vs. JWT token architecture, OAuth 2.0 delegation flow.

### 9. [ ] Case Studies (`HLD/Case_Studies/`)
Applying all concepts to design:
* **Design a URL Shortener (TinyURL)**
* **Design a Chat System (WhatsApp)**
* **Design a Video Streaming Platform (Netflix)**
* **Design an E-Commerce / Flash Sale System (Flipkart/Amazon)**
* **Design a Ride-Hailing App (Uber/Ola)**

---

## 🚀 How We Will Learn
1. **Interactive Concept Discussion:** We will pick one topic (e.g., Load Balancers or Consistent Hashing), break down the core algorithms/math, and document it beautifully.
2. **Deep Dives & Visualizations:** We will use diagrams to explain how requests flow through these systems.
3. **Q&A & Practice:** I will grill you on edge cases (e.g., *"What happens if a DB shard dies during consistent hashing?"*).
