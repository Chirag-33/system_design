# 🌐 Infrastructure: Nginx Reverse Proxy, Load Balancing & Performance

This guide covers the architecture and configuration of **Nginx**: Reverse proxying, load balancing algorithms, SSL/TLS termination, static file caching, and security rate limiting.

---

## 🗺️ What This Guide Covers

```
    Nginx Architecture & Reverse Proxying
    ─────────────────────────────────────────────────────────────────────────────────
     1. Reverse Proxy Mechanics →  Client ──► Nginx ──► Upstream App Servers
     2. Load Balancing           →  Round Robin, Least Connections, IP Hash
     3. SSL / TLS Termination   →  Decrypting HTTPS at proxy layer
     4. Static File Caching     →  Bypassing backend app servers for static assets
     5. Rate Limiting           →  Leaky Bucket algorithm for DDoS protection
    ─────────────────────────────────────────────────────────────────────────────────
```

---

## 1. Reverse Proxy vs. Forward Proxy

```
   Forward Proxy (Client-side):    Client ──► [ Proxy ] ──► Internet / Target Server
   (Hides client IP address)

   Reverse Proxy (Server-side):    Client ──► [ Nginx ] ──► Upstream App Servers
   (Hides backend server IPs)
```

### Why Use a Reverse Proxy?
1. **Security**: Hides backend application server IPs; provides a single point for firewall / WAF inspection.
2. **SSL/TLS Termination**: Handles CPU-intensive cryptographic handshakes at Nginx, forwarding unencrypted HTTP traffic to backend servers over private VPC networks.
3. **Load Balancing**: Distributes incoming HTTP requests across multiple application instances.
4. **Static Asset Offloading**: Serves static images, CSS, and JS files directly from disk without hitting Python/Node application runtimes.

---

## 2. Load Balancing Algorithms (`upstream`)

Nginx distributes incoming traffic using the `upstream` configuration block.

```nginx
# /etc/nginx/nginx.conf

upstream django_backend {
    # Load Balancing Method (Default: Round Robin)
    least_conn; # Routes requests to the server with fewest active connections

    server 10.0.0.1:8000 max_fails=3 fail_timeout=10s;
    server 10.0.0.2:8000 max_fails=3 fail_timeout=10s;
    server 10.0.0.3:8000 backup; # Used only if primary servers fail
}

server {
    listen 80;
    server_name api.example.com;

    location / {
        proxy_pass http://django_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Load Balancing Strategies Comparison

| Algorithm | Directive | Description |
| :--- | :--- | :--- |
| **Round Robin (Default)** | (None) | Cycles requests sequentially across upstream servers |
| **Least Connections** | `least_conn;` | Directs traffic to the server with fewest active requests (Best for long requests) |
| **IP Hash** | `ip_hash;` | Maps client IP to a specific server (Provides sticky sessions) |
| **Weighted** | `server 10.0.0.1 weight=3;` | Sends 3x more traffic to higher capacity servers |

---

## 3. SSL/TLS Termination & Rate Limiting

```nginx
# Rate Limiting Zone: 10 requests per second per IP
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;

server {
    listen 443 ssl http2;
    server_name example.com;

    # SSL Certificates
    ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;

    # Serve static assets directly from Nginx (Bypassing Python)
    location /static/ {
        alias /var/www/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, no-transform";
    }

    # API endpoints with Rate Limiting (Leaky Bucket)
    location /api/ {
        limit_req zone=api_limit burst=20 nodelay;
        proxy_pass http://django_backend;
    }
}
```
