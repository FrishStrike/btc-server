# BTC Price Notifier

WebSocket server that tracks Bitcoin price via [CryptoCompare](https://min-api.cryptocompare.com/), persists it to MySQL, pushes live updates to connected clients, and sends email alerts when the price moves ±$100 for offline users.

## Stack

- **FastAPI** — WebSocket + REST
- **SQLAlchemy 2 (async)** + **aiomysql** — MySQL
- **APScheduler** — price fetch every 60 seconds
- **aiosmtplib** — async email
- **structlog** — structured logging
- **Alembic** — migrations
- **Docker Compose** — local dev environment

## Project structure

```
app/
├── main.py               # FastAPI app, lifespan, scheduler bootstrap
├── dependencies.py       # Dependency injection graph
├── api/v1/
│   ├── router.py         # Mounts all v1 routes
│   ├── ws.py             # WebSocket /api/v1/ws
│   └── notify.py         # POST /api/v1/notify/{user_id}
├── core/
│   ├── config.py         # Settings via pydantic-settings
│   ├── database.py       # Async engine, session factory, Base
│   ├── exceptions.py     # Domain exceptions
│   └── logging.py        # structlog setup
├── models/               # SQLAlchemy ORM models
├── repository/           # Data access — SQL only, no business logic
├── service/              # Business logic — orchestrates repository + cache
├── cache/                # In-memory WebSocket session registry
├── schemas/              # Pydantic request/response models
└── tasks/                # APScheduler jobs
```

## Getting started

```bash
cp .env.example .env
# Fill in your values in .env

docker compose up --build
```

The app will be available at `http://localhost:8000`.  
Swagger docs: `http://localhost:8000/docs` (development only).

## Running migrations

```bash
# Generate a new migration after model changes
docker compose exec app alembic revision --autogenerate -m "description"

# Apply migrations
docker compose exec app alembic upgrade head
```

> In development the app calls `create_all` on startup so migrations are optional.  
> In production set `APP_ENV=production` and run migrations explicitly.

## WebSocket usage

Connect to `ws://localhost:8000/api/v1/ws` and send the following JSON as your first message:

```json
{"user_id": "alice", "email": "alice@example.com"}
```

The server responds with:

```json
{"event": "connected", "user_id": "alice"}
```

Every minute you will receive:

```json
{"event": "price_update", "price": 67420.50}
```

## REST usage

```bash
# Trigger an immediate price push to a user's active session
curl -X POST http://localhost:8000/api/v1/notify/alice
```

Response if active session exists:
```json
{"user_id": "alice", "delivered": true, "message": "Delivered via WebSocket."}
```

Response if no active session:
```json
{"user_id": "alice", "delivered": false, "message": "No active session — email sent."}
```

## Email alerts

When no active session exists for a user **and** the BTC price moves more than $100 since the last recorded price, an email is sent automatically to the address registered during the last WebSocket connection.
