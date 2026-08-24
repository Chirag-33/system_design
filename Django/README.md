# 🐍 Django Study Notes

A comprehensive, structured guide to Django internals — covering the full request lifecycle, model layer, ORM advanced features, and production patterns.

---

## 📁 Guide Index

| File | Topic | Topics Covered | Status |
| :--- | :--- | :--- | :--- |
| [01_Django_CBV_Lifecycle_and_Request_Response.md](file:///d:/system_design/Django/01_Django_CBV_Lifecycle_and_Request_Response.md) | **CBV Lifecycle, Request Pipeline & Async** | `setup()`, `dispatch()`, `http_method_not_allowed()`, Nginx→App Server→Middleware→View, DRF inner lifecycle, WSGI vs ASGI, Async views (`async def`), `sync_to_async`, Async ORM & `SynchronousOnlyOperation` trap, Django Channels (WebSockets) | ✅ Done |
| [02_Django_Models_Validation_Signals_and_ORM.md](file:///d:/system_design/Django/02_Django_Models_Validation_Signals_and_ORM.md) | **Models, Signals, Transactions & ORM** | `clean()`, `full_clean()`, signal pitfalls, `update_fields`, multi-DB, constraints vs validation, indexes, abstract/proxy/multi-table inheritance, `transaction.atomic()`, `F()`, `Q()`, bulk ops | ✅ Done |

---

## 🗺️ Learning Progress

| Topic | Level | Status |
| :--- | :--- | :--- |
| CBV Lifecycle (`setup`, `dispatch`) | 🟡 Intermediate | ✅ Done |
| Full Request–Response Pipeline | 🟡 Intermediate | ✅ Done |
| DRF Inner Lifecycle | 🟡 Intermediate | ✅ Done |
| WSGI vs. ASGI Deep Dive | 🔴 Advanced | ✅ Done |
| Async Views (`async def`) & Adapters (`sync_to_async`) | 🔴 Advanced | ✅ Done |
| Async ORM & Lazy Loading Trap | 🔴 Advanced | ✅ Done |
| Django Channels & WebSockets | 🔴 Advanced | ✅ Done |
| Model Validation (`clean`, `full_clean`) | 🟡 Intermediate | ✅ Done |
| Django Signals — When & When Not | 🟡 Intermediate | ✅ Done |
| `update_fields` & Partial Saves | 🟡 Intermediate | ✅ Done |
| Multi-Database Routing | 🔴 Advanced | ✅ Done |
| Constraints vs Validation | 🟡 Intermediate | ✅ Done |
| Indexes (Composite, Partial, Expression) | 🟡 Intermediate | ✅ Done |
| Abstract / Proxy / Multi-Table Inheritance | 🟡 Intermediate | ✅ Done |
| `transaction.atomic()` & Savepoints | 🔴 Advanced | ✅ Done |
| Bulk Operations (`bulk_create`, `bulk_update`) | 🟡 Intermediate | ✅ Done |
| `F()` & `Q()` ORM Expressions | 🟡 Intermediate | ✅ Done |
