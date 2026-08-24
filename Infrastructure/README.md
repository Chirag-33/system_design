# 🏗️ Infrastructure & Middleware Mastery Roadmap

Welcome to the **Infrastructure & Middleware Mastery Roadmap**! This section of system design notes provides concise, production-grade briefings on core infrastructure building blocks: **Apache Kafka**, **RabbitMQ**, **Nginx**, **Redis**, and **Prometheus**.

---

## 🗺️ Learning Path at a Glance

```
           INFRASTRUCTURE & MIDDLEWARE ROADMAP
                            │
      ┌─────────────────────┼─────────────────────┐
      ▼                     ▼                     ▼
  🔵 PART 1             🟢 PART 2             🟡 PART 3
  Messaging & Events    Reverse Proxy &       Caching, Data &
  (Kafka & RabbitMQ)    Load Balancing        Monitoring
                        (Nginx)               (Redis & Prometheus)
```

---

## 📁 Guide Index

| File | Topic | Key Concepts Covered | Status |
| :--- | :--- | :--- | :--- |
| [01_Kafka_and_RabbitMQ_Messaging_Deep_Dive.md](file:///d:/system_design/Infrastructure/01_Kafka_and_RabbitMQ_Messaging_Deep_Dive.md) | **Kafka & RabbitMQ** | Log-based commit log vs AMQP queue, Topics & Partitions, Consumer Groups, Exchange routing types (Direct, Fanout, Topic, Headers), Message retention & replayability | ✅ Done |
| [02_Nginx_Reverse_Proxy_and_Load_Balancing.md](file:///d:/system_design/Infrastructure/02_Nginx_Reverse_Proxy_and_Load_Balancing.md) | **Nginx Reverse Proxy** | Forward vs Reverse Proxy, Load balancing algorithms (`least_conn`, `ip_hash`, round-robin), SSL/TLS termination, static asset caching, rate limiting (`limit_req`) | ✅ Done |
| [03_Redis_In_Memory_Data_Store_and_Caching.md](file:///d:/system_design/Infrastructure/03_Redis_In_Memory_Data_Store_and_Caching.md) | **Redis Data Store** | Single-threaded event loop, Data structures (Strings, Hashes, Lists, Sets, ZSet), Persistence (RDB vs AOF), Memory Eviction (LRU vs LFU), Cache-Aside, Redlock | ✅ Done |
| [04_Prometheus_Monitoring_and_Metrics.md](file:///d:/system_design/Infrastructure/04_Prometheus_Monitoring_and_Metrics.md) | **Prometheus Monitoring** | Pull-based scraping architecture, 4 metric types (Counter, Gauge, Histogram, Summary), PromQL query language (`rate`, `histogram_quantile`), `/metrics` exposition | ✅ Done |

---

## 📈 Infrastructure Quick Reference

| Tool | Primary Paradigm | Core Use Case | Scalability Pattern |
| :--- | :--- | :--- | :--- |
| **Apache Kafka** | Distributed Append-Only Commit Log | High-throughput event streaming & analytics (100k+ msg/sec) | Partition sharding across cluster brokers |
| **RabbitMQ** | Smart AMQP Message Queue | Complex message routing, worker task queues, DLQs | Clustering & federated exchanges |
| **Nginx** | Event-Driven Asynchronous HTTP Proxy | Reverse proxying, load balancing, SSL termination, static file serving | Multi-worker process model with `epoll` |
| **Redis** | In-Memory Key-Value & Data Structure Store | Sub-millisecond caching, session storage, distributed locks | Redis Sentinel (HA) & Redis Cluster (Sharding) |
| **Prometheus** | Time-Series Metrics Scraper & TSDB | Operational metrics monitoring, alerting, Grafana dashboards | Federated scrapers & Thanos / Cortex long-term storage |
