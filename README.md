# 📚 System Design — Study Notes

A structured, in-depth learning guide for Backend Engineers preparing for system design interviews.  
All topics include code examples, diagrams, trade-offs, and interview tips.

---

## 📁 Folder Structure

```
system_design/
│
├── LLD/                          ← Low-Level Design
│   ├── 01_SOLID_Principles.md   ✅ Done
│   ├── 02_Design_Patterns.md    ✅ Done
│   ├── 03_UML_Basics.md         ✅ Done
│   ├── 04_Concurrency_LLD.md    ✅ Done
│   └── 05_LLD_Practice_Problems.md ✅ Done
│
├── HLD/
│   ├── Networking/
│   │   └── 01_HTTP_APIs_DNS_LoadBalancing.md
│   ├── Databases/
│   │   ├── 01_SQL_vs_NoSQL.md
│   │   ├── 02_Indexing_Internals.md
│   │   ├── 03_Replication.md
│   │   ├── 04_Sharding_Partitioning.md
│   │   ├── 05_ACID_vs_BASE.md
│   │   └── 06_Object_Storage_vs_Block_Storage.md
│   ├── Caching/
│   │   └── 01_Caching_Deep_Dive.md
│   ├── Distributed_Systems/
│   │   ├── 01_CAP_Theorem_Consistency.md
│   │   ├── 02_Consistent_Hashing.md
│   │   ├── 03_Distributed_Locks_Leader_Election.md
│   │   ├── 04_Distributed_Unique_ID_Generators.md
│   │   ├── 05_Distributed_Transactions.md
│   │   ├── 06_Distributed_Search_Indexing.md
│   │   └── 07_Bloom_Filters.md
│   ├── Scalability/
│   │   ├── 01_Horizontal_vs_Vertical_Scaling.md
│   │   ├── 02_Stateless_vs_Stateful.md
│   │   └── 03_Rate_Limiting_Algorithms.md
│   ├── Async_Messaging/
│   │   ├── 01_Queues_PubSub_Streams.md   ✅ Done
│   │   ├── 02_Delivery_Guarantees_DLQ.md  ✅ Done
│   │   └── 03_CQRS_Event_Sourcing.md     ✅ Done
│   ├── Security/
│   │   └── 01_Auth_OAuth_JWT.md         ✅ Done
│   ├── Capacity_Planning/
│   │   └── 01_Back_of_Envelope_Math.md  ✅ Done
│   └── Case_Studies/
│       ├── 01_URL_Shortener.md
│       ├── 02_Rate_Limiter.md
│       ├── 03_Chat_Application.md
│       ├── 04_News_Feed_Timeline.md
│       ├── 05_Notification_System.md
│       ├── 06_Ride_Sharing.md
│       └── 07_Distributed_Job_Scheduler.md
│
├── SQL_NoSQL/                    ← Database Practice (SQL & NoSQL)
│   ├── README.md                 ← Syllabus & Progress Hub
│   └── SQL_01_Basics.md          ← SQL Basics
│
├── Django/                       ← Django Core & Async (CBVs, ORM, Async, Channels)
│   └── README.md                 ← Django Syllabus & Progress Hub
│
├── Fastapi/                      ← FastAPI, Pydantic v2, SQLAlchemy 2.0 & Alembic
│   └── README.md                 ← FastAPI Syllabus & Progress Hub
│
├── Docker/                       ← Docker Containerization & Jenkins CI/CD
│   └── README.md                 ← Docker & Jenkins Syllabus & Progress Hub
│
├── Selenium/                     ← Selenium Web Automation & Bot Development
│   └── README.md                 ← Selenium Syllabus & Progress Hub
│
├── Infrastructure/               ← Infrastructure & Middleware (Kafka, Nginx, Redis, RabbitMQ, Prometheus)
│   └── README.md                 ← Infrastructure Syllabus & Progress Hub
│
└── Python_Data_Stack/            ← NumPy, Pandas, Matplotlib & Seaborn
    └── README.md                 ← Python Data Stack Syllabus & Progress Hub
```

---

## 🗺️ Learning Phases

| Phase | Topic | Status |
|-------|-------|--------|
| **Phase 1** | SOLID Principles | ✅ Done |
| **Phase 1** | Design Patterns (15 patterns) | ✅ Done |
| **Phase 1** | UML Basics | ✅ Done |
| **Phase 1** | Concurrency in LLD | ✅ Done |
| **Phase 1** | LLD Practice Problems | ✅ Done |
| **Phase 2** | HTTP, APIs, DNS, Load Balancing | ✅ Done |
| **Phase 2** | SQL vs NoSQL | ✅ Done |
| **Phase 2** | Indexing Internals | ✅ Done |
| **Phase 2** | Replication | ✅ Done |
| **Phase 2** | Sharding & Partitioning | ✅ Done |
| **Phase 2** | Caching Deep Dive | ✅ Done |
| **Phase 3** | CAP Theorem & Consistency | ✅ Done |
| **Phase 3** | Consistent Hashing | ✅ Done |
| **Phase 3** | Rate Limiting Algorithms | ✅ Done |
| **Phase 3** | Distributed Unique ID Generators | ✅ Done |
| **Phase 3** | Distributed Locks & Leader Election | ✅ Done |
| **Phase 3** | Async Messaging & DLQ | ✅ Done |
| **Phase 3** | CQRS & Event Sourcing | ✅ Done |
| **Phase 3** | Distributed Transactions | ✅ Done |
| **Phase 3** | Distributed Search & Indexing | ✅ Done |
| **Phase 3** | Bloom Filters | ✅ Done |
| **Phase 3** | Object Storage vs. Block/File Storage | ✅ Done |
| **Phase 3** | Authentication & Authorization Basics | ✅ Done |
| **Phase 4** | Capacity Planning & Estimation (Back-of-envelope) | ✅ Done |
| **Phase 4** | HLD Case Studies (7 systems) | 🔜 |
| **Track 2** | [Database Practice (SQL & NoSQL)](./SQL_NoSQL/README.md) | ✅ Complete |
| **Track 3** | [Django Core & Async](./Django/README.md) | ✅ Complete |
| **Track 4** | [FastAPI & Modern Async Stack](./Fastapi/README.md) | ✅ Complete |
| **Track 5** | [Docker & Jenkins CI/CD Automation](./Docker/README.md) | ✅ Complete |
| **Track 6** | [Selenium Web Automation](./Selenium/README.md) | ✅ Complete |
| **Track 7** | [Infrastructure & Middleware (Kafka, Nginx, Redis, RabbitMQ, Prometheus)](./Infrastructure/README.md) | ✅ Complete |
| **Track 8** | [Python Data Stack (NumPy, Pandas, Viz)](./Python_Data_Stack/README.md) | ✅ Complete |

