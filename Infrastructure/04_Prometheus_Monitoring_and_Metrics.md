# 📊 Infrastructure: Prometheus Monitoring, Metrics & Observability

This guide covers **Prometheus**: Time-series database architecture, pull-based metrics scraping, core metric types (Counter, Gauge, Histogram, Summary), PromQL query language, and Grafana dashboard integration.

---

## 🗺️ What This Guide Covers

```
    Prometheus Architecture & Monitoring
    ─────────────────────────────────────────────────────────────────────────────────
     1. Architecture            →  Pull Model vs. Push Model, Time-Series Storage
     2. The 4 Metric Types      →  Counter, Gauge, Histogram, Summary
     3. Scraping Targets        →  /metrics endpoint exposition, Exporters, Service Discovery
     4. PromQL Essentials       →  Rate, Increase, Quantiles, Aggregations
     5. Alerting & Alertmanager →  Rules, Alert Triggering, Slack/PagerDuty routing
    ─────────────────────────────────────────────────────────────────────────────────
```

---

## 1. Prometheus Pull-Based Architecture

Prometheus is a **time-series database (TSDB)** optimized for collecting numerical system metrics. Unlike Push-based metrics systems (like StatsD or DataDog), Prometheus **pulls (scrapes)** metrics via HTTP GET requests from target applications at regular intervals (e.g., every 15 seconds).

```
                         PROMETHEUS ARCHITECTURE
                         ───────────────────────

    Target Applications / Services                Prometheus Server
    ┌─────────────────────────────┐               ┌───────────────────────────┐
    │ Django / Node App           │               │ Retrieval (Scraper)       │
    │  └── GET /metrics ──────────┼── Scraping ──►│  ├── TSDB Storage         │
    ├─────────────────────────────┤ (Pull Model)  │  └── PromQL Engine        │
    │ Node Exporter (OS Metrics)  │               └─────────────┬─────────────┘
    │  └── GET /metrics ──────────┼                             │ PromQL
    └─────────────────────────────┘                             ▼
                                                       Grafana Dashboards
```

---

## 2. The 4 Core Metric Types

| Metric Type | Behavior | Example Use Case |
| :--- | :--- | :--- |
| **Counter** | **Cumulative metric that only increases** (resets to 0 on restart). Never goes down. | Total HTTP requests served, Total errors thrown (`http_requests_total`) |
| **Gauge** | **Numerical value that goes UP and DOWN**. Represents current state. | Memory usage, CPU temperature, active WebSocket connections (`active_users`) |
| **Histogram** | Samples observations (usually durations or sizes) and counts them in **configurable buckets**. | HTTP request latency distribution (`http_request_duration_seconds_bucket`) |
| **Summary** | Similar to Histogram, but calculates **streaming quantiles** (e.g., p95, p99) directly on the client side. | Exact latency percentiles over a rolling time window |

---

## 3. PromQL (Prometheus Query Language) Essentials

PromQL allows real-time aggregation and filtering over time-series metric data.

```promql
# 1. Calculate per-second rate of HTTP requests over the last 5 minutes
rate(http_requests_total[5m])

# 2. Calculate 5-minute error rate percentage across HTTP 5xx responses
sum(rate(http_requests_total{status=~"5.."}[5m])) 
  / 
sum(rate(http_requests_total[5m])) * 100

# 3. Calculate 95th percentile latency (p95) from Histogram buckets
histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))
```

---

## 4. Exposition Endpoint Example (`/metrics`)

Applications expose metrics over HTTP using client libraries (e.g., `prometheus_client` in Python).

```python
from prometheus_client import Counter, Histogram, generate_latest
from django.http import HttpResponse

# Define metrics
REQUEST_COUNT = Counter('app_requests_total', 'Total app requests', ['method', 'endpoint'])
LATENCY = Histogram('app_request_duration_seconds', 'Request latency', ['endpoint'])

def my_view(request):
    start_time = time.time()
    
    # Process request...
    
    REQUEST_COUNT.labels(method=request.method, endpoint='/api/orders').inc()
    LATENCY.labels(endpoint='/api/orders').observe(time.time() - start_time)
    return JsonResponse({"status": "ok"})

# Scrape Endpoint (/metrics)
def metrics_view(request):
    return HttpResponse(generate_latest(), content_type="text/plain; version=0.0.4")
```
