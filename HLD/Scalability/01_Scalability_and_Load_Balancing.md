# ⚖️ Scalability & Load Balancing: The Core Architecture

When moving from a single server running a codebase to a system serving millions of concurrent requests, you transition from **managing threads and memory** (LLD) to **managing network flows, resource allocation, and distributed consensus** (HLD). 

This guide is an exhaustive, production-grade deep dive into the engineering principles of **Scalability** and **Load Balancing**.

---

## 📑 Table of Contents

1. [Architectural Scalability: Scale-Up vs. Scale-Out](#1-architectural-scalability-scale-up-vs-scale-out)
2. [The Load Balancer: Deep Dive & Anatomy](#2-the-load-balancer-deep-dive--anatomy)
3. [Load Balancing Algorithms: Math, Edge Cases, & Failures](#3-load-balancing-algorithms-math-edge-cases--failures)
4. [Layer 4 vs. Layer 7 Load Balancing: Packet-Level Analysis](#4-layer-4-vs-layer-7-load-balancing-packet-level-analysis)
5. [Reverse Proxies vs. API Gateways: Structural Patterns](#5-reverse-proxies-vs-api-gateways-structural-patterns)
6. [System Resilience: High Availability (HA) & Failover Models](#6-system-resilience-high-availability-ha--failover-models)
7. [Production Configurations (Nginx & HAProxy Examples)](#7-production-configurations-nginx--haproxy-examples)
8. [High-Level Design Interview Cheat Sheet](#8-high-level-design-interview-cheat-sheet)

---

## 1. Architectural Scalability: Scale-Up vs. Scale-Out

Scalability is a system's ability to handle increased load by adding resources. There are two primary dimensions of scalability: **Vertical Scaling (Scaling Up)** and **Horizontal Scaling (Scaling Out)**.

```
       VERTICAL SCALING (Scale Up)               HORIZONTAL SCALING (Scale Out)
     
        ┌───────────────────────┐                 ┌───────┐   ┌───────┐   ┌───────┐
        │                       │                 │       │   │       │   │       │
        │                       │                 │Server1│   │Server2│   │Server3│
        │      Giant Server     │                 │ (1x)  │   │ (1x)  │   │ (1x)  │
        │   (64 Core, 512GB)    │                 └───────┘   └───────┘   └───────┘
        │                       │                     ▲           ▲           ▲
        └───────────────────────┘                     └─────┬─────┴───────────┘
                                                            │
                                                     [ Load Balancer ]
```

### 1.1 Vertical Scaling (Scale Up)
Vertical scaling means adding more compute capacity (CPU, RAM, Storage, or Network Bandwidth) to a single machine.

#### Advantages:
* **No Software Changes:** No distributed database sharding, session replication, or network coordination needed. The application treats it as a single node.
* **Low Network Latency:** Inter-process communication happens within the same memory bus or kernel space. No network serialization (JSON/gRPC overhead).
* **Strong Consistency:** Easier to maintain transactions (ACID properties) because there's only one database engine instance.

#### Disadvantages & Structural Failure Points:
* **Hard Hardware Limits:** You eventually hit physical boundaries (e.g., maximum RAM slots on a motherboard, PCIe lane limits).
* **Single Point of Failure (SPOF):** If the OS kernel panics, or the power supply unit fails, 100% of your system goes offline.
* **Non-Linear Pricing:** High-end enterprise servers (e.g., 256 cores, 2TB RAM) do not cost 4x of a 64-core server; they cost 10x to 20x more due to specialized architectures.

---

### 1.2 Horizontal Scaling (Scale Out)
Horizontal scaling means adding more machines (nodes) to the resource pool.

#### Advantages:
* **Elasticity:** Nodes can be dynamically spun up or terminated based on incoming traffic volume (Auto-scaling).
* **Fault Tolerance:** If a node crashes, the system survives. The traffic routing layer shifts load to remaining healthy nodes.
* **Linear Cost Scaling:** You can use cheap commodity hardware (e.g., AWS EC2 spot instances).

#### Disadvantages & Architectural Challenges:
* **Distributed State Management:** Local memory storage (e.g., in-memory sessions) becomes useless. You need stateless servers and a external shared storage layer (Redis, Database).
* **Network Overhead:** Data must travel over the network, introducing serialization/deserialization costs and packet latencies.
* **Eventual Consistency:** Syncing data across multiple database nodes introduces the replication lag problem, forcing trade-offs under the **CAP Theorem**.

---

### 1.3 How Scale-Up & Scale-Out Fail (Real-World Case Studies)
* **The Scale-Up Disaster (Robinhood 2020 Outage):** During unprecedented stock trading volume, Robinhood's single large database machine hit CPU exhaustion. Because they hadn't sharded horizontally, they couldn't quickly add a second write-database. The system remained down for a full trading day.
* **The Scale-Out Complexity (Microservice Storm):** When a major travel portal horizontally scaled their checkout service to 500 instances, they saturated their central DB connection pool. Each app instance established 20 database connections ($500 \times 20 = 10,000$ open connections), causing the database to crash. **Solution:** Connection pooling proxies (like PgBouncer).

---

## 2. The Load Balancer: Deep Dive & Anatomy

A Load Balancer (LB) is a dedicated device or software service that acts as a traffic cop, routing client requests across all backend servers capable of fulfilling them.

### 2.1 Where does the Load Balancer sit?
Load balancing is applied at multiple entry points in a modern architecture:

```
[ Client Browser ]
        │ (Public Internet)
        ▼
[ Anycast DNS / Cloudflare CDN ]
        │ 
        ▼
[ Layer 4 External Load Balancer (e.g. AWS NLB / HAProxy) ] ──► Decides which Web Server gets the TCP connection
        │
        ▼
[ Layer 7 Internal Load Balancer / Reverse Proxy (e.g. Nginx) ] ──► Decides which Microservice gets the HTTP request
        │
        ▼
[ Application Servers / Microservices ]
        │
        ▼
[ Database Load Balancer (e.g. PgBouncer / ProxySQL) ] ──► Routes reads to replicas, writes to master
```

### 2.2 Core Responsibilities of a Load Balancer
1. **Service Discovery & Registry Interaction:** Dynamically keeping track of backend IP addresses as they spin up/down.
2. **Health Checking (Active & Passive):**
   * *Active Health Check:* Sending periodic ping requests (e.g., `GET /health`) to every backend server. If a server fails $N$ consecutive times, it is removed from the rotation pool.
   * *Passive Health Check:* Observing real-time client traffic. If a server starts returning `502 Bad Gateway` or timing out on actual client requests, the LB temporarily drops it from the pool.
3. **Session Persistence (Sticky Sessions):** Routing a user's consecutive requests to the exact same server.
4. **SSL/TLS Offloading:** Handling the heavy mathematical computation of SSL handshakes at the LB level, allowing backend servers to run plain HTTP.

---

## 3. Load Balancing Algorithms: Math, Edge Cases, & Failures

Choosing the wrong load balancing algorithm can lead to hot-spotting (where one server runs at 99% CPU while others sit idle). Let's analyze the core algorithms in depth.

### 3.1 Round Robin & Weighted Round Robin
* **Round Robin:** The LB traverses the list of backend servers sequentially, sending one request to each.
  * *Mathematical Representation:* 
    $$\text{Server Index} = \text{Request Number} \pmod N$$
    where $N$ is the number of active servers.
  * *When it fails:* When servers have unequal CPU/RAM sizes, or when requests have unequal processing times (e.g., Request A takes 5ms to serve a static page, while Request B takes 500ms to run a report).
* **Weighted Round Robin:** Assigns an integer weight to each server.
  * *Example:* Server A (Weight 3), Server B (Weight 1). The sequence of routing is `A, A, A, B, A, A, A, B`.
  * *Edge Case Failure:* If 3 massive resource-intensive requests arrive in a row, they all hit Server A simultaneously, causing a temporary spike in latency.

  

---

### 3.2 Least Connections & Least Response Time
* **Least Connections:** Routes traffic to the server with the fewest active TCP/HTTP connections.
  * *Implementation:* The LB maintains an in-memory counter for each backend: `active_conn_count`. It increments the counter when routing a request, and decrements it when the response completes.
  * *Best for:* Systems where requests have highly variable completion times (e.g., chat systems, FTP transfers).
  * *Edge Case Failure (The Slow Start Problem):* When a newly rebooted, empty server joins the cluster, it has 0 connections. The LB will bombard it with hundreds of incoming connections instantly, causing it to crash before it can fully warm up its database connection pools and caches.
* **Least Response Time:** Combines the active connection count and the moving average of response latency ($T_{\text{response}}$):
  * *Formula:* 
    $$\text{Score} = \text{Active Connections} \times \text{Moving Average Latency}$$
    The server with the lowest Score gets the next request.

---

### 3.3 IP Hash (Source IP Hashing)
* **Concept:** Hashes the client's IPv4/IPv6 address and divides it by the server count.
  * *Mathematical Representation:*
    $$\text{Server Index} = \text{Hash}(\text{Client IP}) \pmod N$$
* **Why use it?** Ensures **Session Stickiness** without storing session state on the load balancer itself.
* **Why it fails (The Corporate Office / NAT Problem):**
  If 10,000 employees in a corporate building access your website, they all share a single public IP address via **NAT (Network Address Translation)**. The IP Hash algorithm will map all 10,000 users to the **exact same backend server**, completely defeating the purpose of the load balancer!

---

### 3.4 Consistent Hashing (The Advanced Scalability Solution)
When the number of servers $N$ changes (due to a server crash or scaling out), the modulo hash calculation $\text{Hash}(X) \pmod N$ completely breaks. Almost all keys map to different servers, destroying cache hit rates across your entire system.

**Consistent Hashing** maps both servers and client requests onto a circular ring (typically $2^{32}-1$ positions).

```
                 Consistent Hashing Ring (0 to 2^32 - 1)
                                
                               [Node A]
                               /      \
                             /          \
                       [Key 1]          [Node B]
                          |                |
                          \              /
                            \          /
                               [Node C]
```

1. **Hash the Servers:** Server IP addresses are hashed and placed at specific coordinates on the ring.
2. **Hash the Request Key:** The client request (or user ID) is hashed and placed on the ring.
3. **Route the Request:** Walk clockwise on the ring from the request point until you hit the first Server. That server handles the request.
4. **Impact of Scale:** If a server is added or removed, **only a fraction ($1/N$) of the keys need to be remapped**, preserving cache integrity.

> [!NOTE]
> To prevent uneven key distribution (hot-spots), consistent hashing systems use **Virtual Nodes (Vnodes)**. Each physical server is mapped to 100-200 virtual points on the ring using different hash functions (e.g., `Node-A#1`, `Node-A#2`).

---

## 4. Layer 4 vs. Layer 7 Load Balancing: Packet-Level Analysis

To understand load balancing deep-dives in interviews, you must look at how packets travel through the network interface card.

```
       LAYER 4 (Transport) LOAD BALANCING             LAYER 7 (Application) LOAD BALANCING
       
   Client                   Load Balancer         Client                   Load Balancer
     │                            │                 │                            │
     │─── TCP SYN ───────────────►│                 │─── TCP SYN ───────────────►│
     │◄── TCP SYN-ACK ────────────│                 │◄── TCP SYN-ACK ────────────│  [Handshake 1]
     │─── TCP ACK ────────────────►│                 │─── TCP ACK ────────────────►│
     │                            │                 │                            │
     │                            │                 │─── HTTP GET /index.html ──►│  [Reads Data]
     │                            │                 │                            │
     │                            │                 │                            │─── TCP SYN ────────► Backend
     │                            │                 │                            │◄── TCP SYN-ACK ──── (Handshake 2)
     │                            │                 │                            │─── TCP ACK ────────►
     │─── TCP Payload ───────────►│                 │                            │
     │    (Forwarded immediately) │                 │                            │─── HTTP GET /index ──►
```

### 4.1 Layer 4 Load Balancing (L4)
L4 load balancing operates at the transport protocol level (TCP/UDP). It does not decrypt or read application layer payloads (like HTTP headers or JSON bodies).

* **Mechanism (NAT / Direct Routing):**
  1. The client sends a TCP packet to the VIP (Virtual IP) of the load balancer.
  2. The LB reads the Source IP, Source Port, Destination IP, and Destination Port.
  3. The LB alters the Destination IP to point to one of the backend servers (DNAT) and routes the packet downstream.
  4. The connection is established **directly between the Client and the Backend Server**.
* **Advantages:**
  * High throughput (can handle millions of packets per second on minimal CPU).
  * Reduced latency (no application-level parsing or decryption delays).
  * Highly secure against L7 vulnerabilities (cannot be targeted by HTTP parsing exploits).

---

### 4.2 Layer 7 Load Balancing (L7)
L7 load balancing operates at the application layer. The load balancer acts as a reverse proxy, fully terminating the client's TCP connection and opening a *new* TCP connection to the backend server.

* **Mechanism (Reverse Proxy / Application Proxy):**
  1. Client initiates a TCP handshake with the Load Balancer.
  2. Client sends HTTP request (e.g., `GET /user/profile` containing cookies).
  3. The LB terminates the SSL/TLS session, decrypts the payload, and parses the request headers.
  4. The LB evaluates routing rules (e.g., *"If path starts with `/user`, route to User-Service"*).
  5. The LB initiates a second TCP handshake with the chosen backend server and passes the request.
* **Advantages:**
  * **Smart Routing:** Route traffic based on request attributes (cookies, device type, language headers, URL paths).
  * **Header Injection:** Inject tracking headers (like `X-Forwarded-For` or request IDs) for debugging.
  * **Intelligent Caching & Compression:** Compress responses (gzip/brotli) or cache static responses.
* **Disadvantages:**
  * High memory/CPU footprint (must maintain two active TCP sockets per connection).
  * Higher latency due to SSL decryption/re-encryption and HTTP parsing.

---

Networking layers and TCP handshakes can look very intimidating, but they are actually very simple once you look at them through real-world analogies.

Let’s break this down step-by-step: what the OSI Layers mean, what TCP SYN / ACK is, and how L4 vs. L7 load balancing works.

1. What are "Layers" anyway? (The OSI Model)
Think of the internet as a postal service. To send a letter, you write a message, put it in an envelope, write the address on the front, and hand it to a mailman who drives it to the destination.

In networking, we divide this process into Layers. The two we care about for load balancing are:

Layer 4 (Transport Layer - TCP/UDP): This is like the envelope. It only cares about Source IP/Port (who sent it) and Destination IP/Port (where is it going). It has no idea what is written inside the letter.
Layer 7 (Application Layer - HTTP/HTTPS/FTP): This is the actual letter inside the envelope. It contains the language (e.g., HTTP), the path (e.g., /login), cookies, and the request data (JSON/HTML).
2. Demystifying the TCP Handshake (SYN, SYN-ACK, ACK)
Before a client (like your browser) can send any HTTP data to a server, they must establish a reliable connection. This is done via a TCP Handshake.

Think of it like a telephone call between you (Client) and a friend (Server):

SYN (Synchronize): You dial the number and say, "Hey, can you hear me? I want to talk."
SYN-ACK (Synchronize-Acknowledge): Your friend picks up and says, "Yes, I can hear you! Can you hear me?"
ACK (Acknowledge): You say, "Yes, I can hear you too. Let's start talking!"
Only after this three-step greeting is complete can you start sending actual data (like "Please give me the login page").

3. Layer 4 Load Balancing (The Post Office Analogy)
Imagine a load balancer that operates at Layer 4.

How it works: The client sends an envelope to the Load Balancer. The LB looks only at the front of the envelope (Destination IP and Port). It does not open the envelope. It immediately changes the destination address to one of the backend servers and sends it along.
The Handshake: The TCP Handshake happens directly between the Client and the Backend Server. The Load Balancer just passes the packets back and forth without looking inside.
Client <================= (TCP Handshake) =================> Backend Server
                 [ Passed through Layer 4 LB ]
Why it's fast: Since the LB doesn't have to open, read, or decrypt the envelopes, it takes almost zero CPU. It can route millions of packets per second.
Why it's limited: It cannot route traffic based on URL paths (like /images vs /api) or cookies, because it cannot see them.
4. Layer 7 Load Balancing (The Secretary/Translator Analogy)
Imagine a load balancer that operates at Layer 7.

How it works: The Load Balancer acts like a personal secretary.
The client establishes a TCP Handshake with the Load Balancer (Handshake 1).
The client gives the HTTP request to the LB.
The LB opens the envelope, decrypts the SSL/TLS, and reads the contents. It sees: "Ah, this user is requesting a image from /images/profile.jpg."
The LB decides: "Images should go to Server B."
The LB then starts a second TCP Handshake with Server B (Handshake 2).
The LB forwards the request to Server B, gets the response, wraps it back up, and hands it to the client.
Client <─── (Handshake 1) ───► [ Layer 7 LB ] ─── (Handshake 2) ───► Backend Server
                                (Opens letter,
                                 decrypts SSL,
                                 reads URL /api)
Why it's slow: The LB has to run two separate TCP handshakes, decrypt SSL certificates, and parse HTTP text. This takes a lot of memory and CPU.
Why it's smart: It can do advanced things like path routing (/api goes to API servers, /static goes to CDN), authenticate JWTs, read cookies to keep sessions sticky, and compress data (GZIP).
💡 Summary Table for Interviews
Feature	Layer 4 (L4)	Layer 7 (L7)
Operates at	Transport level (TCP/UDP)	Application level (HTTP/HTTPS/gRPC)
Handshakes	1 Direct handshake (Client ↔ Server)	2 Separate handshakes (Client ↔ LB ↔ Server)
SSL Decryption	No (just forwards encrypted bytes)	Yes (terminates SSL at the LB)
Speed / CPU	Extremely Fast / Low CPU	Slower / High CPU
Smart Routing	No (cannot see URL paths or cookies)	Yes (can route by headers, paths, cookies)


## 5. Reverse Proxies vs. API Gateways: Structural Patterns

In a microservices architecture, placing a raw load balancer directly in front of internal databases and APIs is insecure. We use **Reverse Proxies** and **API Gateways** to act as security barriers and orchestrators.

```
                  REVERSE PROXY                                    API GATEWAY
          
           Client                                           Client
             │                                                │
             ▼                                                ▼
     ┌───────────────┐                                ┌───────────────┐
     │ Reverse Proxy │ (SSL Termination,              │  API Gateway  │ (Auth, Rate Limiting,
     │ (e.g. Nginx)  │  Static Caching)               │  (e.g. Kong)  │  Service Discovery)
     └───────────────┘                                └───────────────┘
             │                                                │
      ┌──────┼──────┐                                  ┌──────┼──────┐
      ▼      ▼      ▼                                  ▼      ▼      ▼
    App 1  App 2  App 3                             ServiceA ServiceB ServiceC
```

### 5.1 The Reverse Proxy (The Edge Gatekeeper)
A reverse proxy acts on behalf of backend servers. Clients connect to the proxy, which then fetches resources from internal servers.

#### Key Functions:
* **Obfuscation & Security:** Backend servers run in a private subnet. The reverse proxy is the only public face, hiding internal network topologies from attackers.
* **TLS/SSL Acceleration:** Offloads CPU-intensive cryptography calculations from the application servers.
* **Static File Optimization:** Direct serving of static files (HTML, images, CSS) bypassing web application runtime engines entirely (e.g., Django, Spring Boot).

---

### 5.2 The API Gateway (The Microservice Orchestrator)
An API Gateway is a specialized reverse proxy that serves as a single entry point for API consumers. It has rich programmability.

#### Core Features:
* **Authentication and Authorization:** Rather than implementing JWT verification inside 50 different microservices, the API Gateway verifies the token once at the entry point.
* **Rate Limiting / Throttling:** Restricts API consumption per client IP or API Key to prevent abuse or DDoS attacks (using algorithms like Token Bucket).
* **Service Discovery Integration:** Integrates with tools like Consul or ZooKeeper to resolve dynamic IPs of elastic microservices container instances.
* **API Composition / Aggregation:** A client requests a dashboard page. The API Gateway queries `User Service`, `Order Service`, and `Review Service` in parallel, merges the JSON payloads, and returns a single unified response to the client, saving network trips.

---

## 6. System Resilience: High Availability (HA) & Failover Models

If your Load Balancer goes down, the entire system collapses. A production-grade system requires high availability at the load balancing layer itself.

### 6.1 Active-Passive Failover (Virtual IP & Keepalived)
Two load balancers (Active and Passive) share a single **Virtual IP (VIP)**.

```
                              Public Internet
                                     │
                             (Virtual IP: 203.0.113.1)
                                     │
                     ┌───────────────┴───────────────┐
                     ▼                               ▼
            [ Load Balancer 1 ]            [ Load Balancer 2 ]
               Status: ACTIVE                 Status: STANDBY
             (Heartbeat Check) <── VRRP ──> (Waiting for Heartbeat)
```

* **Mechanism:**
  1. The Active LB processes all incoming traffic sent to the VIP.
  2. The Active and Passive load balancers communicate constantly using **VRRP (Virtual Router Redundancy Protocol)** heartbeat packets.
  3. If the Active LB dies (stops sending heartbeats), the Passive LB detects this, claim-grabs the Virtual IP via ARP spoofing, and begins processing traffic immediately.
* **Tools Used:** `Keepalived`, `Pacemaker`.

### 6.2 Active-Active Clustering (DNS Round Robin)
Multiple load balancers are active simultaneously.
* **Mechanism:**
  1. The DNS provider is configured with multiple IP addresses (corresponding to the different public-facing LBs).
  2. When a client requests the IP for `api.example.com`, the DNS server rotates the IPs (e.g., Client A gets LB 1, Client B gets LB 2).
  3. Both LBs actively route traffic to the same pool of backend web servers.


1. The Key Technical Concepts
To make this production-ready, here is how the transition actually happens:

Virtual IP (VIP): The two load balancers share a single IP address (e.g., 203.0.113.1). The outside world only ever sends traffic to this VIP.
VRRP (Virtual Router Redundancy Protocol): This is the protocol they use to send "heartbeats". The Active LB sends a packet every 1 second saying "I am alive, I am alive...".
ARP Spoofing (Gratuitous ARP): When the Active LB dies and the Standby stops receiving heartbeats, the Standby must quickly take over the VIP. It sends a broadcast packet (ARP) to the network switch saying: "Hey! The IP 203.0.113.1 is now at my hardware MAC address. Route all traffic to me now!"
Tools: The most popular open-source tool for this is Keepalived.
2. The Classic Interview Edge Case: "Split-Brain"
Imagine this scenario: Both Load Balancers are perfectly healthy. However, the network cable connecting them breaks, or the switch between them is heavily congested.

What happens?
The Standby LB stops receiving heartbeats.
The Standby assumes the Active LB has died.
The Standby promotes itself to Active and tries to claim the VIP.
But the original Active LB is also still active and claiming the VIP!
The Result: You now have two active load balancers trying to use the exact same IP address. Network routers get confused, packets are dropped, and your system goes down. This is called a Split-Brain Scenario.
How to prevent it?
Redundant Heartbeat Paths: Connect the LBs via multiple distinct network paths (e.g., a dedicated cross-over ethernet cable plus the main network switch).
STONITH / Fencing (Shoot The Other Node In The Head): A hardware mechanism where, if a node detects a failure, it can programmatically cut the power to the other node (via a smart power distribution unit) to guarantee only one is alive.
3. Active-Active Clustering (Alternative Model)
In Active-Passive, you are paying for two servers, but one is sitting 100% idle doing nothing until a crash.

To save money and increase capacity, we can use Active-Active:

Both load balancers are active at the same time.
We use DNS Round Robin (so half the clients get the IP of LB1, and half get the IP of LB2).
If LB1 dies, the DNS health check removes it from the record, and all clients eventually move to LB2.
---

## 7. Production Configurations (Nginx & HAProxy Examples)

Understanding high-level architecture is great, but seeing how it translates to configuration files is what cements LLD/HLD integration.

### 7.1 Nginx L7 Load Balancing Configuration
Here is a production-style configuration for an **Nginx Layer 7 Load Balancer** that handles SSL termination, custom headers, and routes traffic using Weighted Round Robin with health checks.

```nginx
# Define the backend upstream pool
upstream backend_app_servers {
    # Server A: Has higher capacity, gets weight 3
    server 192.168.10.10:8080 weight=3 max_fails=3 fail_timeout=30s;
    
    # Server B: Standard capacity, gets default weight 1
    server 192.168.10.11:8080 weight=1 max_fails=3 fail_timeout=30s;
    
    # Backup Server: Only used if both Server A and B are dead
    server 192.168.10.12:8080 backup;
}

server {
    listen 443 ssl http2;
    server_name api.example.com;

    # SSL Certificates
    ssl_certificate /etc/ssl/certs/api_example.crt;
    ssl_certificate_key /etc/ssl/private/api_example.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # Gzip Compression
    gzip on;
    gzip_types application/json text/plain text/css;

    location / {
        # Route request to backend upstream
        proxy_pass http://backend_app_servers;
        
        # Inject standard proxy headers
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Connection timeouts
        proxy_connect_timeout 5s;
        proxy_read_timeout 60s;
    }
}
```

---

### 7.2 HAProxy L4 TCP Load Balancing Configuration
Here is an **HAProxy configuration** operating at Layer 4 (TCP level) for a database cluster, distributing connections to PostgreSQL read-replicas.

```haproxy
global
    log /dev/log local0
    maxconn 4096

defaults
    log     global
    mode    tcp          # Operating at Layer 4 (No HTTP parsing)
    timeout connect 5000ms
    timeout client  50000ms
    timeout server  50000ms

frontend pg_read_front
    bind *:5432          # Listen on Postgres port 5432
    default_backend pg_read_back

backend pg_read_back
    mode tcp
    balance roundrobin   # Simple round robin at TCP connection level
    
    # Active Health checking via database port ping
    option tcp-check
    
    server pg-replica-01 10.0.5.10:5432 check maxconn 200
    server pg-replica-02 10.0.5.11:5432 check maxconn 200
    server pg-replica-03 10.0.5.12:5432 check maxconn 200
```

---

## 8. High-Level Design Interview Cheat Sheet

When designing a system in interviews, keep this mental checklist for scalability and load balancing:

* **Statelessness is Key:** Never store user sessions in local server memory. Use JWTs or store sessions in a distributed Redis Cluster so any backend instance can process any request.
* **Avoid Modulo Hash ($\text{Hash} \pmod N$):** Always pitch **Consistent Hashing** with virtual nodes if the system description includes scaling up/down servers dynamically (e.g. distributed caches, file storage partitions).
* **Decouple L4 and L7:** 
  * Use **L4 (TCP) LBs** at the network edge to handle heavy throughput and raw connections.
  * Route from L4 LBs to internal **L7 (HTTP) proxies / API Gateways** to execute smart routing, authentication, and headers enrichment.
* **Mitigate the Single Point of Failure:** Always propose **Active-Passive (VIP with Keepalived)** or **Active-Active (DNS Round Robin)** configurations for load balancer redundancy.
* **Dynamic LB Failures:** Be ready to talk about the **Slow Start Problem** (where a newly spawned server crashes from instant load) and solve it by configuring a "warm-up time" parameter in your load balancer configuration.


Specifically, they want to see if you can answer questions like:

"How do you scale your web servers?" (Answer: Make them stateless, put a load balancer in front, store sessions in Redis or use stateless JWTs).
"What happens to your cache if you scale your servers from 3 to 4 nodes?" (Answer: If we use simple modulo routing, we wipe out the cache. So we use Consistent Hashing). This is the single most common question!
"Where do you handle authentication?" (Answer: We centralize it at the API Gateway so our backend microservices don't have to duplicate JWT verification logic).
"How do you protect your database servers from being overloaded by a newly booted server?" (Answer: We use Least Connections load balancing with a slow start warm-up time).