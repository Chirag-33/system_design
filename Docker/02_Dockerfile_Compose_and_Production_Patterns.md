# 🐳 Dockerfile, Docker Compose & Production Deployment Patterns

This guide covers `Dockerfile` best practices, multi-stage builds, `docker-compose.yml` orchestration, environment variable security, healthchecks, and production container hardening.

---

## 🗺️ What This Guide Covers

```
    Dockerfile & Compose Production Architecture
    ─────────────────────────────────────────────────────────────────────────────────
     1. Production Dockerfile   →  ENV variables, non-root user, slim base images
     2. ENTRYPOINT vs. CMD      →  Exec form, argument overrides, entrypoint scripts
     3. ARG vs. ENV             →  Build-time args vs. Runtime environment secrets
     4. Docker Compose          →  Services, networks, volumes, depends_on + healthcheck
     5. Production Hardening    →  Security, logging drivers, restart policies
    ─────────────────────────────────────────────────────────────────────────────────
```

---

## 1. Production-Grade `Dockerfile` Pattern

### Standard Python / Django `Dockerfile`

```dockerfile
# 1. Use an official, lightweight base image
FROM python:3.11-slim

# 2. Set environment flags
# Prevents Python from writing .pyc files to disk
ENV PYTHONDONTWRITEBYTECODE=1
# Ensures stdout/stderr logs stream immediately (unbuffered) to docker logs
ENV PYTHONUNBUFFERED=1

# 3. Create non-root system user for security
RUN adduser --disabled-password --gecos "" appuser

# 4. Set working directory
WORKDIR /app

# 5. Install system dependencies & Python packages (Leveraging Layer Cache)
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# 6. Copy application code
COPY . /app/

# 7. Change ownership to non-root user
RUN chown -R appuser:appuser /app
USER appuser

# 8. Expose application port
EXPOSE 8000

# 9. Healthcheck instruction
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:8000/health/ || exit 1

# 10. Default execution command (Exec Form)
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "3", "myproject.wsgi:application"]
```

---

### `.dockerignore` Best Practices

Always include a `.dockerignore` file in your repository to prevent bloated images, slow build contexts, and accidental credential leaks.

```
# .dockerignore
.git
.gitignore
__pycache__/
*.pyc
*.pyo
*.pyd
.env*
venv/
env/
.pytest_cache/
htmlcov/
media/
static/
Dockerfile
docker-compose*.yml
```

---

## 2. `ENTRYPOINT` vs. `CMD` Deep Dive

| Feature | `ENTRYPOINT` | `CMD` |
| :--- | :--- | :--- |
| **Purpose** | Sets the fixed binary/executable for the container | Supplies default arguments to `ENTRYPOINT` (or default command) |
| **Overridable?** | Hard to override (requires `docker run --entrypoint`) | Easily overridden by appending args to `docker run image <args>` |

```
                       ENTRYPOINT & CMD EXECUTION COMBINATIONS
                       ───────────────────────────────────────

   Dockerfile Definition:
   ENTRYPOINT ["python", "manage.py"]
   CMD ["runserver", "0.0.0.0:8000"]

   Execution 1: docker run myimage
   ► Executed command: python manage.py runserver 0.0.0.0:8000

   Execution 2: docker run myimage migrate
   ► Executed command: python manage.py migrate  (CMD replaced by "migrate")
```

### Production Entrypoint Script Pattern (`entrypoint.sh`)

Use an entrypoint shell script to execute pre-flight database migrations before launching the application server:

```bash
#!/bin/sh
# entrypoint.sh

# Exit immediately if a command exits with a non-zero status
set -e

echo "Running database migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput

# Execute the container's main command (passed via CMD)
exec "$@"
```

```dockerfile
# In Dockerfile:
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "myproject.wsgi:application"]
```

---

## 3. `ARG` vs. `ENV`: Build-Time vs. Runtime Secrets

```
                           ARG vs. ENV SCOPE MATRIX
                           ─────────────────────────

   Build Time (docker build)                   Runtime (docker run / compose)
   ─────────────────────────                   ──────────────────────────────
   ARG BUILD_VERSION="1.0.0"                   ENV DATABASE_URL="postgres://..."
   (Available ONLY during image build)         (Persists inside running container)
   ⚠️ Visible in docker history!              🔒 Injected dynamically at runtime!
```

> [!CAUTION]
> **Never store production passwords or secret keys in `ARG` or `ENV` inside a `Dockerfile`.** Any value declared inside a `Dockerfile` is baked into the image layers and can be retrieved by running `docker history <image_id>`. Injected runtime secrets must come from `.env` files or environment injectors.

---

## 4. Multi-Container Orchestration: `docker-compose.yml`

### Complete Production-Ready `docker-compose.yml`

```yaml
version: "3.8"

services:
  # 1. Database Service
  db:
    image: postgres:15-alpine
    container_name: prod_postgres
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${DB_NAME}
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER} -d ${DB_NAME}"]
      interval: 10s
      timeout: 5s
      retries: 5

  # 2. Redis Cache & Task Queue
  redis:
    image: redis:7-alpine
    container_name: prod_redis
    restart: unless-stopped
    ports:
      - "127.0.0.1:6379:6379" # Bound only to localhost for security!

  # 3. Web Application Service
  web:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: prod_django_web
    restart: unless-stopped
    command: gunicorn --bind 0.0.0.0:8000 myproject.wsgi:application
    ports:
      - "8000:8000"
    env_file:
      - .env
    environment:
      DB_HOST: db
      DB_PORT: 5432
      REDIS_URL: redis://redis:6379/0
    depends_on:
      db:
        condition: service_healthy # Waits until PostgreSQL passes healthcheck!
      redis:
        condition: service_started

volumes:
  postgres_data:
```

> [!IMPORTANT]
> **`depends_on` vs. Healthcheck:** Standard `depends_on: [db]` only checks if the database container process has started — **NOT whether PostgreSQL is ready to accept socket connections**. Adding `condition: service_healthy` ensures Django won't crash on startup due to uninitialized database connections.

---

## 5. Production Hardening & Best Practices

1. **Restart Policies**:
   * Use `restart: unless-stopped` or `restart: always` so containers recover automatically after crashes or host reboots.
2. **Logging Drivers & Log Rotation**:
   * By default, Docker logs continuously to `json-file` on disk without size caps, eventually filling host disk space.
   * Configure log rotation in `/etc/docker/daemon.json` or `docker-compose.yml`:
     ```yaml
     logging:
       driver: "json-file"
       options:
         max-size: "10m"
         max-file: "3"
     ```
3. **Never Expose Internal Databases to the Internet**:
   * Do not declare `ports: ["5432:5432"]` on database containers unless strictly required for debugging. Let containers communicate securely over the internal Docker network.
