# HLD Interview Questions & Practice

This document tracks our High-Level Design (HLD) interview practice questions, architectural trade-offs, and solutions. Use it for quick revision.

---

## 📌 Q1: Scalable Auth & Revocation in Microservices

### ❓ The Question
We are designing a microservices-based e-commerce platform with high traffic. The platform has a web SPA, a mobile app, and 20+ downstream backend microservices (e.g., Order Service, Payment Service, User Profile Service).

1. **Stateful vs. Stateless:** Compare **Stateful Session-based Authentication** vs. **Stateless Token-based Authentication (JWT)** for this scenario. What are the horizontal scaling bottlenecks of each?
2. **Key Distribution:** If we choose JWTs signed using **RS256 (asymmetric encryption)**:
   * How do downstream microservices verify the token signature without calling the central Identity Provider (IdP) on every single request?
3. **The Revocation Problem:** Since JWTs are stateless and self-contained, they are valid until they expire. If a user logs out, changes their password, or gets banned, how do we invalidate/revoke their JWT immediately across all microservices without re-introducing the performance bottleneck of a central database lookup for every API request?

### 💡 Core Discussion & Solution
* **Stateful Sessions Bottleneck:**
  * In stateful sessions, user identity is tied to a session ID stored in a centralized session store (like Redis) or database.
  * **The Bottleneck:** Every request sent to any of the 20+ microservices requires a network lookup to the central session store. Under high traffic, this store becomes a severe **database hotspot** and a **single point of failure**. If not centralized, we're forced to use sticky sessions or replicate session state, which breaks horizontal scaling.
* **Stateless Tokens (JWT) & Key Distribution:**
  * JWTs are self-contained and cryptographically signed.
  * **How verification is stateless:** Downstream microservices do not need to call the central auth server (IdP) or database. The IdP signs the JWT with its **Private Key**, and exposes its **Public Key** via a public endpoint called a **JWKS (JSON Web Key Set)** endpoint (e.g., `/.well-known/jwks.json`).
  * At startup or periodically, downstream microservices fetch the public keys from JWKS and cache them in-memory. They verify incoming JWTs completely **in-memory** with zero network calls.
* **The Revocation Solution (Hybrid Blocklist):**
  * To revoke stateless tokens without hitting a database on every request:
    1. **Short Expiry for Access Tokens:** Access JWTs are kept short-lived (e.g., 5–15 minutes). If a token is stolen, the window of vulnerability is small.
    2. **Redis-Based Deny/Blocklist:** When a user logs out, changes their password, or is banned, the system publishes the token's unique ID (`jti` claim) or the user ID along with a timestamp to a central **Redis blocklist**.
    3. **Token TTL Matching:** The revoked token ID is stored in Redis with a Time-To-Live (TTL) matching the token's remaining validity duration. Once the token naturally expires, Redis automatically cleans it up, keeping memory footprint low.
    4. **API Gateway / Local Cache Checks:**
       * To avoid microservices hitting Redis on every request, the **API Gateway** checks the Redis blocklist on incoming requests and caches the list locally or distributes it to microservices.
       * If a request bypasses the gateway, services only check Redis if a token is valid but needs revocation verification, or they poll a local cache of the revoked list.

---

## 📌 Q2: Securing Public Clients with OAuth 2.0 & PKCE

### ❓ The Question
We are designing a native mobile application (iOS & Android) and a React Single Page Application (SPA) that need to authenticate users using Google Login and securely access our backend APIs.

1. **The Secret Leak:** Why is the standard **Authorization Code Flow** (which relies on a `client_secret` to exchange the auth code for a token) insecure for mobile apps and browser SPAs?
2. **Implicit Flow Deprecation:** Why is the **Implicit Grant Flow** (which directly returns the token in the URL fragment `#access_token=...` without an auth code exchange) deprecated and considered highly dangerous for modern apps?
3. **The PKCE Handshake:** How does **PKCE (Proof Key for Code Exchange)** solve these issues for public clients? Explain the high-level handshake process using `code_verifier` and `code_challenge`.

### 💡 Core Discussion & Solution
* **Why Client Secrets are Insecure in Public Clients:**
  * Native mobile applications and single-page apps (SPAs) are **public clients** because their source code/binary is distributed to the user.
  * An attacker can easily decompile the mobile binary or inspect the browser's JavaScript source bundle to extract any hardcoded `client_secret`. Therefore, public clients cannot hold secrets safely.
* **Why the Implicit Flow is Deprecated:**
  * Implicit Flow returns the access token directly in the redirect URL fragment (`#access_token=...`).
  * **The Vulnerability:** URLs are exposed in browser history, proxy server logs, referrer headers (when navigating to external links), and mobile custom URL scheme interception. An attacker intercepting the redirect URL gets the token immediately.
* **How PKCE Solves This (The Handshake):**
  * PKCE replaces the static `client_secret` with a **one-time, dynamically generated cryptographic proof**.
  * **Note:** PKCE is *not* used for accessing standard API endpoints, nor is it stored in a database forever. It is used *only* during the initial login/token acquisition phase:
    1. **Generate Proof:** The client generates a random, cryptographically secure string for the login session called the `code_verifier`.
    2. **Hash & Challenge:** The client hashes the verifier (`SHA256(code_verifier)`) and Base64URL-encodes it to create the `code_challenge`.
    3. **Request Auth Code:** The client redirects the user to the Auth Server, passing the `code_challenge` (the hash). The Auth Server remembers this challenge.
    4. **Receive Auth Code:** The Auth Server redirects back to the client with a temporary `auth_code`.
    5. **Exchange Code for Token:** The client sends the `auth_code` and the *original* plaintext `code_verifier` directly via a POST request to the Auth Server.
    6. **Verify and Issue:** The Auth Server hashes the `code_verifier` and checks if it matches the `code_challenge` it received in step 3. If they match, it issues the tokens.
  * **Security Value:** If an attacker intercepts the `auth_code` in transit (e.g., from browser history or URL schemes), they *cannot* exchange it for a token because they do not have the original `code_verifier` which resides only in the client's memory.

---

## 📌 Q3: Granular Authorization (RBAC vs. ABAC vs. ReBAC)

### ❓ The Question
We are designing a collaborative document workspace system (similar to Google Drive or Notion).
1. **Roles:** We need to support standard organization-wide roles like "Admin", "Editor", and "Viewer". Which authorization model is best suited here?
2. **Dynamic Sharing:** We must also support:
   * Sharing a document directly with an individual user (`alice@example.com`).
   * Sharing a document with a group (`engineering-team`), where membership can be nested (e.g., `backend-subgroup` is a member of `engineering-team`).
   * Inherited permissions (e.g., if a user has access to a folder, they automatically have access to all documents inside it).
   
   **Why does standard Role-Based Access Control (RBAC) fail or become a nightmare to scale under these dynamic sharing requirements?**
3. **Graph-Based Authorization:** How does **ReBAC (Relationship-Based Access Control)** (like Google Zanzibar) solve these dynamic sharing and nested group requirements? What is a "relationship tuple"?

### 💡 Core Discussion & Solution
* **1. Organization-Wide Roles (Static):**
  * **Best Model:** **RBAC (Role-Based Access Control)**.
  * **Why:** For macro-level, static user permissions (e.g. system-wide Admin vs. Viewer), RBAC is simple, fast, and industry-standard. A basic relational schema with `users`, `roles`, and `permissions` tables is perfect here.
* **2. Why RBAC Fails for Google Drive/Notion (Dynamic sharing):**
  * If we try to use standard RBAC for individual document sharing (e.g., sharing a single file `design.pdf` with Bob), we run into **Role Explosion**.
  * Because roles are global, we would have to generate a unique role for every single document created in the system (e.g. `Role_Doc_123_Viewer`, `Role_Doc_456_Editor`). With millions of documents, this results in millions of roles, making database joins extremely slow, management impossible, and migrations a nightmare.
* **3. How ReBAC Solves this (Graph/Zanzibar Model):**
  * ReBAC models permissions as a **directed graph** where nodes are resources, groups, or users, and edges are relationships.
  * **Relationship Tuples:** All permissions are stored as simple tuples of the form `[object_type]:[object_id]#[relation]@[user_or_group]`.
  * **Examples of Nested & Inherited Relationships:**
    1. `group:engineering#member@charlie` (Charlie is a member of engineering)
    2. `folder:design_docs#viewer@group:engineering#member` (Members of engineering can view the folder)
    3. `document:spec.pdf#parent@folder:design_docs` (The document inherits access from its parent folder)
  * **Graph Traversal:** When Charlie requests access to `spec.pdf`, the authorization engine traverses the graph: `spec.pdf` ➔ `folder:design_docs` ➔ `group:engineering` ➔ `charlie`. If a path exists, access is granted. This naturally handles nested groups and hierarchical inheritance without role explosion.

---

## 📌 Q4: XSS, CSRF, and Secure Token Storage

### ❓ The Question
We are designing the client-server communication and token storage strategy for a web application handling sensitive data (e.g., a personal banking dashboard).

1. **XSS vs. CSRF:** Briefly explain the difference between a **Cross-Site Scripting (XSS)** attack and a **Cross-Site Request Forgery (CSRF)** attack. How does each threaten authentication?
2. **Storage Trade-Offs:**
   * If we store our authentication tokens in `localStorage` or `sessionStorage`, which of the two attacks (XSS or CSRF) are we highly vulnerable to, and why?
   * If we store our tokens in standard browser cookies, which attack are we vulnerable to, and why?
3. **The Secure Pattern:** How does the industry-standard pattern of **"Short-lived Access Token in JS Memory + Long-lived Refresh Token in an HttpOnly, Secure, SameSite Cookie"** mitigate both XSS and CSRF? Explain the role of these three cookie flags:
   * `HttpOnly`
   * `Secure`
   * `SameSite` (Strict/Lax)

### 💡 Core Discussion & Solution
* **1. XSS vs. CSRF (Core Distinctions):**
  * **Cross-Site Scripting (XSS):** An attacker injects malicious JavaScript into a trusted website. The user's browser executes the script thinking it's safe. This script can **read** sensitive client-side data (like `localStorage` or un-protected cookies) and send it back to the attacker.
  * **Cross-Site Request Forgery (CSRF):** An attacker uses a malicious third-party site (`evil.com`) to trick a user's browser into executing an unwanted action (e.g., a funds transfer) on another site (`bank.com`) where the user is already authenticated.
  * **The Key Difference:** In XSS, the attacker **steals** the token data. In CSRF, the attacker **cannot read or steal** the token; instead, they exploit the browser's behavior of automatically sending cookies with requests to trick the server into using the credentials on behalf of the victim.
* **2. Storage Trade-offs:**
  * **`localStorage` / `sessionStorage`:** Highly vulnerable to **XSS**. Because JavaScript has full access to local storage APIs, any injected script can read the auth token instantly and compromise the account. However, it is **immune to CSRF** because custom HTTP headers (like `Authorization: Bearer <token>`) must be attached manually by JavaScript, which a cross-site attacker cannot trigger.
  * **Standard Browser Cookies:** Vulnerable to **both**. If not flagged `HttpOnly`, XSS scripts can read them via `document.cookie`. Additionally, because browsers automatically attach cookies to cross-domain requests, a malicious website can trigger state-changing requests (CSRF) that the browser will authorize using the attached cookies.
* **3. The Secure Hybrid Pattern:**
  * **Short-lived Access Token in JS Memory:** The access token is stored in a simple JavaScript variable. If an XSS attack occurs, the token is not in local storage or cookies, making it harder to extract. Even if hijacked, it naturally expires in 5-15 minutes, limiting the attacker's window.
  * **Long-lived Refresh Token in a Hardened Cookie:** The refresh token (used to fetch new access tokens) is stored in a cookie configured with three critical flags:
    * **`HttpOnly`:** Blocks all client-side JavaScript from reading the cookie (`document.cookie` returns empty). This completely **mitigates XSS-based theft**.
    * **`Secure`:** Tells the browser to only transmit the cookie over encrypted (HTTPS) connections, preventing network eavesdropping.
    * **`SameSite=Lax` or `Strict`:** Directs the browser **not** to attach the cookie to cross-site requests (e.g. requests initiated from `evil.com` to `bank.com`). This completely **mitigates CSRF attacks**.

---

## 📌 Q5: Machine-to-Machine (M2M) Auth & API Keys

### ❓ The Question
We are designing a large developer platform (similar to Stripe or GitHub). We have two distinct requirements:
1. **Internal Services:** Our internal backend microservices (e.g., Billing Service, Auth Service) need to talk to each other securely.
2. **External Developers:** Third-party developer servers need to write scripts and programs to fetch data from our APIs on behalf of their businesses.

* **The Problem:** Why is the standard **OAuth 2.0 Authorization Code Flow** unsuitable for both of these scenarios?
* **Internal solution:** What is the standard OAuth 2.0 flow used for internal service-to-service communication (Machine-to-Machine), and how does it work?
* **External solution:** For external developers, should we issue **API Keys** (like Stripe's `sk_live_...`) or **JWTs**? Compare the two options on:
  1. **Verification Speed/Performance**
  2. **Token Size**
  3. **Immediate Revocation**

### 💡 Core Discussion & Solution
* **1. Why Authorization Code Flow Fails for M2M:**
  * The Authorization Code Flow is fundamentally designed for **user-delegated access** and relies on **user interaction**. It requires redirecting a human user to a browser login screen, prompting them to enter credentials, and showing a consent screen.
  * In both machine-to-machine (service-to-service) and developer scripting environments, **there is no human user present to interact with a browser**. An automated cron job or payment service cannot click "Allow".
* **2. The M2M Standard: Client Credentials Flow:**
  * For internal service-to-service communication, we use the **OAuth 2.0 Client Credentials Flow**.
  * **How it works:**
    1. Service A holds a secure, pre-configured `client_id` and `client_secret` (stored in env variables or vault).
    2. Service A makes a direct `POST` call to the Auth Server's token endpoint (`POST /token` with `grant_type=client_credentials`).
    3. The Auth Server validates the credentials and returns a short-lived access token (JWT).
    4. Service A caches the JWT and attaches it as a Bearer token in the `Authorization` header of all requests to Service B.
    5. Service B verifies the JWT signature in-memory (stateless, zero network calls).
* **3. External Developers: API Keys vs. JWTs:**
  * For developer APIs, we issue **API Keys** (e.g., Stripe's `sk_live_...`) rather than JWTs. 
  * Developers need a long-lived, simple credential they can copy once into their environment config. Running an OAuth flow to refresh short-lived JWTs is a terrible developer experience for scripting.
  * **Comparison Matrix:**
    * **Verification Speed:**
      * **JWT:** Extremely fast (verified completely in-memory by microservices via public keys, 0 DB/cache hits).
      * **API Key:** Slower (the API gateway/server must query a central database or high-speed cache like Redis on every single request to check if the opaque key exists and is active).
    * **Token Size:**
      * **JWT:** Large (~500+ bytes) because it contains claims, header, and signature.
      * **API Key:** Very small (~32-64 bytes) since it is just an opaque random string.
    * **Immediate Revocation:**
      * **JWT:** Extremely hard (stateless; requires complex denylisting/blocklisting).
      * **API Key:** Instant (stateful; deleting or disabling the key in the database/Redis immediately rejects the very next request).

---

## 📌 Q6: Distributed Ride-Sharing: Multi-Layer Load Balancing & Rate Limiting

### ❓ The Question
We are designing the entry layer for a global ride-sharing platform handling a peak load of 500,000 requests per second (RPS).
1. **Multi-Layer Load Balancing:** How do L4 and L7 load balancers work together with DNS to scale to this volume?
2. **The Corporate NAT Hotspot:** If 5,000 users in a single building share a NAT IP and we use IP Hashing, what happens? Does Consistent IP Hashing solve this?
3. **Rate Limiting Bursts:** We need to rate limit passengers to 60 requests/minute but allow short bursts of up to 10 requests. Which algorithm is best, and how do we solve the distributed race condition in Redis?

### 💡 Core Discussion & Solution
* **L4 vs. L7 Multi-Layer Architecture:**
  * **DNS Layer:** GeoDNS/Anycast DNS resolves the platform's domain name to multiple L4 IP addresses, distributing initial traffic globally.
  * **L4 Layer (Transport):** Terminating 500k RPS of SSL/HTTP directly on L7 instances is too CPU-heavy. We place L4 load balancers (e.g., AWS NLB or HAProxy in TCP mode) at the entry point. They handle routing at the packet level (TCP/IP) without parsing HTTP, distributing connections to a pool of L7 instances.
  * **L7 Layer (Application):** L7 load balancers (e.g., Nginx) terminate SSL/TLS, parse HTTP headers, inspect cookies/JWTs, and route requests to specific microservices (e.g., location updates to Location Service, search requests to Search Service).
* **The NAT Hotspot & Consistent Hashing Pitfall:**
  * **The Pitfall:** If users share a corporate NAT IP, standard IP Hashing routes all 5,000 users to the *same* backend server, creating a hotspot.
  * **Consistent Hashing Myth:** Consistent hashing on IP *does not* solve this. Since the NAT IP is the same, the hash remains identical, still routing all traffic to one server. Consistent hashing only minimizes remapping when scaling nodes.
  * **The Solution:** Use **L7 Load Balancing** and hash on a unique client identifier rather than the IP, such as a **Session Cookie**, **JWT claim (User ID)**, or **API header**. Alternatively, design completely stateless backend services and use Round Robin / Least Connections at L7, using a Redis-backed session store.
* **Rate Limiting with Burst Requirements:**
  * **Token Bucket vs. Fixed Window:** Token Bucket is ideal. By setting Capacity $C = 10$ and Refill Rate $r = 1$ token/sec (60/min), we allow a user to burst up to 10 requests instantly, followed by a steady rate limit of 1/sec. Fixed Window suffers from the *boundary reset spike*, allowing up to $2 \times L$ (120 requests in 2 seconds) at window boundaries. Leaky Bucket is unsuitable because it smooths traffic and prevents bursts entirely.
  * **The Solution (Lua Scripting):** Since Redis is single-threaded, running the check-and-increment logic inside an atomic **Lua Script** guarantees that no other writes can occur intermediately, resolving the race condition without distributed locks.

---

## 📌 Q7: Load Balancer High Availability (Active-Passive vs. Active-Active)

### ❓ The Question
We designed a multi-layer load-balancing system using Layer 4 (L4) load balancers. But an L4 load balancer is a single server. If it crashes, all traffic goes offline.
1. How do we design the L4 load balancer tier to be **Highly Available (HA)**?
2. What is the difference between an **Active-Passive** vs. **Active-Active** failover model at this tier?
3. How do **Virtual IPs (VIP)**, **VRRP**, and **BGP Anycast** work in these setups?

### 💡 Core Discussion & Solution
* **Active-Passive Failover (VRRP & VIP):**
  * **The Mechanism:** Two physical L4 load balancers are configured in a cluster. They share a single **Virtual IP (VIP)** address.
  * **How it works:** Only the **Active** load balancer binds the VIP and serves incoming traffic. The **Passive** (standby) load balancer runs a daemon (like `keepalived`) that listens for a constant network heartbeat from the Active node using **VRRP (Virtual Router Redundancy Protocol)**.
  * **Failover:** If the Active node crashes, the heartbeat stops. The Passive node detects this loss, claims the VIP for itself, and broadcasts a **Gratuitous ARP** packet to the network switches to update their routing tables. To the outside world, traffic continues flowing to the same VIP without interruption.
  * **Limitation:** The Passive node sits completely idle, wasting hardware resources.
* **Active-Active Failover (BGP Anycast & ECMP):**
  * **Why DNS Failover is insufficient:** DNS-based active-active failover (returning multiple A records) is slow because browsers and internet providers cache DNS records. If one IP dies, users experience outages until the DNS Cache TTL expires (which takes minutes).
  * **How BGP Anycast works:** In a data center, multiple active L4 load balancers advertise the **exact same public IP address** to upstream routers using **BGP (Border Gateway Protocol)**.
  * **Routing:** Upstream routers use **ECMP (Equal-Cost Multi-Path)** to hash incoming TCP traffic flows and split them evenly across all active load balancers. If one load balancer goes offline, the router immediately stops routing packets to it, distributing the load instantly to the remaining active servers.
  * **Advantage:** 100% hardware utilization and sub-second failover.

---

## 📌 Q8: Consistent Hashing Ring Imbalance & Virtual Nodes

### ❓ The Question
When mapping physical servers to a consistent hashing ring, a simple hash of server names/IPs often leads to severe load imbalance (e.g., one node gets 85% traffic, while another gets 5%).
1. Why does standard hashing of raw server IPs/names lead to this hotspotting?
2. How do **Virtual Nodes (Vnodes)** solve this? What are the trade-offs of using a very high number of Vnodes?

### 💡 Core Discussion & Solution
* **The Ring Imbalance Problem:**
  * If we only hash raw server identifiers (e.g., `server_1` at hash index 1000, `server_2` at 1200, `server_3` at 9000), the servers are placed at arbitrary coordinates on the ring.
  * The segments between the nodes on the ring will be highly unequal. Because requests map to the next server walking clockwise, `server_3` is responsible for a massive range (1201 to 9000), while `server_2` only handles a tiny range (1001 to 1200). This leads to severe hotspots.
* **How Virtual Nodes (Vnodes) Solve It:**
  * Instead of mapping a physical server once, we map it to **100–200 virtual positions** on the ring using multiple hashed labels (e.g., `server_1#1`, `server_1#2`, `server_1#3`).
  * The virtual nodes of all servers interlace across the entire ring. This segments the ring into thousands of tiny, evenly distributed intervals, ensuring that key allocation is statistically uniform.
* **Trade-Off of High Vnode Counts:**
  * **Pros:** Lower standard deviation in load distribution (tighter uniformity).
  * **Cons:** Storing the ring in memory requires more space ($N \text{ servers} \times V \text{ vnodes}$ coordinates). Finding the next node clockwise (binary search on the coordinates) takes slightly longer ($O(\log(N \times V))$ time). 

---

## 📌 Q9: Sliding Window Log vs. Counter (Memory Optimization)

### ❓ The Question
We need to rate-limit a client to **10,000 requests per hour**.
1. Under a **Sliding Window Log** approach, what is the memory footprint impact on Redis if a client floods the system?
2. How does the **Sliding Window Counter** approximate the rate limit with $O(1)$ space complexity? Explain using a concrete example.

### 💡 Core Discussion & Solution
* **Sliding Window Log (High Memory Footprint):**
  * **Data Structure:** Uses a Sorted Set (ZSET) in Redis for each client. Every request adds a timestamp to the set (e.g., `ZADD client_ip <timestamp> <timestamp>`).
  * **Vulnerability:** If a user makes 10,000 requests, Redis must store 10,000 integers. Under a flood or high scale (1 million users), storing millions of timestamps exhausts Redis memory rapidly ($O(N)$ space complexity).
* **Sliding Window Counter (Memory Optimization):**
  * **Concept:** Instead of storing exact timestamps, it keeps only two simple integer counters in Redis: the count for the **previous window** and the count for the **current window** (e.g., previous minute and current minute).
  * **Uniform Distribution Assumption:** It assumes requests are distributed evenly across each window.
  * **The Formula:**
    $$\text{Approximated Count} = \text{Count}_{\text{prev}} \times \left(1 - \frac{\text{seconds elapsed in current minute}}{60}\right) + \text{Count}_{\text{curr}}$$
  * **Concrete Example:** 
    * Limit: 100 requests per minute.
    * A request arrives at **10:01:30** (30 seconds into the current minute).
    * Previous minute (`10:00 - 10:01`) count: **100**.
    * Current minute (`10:01 - 10:02`) count so far: **30**.
    * Since 30 seconds have passed in the current minute, the overlapping sliding window covers the last 30 seconds of the previous minute and the first 30 seconds of the current minute.
    * Weight of the previous minute is $1 - 30/60 = 0.50$.
    * Calculated request count: $100 \times 0.50 + 30 = 80$.
    * Since $80 \le 100$, the request is allowed, and we increment the current counter.
  * **Pros:** Constant space complexity ($O(1)$)—only requires storing two integer counters per client, saving gigabytes of Redis memory under scale.

---

## 📌 Q10: HTTP Evolution (HTTP/2 Multiplexing vs. HTTP/3 QUIC)

### ❓ The Question
1. How did HTTP/2 solve application-level Head-of-Line (HoL) blocking, but introduce transport-level (TCP) HoL blocking?
2. How does HTTP/3's use of **QUIC (built on UDP)** solve this transport-level blocking?
3. What is **Connection Migration** in HTTP/3, and why does switching from Wi-Fi to cellular data not drop a download or video stream?

### 💡 Core Discussion & Solution
* **HTTP/2 Multiplexing & HoL Blocking:**
  * **How HTTP/2 works:** Instead of opening multiple TCP connections (which is what HTTP/1.1 did as a workaround), HTTP/2 runs **multiple logical streams over a single TCP connection**. Messages are split into binary frames and interleaved.
  * **The TCP Problem:** TCP is a reliable, ordered stream. If a packet containing a frame of one stream (e.g., `style.css`) is dropped on the network, **TCP halts all packet processing** on that connection until the lost packet is retransmitted. This blocks all other streams (e.g., `main.js`) on the same connection, causing transport-level HoL blocking.
* **How HTTP/3 QUIC Resolves This:**
  * **UDP Foundation:** HTTP/3 replaces TCP with **QUIC**, which runs on top of UDP.
  * **Independent Streams:** QUIC natively understands streams. If a packet in Stream A is lost, only Stream A is blocked. Streams B and C continue delivering data to the application layer. The loss of one packet does not halt the entire connection.
* **Connection Migration:**
  * **The Problem in TCP:** TCP connections are bound to a 4-tuple: (Source IP, Source Port, Destination IP, Destination Port). Switching from Wi-Fi to Cellular changes the client's IP, instantly breaking the TCP socket and forcing a complete renegotiation (TCP + TLS handshake).
  * **QUIC Solution:** QUIC uses a unique **64-bit Connection ID** to identify connections. When the client switches networks and its IP changes, it sends the next packet with the same Connection ID. The server validates the packet and updates the route instantly without breaking the session or requiring a handshake.

---

## 📌 Q11: Real-Time Protocols (WebSockets vs. Server-Sent Events)

### ❓ The Question
We need to push real-time, unidirectional stock price updates to a dashboard.
1. Between **WebSockets** and **SSE**, which is the better architectural fit, and why?
2. In what scenario would you be forced to choose WebSockets over SSE?

### 💡 Core Discussion & Solution
* **Why Server-Sent Events (SSE) is the Better Fit:**
  * **Unidirectional Stream:** SSE is unidirectional (Server-to-Client), which perfectly matches the requirement of pushing prices to a client who does not send messages back.
  * **Built on HTTP:** SSE runs over standard HTTP (`text/event-stream`). This means it passes through corporate firewalls/proxies without issues, works natively with HTTP/2 multiplexing, and supports HTTP/2 header compression.
  * **Reconnection Support:** SSE has built-in automatic reconnection handling.
  * **WebSockets Overhead:** WebSockets require a custom stateful protocol upgrade and keep-alive frames, making them heavier and harder to scale for unidirectional streams.
* **When you would be forced to choose WebSockets:**
  * If the client must send rapid, low-latency control messages back to the server (bidirectional duplex communication), such as a real-time multiplayer game controller.
  * If you need to support old legacy clients (like IE11) that do not support SSE natively (though polyfills exist).

---

## 📌 Q12: Horizontal Scaling of WebSockets (Message Routing)

### ❓ The Question
In a chat app, `User 1` is connected to `WebSocket Server A` and `User 2` is connected to `WebSocket Server B`. If `User 1` sends a message to `User 2`, how do you design the system so it reaches `User 2` across the servers?

### 💡 Core Discussion & Solution
* **The Challenge:** WebSocket connections are stateful TCP sockets held in a server's local RAM. `Server A` cannot write directly to `User 2` because the socket resides on `Server B`.
* **The Solution (Message Broker & Pub/Sub Pattern):**
  1. **Connection Registry:** When a user logs in, we record which server they are connected to in a shared database or high-speed cache like Redis (e.g., `User 2` -> `Server B`).
  2. **Message Ingress:** `User 1` sends a message to `Server A` targeted for `User 2`.
  3. **Publishing to Broker:** `Server A` doesn't know how to reach `User 2` directly. It publishes the message to a central **Message Broker** (e.g., Redis Pub/Sub, Kafka, or RabbitMQ) on a shared topic or a specific channel.
  4. **Subscribed Broadcast:** All WebSocket servers (`Server A`, `Server B`, `Server C`) subscribe to the message broker's broadcast topic.
  5. **Socket Push:** All servers receive the broadcast. `Server B` checks its local connection memory, finds the active socket for `User 2`, and writes the message directly to it. `Server A` and `Server C` receive the message but ignore it since they do not hold `User 2`'s connection.

---

## 📌 Q13: API Architecture Trade-Offs (gRPC, GraphQL, REST)

### ❓ The Question
1. Which API architecture (gRPC, GraphQL, REST) is best for **internal microservices**, and why?
2. Which is best for **mobile client-to-backend (BFF)** communication, and why?
3. What is the major cacheability issue with GraphQL at the HTTP layer, and how does REST handle it better?

### 💡 Core Discussion & Solution
* **Internal Microservices: gRPC**
  * **Why:** Internal communication requires high throughput and low latency. gRPC uses **Protocol Buffers (Protobuf)**, which serializes data into a highly compressed binary format. It runs over **HTTP/2**, allowing native multiplexing and streaming. It also generates strongly typed clients across multiple languages.
* **Mobile Client-to-Backend: GraphQL or REST**
  * **GraphQL Advantage:** Mobile apps run on limited bandwidth. GraphQL allows the client to request only the specific fields they need, avoiding **over-fetching** (sending extra fields) and **under-fetching** (avoiding multiple network round-trips via a single query).
  * **REST Advantage:** Simpler, requires no complex query parser/executor, and is the universal industry standard.
* **The GraphQL Cacheability Issue:**
  * **GraphQL:** Almost all GraphQL operations (even queries) are sent via `POST` requests to a single endpoint (`POST /graphql`) with the query parameters contained in the request body. HTTP cache proxies (CDNs, Varnish) cache requests using the HTTP Method and URI path as the key. They do not parse `POST` bodies, making caching GraphQL at the CDN/HTTP layer extremely difficult.
  * **REST:** REST maps resources to unique URLs using `GET` requests (e.g., `GET /products/123`). This makes it trivial for CDNs to cache responses using the URL path, drastically reducing database load.

---

## 📌 Q14: Webhook Security & Reliability (Server-to-Server)

### ❓ The Question
1. How do you prevent attackers from spoofing Stripe Webhooks and sending fake payload updates to your endpoint?
2. What happens if your server goes down? How does the webhook provider ensure the message is delivered?

### 💡 Core Discussion & Solution
* **Webhook Security (Verification):**
  * **HMAC Signature Verification:** Webhook providers (like Stripe) do not rely on static API keys in headers. Instead, they sign the request payload using a **shared webhook secret** and an HMAC algorithm (e.g., HMAC-SHA256).
  * **Verification Logic:** Stripe attaches the signature and a timestamp in the headers (e.g., `Stripe-Signature`). Our server calculates the HMAC hash of the *raw* request body using our local webhook secret. If our calculated hash matches the header signature, we accept the request. The timestamp check prevents **replay attacks** (where an attacker intercepts a valid payload and resends it later).
* **Webhook Reliability (Retries):**
  * **Event Queuing & Retries:** Webhook providers use persistent message queues. If our server is down (returns a non-200 status or times out), the provider retries the request.
  * **Exponential Backoff:** The provider schedules retries with increasing intervals (e.g., retrying in 10 seconds, then 1 minute, 10 minutes, 1 hour, etc.) over a period of 2 to 3 days. This ensures that transient network issues or system maintenance do not result in lost events.



