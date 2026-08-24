# 🐳 Docker Core: Architecture, Containers, Storage & Networking

This guide covers the core mechanics of Docker: image layer immutability, container process isolation (PID 1), storage persistence (Volumes vs. Bind Mounts), container networking modes, and security fundamentals.

---

## 🗺️ What This Guide Covers

```
    Docker Core Architecture
    ─────────────────────────────────────────────────────────────────────────────────
     1. Architecture & Layers   →  Immutability, Layer caching, Copy-on-Write (CoW)
     2. Process Model (PID 1)   →  Container isolation, Signal handling, Tini init
     3. Storage Mechanics      →  Named Volumes vs. Bind Mounts vs. tmpfs
     4. Container Networking    →  Bridge, Host, None, Overlay & DNS service discovery
     5. Port Forwarding         →  Host vs Container port mapping mechanics
    ─────────────────────────────────────────────────────────────────────────────────
```

---

## 1. Docker Images & Layer Architecture

### Image Immutability & Copy-on-Write (CoW)

A Docker Image is an **immutable, read-only package** containing the application code, runtime, system tools, libraries, and default settings.

```
       ┌─────────────────────────────────────────────────────────┐
       │                  DOCKER IMAGE LAYERS                    │
       ├─────────────────────────────────────────────────────────┤
       │ Container Layer (Read-Write)  ← Deleted when container dies│
       ├─────────────────────────────────────────────────────────┤
       │ Layer 4: COPY . /code/ (Read-Only)                      │
       │ Layer 3: RUN pip install -r requirements.txt (Read-Only)│
       │ Layer 2: WORKDIR /code (Read-Only)                       │
       │ Layer 1: FROM python:3.11-slim (Read-Only)               │
       └─────────────────────────────────────────────────────────┘
```

* **Layer Stacking**: Every instruction in a `Dockerfile` (`FROM`, `RUN`, `COPY`) creates a read-only layer.
* **Copy-on-Write (CoW)**: When a container runs, Docker adds a thin **Read-Write container layer** on top of the image stack. Changes made inside the running container (files created/modified) are written only to this top layer.
* **Immutability**: Once an image layer is created, it **cannot be changed**. Re-running or modifying code produces a new image with updated layer hashes.

---

### Layer Caching Optimization

Docker builds images sequentially from top to bottom. If a layer hasn't changed, Docker reuses the cached layer from previous builds.

```dockerfile
# ❌ POOR CACHING: COPYing code before installing dependencies
FROM python:3.11-slim
WORKDIR /code
COPY . /code/                             # 💥 Changes on every code edit!
RUN pip install -r requirements.txt       # 💥 Forces pip install to re-run every build!

# ✅ OPTIMAL CACHING: Copy dependencies first
FROM python:3.11-slim
WORKDIR /code
COPY requirements.txt /code/              # ⚡ Only changes when dependencies change
RUN pip install --no-cache-dir -r requirements.txt # ⚡ Reused from cache when code changes!
COPY . /code/                             # ⚡ Code edits only invalidate this final layer
```

---

## 2. Container Process Model & The PID 1 Problem

### Container Isolation (Namespaces & Cgroups)

Containers are **not virtual machines**. A container is simply a isolated process running directly on the host Linux kernel.

* **Linux Namespaces**: Provide process isolation.
  * `PID Namespace`: Isolates Process IDs (container processes see themselves as PID 1).
  * `NET Namespace`: Isolates network devices, IP addresses, and routing tables.
  * `MNT Namespace`: Isolates filesystem mount points.
  * `IPC / UTS Namespace`: Isolates IPC resources and hostnames.
* **Cgroups (Control Groups)**: Enforce hardware resource limits (CPU, Memory, Disk I/O).

---

### The PID 1 Problem & Signal Handling

Inside a container, your main application (`gunicorn`, `python`, `node`) runs as **PID 1** (Process ID 1).

```
   Host System                  Container Process Tree
   ───────────                  ──────────────────────
   PID 14201: docker-daemon
       └── PID 14350: containerexec ──► PID 1: python manage.py runserver (App is PID 1)
```

**Why PID 1 is Special:**
1. **Signal Handling**: Standard Linux processes ignore `SIGTERM` / `SIGINT` unless explicit handlers are registered. If PID 1 does not handle `SIGTERM`, running `docker stop` waits 10 seconds and forcibly kills the process with `SIGKILL` (causing corrupted database writes or interrupted web requests).
2. **Zombie Process Reaping**: If sub-processes spawn and die, PID 1 is responsible for reaping orphan processes. Standard apps often ignore orphan reaping, leading to resource leaks.

### Fixing PID 1 with `tini` / `exec` Form

#### Solution 1: Use Exec Form in `CMD` / `ENTRYPOINT`
Writing `CMD` in JSON exec form prevents Docker from spawning `/bin/sh -c` as PID 1.

```dockerfile
# ❌ Shell Form: /bin/sh becomes PID 1, python is PID 2 (ignores SIGTERM)
CMD python manage.py runserver 0.0.0.0:8000

# ✅ Exec Form: python directly becomes PID 1
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
```

#### Solution 2: Use Init Process (`tini` / `--init`)
For apps that spawn sub-processes, use `tini` as the init daemon:

```dockerfile
# Add tini init system to reap zombies and forward signals
RUN apt-get update && apt-get install -y tini
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "myproject.wsgi"]
```
*(Or pass `--init` when running: `docker run --init -d myimage`)*

---

## 3. Storage Persistence: Volumes vs. Bind Mounts

Without persistent storage, when a container is removed, **all data in the container layer is deleted permanently**.

```
                           STORAGE MOUNT TYPES
                           ───────────────────

       Host File System                         Container File System
    ┌──────────────────────────┐               ┌──────────────────────┐
    │ Named Volume             │──────────────►│ /var/lib/postgresql/ │ (Managed by Docker)
    │ /var/lib/docker/volumes/ │               │                      │
    ├──────────────────────────┤               ├──────────────────────┤
    │ Bind Mount               │──────────────►│ /code/               │ (Dev live-reload)
    │ /home/user/project/      │               │                      │
    ├──────────────────────────┤               ├──────────────────────┤
    │ tmpfs (RAM)              │──────────────►│ /tmp/                │ (Non-persistent RAM)
    └──────────────────────────┘               └──────────────────────┘
```

### Mount Type Comparison

| Feature | Named Volume | Bind Mount | `tmpfs` Mount |
| :--- | :--- | :--- | :--- |
| **Host Location** | Managed by Docker (`/var/lib/docker/volumes/`) | Explicit user path (e.g., `D:/project/app`) | Host Memory (RAM) |
| **Performance** | High (optimized I/O engine) | Slower on macOS/Windows VM drivers | Fast (In-Memory) |
| **Primary Use Case** | Production databases (`PostgreSQL`, `Redis`) | Development live-reloading | High-security secrets, temporary cache |
| **CLI Syntax** | `-v my_db_data:/var/lib/postgresql/data` | `-v ./code:/code` | `--tmpfs /tmp` |

---

## 4. Container Networking & Service Discovery

Docker creates virtual networks allowing containers to communicate cleanly.

```
                         DOCKER BRIDGE NETWORK
                         ─────────────────────

                  Bridge Interface: docker0 (172.17.0.1)
                 ┌──────────────────────────────────────┐
                 │                                      │
                 ▼                                      ▼
        ┌──────────────────┐                   ┌──────────────────┐
        │  Web Container   │                   │   DB Container   │
        │  IP: 172.17.0.2  │ ──► DNS: "db" ──► │  IP: 172.17.0.3  │
        │  Name: "web"     │                   │  Name: "db"      │
        └──────────────────┘                   └──────────────────┘
```

### Network Driver Types

1. **Bridge (Default User-Defined)**:
   * Isolates containers on a virtual network switch.
   * **Automatic DNS Resolution**: Containers on a user-defined bridge network can ping each other using **service names** (e.g., `http://db:5432`).
2. **Host**:
   * Removes network isolation. The container shares the host machine's IP address and port namespace directly.
   * Maximum performance, but port conflicts can occur.
3. **None**:
   * Completely disables networking for the container. Useful for isolated computation jobs.
4. **Overlay**:
   * Enables multi-host networking across different Docker hosts/Swarm nodes.

---

## 5. Port Mapping Mechanics

Container ports are private by default. Port mapping bridges the host IP interface to the container namespace.

```
       Incoming HTTP Request (Host Port 8000)
                         │
                         ▼
             ┌───────────────────────┐
             │ Host Machine: Port 8000│
             └───────────┬───────────┘
                         │ Docker NAT / iptables forwarding
                         ▼
             ┌───────────────────────┐
             │Container Port: 8000   │  (Listens on 0.0.0.0:8000)
             └───────────────────────┘
```

### Syntax & Rules: `-p <Host_Port>:<Container_Port>`

```bash
# Map host port 8000 to container port 8000
docker run -d -p 8000:8000 my_django_app
```

> [!IMPORTANT]
> **The `0.0.0.0` Binding Rule:** Inside a containerized web server (like Django `runserver` or `gunicorn`), you MUST bind to `0.0.0.0` (all interfaces), **NOT** `127.0.0.1` (localhost). If bound to `127.0.0.1`, the app only listens inside its own loopback interface and rejects forwarded requests from the host!
