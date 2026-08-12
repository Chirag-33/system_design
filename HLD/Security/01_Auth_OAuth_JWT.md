# 🔐 Authentication & Authorization: OAuth 2.0, JWT, and Modern Auth Patterns

In any distributed system, two fundamental security questions must be answered for every request:

1. **Authentication (AuthN):** *"Who are you?"* — Verifying the identity of a user or service.
2. **Authorization (AuthZ):** *"What are you allowed to do?"* — Determining what resources and actions an authenticated identity is permitted to access.

Conflating these two concepts is one of the most common design mistakes in system design interviews. **Authentication always happens before Authorization.**

---

## 📑 Table of Contents

1. [Authentication vs Authorization — The Core Distinction](#1-authentication-vs-authorization--the-core-distinction)
2. [Session-Based Authentication (Stateful)](#2-session-based-authentication-stateful)
   * [How Sessions Work](#21-how-sessions-work)
   * [Scaling Problems with Sessions](#22-scaling-problems-with-sessions)
3. [Token-Based Authentication (Stateless)](#3-token-based-authentication-stateless)
4. [JSON Web Tokens (JWT) — Deep Dive](#4-json-web-tokens-jwt--deep-dive)
   * [JWT Structure Breakdown](#41-jwt-structure-breakdown)
   * [Signing Algorithms: HS256 vs RS256](#42-signing-algorithms-hs256-vs-rs256)
   * [JWT Verification Flow](#43-jwt-verification-flow)
   * [JWT Expiry & Refresh Token Pattern](#44-jwt-expiry--refresh-token-pattern)
   * [JWT Pitfalls & Security Vulnerabilities](#45-jwt-pitfalls--security-vulnerabilities)
5. [OAuth 2.0 — The Authorization Framework](#5-oauth-20--the-authorization-framework)
   * [Core Roles & Terminology](#51-core-roles--terminology)
   * [Authorization Code Flow (The Gold Standard)](#52-authorization-code-flow-the-gold-standard)
   * [PKCE Extension (Mobile & SPAs)](#53-pkce-extension-mobile--spas)
   * [Client Credentials Flow (Machine-to-Machine)](#54-client-credentials-flow-machine-to-machine)
   * [OAuth 2.0 Scopes](#55-oauth-20-scopes)
6. [OpenID Connect (OIDC) — Authentication on top of OAuth](#6-openid-connect-oidc--authentication-on-top-of-oauth)
7. [API Keys vs OAuth Tokens vs JWTs](#7-api-keys-vs-oauth-tokens-vs-jwts)
8. [Authorization Models: RBAC vs ABAC vs ReBAC](#8-authorization-models-rbac-vs-abac-vs-rebac)
9. [Security Best Practices for Production Systems](#9-security-best-practices-for-production-systems)
10. [System Design Interview Trade-Off Matrix](#10-system-design-interview-trade-off-matrix)

---

## 1. Authentication vs Authorization — The Core Distinction

| | Authentication (AuthN) | Authorization (AuthZ) |
|---|---|---|
| **Question** | *Who are you?* | *What can you do?* |
| **When** | First — Identity verification | Second — After AuthN succeeds |
| **Example** | Username + Password, Google Login | Can user DELETE `/posts/123`? |
| **Output** | An identity (user ID, claims) | A permission decision (allow / deny) |
| **Failure HTTP Code** | `401 Unauthorized` | `403 Forbidden` |
| **Technologies** | Passwords, OAuth, SAML, MFA | RBAC, ABAC, ReBAC, ACLs |

> 📌 **Interview Tip:** `401` means "you haven't proven who you are yet." `403` means "I know who you are, but you're not allowed."

---

## 2. Session-Based Authentication (Stateful)

### 2.1 How Sessions Work

The traditional approach used by monolithic web apps for decades:

```
User                        Server                      Session Store (Redis/DB)
 │                              │                               │
 │── POST /login (user+pass) ──>│                               │
 │                              │── Validate credentials ──────>│
 │                              │                               │
 │                              │── CREATE session_id="abc123" ─>│ (store user_id, roles, expiry)
 │<── Set-Cookie: sid=abc123 ───│                               │
 │                              │                               │
 │── GET /dashboard             │                               │
 │   Cookie: sid=abc123 ───────>│                               │
 │                              │── Lookup session "abc123" ───>│
 │                              │<── {user_id:42, role:"admin"} ─│
 │<── 200 OK (Dashboard) ───────│                               │
```

1. User submits credentials (username + password).
2. Server validates credentials against the user DB.
3. Server creates a **session record** in a centralized store (Redis, Memcached, DB).
4. Server sends back a **session ID** via a `Set-Cookie` header.
5. Browser automatically attaches the cookie to every subsequent request.
6. Server looks up the session ID on every request to retrieve the user's identity.

### 2.2 Scaling Problems with Sessions

| Problem | Description |
|---|---|
| **Sticky Sessions** | Load balancers must route a user to the same server that holds their session, limiting horizontal scalability. |
| **Central Store Bottleneck** | Every request hits the session store (Redis) — becomes a hotspot under high load. |
| **Cross-Domain Failure** | Cookies are domain-scoped; they don't work cleanly across `api.example.com` + `app.example.com` without CORS configuration. |
| **Mobile & API Clients** | Native mobile apps don't have browser cookie jars; sessions are awkward for REST APIs. |
| **Horizontal Scaling** | Adding new server instances is complicated — they all need access to the shared session store. |

---

## 3. Token-Based Authentication (Stateless)

The modern, stateless alternative. The server issues a cryptographically signed **token** that encodes the user's identity and claims. The server stores **nothing** — all state is inside the token itself.

```
User                        Server (Stateless)
 │                              │
 │── POST /login (user+pass) ──>│
 │                              │── Validate credentials
 │                              │── Generate signed JWT token
 │<── 200 OK { token: "eyJ..." }│
 │                              │
 │── GET /dashboard             │
 │   Authorization: Bearer eyJ─>│
 │                              │── Verify token signature (no DB lookup!)
 │                              │── Extract claims from payload
 │<── 200 OK (Dashboard) ───────│
```

**Key Advantage:** The server only needs its **private signing key** to verify any token — no session store required. Any server instance behind a load balancer can independently verify the token.

---

## 4. JSON Web Tokens (JWT) — Deep Dive

A **JSON Web Token (JWT)** is an open standard (RFC 7519) for transmitting information between parties as a compact, URL-safe, cryptographically signed string.

### 4.1 JWT Structure Breakdown

A JWT consists of exactly **3 Base64URL-encoded parts** separated by dots (`.`):

```
eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9
.
eyJ1c2VyX2lkIjo0Miwicm9sZSI6ImFkbWluIiwiaWF0IjoxNzIzNDUwMDAwLCJleHAiOjE3MjM0NTM2MDB9
.
SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c
│                                                │
└───────────── HEADER.PAYLOAD.SIGNATURE ─────────┘
```

#### Part 1: Header
```json
{
  "alg": "RS256",
  "typ": "JWT"
}
```

#### Part 2: Payload (Claims)
```json
{
  "sub":   "42",
  "iss":   "auth.myapp.com",
  "aud":   "api.myapp.com",
  "iat":   1723450000,
  "exp":   1723453600,
  "role":  "admin",
  "email": "alice@myapp.com"
}
```

> ⚠️ **Critical Warning:** The JWT payload is **Base64-encoded, NOT encrypted**. Anyone who gets the token can read the payload. **Never put secrets, passwords, or sensitive PII inside a JWT payload.**

#### Part 3: Signature
```
HMACSHA256(
  base64UrlEncode(header) + "." + base64UrlEncode(payload),
  SECRET_KEY
)
```
The signature ensures the token was not tampered with. If any byte in the header or payload changes, the signature verification fails.

---

### 4.2 Signing Algorithms: HS256 vs RS256

| | HS256 (Symmetric) | RS256 (Asymmetric) |
|---|---|---|
| **Algorithm** | HMAC-SHA256 | RSA-SHA256 |
| **Key Type** | Single shared secret | Public/Private key pair |
| **Signing** | Server signs with `SECRET` | Auth server signs with `PRIVATE_KEY` |
| **Verification** | Any party with `SECRET` can verify | Any party with `PUBLIC_KEY` can verify |
| **Best For** | Single server / monolith | Microservices, multi-tenant |
| **Key Distribution** | Risky — all verifiers need the secret | Safe — only distribute public key |

```
RS256 in Microservices:

  Auth Service                API Services (Stateless)
  ─────────────               ─────────────────────────
  Has: PRIVATE_KEY            Has: PUBLIC_KEY (safe to distribute)
       └──> Signs JWT              └──> Verifies JWT signature only
```

> 📌 **Always prefer RS256 (asymmetric) in microservice architectures.** Your API services only need the public key for verification — they can never forge new tokens.

---

### 4.3 JWT Verification Flow

When an API server receives a request with a JWT:

```
Incoming Request
Authorization: Bearer eyJhbGci...
        │
        ▼
┌─────────────────────────────────────────┐
│ Step 1: Split token into 3 parts        │
│         header.payload.signature        │
└────────────────────┬────────────────────┘
                     │
        ▼
┌─────────────────────────────────────────┐
│ Step 2: Verify Signature                │
│         Recompute HMAC/RSA on           │
│         header + payload                │
│         Compare with token's signature  │
│         Mismatch? Reject (401)          │
└────────────────────┬────────────────────┘
                     │
        ▼
┌─────────────────────────────────────────┐
│ Step 3: Validate Standard Claims        │
│         exp  > current_time? (Expired?) │
│         iss  == "auth.myapp.com"?       │
│         aud  == "api.myapp.com"?        │
│         Any failure? Reject (401)       │
└────────────────────┬────────────────────┘
                     │
        ▼
┌─────────────────────────────────────────┐
│ Step 4: Extract Custom Claims           │
│         user_id = payload.sub           │
│         role    = payload.role          │
│         Proceed to Authorization        │
└─────────────────────────────────────────┘
```

**All of this happens in-memory with zero database lookups** — this is why JWTs scale horizontally so well.

---

### 4.4 JWT Expiry & Refresh Token Pattern

Short-lived JWTs are critical for security — if a token is stolen, it should expire quickly. But forcing users to re-login every 15 minutes is terrible UX.

**Solution: Access Token + Refresh Token Pattern**

| Token | Lifetime | Storage | Purpose |
|---|---|---|---|
| **Access Token** (JWT) | Short (5–60 minutes) | Memory / JS variable | Sent with every API request |
| **Refresh Token** (opaque) | Long (7–90 days) | HttpOnly Cookie or secure storage | Used only to get new access tokens |

```
Client                  Auth Server              API Server
  │                          │                       │
  │── POST /login ──────────>│                       │
  │<── access_token (15min)  │                       │
  │    refresh_token (30days)│                       │
  │                          │                       │
  │── GET /data              │                       │
  │   Bearer: access_token ─────────────────────────>│
  │<── 200 OK ─────────────────────────────────────── │
  │                          │                       │
  │   [15 min later...]      │                       │
  │                          │                       │
  │── GET /data              │                       │
  │   Bearer: expired_token ─────────────────────────>│
  │<── 401 Unauthorized ──────────────────────────────│
  │                          │                       │
  │── POST /refresh          │                       │
  │   refresh_token ────────>│                       │
  │<── new access_token ─────│                       │
  │                          │                       │
  │── GET /data              │                       │
  │   Bearer: new_token ─────────────────────────────>│
  │<── 200 OK ─────────────────────────────────────── │
```

**Refresh Token Rotation:** On every refresh, issue a **new refresh token** and invalidate the old one. If the old token is ever used again (indicating theft), immediately invalidate the entire session family (detect token theft).

---

### 4.5 JWT Pitfalls & Security Vulnerabilities

#### Vulnerability 1: The `"alg": "none"` Attack
Some early JWT libraries accepted `"alg": "none"` in the header, bypassing signature verification entirely.
- **Fix:** Always explicitly whitelist allowed algorithms in your JWT library configuration. Never accept `none`.

#### Vulnerability 2: Algorithm Confusion Attack (RS256 to HS256)
If a server uses RS256 (asymmetric), an attacker can craft a token with `"alg": "HS256"` and sign it using the server's public key as the HMAC secret (since the public key is public).
- **Fix:** Hard-code the expected algorithm on the verifier side. Never derive the algorithm from the token's header.

#### Vulnerability 3: Weak Secret Keys (HS256)
HS256 with a short or guessable secret is brute-forceable offline.
- **Fix:** Use at least a 256-bit (32-byte) cryptographically random secret. Prefer RS256 for production.

#### Vulnerability 4: Storing JWT in localStorage
`localStorage` is accessible by any JavaScript on the page — vulnerable to XSS attacks.
- **Fix:** Store access tokens in JavaScript **memory only** (a variable). Store refresh tokens in `HttpOnly; Secure; SameSite=Strict` cookies (inaccessible to JS).

#### Vulnerability 5: No Token Revocation
JWTs are stateless — a revoked JWT (logged-out user, banned user) remains valid until it expires.
- **Fix:** For critical operations, maintain a **token blocklist** (denylist) in Redis keyed by JWT ID (`jti` claim). Check on every request. Alternatively, use very short expiry (5-15 min) + refresh tokens.

---

## 5. OAuth 2.0 — The Authorization Framework

**OAuth 2.0** is an *authorization framework* (not authentication!) that enables a third-party application to obtain **limited access** to a user's resources on another service, **without the user sharing their password**.

> 📌 **Key Mental Model:** OAuth answers *"Can app X access my data on service Y on my behalf?"*

**Classic Scenario:** You're building a travel app that wants to access a user's Google Calendar to check availability. OAuth 2.0 lets your app get a token to access *only* Google Calendar, scoped to *read-only*, without the user ever giving your app their Google password.

### 5.1 Core Roles & Terminology

| Role | Also Called | Description | Example |
|---|---|---|---|
| **Resource Owner** | User | The person who owns the data | Alice (Google user) |
| **Client** | Third-Party App | App requesting access to resources | Travel App |
| **Authorization Server** | IdP, Auth Server | Issues access tokens after user consent | Google's OAuth Server |
| **Resource Server** | API Server | Holds the protected resources | Google Calendar API |

---

### 5.2 Authorization Code Flow (The Gold Standard)

The most secure OAuth 2.0 flow, designed for server-side web applications.

```
User (Browser)         Client App (Server)      Auth Server (Google)     Resource Server
      │                       │                         │                       │
      │ Click "Login w/Google"│                         │                       │
      │──────────────────────>│                         │                       │
      │                       │── Redirect to Google ──>│                       │
      │                       │   client_id=XYZ         │                       │
      │                       │   redirect_uri=callback  │                       │
      │                       │   scope=calendar.read    │                       │
      │                       │   state=random_string    │                       │
      │<──────────────────────│                         │                       │
      │                       │                         │                       │
      │──── Google Login Page ────────────────────────> │                       │
      │     (User enters Google credentials)            │                       │
      │<──── Consent Screen ("Allow Travel App to...") ─│                       │
      │──── User clicks "Allow" ───────────────────────>│                       │
      │<──── Redirect to callback?code=AUTH_CODE ───────│                       │
      │                       │                         │                       │
      │──── GET callback?code=AUTH_CODE ─────────────>  │                       │
      │                       │                         │                       │
      │                       │── POST /token ─────────>│                       │
      │                       │   code=AUTH_CODE         │                       │
      │                       │   client_secret=SECRET   │                       │
      │                       │<── access_token (1hr)   │                       │
      │                       │    refresh_token (30d)  │                       │
      │                       │                         │                       │
      │                       │── GET /calendar/events ──────────────────────>  │
      │                       │   Authorization: Bearer access_token             │
      │                       │<── Calendar Data ──────────────────────────────  │
      │<── Travel App shows available slots             │                       │
```

**Why is the auth code exchanged server-side?**
The `client_secret` is required to exchange the authorization code for an access token. This exchange must happen **server-to-server** so the client secret never appears in the browser (where it could be stolen by an attacker).

---

### 5.3 PKCE Extension (Mobile & SPAs)

**PKCE (Proof Key for Code Exchange, pronounced "pixy")** solves the problem that mobile apps and Single Page Applications (SPAs) **cannot safely store a `client_secret`** (the source code is on the device or in the browser).

**PKCE replaces the client secret with a one-time cryptographic proof:**

```
Step 1: Client generates a random 'code_verifier' (43-128 char random string)
Step 2: Client computes code_challenge = BASE64URL(SHA256(code_verifier))
Step 3: Client sends code_challenge in the authorization request
Step 4: Auth server stores code_challenge
Step 5: Client sends code_verifier when exchanging the auth code for a token
Step 6: Auth server computes SHA256(code_verifier) and compares to stored code_challenge
        They must match, proving this is the same client that initiated the flow
```

Even if an attacker intercepts the authorization code in transit, they cannot use it without knowing the original `code_verifier`.

---

### 5.4 Client Credentials Flow (Machine-to-Machine)

Used when **no user is involved** — a backend service needs to access another service's API.

```
Service A (Client)                    Auth Server
        │                                  │
        │── POST /token ──────────────────>│
        │   client_id=service-a            │
        │   client_secret=abc123           │
        │   grant_type=client_credentials  │
        │   scope=data:read                │
        │<── access_token (short-lived) ───│
        │                                  │
        │── GET /internal-data ──────────> Service B
        │   Authorization: Bearer token
```

Used for: microservice-to-microservice auth, CI/CD pipeline API access, background jobs calling internal APIs.

---

### 5.5 OAuth 2.0 Scopes

Scopes define the **granularity of access** being requested. They are strings agreed upon between the Auth Server and Resource Server.

```
scope=calendar.read           → Read-only access to calendar
scope=calendar.read calendar.write → Read + write access
scope=profile email           → Basic profile info + email address
scope=openid profile email    → OpenID Connect identity token + profile
```

**Principle of Least Privilege:** Applications should always request the **minimum scopes necessary**. Users and security reviewers can inspect exactly what access an app has.

---

## 6. OpenID Connect (OIDC) — Authentication on top of OAuth

**OpenID Connect (OIDC)** is an identity layer built on top of OAuth 2.0. While OAuth only answers "what can this app access?", OIDC additionally answers "who is the user?"

| | OAuth 2.0 | OpenID Connect |
|---|---|---|
| **Purpose** | Authorization only | Authorization + Authentication |
| **Token Issued** | Access Token (opaque or JWT) | Access Token + **ID Token (JWT)** |
| **User Info** | Not standardized | Standard claims: `sub`, `name`, `email`, `picture` |
| **Use Case** | "Let app access my data" | "Log me in with Google / GitHub" |

**OIDC adds the `openid` scope** to a standard OAuth flow. When present, the Auth Server also returns an **ID Token** — a JWT containing verified user identity information.

```json
{
  "iss":   "https://accounts.google.com",
  "sub":   "110169484474386276334",
  "aud":   "client_id_of_your_app",
  "exp":   1723453600,
  "iat":   1723450000,
  "email": "alice@gmail.com",
  "name":  "Alice Smith",
  "picture": "https://..."
}
```

Your app reads the `sub` claim as the canonical user identifier (never rely on `email` — it can change).

---

## 7. API Keys vs OAuth Tokens vs JWTs

| | API Keys | OAuth Access Tokens | JWT (Self-contained) |
|---|---|---|---|
| **Format** | Opaque random string | Opaque or JWT | Structured (header.payload.sig) |
| **Stateful?** | Yes (DB lookup to verify) | Yes (introspect endpoint) | **No** (self-verifying) |
| **Revocable?** | Yes (delete from DB) | Yes (revoke at Auth Server) | Only via denylist |
| **Contains User Info?** | No (just an identifier) | No (opaque) | **Yes** (claims in payload) |
| **Expiry** | Usually long-lived or permanent | Short-lived | Short-lived (`exp` claim) |
| **Best For** | B2B APIs, server-to-server | User-delegated access | Microservice auth, stateless APIs |
| **Example** | Stripe API Key | GitHub OAuth App token | Auth0 access token |

---

## 8. Authorization Models: RBAC vs ABAC vs ReBAC

Once identity is established (AuthN), the system must determine permissions (AuthZ).

### RBAC — Role-Based Access Control

The most widely used model. Users are assigned **Roles**, and roles have **Permissions**.

```
Users ──> Roles ──> Permissions
─────────────────────────────────
alice ──> admin ──> read, write, delete
bob   ──> viewer ──> read only
```

```sql
-- Classic RBAC schema
CREATE TABLE user_roles (user_id INT, role_id INT);
CREATE TABLE role_permissions (role_id INT, permission VARCHAR);

-- Check: Can alice delete post 123?
SELECT 1 FROM user_roles ur
JOIN role_permissions rp ON ur.role_id = rp.role_id
WHERE ur.user_id = 42 AND rp.permission = 'posts:delete';
```

**Best For:** Enterprise software, SaaS platforms with clear organizational roles (admin, editor, viewer).

---

### ABAC — Attribute-Based Access Control

Access decisions are based on **attributes** of the user, resource, and environment — evaluated as policies.

```
Policy: ALLOW if:
  user.department == resource.department
  AND user.clearance_level >= resource.classification
  AND time.hour BETWEEN 9 AND 17
  AND request.ip IN company_network_range
```

**Best For:** Government systems, healthcare (HIPAA), fine-grained cloud IAM (like AWS IAM Policies).
**Trade-off:** Very flexible but complex to reason about and debug.

---

### ReBAC — Relationship-Based Access Control

Access is determined by the **graph of relationships** between users and objects. Made famous by **Google Zanzibar** (which powers Google Drive, Docs, YouTube).

```
Relationship Tuples:
  document:design_doc#owner@alice
  document:design_doc#viewer@bob
  group:engineering#member@charlie
  document:design_doc#viewer@group:engineering#member

Can charlie view document:design_doc?
  charlie is member of group:engineering
  group:engineering members can view document:design_doc
  YES ✅
```

**Best For:** Google Docs-style sharing, GitHub repository permissions, Notion pages. Handles "shared with a group" and inherited permissions naturally.

---

## 9. Security Best Practices for Production Systems

### Token Storage
| Location | XSS Vulnerable? | CSRF Vulnerable? | Recommended For |
|---|---|---|---|
| `localStorage` | Yes | No | Never for auth tokens |
| `sessionStorage` | Yes | No | Never for auth tokens |
| JS Memory (variable) | No | No | **Access Tokens** ✅ |
| `HttpOnly` Cookie | No | Yes (needs CSRF protection) | **Refresh Tokens** ✅ |

### Transport Security
- Always use **HTTPS/TLS** — never transmit tokens over plaintext HTTP.
- Use **HSTS (HTTP Strict Transport Security)** headers to prevent protocol downgrade attacks.

### CSRF Protection
- For cookie-based auth, use **Double Submit Cookie** or **SameSite=Strict** cookie attribute.
- For Bearer token auth (Authorization header), CSRF is not a concern (browsers don't auto-attach auth headers).

### Password Hashing
Never store plaintext or MD5/SHA1 hashed passwords. Use:
- **bcrypt** (cost factor 12+): Industry standard for web apps.
- **Argon2id**: Winner of the Password Hashing Competition — preferred for new systems.
- **scrypt**: Memory-hard, used by many crypto wallets.

```python
import bcrypt

# Hash password on registration
password_hash = bcrypt.hashpw(b"user_password", bcrypt.gensalt(rounds=12))

# Verify password on login (timing-safe comparison built-in)
is_valid = bcrypt.checkpw(b"user_password", password_hash)
```

### Rate Limiting Auth Endpoints
- Implement exponential backoff on login failures to prevent brute-force.
- Lockout accounts after N failed attempts (or use CAPTCHA).
- Rate limit `POST /login` by IP (e.g., 5 attempts per minute).

### Multi-Factor Authentication (MFA)
- **TOTP (Time-based One-Time Password):** Google Authenticator, Authy — 6-digit codes, 30-second window, HMAC-based.
- **WebAuthn / Passkeys:** Hardware security keys (YubiKey), biometrics — phishing-resistant, the future of auth.
- **SMS OTP:** Better than nothing, but vulnerable to SIM-swapping attacks.

---

## 10. System Design Interview Trade-Off Matrix

| Dimension | Session-Based (Stateful) | JWT (Stateless) | API Key |
|---|---|---|---|
| **Scalability** | Requires shared session store | No central store | Simple DB lookup |
| **Revocation** | Instant (delete session) | Until expiry (or denylist) | Instant (delete key) |
| **Performance** | Store lookup on every request | In-memory verification | DB lookup on every request |
| **Token Size** | Tiny (session ID only) | Large (~500 bytes+) | Small |
| **User Info in Token** | None | Full claims payload | None |
| **Best Fit** | Traditional web apps, admin dashboards | Microservices, mobile APIs | B2B APIs, developer tools |
| **Cross-Domain Auth** | Cookie scope limitations | Works anywhere (header) | Works anywhere |

---

### 💡 Quick Summary for System Design Interviews

1. **Use sessions for traditional web apps** where server-side session invalidation (logout, ban) is critical.
2. **Use JWTs for microservices** — each service can independently verify tokens without a shared session store.
3. **OAuth 2.0 + PKCE** is the standard for "Login with Google/GitHub" and third-party delegated access.
4. **OpenID Connect** is OAuth 2.0 + identity — use it when you need to know *who* the user is, not just *what* they're allowed to access.
5. **Never put secrets in JWT payloads** — they're Base64 encoded, not encrypted.
6. **Short-lived access tokens + long-lived refresh tokens** is the gold standard UX/security balance.
7. **RS256 over HS256** in multi-service architectures — distribute public keys, never share the private signing key.
