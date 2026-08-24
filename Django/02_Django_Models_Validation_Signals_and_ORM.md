# 🟡 Django Models: Validation, Signals, Transactions & ORM Advanced

This guide covers the full Django model layer — validation pipeline, signal system and its pitfalls, `update_fields`, multi-database routing, constraints vs validation, indexing, model inheritance types, `transaction.atomic()`, and bulk/expression operations (`F`, `Q`).

---

## 🗺️ What This Guide Covers

```
    Django Model Layer Topics
    ─────────────────────────────────────────────────────────────────────
     1. Validation Pipeline        →  field clean, clean(), full_clean()
     2. Signals — When & When Not  →  overuse pitfalls, correct use cases
     3. update_fields              →  partial saves, SQL implications
     4. Multi-DB Routing           →  DATABASES, routers, .using()
     5. Constraints vs Validation  →  trust boundary, race conditions
     6. Indexes                    →  Index, composite, partial, expression
     7. Model Inheritance          →  Abstract, Proxy, Multi-table
     8. transaction.atomic()       →  atomicity, savepoints, select_for_update
     9. Bulk Operations & F/Q      →  bulk_create, bulk_update, F, Q expressions
    ─────────────────────────────────────────────────────────────────────
```

---

## 1. Django Model Validation Pipeline

Django has three distinct levels of validation, running from narrow (field-level) to broad (model-wide).

```
    full_clean()  ← Master validation method — runs all three steps
        │
        ├── 1. clean_fields()   → Each field's own validators + type conversion
        │                         Runs: field.clean(value, instance)
        │
        ├── 2. clean()          → Cross-field / model-wide logic (you override this)
        │                         e.g., start_date must be before end_date
        │
        └── 3. validate_unique() → Checks unique=True, unique_together, UniqueConstraint
```

### 1a. Field-Level Validation

Each model field has built-in validation for its type options. Custom field validators can be added via `validators=[...]`.

```python
from django.core.validators import MinValueValidator, MaxValueValidator

class Person(models.Model):
    age = models.IntegerField(validators=[
        MinValueValidator(0),   # age >= 0
        MaxValueValidator(150)  # age <= 150
    ])
    email = models.EmailField(unique=True)  # unique=True adds DB constraint + index

# Field validation happens per field, knows nothing about other fields
```

---

### 1b. `clean()` — Cross-Field / Model-Wide Validation

Override `clean()` when a validation rule **involves multiple fields together**.

```python
class Booking(models.Model):
    start_date = models.DateField()
    end_date   = models.DateField()
    price      = models.DecimalField(max_digits=10, decimal_places=2)
    discount   = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    def clean(self):
        # Cross-field rule: start must be before end
        if self.start_date and self.end_date:
            if self.start_date > self.end_date:
                raise ValidationError({
                    "end_date": "End date must be after start date."
                })

        # Another cross-field rule: discount cannot exceed price
        if self.discount > self.price:
            raise ValidationError("Discount cannot exceed price.")
```

> [!IMPORTANT]
> `clean()` is **NOT automatically called** by `save()`. You must either:
> - Use `ModelForm.is_valid()` which calls `full_clean()` automatically, OR
> - Call `obj.full_clean()` manually before `obj.save()` when creating objects outside forms.

---

### 1c. `full_clean()` — The Master Validation Method

```python
# Correct pattern for validated saves outside of forms:
def create_booking(data):
    booking = Booking(**data)
    booking.full_clean()  # Validates fields → clean() → unique checks
    booking.save()        # Only reached if validation passes
```

### Validation Summary Table

| Method | Scope | Called Automatically? | Typical Use |
| :--- | :--- | :--- | :--- |
| Field `clean()` | Single field | ✅ Yes (via `full_clean`) | Field constraints, type checks |
| `clean()` | Model-wide | Only via `full_clean()` | Cross-field logic |
| `full_clean()` | Entire model | ✅ Forms only | Manual validation before save |

---

## 2. Django Signals — When to Use & When to Avoid

### What Signals Are Good For

Signals are designed for **optional, decoupled, infrastructure-level side effects** — things the system should still work without.

```python
from django.db.models.signals import post_save
from django.dispatch import receiver

# ✅ GOOD: Cache invalidation — non-critical, optional
@receiver(post_save, sender=Article)
def clear_article_cache(sender, instance, **kwargs):
    cache.delete(f"article:{instance.id}")

# ✅ GOOD: Search index update — async, failure isolated
@receiver(post_save, sender=Article)
def update_search_index(sender, instance, **kwargs):
    reindex_article.delay(instance.id)  # Celery task

# ✅ GOOD: Audit logging — passive observer
@receiver(post_save, sender=Order)
def log_order_change(sender, instance, **kwargs):
    AuditLog.objects.create(model="Order", object_id=instance.id)

# ✅ ACCEPTABLE: Auto-create related objects (one-time, deterministic)
@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
```

---

### Why NOT to Use Signals for Notifications / Business Logic

```
    The core problem with signals:
    order.save()   ← What happens here? You can't tell by reading this line.
                     Emails are sent? Payments processed? Webhooks fire?
                     This violates "explicit is better than implicit".
```

**5 Reasons Signals Fail for Notifications:**

1. **Hidden control flow** — Nothing in the calling code reveals what will happen
2. **Harder to test** — Side effects fire unexpectedly in unit tests
3. **Synchronous by default** — A failing email server can rollback your `save()`
4. **Double-send problem** — `order.save()` twice → two emails, two push notifications
5. **No context** — The signal has no idea *why* the model was saved (user action? migration? bulk update?)

```python
# ❌ WRONG: Notifications in signals
@receiver(post_save, sender=Order)
def send_order_notification(sender, instance, **kwargs):
    send_email(instance.user, "Order confirmed!")  # Can fail, block the request, double-fire

# ✅ RIGHT: Explicit service function
def complete_order(order):
    order.mark_as_paid()
    order.save(update_fields=["status"])
    notify_user.delay(order.id)  # Celery task — async, retryable, isolated
```

**Quick Decision Checklist Before Using a Signal:**
- Can it safely fail without breaking the app? ✅ Use signal
- Should it run every time, regardless of caller? ✅ Use signal
- Would it surprise someone reading the calling code? ❌ Don't use signal
- Is it a core business rule? ❌ Don't use signal

---

## 3. `update_fields` — Partial Saves

`update_fields` is an argument to `save()` that tells Django to only update **specific columns** in the database.

```python
order.status = "paid"
order.save(update_fields=["status"])

# SQL generated:
# UPDATE orders SET status = 'paid' WHERE id = 1;
# (name, total, user_id, updated_at, etc. are NOT touched)
```

### What `update_fields` Does and Does NOT Do

| Behavior | With `update_fields` |
| :--- | :--- |
| Updates the database row | ✅ Yes (only listed columns) |
| Fires `pre_save` / `post_save` signals | ✅ Yes (signals still fire) |
| Updates `auto_now` fields | ❌ No (unless you include them) |
| Calls `full_clean()` / validation | ❌ No |
| Skips unlisted fields in SQL | ✅ Yes |

### Signals Still Fire — But Can Check `update_fields`

```python
@receiver(post_save, sender=Order)
def on_order_save(sender, instance, update_fields, **kwargs):
    # Only react when the status field specifically changed
    if update_fields and "status" not in update_fields:
        return
    # Process status change...
```

### `update_fields` vs `QuerySet.update()`

| Feature | `save(update_fields=[...])` | `QuerySet.update()` |
| :--- | :--- | :--- |
| Calls `save()` | ✅ | ❌ |
| Fires signals | ✅ | ❌ |
| Runs Python code | ✅ | ❌ |
| Updates multiple rows | ❌ | ✅ |
| Fastest for bulk | ❌ | ✅ |

**Use `QuerySet.update()`** when you want pure SQL without signals or Python logic (e.g., bulk expiry, migration scripts).

---

## 4. Multi-Database Routing

Django supports multiple database connections within a single project, controlled via **database routers**.

### Configuration

```python
# settings.py
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "main_db",
        "HOST": "primary.db.internal",
    },
    "replica": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "main_db",
        "HOST": "replica.db.internal",
    },
    "analytics": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "analytics_db",
    },
}

DATABASE_ROUTERS = ["myapp.routers.PrimaryReplicaRouter"]
```

### Primary/Replica Router

```python
class PrimaryReplicaRouter:
    def db_for_read(self, model, **hints):
        """Route reads to replica (eventually consistent)"""
        return "replica"

    def db_for_write(self, model, **hints):
        """Route writes to primary"""
        return "default"

    def allow_migrate(self, db, app_label, **hints):
        """Only run migrations on the primary database"""
        return db == "default"
```

### App-Specific Router

```python
class AppRouter:
    def db_for_read(self, model, **hints):
        if model._meta.app_label == "analytics":
            return "analytics"
        return "default"

    def db_for_write(self, model, **hints):
        if model._meta.app_label == "analytics":
            return "analytics"
        return "default"
```

### Explicit Routing (Override Automatic Routing)

```python
# Force a specific database regardless of router
User.objects.using("replica").get(id=1)
order.save(using="default")

# Run migrations on a specific database
# python manage.py migrate --database=analytics
```

### Multi-DB Limitations

```
    ❌ Cross-database ForeignKeys are NOT supported
       class Order(models.Model):
           user = models.ForeignKey(User)  # User in another DB → NOT allowed

    ❌ Transactions are per-database (no distributed 2-phase commit)
    ❌ select_related() / prefetch_related() cannot cross databases
    ✅ Workaround: store IDs, enforce integrity at application level
```

---

## 5. Constraints vs Validation — The Trust Boundary

> [!IMPORTANT]
> **Database constraints cannot be bypassed. Application validation can.**
> `User.objects.update(age=15)` bypasses all Python validation but will be rejected by a `CheckConstraint`.

```python
class User(models.Model):
    email    = models.EmailField()
    company  = models.ForeignKey(Company, on_delete=models.CASCADE)
    age      = models.IntegerField()

    def clean(self):
        """Validation — user-friendly, context-aware, can be bypassed"""
        if self.age < 18:
            raise ValidationError({"age": "Must be at least 18."})

    class Meta:
        constraints = [
            # Database enforces these — cannot be bypassed by any code path
            models.UniqueConstraint(
                fields=["email", "company"],
                name="unique_email_per_company"
            ),
            models.CheckConstraint(
                check=Q(age__gte=18),
                name="age_gte_18"
            )
        ]
```

### Why Validation Alone Is Not Enough

**Race condition in validation:**
```python
def clean(self):
    # Thread 1 and Thread 2 BOTH pass this check simultaneously
    if User.objects.filter(email=self.email, company=self.company).exists():
        raise ValidationError("Duplicate email.")
    # Both then save → DUPLICATE ROW EXISTS
```

A `UniqueConstraint` prevents this at the database level — only one transaction can win.

### When to Use Each

| Rule Type | Use Constraints | Use Validation |
| :--- | :--- | :--- |
| Must never be broken | ✅ | ✅ (complementary) |
| Complex cross-model logic | ❌ | ✅ |
| User-friendly error messages | ❌ | ✅ |
| Protection against bulk updates | ✅ | ❌ |
| Context-dependent rules | ❌ | ✅ |

**Best practice: Use both. Constraints for data integrity, validation for UX.**

---

## 6. Indexing in Django

Django indexes map directly to database indexes declared in Python via migrations.

```python
class Meta:
    indexes = [
        models.Index(fields=["created_at"]),           # Single field
        models.Index(fields=["email", "status"]),       # Composite (leftmost prefix!)
    ]
```

Django generates:
```sql
CREATE INDEX app_model_created_at_idx ON app_model (created_at);
CREATE INDEX app_model_email_status_idx ON app_model (email, status);
```

### The Leftmost Prefix Rule (Critical!)

```
    Index: (email, status)
    ──────────────────────────────────────────────────────────────────
    ✅  .filter(email="a@x.com", status="active")  → Uses index
    ✅  .filter(email="a@x.com")                   → Uses index (leftmost)
    ❌  .filter(status="active")                   → CANNOT use index efficiently
```

### Index Types

```python
# 1. Partial Index (PostgreSQL) — only index a subset of rows
models.Index(
    fields=["email"],
    condition=Q(is_active=True),
    name="active_email_idx"
)

# 2. Expression Index — for case-insensitive search
from django.db.models.functions import Lower
models.Index(
    Lower("email"),
    name="lower_email_idx"
)

# 3. db_index=True (shorthand for single-field index)
email = models.EmailField(db_index=True)

# 4. unique=True creates a UNIQUE index (constraint + index in one)
email = models.EmailField(unique=True)
```

### When to Use / Avoid Indexes

| Use When | Avoid When |
| :--- | :--- |
| Field in `filter()`, `WHERE` clause | Low-cardinality fields (is_active, status alone) |
| Field in `order_by()` | Fields rarely queried |
| Field in `JOIN` / `select_related()` | Very small tables |
| Paginating large tables | Heavy write tables (indexes slow INSERT/UPDATE/DELETE) |

### Analyzing Index Usage with `explain()`

```python
MyModel.objects.filter(email="x@example.com").explain()
# Look for: "Index Scan" (good) vs "Seq Scan" (bad — no index used)
```

---

## 7. Model Inheritance Types

Django offers three types of model inheritance with completely different database behaviors.

### Abstract Base Models (Most Common)

No database table is created for the base class. Fields are **copied into each child model's table**.

```python
class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True  # ← No table created

class Order(TimeStampedModel):    # Gets created_at and updated_at columns
    total = models.DecimalField(max_digits=10, decimal_places=2)

class Product(TimeStampedModel):  # Also gets created_at and updated_at columns
    name = models.CharField(max_length=200)
```

**Use when:** Sharing common fields/methods across models. **90% of the time.**

---

### Proxy Models (Same Table, Different Behavior)

Uses the **same database table** as the parent. Only adds Python-level behavior (methods, managers, ordering).

```python
class Order(models.Model):
    status = models.CharField(max_length=50)

class PaidOrder(Order):
    class Meta:
        proxy = True  # ← Same DB table as Order
        ordering = ["-created_at"]

    def is_refundable(self):
        return False

    objects = PaidOrderManager()  # Custom manager

# Both write to the same "orders" table
# PaidOrder adds no new columns
```

**Use when:** You want a different Python interface to the same data (different default ordering, custom manager, separate Admin registration, different methods per subtype).

---

### Multi-Table Inheritance (Separate Tables with JOIN)

Each model gets its **own table**, linked by an implicit `OneToOneField`.

```python
class Product(models.Model):
    name  = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=10, decimal_places=2)

class Book(Product):
    author = models.CharField(max_length=100)
    isbn   = models.CharField(max_length=13)

# Two tables: "products" and "books"
# books.product_ptr_id → OneToOneField → products.id
```

**Query behavior:** Every `Book.objects.get(id=1)` does an implicit JOIN:
```sql
SELECT p.name, p.price, b.author, b.isbn
FROM products p
INNER JOIN books b ON b.product_ptr_id = p.id
WHERE b.id = 1;
```

**Use when:** True "is-a" relationship where different subtypes have different fields AND you need polymorphic queries. **Use sparingly** — the implicit JOIN on every query adds overhead.

### Inheritance Comparison Table

| Feature | Abstract | Proxy | Multi-Table |
| :--- | :--- | :--- | :--- |
| Creates DB table | ❌ | ❌ | ✅ |
| Shares fields | ✅ | ❌ | ✅ |
| Can add fields | ✅ | ❌ | ✅ |
| Changes behavior | ✅ | ✅ | ✅ |
| Extra JOINs | ❌ | ❌ | ✅ |
| How often to use | 90% | Occasional | Rare |

---

## 8. `transaction.atomic()` — Atomicity in Django

`transaction.atomic()` wraps multiple database operations into a single atomic unit — either all succeed and commit, or any failure rolls back all of them.

```python
from django.db import transaction

# As a context manager
def transfer_money(from_user_id, to_user_id, amount):
    with transaction.atomic():
        sender   = Account.objects.select_for_update().get(pk=from_user_id)
        receiver = Account.objects.select_for_update().get(pk=to_user_id)

        if sender.balance < amount:
            raise ValueError("Insufficient funds")  # → triggers rollback

        sender.balance   -= amount
        receiver.balance += amount
        sender.save()
        receiver.save()
        # Both saves commit together, or neither does

# As a decorator
@transaction.atomic
def create_order(order_data):
    order   = Order.objects.create(**order_data)
    payment = Payment.objects.create(order=order, amount=order.total)
    return order
```

### Nested `atomic()` Blocks and Savepoints

Django uses **database savepoints** for nested `atomic()` calls, allowing the inner block to roll back independently without affecting the outer transaction.

```python
with transaction.atomic():              # Outer transaction
    order = Order.objects.create(...)

    try:
        with transaction.atomic():      # Inner savepoint
            payment = Payment.objects.create(order=order, amount=0)
            if payment.amount <= 0:
                raise ValueError("Invalid payment amount")  # Rolls back inner only
    except ValueError:
        # Order still exists! Only the payment was rolled back (savepoint)
        order.status = "payment_failed"
        order.save(update_fields=["status"])

# Outer block commits — order record is saved, payment is not
```

### `select_for_update()` — Row-Level Locking

Use with `atomic()` to prevent concurrent updates from stepping on each other.

```python
with transaction.atomic():
    # Locks the order row until the transaction commits or rolls back
    # Other concurrent processes trying to get this row will WAIT
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status != "pending":
        raise ValueError("Already processed")
    order.status = "processing"
    order.save(update_fields=["status"])
```

### `atomic()` Best Practices

| Do | Don't |
| :--- | :--- |
| Keep `atomic()` blocks small and fast | Wrap entire long HTTP requests in one transaction |
| Combine with `select_for_update()` for concurrency safety | Do external HTTP calls (email, Stripe) inside `atomic()` |
| Use nested `atomic()` for isolated rollbacks | Rely on `atomic()` alone for race condition prevention |
| Catch `IntegrityError` outside the block | Let uncaught exceptions silently swallow rollbacks |

> [!CAUTION]
> Never perform external side effects (send emails, call APIs, publish to queues) inside a `transaction.atomic()` block. If the transaction rolls back, the external call will already have happened — you cannot un-send an email or un-charge a payment.

---

## 9. Bulk Operations & ORM Expressions (F, Q)

### `bulk_create()` — Insert Many Rows in One Query

```python
products = [
    Product(name="Keyboard", price=149.99),
    Product(name="Mouse",    price=49.99),
    Product(name="Monitor",  price=399.99),
]

# One SQL INSERT for all 3 (vs. 3 separate save() calls)
Product.objects.bulk_create(products, batch_size=1000)

# ❌ Does NOT call save() — signals won't fire, auto_now won't update
# ❌ Does NOT validate (full_clean not called)
# ✅ Extremely fast for large data imports
```

### `bulk_update()` — Update Many Rows in One Query

```python
products = list(Product.objects.filter(price__lt=20))
for p in products:
    p.price += 5  # Modify in Python

# One SQL UPDATE for all of them (vs. N separate save() calls)
Product.objects.bulk_update(products, fields=["price"], batch_size=500)

# ❌ No signals, no auto_now, no validation
# ✅ Efficient — the only case where you load into Python AND write back bulk
```

### `F()` Expression — Database-Level Field Operations

`F()` lets you reference a field's current database value without loading it into Python first. This eliminates race conditions.

```python
from django.db.models import F

# ❌ WRONG — Race condition prone
user = User.objects.get(id=1)
user.points -= 100
user.save()
# Between get() and save(), another request could have also read old value

# ✅ CORRECT — Atomic in SQL (UPDATE users SET points = points - 100 WHERE id = 1)
User.objects.filter(id=1).update(points=F("points") - 100)

# Other F() uses
Product.objects.update(price=F("price") * 1.1)          # 10% price increase
Product.objects.filter(stock__gt=F("min_stock"))         # Compare two fields
Product.objects.annotate(margin=F("price") - F("cost"))  # Computed column
```

### `Q()` Object — Complex Filter Logic

`Q()` enables OR, NOT, and dynamic filter composition — things impossible with chained `.filter()` alone.

```python
from django.db.models import Q

# OR condition (default .filter() only supports AND)
users = User.objects.filter(
    Q(name__startswith="A") | Q(points__gt=100)
)

# NOT condition
inactive_users = User.objects.filter(~Q(is_active=True))

# Dynamic filter composition
def search_users(name=None, min_points=None, include_inactive=False):
    q = Q()
    if name:
        q &= Q(name__icontains=name)
    if min_points:
        q &= Q(points__gte=min_points)
    if include_inactive:
        q |= Q(is_active=False)
    return User.objects.filter(q)

# Combining F() and Q()
# Users whose points exceed their bonus_points field OR are inactive
users = User.objects.filter(
    Q(points__gt=F("bonus_points")) | Q(is_active=False)
)
```

### Bulk Operations & Expression Summary

| Feature | Purpose | Key Behavior |
| :--- | :--- | :--- |
| `bulk_create([...])` | Insert many rows — one SQL query | No `save()`, no signals, no validation |
| `bulk_update([...], fields)` | Update many rows — one SQL query | No `save()`, no signals, no `auto_now` |
| `F("field")` | DB-level field reference / arithmetic | Atomic SQL, no race condition |
| `Q(...)` | Complex filters: OR, AND, NOT, dynamic | Composable, nestable conditions |
