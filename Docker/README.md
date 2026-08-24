# 🐳 Docker & Jenkins CI/CD Mastery Roadmap

Welcome to the **Docker & Jenkins CI/CD Mastery Roadmap**! This guide covers containerization architecture, production `Dockerfile` & `docker-compose.yml` patterns, process model isolation (PID 1), networking, volumes, and end-to-end Jenkins declarative CI/CD automation pipelines.

---

## 🗺️ Learning Path at a Glance

```
           DOCKER & JENKINS CI/CD ROADMAP
                         │
      ┌──────────────────┼──────────────────┐
      ▼                  ▼                  ▼
  🔵 PART 1          🟢 PART 2          🟡 PART 3
  Docker Core        Dockerfile &       Jenkins CI/CD
  Architecture       Compose Patterns   Automated Pipelines
```

---

## 📁 Guide Index

| File | Topic | Key Concepts Covered | Status |
| :--- | :--- | :--- | :--- |
| [01_Docker_Core_Concepts_and_Architecture.md](file:///d:/system_design/Docker/01_Docker_Core_Concepts_and_Architecture.md) | **Docker Core Architecture** | Layer immutability, CoW, caching optimization, process model & PID 1 problem, `tini` init, named volumes vs bind mounts vs `tmpfs`, container networks (bridge, host, overlay), port forwarding (`0.0.0.0`) | ✅ Done |
| [02_Dockerfile_Compose_and_Production_Patterns.md](file:///d:/system_design/Docker/02_Dockerfile_Compose_and_Production_Patterns.md) | **Dockerfile & Compose Patterns** | Production Dockerfile, `.dockerignore`, `ENTRYPOINT` vs `CMD` exec form, `ARG` vs `ENV` secret security, `docker-compose.yml` (`depends_on` + healthcheck), non-root execution, log rotation | ✅ Done |
| [03_Jenkins_CI_CD_Pipelines_and_Automation.md](file:///d:/system_design/Docker/03_Jenkins_CI_CD_Pipelines_and_Automation.md) | **Jenkins CI/CD Pipelines** | Declarative syntax (`pipeline`, `agent`, `stages`, `post`), secrets management (`withCredentials`), Webhooks vs SCM polling vs Cron, artifacts archiving vs caching, end-to-end deployment pipeline | ✅ Done |

---

## 📈 Learning Progress Tracker

| Topic | Level | Status |
| :--- | :--- | :--- |
| Image Layers & Cache Optimization | 🟢 Basics | ✅ Done |
| Process Model & PID 1 Signal Handling | 🟡 Intermediate | ✅ Done |
| Storage: Volumes vs. Bind Mounts | 🟢 Basics | ✅ Done |
| Container Networks & Service Discovery | 🟡 Intermediate | ✅ Done |
| Production Dockerfile & Non-Root Execution | 🟡 Intermediate | ✅ Done |
| `ENTRYPOINT` vs. `CMD` Exec Form | 🟡 Intermediate | ✅ Done |
| `ARG` vs. `ENV` Secrets Security | 🟡 Intermediate | ✅ Done |
| Multi-Container Compose with Healthchecks | 🔴 Advanced | ✅ Done |
| Jenkins Declarative Pipelines | 🟡 Intermediate | ✅ Done |
| Secure Credentials (`withCredentials`) | 🟡 Intermediate | ✅ Done |
| Git Webhooks & Automated Triggers | 🟡 Intermediate | ✅ Done |
| Artifact Archiving vs. Build Caching | 🟡 Intermediate | ✅ Done |
