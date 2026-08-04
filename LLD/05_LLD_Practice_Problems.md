# 🛠️ LLD Practice Problems (Python Implementations)

> Low-Level Design (LLD) interviews evaluate your ability to write **clean, modular, extensible, and thread-safe Object-Oriented code**.

---

## 📑 Table of Contents

1. [The 6-Step LLD Interview Framework](#1-the-6-step-lld-interview-framework)
2. [Problem 1: Parking Lot System](#problem-1-parking-lot-system)
3. [Problem 2: Thread-Safe Rate Limiter (Token Bucket)](#problem-2-thread-safe-rate-limiter-token-bucket)
4. [Problem 3: In-Memory Key-Value Store with TTL & Transactions](#problem-3-in-memory-key-value-store-with-ttl--transactions)
5. [Problem 4: Snake & Ladder Game](#problem-4-snake--ladder-game)
6. [Top LLD Questions to Practice Next](#6-top-lld-questions-to-practice-next)

---

## 1. The 6-Step LLD Interview Framework

Use this systematic approach to crack any 45-minute LLD interview:

```
┌────────────────────────────────────────────────────────────────────────┐
│  Step 1: Clarify Scope & Requirements (5 mins)                          │
│  Step 2: Identify Core Entities & Enums (5 mins)                        │
│  Step 3: Define Class Relationships & Interfaces (10 mins)             │
│  Step 4: Design Patterns & SOLID Application (5 mins)                  │
│  Step 5: Write Clean Python Code for Core Flows (15 mins)              │
│  Step 6: Handle Concurrency & Edge Cases (5 mins)                      │
└────────────────────────────────────────────────────────────────────────┘
```

---

## Problem 1: Parking Lot System

### 📌 Requirements
1. **Capacity:** Multi-floor parking lot with different spot types (`BIKE`, `COMPACT`, `LARGE`).
2. **Vehicles:** `BIKE` fits in any spot; `CAR` fits in `COMPACT` or `LARGE`; `TRUCK` fits only in `LARGE`.
3. **Ticket:** Issued upon vehicle entry with a unique ID and timestamp.
4. **Pricing Strategy:** Flexible fee calculation based on duration (e.g., hourly rate depending on vehicle type).
5. **Extensibility:** Easy to add new spot types, vehicle types, or fee strategies without modifying core classes (Open/Closed Principle).

---

### 💻 Production-Ready Python Code

```python
from abc import ABC, abstractmethod
from enum import Enum, auto
from datetime import datetime, timedelta
import math
from typing import List, Optional, Dict


# --- Enums ---
class VehicleType(Enum):
    BIKE = auto()
    CAR = auto()
    TRUCK = auto()


class SpotType(Enum):
    BIKE = auto()
    COMPACT = auto()
    LARGE = auto()


# --- Models ---
class Vehicle:
    def __init__(self, license_plate: str, vehicle_type: VehicleType):
        self.license_plate = license_plate
        self.vehicle_type = vehicle_type


class ParkingSpot:
    def __init__(self, spot_id: str, spot_type: SpotType):
        self.spot_id = spot_id
        self.spot_type = spot_type
        self.is_occupied: bool = False
        self.parked_vehicle: Optional[Vehicle] = None

    def can_fit_vehicle(self, vehicle: Vehicle) -> bool:
        if self.is_occupied:
            return False
        if vehicle.vehicle_type == VehicleType.BIKE:
            return True  # Bike fits anywhere
        if vehicle.vehicle_type == VehicleType.CAR:
            return self.spot_type in (SpotType.COMPACT, SpotType.LARGE)
        if vehicle.vehicle_type == VehicleType.TRUCK:
            return self.spot_type == SpotType.LARGE
        return False

    def park(self, vehicle: Vehicle) -> bool:
        if self.can_fit_vehicle(vehicle):
            self.parked_vehicle = vehicle
            self.is_occupied = True
            return True
        return False

    def vacate(self) -> None:
        self.parked_vehicle = None
        self.is_occupied = False


class Ticket:
    def __init__(self, ticket_id: str, vehicle: Vehicle, spot: ParkingSpot):
        self.ticket_id = ticket_id
        self.vehicle = vehicle
        self.spot = spot
        self.entry_time: datetime = datetime.now()
        self.exit_time: Optional[datetime] = None
        self.fee: float = 0.0


# --- Strategy Pattern for Pricing ---
class PricingStrategy(ABC):
    @abstractmethod
    def calculate_fee(self, ticket: Ticket) -> float:
        pass


class HourlyPricingStrategy(PricingStrategy):
    RATES = {
        VehicleType.BIKE: 10.0,   # ₹10/hr
        VehicleType.CAR: 30.0,    # ₹30/hr
        VehicleType.TRUCK: 50.0   # ₹50/hr
    }

    def calculate_fee(self, ticket: Ticket) -> float:
        exit_time = ticket.exit_time or datetime.now()
        duration = exit_time - ticket.entry_time
        hours = math.ceil(duration.total_seconds() / 3600.0)
        rate = self.RATES.get(ticket.vehicle.vehicle_type, 20.0)
        return max(1, hours) * rate


# --- Main Manager (Facade Pattern) ---
class ParkingFloor:
    def __init__(self, floor_number: int, spots: List[ParkingSpot]):
        self.floor_number = floor_number
        self.spots = spots

    def find_available_spot(self, vehicle: Vehicle) -> Optional[ParkingSpot]:
        for spot in self.spots:
            if spot.can_fit_vehicle(vehicle):
                return spot
        return None


class ParkingLot:
    _instance = None  # Singleton Pattern

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, name: str, pricing_strategy: PricingStrategy):
        if not hasattr(self, "_initialized"):
            self.name = name
            self.pricing_strategy = pricing_strategy
            self.floors: List[ParkingFloor] = []
            self.active_tickets: Dict[str, Ticket] = {}
            self._ticket_counter = 1
            self._initialized = True

    def add_floor(self, floor: ParkingFloor) -> None:
        self.floors.append(floor)

    def park_vehicle(self, vehicle: Vehicle) -> Optional[Ticket]:
        for floor in self.floors:
            spot = floor.find_available_spot(vehicle)
            if spot:
                spot.park(vehicle)
                ticket_id = f"TICK-{self._ticket_counter}"
                self._ticket_counter += 1
                ticket = Ticket(ticket_id, vehicle, spot)
                self.active_tickets[ticket_id] = ticket
                print(f"✅ Vehicle {vehicle.license_plate} parked at Spot {spot.spot_id} (Floor {floor.floor_number}). Ticket: {ticket_id}")
                return ticket
        print(f"❌ No spot available for Vehicle {vehicle.license_plate}")
        return None

    def checkout(self, ticket_id: str) -> Optional[float]:
        ticket = self.active_tickets.get(ticket_id)
        if not ticket:
            print("❌ Invalid Ticket ID")
            return None

        ticket.exit_time = datetime.now()
        ticket.fee = self.pricing_strategy.calculate_fee(ticket)
        ticket.spot.vacate()
        del self.active_tickets[ticket_id]
        print(f"🚗 Vehicle {ticket.vehicle.license_plate} checked out. Total Fee: ₹{ticket.fee}")
        return ticket.fee


# --- Execution / Demonstration ---
if __name__ == "__main__":
    pricing = HourlyPricingStrategy()
    parking_lot = ParkingLot("City Center Parking", pricing)

    # Floor 1 Setup
    spots = [
        ParkingSpot("F1-S1", SpotType.BIKE),
        ParkingSpot("F1-S2", SpotType.COMPACT),
        ParkingSpot("F1-S3", SpotType.LARGE)
    ]
    parking_lot.add_floor(ParkingFloor(1, spots))

    # Vehicles
    car = Vehicle("MH-12-AB-1234", VehicleType.CAR)
    bike = Vehicle("MH-12-XY-9999", VehicleType.BIKE)

    # Park
    t1 = parking_lot.park_vehicle(car)
    t2 = parking_lot.park_vehicle(bike)

    # Checkout
    if t1:
        parking_lot.checkout(t1.ticket_id)
```

---

## Problem 2: Thread-Safe Rate Limiter (Token Bucket)

### 📌 Requirements
1. **Algorithm:** Token Bucket Algorithm.
2. **Behavior:** Allows up to `capacity` requests. Refills tokens at a rate of `refill_rate` tokens per second.
3. **Thread-Safety:** Must be safe under high concurrent traffic using Python `threading.Lock`.

---

### 💻 Production-Ready Python Code

```python
import time
import threading

class TokenBucketRateLimiter:
    def __init__(self, capacity: int, refill_rate_per_sec: float):
        self.capacity = capacity
        self.refill_rate = refill_rate_per_sec
        self.tokens = float(capacity)
        self.last_refill_timestamp = time.time()
        self._lock = threading.Lock()

    def _refill(self) -> None:
        now = time.time()
        time_elapsed = now - self.last_refill_timestamp
        tokens_to_add = time_elapsed * self.refill_rate
        self.tokens = min(self.capacity, self.tokens + tokens_to_add)
        self.last_refill_timestamp = now

    def allow_request(self, tokens_requested: int = 1) -> bool:
        with self._lock:  # Critical section for thread-safety
            self._refill()
            if self.tokens >= tokens_requested:
                self.tokens -= tokens_requested
                return True
            return False


# --- Demonstration with Threads ---
if __name__ == "__main__":
    # Capacity = 3, Refills 1 token every second
    limiter = TokenBucketRateLimiter(capacity=3, refill_rate_per_sec=1.0)

    def make_request(request_id: int):
        if limiter.allow_request():
            print(f"✅ Request {request_id}: Allowed")
        else:
            print(f"❌ Request {request_id}: Rate Limited (429)")

    # Simulate 5 rapid requests
    threads = [threading.Thread(target=make_request, args=(i+1,)) for i in range(5)]
    for t in threads: t.start()
    for t in threads: t.join()

    print("\nSleeping for 2 seconds to let tokens refill...")
    time.sleep(2)

    # Make another request after refill
    make_request(6)
```

---

## Problem 3: In-Memory Key-Value Store with TTL & Transactions

### 📌 Requirements
1. Core operations: `set(key, value, ttl_sec=None)`, `get(key)`, `delete(key)`.
2. Automatic TTL expiration handling.
3. Transaction support: `begin()`, `commit()`, `rollback()` with nested transaction support.

---

### 💻 Production-Ready Python Code

```python
import time
from typing import Any, Dict, Optional, List


class KeyValueStore:
    def __init__(self):
        self._store: Dict[str, Any] = {}
        self._ttl_store: Dict[str, float] = {}  # key -> expiration timestamp
        self._transaction_stack: List[Dict[str, Optional[Any]]] = []

    def _is_expired(self, key: str) -> bool:
        if key in self._ttl_store:
            if time.time() > self._ttl_store[key]:
                # Clean up expired key
                del self._store[key]
                del self._ttl_store[key]
                return True
        return False

    def set(self, key: str, value: Any, ttl_sec: Optional[int] = None) -> None:
        # If inside a transaction, record original value for rollback
        if self._transaction_stack:
            if key not in self._transaction_stack[-1]:
                self._transaction_stack[-1][key] = self._store.get(key, None)

        self._store[key] = value
        if ttl_sec:
            self._ttl_store[key] = time.time() + ttl_sec
        elif key in self._ttl_store:
            del self._ttl_store[key]

    def get(self, key: str) -> Optional[Any]:
        if self._is_expired(key):
            return None
        return self._store.get(key, None)

    def delete(self, key: str) -> None:
        if self._transaction_stack:
            if key not in self._transaction_stack[-1]:
                self._transaction_stack[-1][key] = self._store.get(key, None)

        self._store.pop(key, None)
        self._ttl_store.pop(key, None)

    # --- Transaction Management ---
    def begin((self) -> None:
        self._transaction_stack.append({})

    def commit(self) -> None:
        if not self._transaction_stack:
            raise RuntimeError("No active transaction to commit!")
        # Discard transaction log (changes are already in _store)
        self._transaction_stack.pop()

    def rollback(self) -> None:
        if not self._transaction_stack:
            raise RuntimeError("No active transaction to rollback!")

        changes = self._transaction_stack.pop()
        for key, original_val in changes.items():
            if original_val is None:
                self._store.pop(key, None)
            else:
                self._store[key] = original_val


# --- Demonstration ---
if __name__ == "__main__":
    kv = KeyValueStore()

    # Basic Operations
    kv.set("a", 100)
    print("a:", kv.get("a"))  # Output: 100

    # Transaction + Rollback Test
    kv.begin()
    kv.set("a", 200)
    kv.set("b", 300)
    print("Inside Transaction -> a:", kv.get("a"), "b:", kv.get("b"))  # 200, 300

    kv.rollback()
    print("After Rollback -> a:", kv.get("a"), "b:", kv.get("b"))      # 100, None
```

---

## Problem 4: Snake & Ladder Game

### 📌 Requirements
1. **Board:** 100 cells with customizable Snakes (move down) and Ladders (move up).
2. **Dice:** Can be standard 1-6 dice or multi-dice.
3. **Players:** Queue-based turn management until a player reaches position 100.

---

### 💻 Production-Ready Python Code

```python
import random
from collections import deque
from typing import List, Dict


class Player:
    def __init__(self, name: str):
        self.name = name
        self.position: int = 0


class Dice:
    def __init__(self, count: int = 1):
        self.count = count

    def roll(self) -> int:
        return sum(random.randint(1, 6) for _ in range(self.count))


class SnakeAndLadderGame:
    def __init__(self, board_size: int = 100):
        self.board_size = board_size
        self.snakes: Dict[int, int] = {}    # head -> tail
        self.ladders: Dict[int, int] = {}   # start -> end
        self.players: deque[Player] = deque()
        self.dice = Dice()

    def add_snake(self, head: int, tail: int):
        self.snakes[head] = tail

    def add_ladder(self, start: int, end: int):
        self.ladders[start] = end

    def add_player(self, player: Player):
        self.players.append(player)

    def play(self):
        print("🎮 Game Started!\n" + "="*30)
        while True:
            current_player = self.players.popleft()
            roll = self.dice.roll()
            new_pos = current_player.position + roll

            if new_pos > self.board_size:
                # Can't move past board size
                self.players.append(current_player)
                continue

            # Check Snakes & Ladders
            if new_pos in self.snakes:
                print(f"🐍 {current_player.name} rolled {roll}, landed on Snake at {new_pos}! Bitten down to {self.snakes[new_pos]}")
                new_pos = self.snakes[new_pos]
            elif new_pos in self.ladders:
                print(f"🪜 {current_player.name} rolled {roll}, landed on Ladder at {new_pos}! Climbed up to {self.ladders[new_pos]}")
                new_pos = self.ladders[new_pos]
            else:
                print(f"🎲 {current_player.name} rolled {roll}, moved from {current_player.position} to {new_pos}")

            current_player.position = new_pos

            if current_player.position == self.board_size:
                print(f"\n🎉 {current_player.name} WINS THE GAME!")
                break

            self.players.append(current_player)


# --- Demonstration ---
if __name__ == "__main__":
    game = SnakeAndLadderGame(board_size=100)

    # Add Snakes & Ladders
    game.add_snake(99, 10)
    game.add_snake(50, 5)
    game.add_ladder(4, 25)
    game.add_ladder(30, 85)

    # Add Players
    game.add_player(Player("Alice"))
    game.add_player(Player("Bob"))

    # Run Game
    game.play()
```

---

## 6. Top LLD Questions to Practice Next

| Question | Core Pattern Used | Key Challenge |
| :--- | :--- | :--- |
| **LRU Cache** | Doubly Linked List + Hash Map | $O(1)$ lookup and eviction |
| **ATM Machine** | State Machine Pattern | Dispensing cash, PIN auth |
| **Vending Machine** | State Pattern | Idle, HasMoney, Dispensing states |
| **BookMyShow** | Strategy + Lock | Seat reservation with lock expiration |
| **Notification Service** | Factory + Observer | Multi-channel dispatch (SMS, Email, Push) |

---

> 🎉 **Phase 1 Complete!**  
> You have mastered **SOLID Principles**, **Design Patterns**, **UML Basics**, **Concurrency**, and **LLD Practice Problems**.  
> **Next Step:** Move to **Phase 2: High-Level Design (HLD) Fundamentals** in `README.md`!
