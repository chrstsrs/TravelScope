# TravelScope

TravelScope is a FastAPI-based microservice for estimating travel times between an event and nearby hotels.
It combines lightweight geographical calculations (Haversine) with Redis caching for performance, supports sorting and pagination, and is ready to integrate with external APIs for more accurate travel distances.

## Design, Trade-offs & Rationale
## 1. Architecture Overview

FastAPI: chosen for its async-friendly design, auto-generated OpenAPI docs, and fast JSON serialization.

PostgreSQL: persistent storage for events and hotels.

Alembic: manages schema migrations.

Redis: in-memory cache for event→hotel distance data.

Docker Compose: orchestrates containers for the app, DB, and Redis.

pytest: for unit/integration testing.

### Layered Design

app/db/models: database entities.

app/services: business logic (search, distance computation, travel-time estimation).

app/utils: Redis caching utilities and logging setup.

app/routers: API routes (/search).

## 2. Core Concepts
### a) Haversine Distance (Baseline)

All distance calculations use the Haversine formula to compute straight-line distances between coordinates.
This ensures:

- Constant-time computation

- Independence from any external API

- A deterministic baseline for caching

### b) Redis Caching (Two-Tier System)

Redis stores per-event hotel distances in two logical sets:

- Haversine list → baseline straight-line distances.

- Accurate list → future-ready for real routing API distances, (currently use the Haversine data).

Each hotel starts in the Haversine list.
Once promoted (today still Haversine; future: from API), it moves to the Accurate list.
Event keys expire automatically after the event ends (if known) or with a sliding TTL.

### c) Travel Time Estimation

Travel time (in seconds) is computed with fixed constants:

- Walking: 5 km/h
- Driving: 30 km/h
- Public Transport: 25 km/h + 8 min overhead

- All results are rounded to the nearest whole second.

### d) Pagination & Sorting

Results can be sorted by:

- travel_time (default)

- distance

- price (mocked in DB)

Pagination is handled by limit and offset query parameters.

## 3. Trade-offs
| Aspect             | Decision                      | Rationale                                                          |
| ------------------ | ----------------------------- | ------------------------------------------------------------------ |
| Distance accuracy  | Haversine only (for now)      | Fast, deterministic, no API cost.                                  |
| Redis cache TTL    | Sliding or event-based expiry | Balances memory and correctness.                                   |
| Sync SQLAlchemy    | Not async                     | Simpler transaction control; sufficient for current scale.         |
| External API calls | Deferred                      | Structure prepared for drop-in integration (Google, Mapbox, etc.). |


## How to Run the Service
### 1) Prerequisites

Docker & Docker Compose

Python 3.11+

### 2) Environment File

Create a .env file in the project root:

```
POSTGRES_USER=travelscope
POSTGRES_PASSWORD=travelscope
POSTGRES_DB=travelscope
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
REDIS_URL=redis://redis:6379/0
```

### 3) Development Run

Run all containers (app + Postgres + Redis):

```
docker compose -f docker-compose.dev.yml up --build
```

App will start on
http://localhost:8000

### 4) Migrations

Create and apply schema:

```
docker compose -f docker-compose.dev.yml run --rm app alembic upgrade head
```

### 5) Running Tests

```
docker compose -f docker-compose.dev.yml run --rm app sh -lc "pytest -q"
```

### 6) Production Build

```
docker compose -f docker-compose.prod.yml up --build -d
```

Logs are streamed to the console via logging.py (stdout).

## Example Requests
### Example 1 — Get nearby hotels (default)

```
GET /search?event_id=1&radius_km=3
```

Response
```
{
"data": [
{
"hotelID": 10,
"latitude": 51.5074,
"longitude": -0.1278,
"distance_km": 1.12,
"estimated_travel": {
"walking": 806,
"driving": 134,
"public_transport": 568
}
}
]
}
```

### Example 2 — Filter + sort by price

```
GET /search?event_id=1&radius_km=5&modes=walking,driving&sort_by=price&limit=10&offset=0
```

### Example 3 — Error cases
| Case                      | Response Code | Message                                            |
| ------------------------- | ------------- | -------------------------------------------------- |
| Missing or invalid params | 400           | `"Missing/invalid params."`                        |
| Event not found           | 404           | `"Event not found, or no Hotels within vicinity."` |
| No hotels in radius       | 404           | `"Event not found, or no Hotels within vicinity."` |

## Assumptions & Notes

1. End dates come from the events table.
   - If an event’s enddate is known, all related Redis keys expire exactly at that timestamp.
   - If not, a sliding 24-hour TTL is used instead.
2. Prices are mock integers stored in the hotels table; real integration would fetch them from a dynamic feed.
3. Travel times are fixed and approximate — accurate routing APIs can be dropped in at the marked “REPLACEMENT” points in code.
4. Redis & Database must be running for full functionality (distance cache + storage).
5. Logging: All logs are emitted to stdout (Docker console); adjustable via log level in app/core/logging.py.

## Summary

TravelScope balances speed, clarity, and extensibility:

- Fast Haversine fallback
- Redis-backed caching
- Clean FastAPI design
- Ready for external distance APIs
- Deterministic and fully test-covered

Run it once: the cache warms up instantly, and future queries respond in milliseconds!