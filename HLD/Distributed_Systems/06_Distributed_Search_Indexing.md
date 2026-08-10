# 🔍 Distributed Search & Indexing: Architecture of Full-Text Search Engines

In typical transactional databases (OLTP), queries target specific rows using exact matching (e.g., `WHERE user_id = 123` or `WHERE status = 'ACTIVE'`). These databases leverage B+ Trees or LSM Trees to locate keys with $O(\log N)$ complexity.

However, when users type search queries like `"best high-performance database for microservices"`, transactional indexes fail. Performing wildcard queries like `LIKE '%database%'` forces the database to perform slow, linear table scans. Furthermore, relational databases cannot score documents by text relevance.

To solve this, modern full-text search engines (such as Elasticsearch and Apache Solr, powered by Apache Lucene) use a highly optimized data structure called the **Inverted Index** distributed across a cluster of nodes.

---

## 📑 Table of Contents

1. [Why Relational B+ Trees Fail at Full-Text Search](#1-why-relational-b-trees-fail-at-full-text-search)
2. [The Inverted Index Internals](#2-the-inverted-index-internals)
   * [The Document Preprocessing Pipeline](#21-the-document-preprocessing-pipeline)
   * [Term Dictionary & Postings Lists](#22-term-dictionary--postings-lists)
3. [Distributed Indexing Architecture](#3-distributed-indexing-architecture)
   * [Documents, Indices, and Shards](#31-documents-indices-and-shards)
   * [Document Routing Mechanics](#32-document-routing-mechanics)
4. [Search Engine Request Flows](#4-search-engine-request-flows)
   * [The Write Path (Indexing Documents)](#41-the-write-path-indexing-documents)
   * [The Read Path (Two-Phase Search Protocol)](#42-the-read-path-two-phase-search-protocol)
5. [Relevance Scoring Math: TF-IDF vs. BM25](#5-relevance-scoring-math-tf-idf-vs-bm25)
6. [System Design Interview Cheat Sheet](#6-system-design-interview-cheat-sheet)

---

## 1. Why Relational B+ Trees Fail at Full-Text Search

A **B+ Tree** index is structured to quickly find keys based on their prefix. For example, if you index a column of titles, the B+ Tree keeps the titles sorted lexicographically. 

```
                       [ Root Node: G - P ]
                            /        \
             [ Leaf: A - F ]          [ Leaf: Q - Z ]
```

* **The Prefix Problem:** If you search for a substring at the beginning of a title (e.g., `WHERE title LIKE 'Database%'`), the index can navigate down the tree. But if you search for a substring in the middle or end (e.g., `WHERE title LIKE '%Database%'`), the index is useless. The database engine must scan every single page on disk.
* **Lack of Term Intersection:** If you search for multiple terms (e.g., `"Distributed Caching"`), a relational database must find rows matching `"Distributed"` and rows matching `"Caching"`, and then perform a slow hash-join or index-merge on the intermediate result sets.
* **No Relevance Scoring:** A database index only performs binary matching (the row matches or it doesn't). It cannot compute how relevant a text block is to a user's intent.

---

## 2. The Inverted Index Internals

The foundational data structure of full-text search is the **Inverted Index**. Instead of mapping a document to the words it contains, an inverted index **maps words (terms) to the list of documents they appear in**.

---

### 2.1 The Document Preprocessing Pipeline

Before a document's text is indexed, it passes through an **Analyzer** consisting of three stages:

```
[ Raw Text ] ──> [ Character Filters ] ──> [ Tokenizer ] ──> [ Token Filters ] ──> [ Terms ]
```

1. **Character Filters:** Strip HTML tags (e.g., `<html>`) or convert characters (e.g., mapping `&` to `and`).
2. **Tokenizer:** Break the stream of characters into individual words (tokens), usually splitting on whitespace and punctuation.
3. **Token Filters:** Post-process the tokens:
   * **Lowercasing:** Convert all tokens to lowercase (so `"Database"` matches `"database"`).
   * **Stop-Word Removal:** Remove high-frequency, low-meaning words like `"the"`, `"is"`, `"at"`, and `"on"`.
   * **Stemming / Lemmatization:** Reduce words to their base root form (e.g., `"jumping"`, `"jumps"`, and `"jumped"` are all normalized to `"jump"`).

---

### 2.2 Term Dictionary & Postings Lists

Once analyzed, the terms are written into the index structure, which is divided into two primary parts:

* **Term Dictionary:** A sorted list of all unique terms across all documents. Because it is sorted, search engines can keep it in memory (using structures like Finite State Transducers) for fast lookup.
* **Postings Lists:** For every term in the dictionary, a postings list points to an array of document IDs where the term appears, along with the positions of the term (for phrase matching) and term frequencies.

#### Example:
Suppose we have two documents:
* **Doc 1:** *"The distributed system is fast."* (Analyzed: `["distribut", "system", "fast"]`)
* **Doc 2:** *"Fast system scaling."* (Analyzed: `["fast", "system", "scale"]`)

The resulting inverted index looks like this:

| Term | Postings List (Doc IDs + Positions) |
| :--- | :--- |
| **distribut** | `[Doc 1 (Pos 1)]` |
| **fast** | `[Doc 1 (Pos 4), Doc 2 (Pos 0)]` |
| **scale** | `[Doc 2 (Pos 2)]` |
| **system** | `[Doc 1 (Pos 2), Doc 2 (Pos 1)]` |

> [!NOTE]
> **Postings List Compression:**
> Because postings lists can contain millions of document IDs, search engines store them as **sorted deltas** (e.g., instead of `[1002, 1005, 1009]`, they store `[1002, 3, 4]`) and compress them using algorithms like **Frame of Reference (FOR)** to minimize disk read latency.

---

## 3. Distributed Indexing Architecture

To handle petabytes of data, search engines partition their indexes across multiple machines in a cluster. The architecture described below is the model used by Elasticsearch.

---

### 3.1 Documents, Indices, and Shards

* **Document:** The basic unit of information (represented as a JSON object).
* **Index:** A logical namespace that groups documents together (analogous to a table in a relational database).
* **Shard:** A single, fully functional instance of Apache Lucene. An index is split into one or more primary shards to distribute data.

```
┌──────────────────────────────────────────────┐
│                  Search Index                │
│  ┌────────────────┐      ┌────────────────┐  │
│  │ Primary Shard 0│      │ Primary Shard 1│  │
│  │ (Lucene Index) │      │ (Lucene Index) │  │
│  └────────────────┘      └────────────────┘  │
└──────────────────────────────────────────────┘
```

Each primary shard has zero or more **Replica Shards** for high availability and read scalability. Replica shards are kept on different physical nodes than their primary shard to tolerate hardware failures.

---

### 3.2 Document Routing Mechanics

When you write a document to an index, the search engine must decide which primary shard should store it. It uses a deterministic hashing formula:

$$\text{Shard ID} = \text{hash}(\text{routing\_key}) \pmod{\text{number\_of\_primary\_shards}}$$

* The `routing_key` defaults to the document's `_id` field.
* **Immutability of Primary Shard Count:** Because the formula depends on the total number of primary shards, **you cannot change the number of primary shards once an index is created**. Changing the denominator would cause future document lookups to hash to different shards, making existing documents unfindable. To scale shards, you must create a new index and perform a complete **Reindex** operation.

---

## 4. Search Engine Request Flows

A distributed search cluster consists of multiple nodes. Any node can receive client requests; the node that receives the request acts as the **Coordinating Node**.

---

### 4.1 The Write Path (Indexing Documents)

When a client sends a write request to index a new document:

1. **Routing:** The client sends the document to any node (Coordinating Node). The Coordinating Node hashes the document ID to find the destination primary shard.
2. **Primary Execution:** The Coordinating Node forwards the request to the node holding the **Primary Shard**. The primary shard validates the document and processes it locally.
3. **Replication:** The Primary Shard forwards the indexing request in parallel to all **Replica Shards**.
4. **Acknowledgment:** Once all replica shards successfully index the document and acknowledge back to the primary, the primary reports success to the Coordinating Node, which responds to the client.

```
[Client] ──> [Coordinating Node] ──(Route)──> [Primary Shard Node]
                                                     │
                                            ┌────────┴────────┐
                                    (Parallel Write)  (Parallel Write)
                                            ▼                 ▼
                                     [Replica Shard]   [Replica Shard]
```

> [!IMPORTANT]
> **Refresh vs. Flush (Near Real-Time Search):**
> Writing to disk is slow. To keep writes fast, Lucene writes new documents to an in-memory **Indexing Buffer**. 
> 
> * **Refresh (Every 1s by default):** The indexing buffer is written to an in-memory OS file cache segment. Once in the cache, the segment is opened for search, making the documents findable. This makes search **Near Real-Time (NRT)**.
> * **Flush (Every 30m or when translog is full):** The segments are fsynced to physical disk, and the transaction log (Translog) is cleared to guarantee durability.

---

### 4.2 The Read Path (Two-Phase Search Protocol)

Search operations are complex because a query might match documents distributed across any shard in the cluster. Therefore, reads use a two-phase protocol: **Query Phase** and **Fetch Phase**.

```mermaid
sequenceDiagram
    autonumber
    Participant Client
    Participant CoordinatingNode as Coordinating Node
    Participant Shard0 as Shard 0 (Node A)
    Participant Shard1 as Shard 1 (Node B)

    Note over Client, CoordinatingNode: 1. Query Phase
    Client->>CoordinatingNode: Search Query (Size=10)
    CoordinatingNode->>Shard0: Broadcast Query
    CoordinatingNode->>Shard1: Broadcast Query

    Note over Shard0: Match terms, score docs, return top 10 IDs
    Note over Shard1: Match terms, score docs, return top 10 IDs

    Shard0-->>CoordinatingNode: IDs [102, 105...] + Scores
    Shard1-->>CoordinatingNode: IDs [201, 203...] + Scores

    Note over CoordinatingNode: Merge lists, sort by score, select top 10

    Note over Client, CoordinatingNode: 2. Fetch Phase
    CoordinatingNode->>Shard0: GET Document 102, 105
    CoordinatingNode->>Shard1: GET Document 201
    
    Shard0-->>CoordinatingNode: Return Raw Document JSONs
    Shard1-->>CoordinatingNode: Return Raw Document JSONs
    
    CoordinatingNode->>Client: Return merged search results (Top 10 JSONs)
```

#### Phase 1: The Query Phase
1. The client sends a search query to the **Coordinating Node**.
2. The Coordinating Node broadcasts the query to a set of shards (either primary or replica) for all shards in the index.
3. Each shard executes the search locally, sorting matching documents by score, and returns only a priority queue containing the document **IDs** and **sort values/scores** to the Coordinating Node (not the full document JSON).
4. The Coordinating Node merges the sorted results from all shards into a single globally sorted priority queue.

#### Phase 2: The Fetch Phase
1. The Coordinating Node identifies which specific documents are needed to fulfill the client's request (e.g., if the user asked for page 1 with `size=10`, it takes the top 10 document IDs).
2. It sends targeted `GET` requests to the individual shards holding those documents.
3. Each shard retrieves the full document JSON from disk and returns it.
4. The Coordinating Node packages the JSON documents and returns them to the client.

---

## 5. Relevance Scoring Math: TF-IDF vs. BM25

To sort search results, engines calculate a relevance score for every matching document.

### The Classical Model: TF-IDF
Traditionally, scoring was calculated using **Term Frequency-Inverse Document Frequency**:

1. **Term Frequency ($TF$):** How often does the query term appear in this document? (More occurrences = higher relevance).
2. **Inverse Document Frequency ($IDF$):** How common is the term across *all* documents in the index? If a word is rare (e.g., `"Consistent"`), it holds high informational value. If it is common (e.g., `"the"` or `"system"`), it holds low value.
3. **Field Length Norm:** If a term matches in a short title, it is more significant than if it matches in a 10,000-word paragraph.

$$\text{Score} \propto TF \times IDF$$

---

### The Modern Standard: Okapi BM25
Modern search engines use **Okapi BM25**, which improves TF-IDF by adding two key refinements:

```
Score
 ▲
 │                 /  TF-IDF (Unlimited linear growth)
 │                /
 │               /      /-- BM25 (Term Saturation limit)
 │              /    /--
 │             /  /--
 │            /--
 └────────────────────────────► Term Frequency
```

1. **Term Frequency Saturation:** In TF-IDF, if a word appears 100 times in a document, it is scored 100 times higher than if it appears once. BM25 recognizes that relevance plateaus: a term appearing 20 times isn't 20 times more relevant than one appearing 3 times. It uses a saturation constant $k_1$ to cap term frequency impact.
2. **Document Length Normalization:** BM25 normalizes document length relative to the *average* document length of all documents in the index using a tuning parameter $b$.

---

## 6. System Design Interview Cheat Sheet

#### ❓ Why shouldn't you use Elasticsearch as your primary transactional database?
* **Junior Answer:** "Elasticsearch is only for log analysis, SQL databases are for transactions."
* **Senior "Why" Answer:** Elasticsearch trades off transactional guarantees for search performance. 
  1. **No ACID transactions:** It does not support multi-document transactions with commit/rollback capabilities.
  2. **Eventually Consistent Reads:** Due to the refresh interval (default 1 second), writes are not immediately visible to reads. If you write a record and immediately read it, you may see stale data.
  3. **High Write Amplification:** Adding a document requires parsing, tokenization, stemming, updating the term dictionary, and rewriting segment files. This overhead makes ES writes significantly slower than relational database appends.
  4. **Data Loss Risk:** While ES has a translog to guarantee durability of segments, it is not designed to handle the strict constraint checking or foreign key integrity of relational schemas.

#### ❓ What is the "Deep Paging" problem in search engines?
* **Answer:** Deep paging occurs when a client requests results far down the list (e.g., page 1,000 with `size=10`, meaning documents 10,000 to 10,010).
  * In the **Query Phase**, the coordinating node must request the top 10,010 document IDs from *every single shard* in the index.
  * If there are 5 shards, the coordinating node receives $5 \times 10,010 = 50,050$ document IDs, sorts them in memory, and throws away 50,040 of them.
  * This causes high CPU, memory, and network utilization.
  * **Mitigation:** Interviews should recommend capping page results (e.g., Google only showing a few pages) or using Lucene's `search_after` cursor, which queries for documents relative to the last returned sort value instead of using absolute offsets.

#### ❓ How do you prevent split-brain in an Elasticsearch cluster?
* **Answer:** Split-brain occurs when a network partition divides the cluster, and nodes on both sides elect their own master node, creating two diverging cluster states.
  * **Modern Elasticsearch (v7+):** Uses a customized consensus algorithm (resembling Raft) where master election requires a quorum of master-eligible nodes. The cluster maintains a configuration state of the active voting nodes, preventing split-brain by ensuring only the partition containing a majority of master-eligible nodes can elect a master and accept cluster state updates.
