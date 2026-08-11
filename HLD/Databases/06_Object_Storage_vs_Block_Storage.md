# 📦 Object Storage vs. Block Storage vs. File Storage: Deep Dive & Distributed Architecture

In backend and system design architecture, data storage is not one-size-fits-all. A common mistake in system design interviews is treating disk storage as a generic entity. Selecting the wrong storage tier (e.g., attempting to run a relational database on object storage, or storing petabytes of video files on block storage) leads to cost overruns, severe performance bottlenecks, or system failures.

Storage solutions are categorized into three distinct paradigms based on their **abstraction level**, **access protocol**, **data organization**, and **performance characteristics**:

1. **Block Storage** (e.g., AWS EBS, SAN, NVMe-oF)
2. **File Storage** (e.g., AWS EFS, Network File System - NFS, SMB)
3. **Object Storage** (e.g., AWS S3, Google Cloud Storage, Ceph RADOS, MinIO)

---

## 📑 Table of Contents

1. [The Storage Taxonomy & Abstraction Pyramid](#1-the-storage-taxonomy--abstraction-pyramid)
2. [Block Storage Deep Dive](#2-block-storage-deep-dive)
   * [Core Mechanics & Architecture](#21-core-mechanics--architecture)
   * [Performance Profile & IOPS](#22-performance-profile--iops)
   * [Primary Use Cases & Limitations](#23-primary-use-cases--limitations)
3. [File Storage Deep Dive](#3-file-storage-deep-dive)
   * [Core Mechanics & Hierarchical Tree](#31-core-mechanics--hierarchical-tree)
   * [Multi-Attach & File Locking](#32-multi-attach--file-locking)
   * [Primary Use Cases & Limitations](#33-primary-use-cases--limitations)
4. [Object Storage Deep Dive](#4-object-storage-deep-dive)
   * [Flat Key-Value Namespace & Immutability](#41-flat-key-value-namespace--immutability)
   * [HTTP REST API Interface](#42-http-rest-api-interface)
   * [Consistency Models: Eventual vs. Strong Read-After-Write](#43-consistency-models-eventual-vs-strong-read-after-write)
   * [Durability Mechanics: 3x Replication vs. Erasure Coding](#44-durability-mechanics-3x-replication-vs-erasure-coding)
5. [Architectural Comparison Matrix](#5-architectural-comparison-matrix)
6. [Real-World System Design Scenarios](#6-real-world-system-design-scenarios)
   * [Scenario A: Netflix Video Streaming Platform](#scenario-a-netflix-video-streaming-platform)
   * [Scenario B: Large-Scale AI/ML Training Pipeline](#scenario-b-large-scale-aiml-training-pipeline)
   * [Scenario C: Enterprise Database Clusters](#scenario-c-enterprise-database-clusters)
7. [System Design Interview Decision Flowchart & Cheat Sheet](#7-system-design-interview-decision-flowchart--cheat-sheet)

---

## 1. The Storage Taxonomy & Abstraction Pyramid

```
+-----------------------------------------------------------------------+
|                         APPLICATION LAYER                             |
+-----------------------------------------------------------------------+
      │                                │                          │
      │ HTTP (PUT/GET)                 │ POSIX System Calls       │ Block i/o (SCSI/NVMe)
      ▼                                ▼                          ▼
┌──────────────────┐          ┌──────────────────┐       ┌──────────────────┐
│  OBJECT STORAGE  │          │   FILE STORAGE   │       │  BLOCK STORAGE   │
│   (AWS S3/GCS)   │          │   (AWS EFS/NFS)  │       │  (AWS EBS/SAN)   │
├──────────────────┤          ├──────────────────┤       ├──────────────────┤
│ Flat Key-Value   │          │ Hierarchical Tree│       │ Fixed-Size Blocks│
│ Objects + Meta   │          │ Folders & Files  │       │ (4KB Sectors)    │
└──────────────────┘          └──────────────────┘       └──────────────────┘
```

The storage hierarchy spans from low-level raw hardware interfaces to high-level HTTP web services:

* **Block Storage:** Operates at the **hardware level**. It presents raw, unformatted storage sectors directly to the operating system kernel.
* **File Storage:** Operates at the **OS directory level**. It exposes a shared file system hierarchy with folders, files, and POSIX permissions.
* **Object Storage:** Operates at the **application API level**. It exposes an HTTP REST endpoint managing immutable objects containing data, custom metadata, and a unique key identifier.

---

## 2. Block Storage Deep Dive

### 2.1 Core Mechanics & Architecture

Block storage splits data into fixed-size storage chunks called **blocks** (typically 4KB to 64KB). Each block is assigned a unique logical block address (LBA).

```
Data Stream ──> [ Block 001 ] [ Block 002 ] [ Block 003 ] [ Block 004 ]
                      │             │             │             │
                      ▼             ▼             ▼             ▼
               ┌───────────────────────────────────────────────────┐
               │    SAN Controller / Network Storage Array Board   │
               └───────────────────────────────────────────────────┘
```

* **No Metadata at Block Level:** The block storage system knows nothing about files, filenames, file types, or directory paths. It only knows block numbers and raw bytes.
* **OS File System Required:** An operating system must format the raw block device with a filesystem (e.g., **ext4**, **xfs**, or **NTFS**) to translate file operations into block reads and writes.

---

### 2.2 Performance Profile & IOPS

Block storage provides the **highest performance** and **lowest latency** of any network-attached storage type:

* **Sub-millisecond Latency:** Direct block addressing bypasses filesystem lookup overhead.
* **High IOPS (Input/Output Operations Per Second):** Provisioned IOPS volumes (e.g., AWS EBS `io2 Block Express`) scale up to **256,000 IOPS** and **4,000 MB/s throughput** per volume with latency as low as sub-200 microseconds.
* **Random Read/Write Efficiency:** Allows modifying a single byte inside a 100 GB file by overwriting only the specific 4KB block on disk without touching the remaining 99.99 GB.

---

### 2.3 Primary Use Cases & Limitations

#### Ideal Use Cases:
1. **Relational Databases (OLTP):** PostgreSQL, MySQL, Oracle, Microsoft SQL Server require random disk I/O, atomic in-place updates, and write-ahead log (WAL) syncs (`fsync`).
2. **NoSQL Storage Nodes:** Cassandra SSTables, MongoDB WiredTiger data files.
3. **Virtual Machine Boot Disks:** Root volumes for AWS EC2 instances or VMware ESXi hypervisors.

#### Key Limitations:
* **Single-Attach Constraint:** Under normal configurations, a block volume can only be attached to **one compute instance at a time** (AWS EBS volumes are scoped to a single Availability Zone).
* **Cost:** Expensive per GB ($0.08 - $0.125/GB/month for general SSD + provisioned IOPS fees).
* **Capacity Limit:** Individual volume sizes are capped (e.g., AWS EBS maximum volume size is 64 TB).

---

## 3. File Storage Deep Dive

### 3.1 Core Mechanics & Hierarchical Tree

File storage manages data in a traditional **hierarchical folder tree**. Files are identified by a path (e.g., `/var/log/app/output.log`).

```
                          [ Root / ]
                         /          \
                  [ home/ ]        [ var/ ]
                  /       \           │
             [ user1 ]  [ user2 ]  [ log/ ] ──> output.log
```

* **Metadata Management:** Stores extensive file metadata (owner, group permissions, creation date, access time, file size).
* **Protocols:** Accessed over standard network protocols such as **NFS** (Linux) or **SMB/CIFS** (Windows).

---

### 3.2 Multi-Attach & File Locking

The primary advantage of Network File Storage is **concurrent multi-instance access**:

* Hundreds or thousands of compute nodes can concurrently mount the same NFS volume over a Virtual Private Cloud (VPC).
* **POSIX File Locking:** Supports mandatory and advisory file locks (`flock`, `fcntl`), allowing multiple processes to coordinate read/write operations without corrupting shared files.

---

### 3.3 Primary Use Cases & Limitations

#### Ideal Use Cases:
1. **Shared Web Content Management (CMS):** Hosting WordPress media folders shared across a auto-scaling cluster of PHP servers.
2. **Legacy Enterprise Software Migration:** Applications expecting standard POSIX file system system calls (`open()`, `read()`, `write()`, `close()`).
3. **DevOps Shared Tools & Build Artifacts:** Shared home directories, CI/CD pipeline code repositories.

#### Key Limitations:
* **Performance Bottleneck:** Metadata operations (such as traversing directory trees with millions of tiny files or running `ls -l`) require lock negotiations, causing severe latency spikes.
* **Scalability Ceiling:** Does not scale out as effortlessly as Object Storage due to path lookup and locking contention.

---

## 4. Object Storage Deep Dive

### 4.1 Flat Key-Value Namespace & Immutability

Object Storage discards hierarchical directories entirely in favor of a **flat key-value namespace**. 

An **Object** consists of three things:
1. **Unique Key (ID):** A string identifier (e.g., `photos/2026/vacation.png`). The slashes are purely part of the string name, not physical folders!
2. **Binary Data Payload:** The actual file contents (from 0 bytes up to 5 TB in AWS S3).
3. **Metadata:** System metadata (creation date, ETag, content-type) plus **custom user metadata** key-value pairs (e.g., `user_id: 9942`, `processed: true`).

```
                    ┌──────────────────────────────────────────────┐
                    │              BUCKET NAMESPACE                │
                    ├──────────────────────────────────────────────┤
                    │ Key: "images/avatar.jpg"                     │
                    │ Metadata: { Content-Type: "image/jpeg" }     │
                    │ Payload: [ 0xFF 0xD8 0xFF 0xE0 ... ]         │
                    └──────────────────────────────────────────────┘
```

#### Immutability (Write Once, Read Many - WORM):
Objects in Object Storage are **immutable**:
* You **cannot** modify a specific byte range inside an existing object.
* Updating an object requires uploading a **complete replacement copy**. The object storage cluster writes the new object to a new location and updates its internal index.

---

### 4.2 HTTP REST API Interface

Unlike Block or File storage, Object Storage is accessed directly via standard web protocols:

```http
PUT /my-bucket/videos/movie.mp4 HTTP/1.1
Host: s3.us-east-1.amazonaws.com
Authorization: AWS4-HMAC-SHA256 ...
Content-Type: video/mp4

[ Binary Data ]
```

* **No OS File System Required:** Mobile apps, frontend clients, and microservices interact directly with storage via simple HTTP verbs (`GET`, `PUT`, `DELETE`, `HEAD`).
* **Pre-Signed URLs:** Allows backend services to generate temporary secure upload/download URLs for client browsers, bypassing app server bandwidth bottlenecks.

---

### 4.3 Consistency Models: Eventual vs. Strong Read-After-Write

Historically, object stores used **eventual consistency** due to asynchronous metadata replication across geographic clusters. 

* **The Old Problem (Pre-2020):** Uploading an object (`PUT key1`) followed immediately by a read (`GET key1`) or list (`LIST`) could return `404 Not Found` or stale data.
* **Modern Standard (AWS S3 December 2020 Update):** All AWS S3 `PUT`, `POST`, and `DELETE` operations for new and existing objects are **strongly consistent read-after-write** globally across all metadata operations.

---

### 4.4 Durability Mechanics: 3x Replication vs. Erasure Coding

To achieve extreme durability (e.g., AWS S3 **99.999999999% - 11 Nines of Durability**), object stores do not rely on hardware RAID arrays. They distribute data across separate physical storage nodes and availability zones.

#### 1. 3x Synchronous/Asynchronous Replication
* Stores 3 complete copies of each object across 3 different facilities.
* **Overhead:** $200\%$ storage overhead ($3\times$ raw capacity cost).

#### 2. Erasure Coding ($N + K$ Reed-Solomon Encoding)
To reduce storage cost for petabyte-scale data, modern object stores (S3, Ceph) use **Erasure Coding**:

An object is split into $N$ data chunks and processed mathematically to generate $K$ parity chunks.

$$\text{Total Chunks} = N + K$$

```
Original Data File (100 MB)
          │
          ▼  (8+4 Reed-Solomon Coding)
┌───┬───┬───┬───┬───┬───┬───┬───┐ ┌───┬───┬───┬───┐
│ D1│ D2│ D3│ D4│ D5│ D6│ D7│ D8│ │ P1│ P2│ P3│ P4│  (12 total chunks sent to 12 separate drive racks)
└───┴───┴───┴───┴───┴───┴───┴───┘ └───┴───┴───┴───┘
     Data Chunks (N=8)              Parity Chunks (K=4)
```

* **Fault Tolerance:** The system can reconstruct the entire original object from **ANY $N$ out of the $N+K$ chunks**. In an $8+4$ scheme, up to 4 arbitrary storage drives/racks can fail simultaneously without data loss.
* **Storage Overhead:** $\frac{K}{N} \times 100\% = \frac{4}{8} = 50\%$ overhead ($1.5\times$ cost vs $3\times$ replication!).

---

## 5. Architectural Comparison Matrix

| Feature / Metric | Block Storage (EBS) | File Storage (EFS) | Object Storage (S3) |
| :--- | :--- | :--- | :--- |
| **Data Organization** | Fixed 4KB Blocks | Hierarchical Folders/Files | Flat Key-Value Namespace |
| **Interface / Protocol** | iSCSI, NVMe-oF, Fibre Channel | NFSv4, SMB/CIFS | HTTP REST API (S3 API) |
| **Access Latency** | **Sub-millisecond (0.5 - 2 ms)** | Low (2 - 10 ms) | Moderate (10 - 100 ms) |
| **Max IOPS** | **Up to 256,000 IOPS** | Tens of thousands | Virtually Unlimited (Scales with parallel keys) |
| **In-place Modifications** | ✅ Yes (Byte-level update) | ✅ Yes (Modify parts of file) | ❌ No (Immutable WORM) |
| **Concurrent Access** | ❌ 1 Instance per volume | ✅ Thousands of Instances | ✅ Millions of Clients |
| **Scalability Limit** | Terabytes (64 TB per volume) | Petabytes | **Exabytes (Unbounded)** |
| **Cost per GB/Month** | High (~$0.08 - $0.125 / GB) | Medium (~$0.30 / GB standard) | **Low (~$0.023 / GB standard, $0.00099 Glacier)** |
| **Durability Guarantee** | 99.999% (Single AZ) | 99.999999999% (11 9s) | **99.999999999% (11 9s across multiple AZs)** |
| **Metadata Flexibility** | None | Limited POSIX Attributes | **Extensive Custom Key-Value Pairs** |

---

## 6. Real-World System Design Scenarios

### Scenario A: Netflix Video Streaming Platform

How does Netflix store its multi-petabyte movie catalog, customer metadata, and transcoding cache?

```
                                  [ User Request ]
                                         │
                 ┌───────────────────────┴───────────────────────┐
                 │                                               │
                 ▼                                               ▼
     ┌───────────────────────┐                       ┌───────────────────────┐
     │  CockroachDB / Cassandra │                     │       AWS S3          │
     │    (Block Storage/EBS)│                       │   (Object Storage)    │
     ├───────────────────────┤                       ├───────────────────────┤
     │ Customer Profiles,    │                       │ Master Video Blobs,   │
     │ Watch History,        │                       │ Subtitle files,       │
     │ Movie Metadata        │                       │ Audio Tracks          │
     └───────────────────────┘                       └───────────────────────┘
```

1. **AWS S3 (Object Storage):** Stores the raw video files, 4K video chunks, and audio/subtitle tracks. Cost-effective, 11-nines durable, accessible directly via CDN edge nodes.
2. **AWS EBS (Block Storage):** Attached to active database nodes (Cassandra / MySQL) holding user profiles, billing history, and session tokens requiring sub-millisecond ACID transactions.
3. **Local NVMe SSDs (Ephemeral Block Storage):** Attached to video transcoding worker nodes to store transient, high-IOPS temporary file frames during encoding.

---

### Scenario B: Large-Scale AI/ML Training Pipeline

A machine learning cluster running PyTorch/TensorFlow needs to train a computer vision model on 50 Million image files (5 TB dataset).

* **Bad Design (Direct S3 Reads):** Fetching 50 million small image files directly from S3 during training loop epochs causes HTTP handshake latency bottlenecks, keeping GPU utilization low (~15%).
* **Optimal Design (Hybrid Approach):**
  1. **Dataset Archive:** Store master dataset in **AWS S3** as consolidated large tar/TFRecord archives.
  2. **High-Speed Cache:** Before training begins, stream archives onto a shared **AWS EFS / Lustre High-Performance Parallel File System** mounted locally on GPU nodes, achieving high throughput and sequential file reading.

---

### Scenario C: Enterprise Database Clusters

Why can't you run a PostgreSQL production database directly on AWS S3 or NFS?

* **S3 Failure:** PostgreSQL updates data in 8KB pages and writes WAL (Write-Ahead Log) entries sequentially. S3 cannot perform sub-file updates or execute `fsync()`. Uploading an entire 8KB page as a new S3 object introduces 50ms network overhead per write.
* **NFS Failure:** Running PostgreSQL on NFS risks corruption if network hiccups cause stale file handle errors or break POSIX file lock assertions.
* **Correct Choice:** Use **AWS EBS Provisioned IOPS (io2)** or local NVMe drives.

---

## 7. System Design Interview Decision Flowchart & Cheat Sheet

```
Is the data unstructured (Images, Videos, Backups, Logs, ML Datasets)?
   ├── YES ──> Do you need sub-file random byte edits or POSIX execution?
   │            ├── NO  ──> Use OBJECT STORAGE (AWS S3 / GCS)  [Cheapest, Exabyte Scale]
   │            └── YES ──> Use FILE STORAGE (AWS EFS / NFS)   [Multi-Instance Mounted]
   │
   └── NO (Structured DB Data, OS Boot Volume, Custom Engine, Low Latency Needed)
                └── ──> Use BLOCK STORAGE (AWS EBS / SAN)      [Sub-ms Latency, High IOPS]
```

### 💡 Golden Rules for System Design Interviews
1. **Never store static media files (user avatars, uploaded PDFs, video clips) inside a database or block storage volume.** Put them in **Object Storage (S3)** and store only the resulting HTTP URL string in your database.
2. **If designing for extreme low-latency random reads/writes (DBs, Caches):** Choose **Block Storage**.
3. **If designing for multi-server shared file access without application code changes:** Choose **File Storage (NFS/EFS)**.
4. **If designing for massive scale, cost optimization, and global distribution:** Choose **Object Storage (S3)** with a **CDN (CloudFront)** in front.
