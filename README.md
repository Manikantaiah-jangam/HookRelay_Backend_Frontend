# HookRelay — Webhook Delivery & Retry Management

A Django REST Framework backend for registering webhook destinations, accepting events idempotently, delivering signed HTTP requests, recording attempts, and retrying transient failures with exponential backoff.

## Features
- Custom Django user model and JWT registration/login/refresh.
- User-owned endpoint CRUD; secrets are write-only in API responses.
- Event create/list/detail APIs with endpoint-scoped idempotency.
- HMAC-SHA256 request signature in `X-HookRelay-Signature`.
- Delivery attempt history and retry scheduling.
- Retryable HTTP statuses: 408, 429, 500, 502, 503, 504; network errors/timeouts are retried.
- Exponential backoff with a cap; honors integer `Retry-After` for 429.
- Management command to process due events.
- Automated API and delivery-service tests.

## Setup (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py makemigrations accounts endpoints events deliveries
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The first migration must create `accounts.User` before other app migrations. The command above generates the initial migrations for this clean project. Do not add a second custom user model after migrating.

## Authentication
- Register: `POST /api/auth/register/` with `username`, `email`, `password`.
- Login: `POST /api/token/` with `username`, `password`; returns `access` and `refresh`.
- Refresh: `POST /api/token/refresh/` with `refresh`.
- For protected APIs send `Authorization: Bearer <access-token>`.

## API reference

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/register/` | Register a user |
| POST | `/api/token/` | Obtain JWT pair |
| POST | `/api/token/refresh/` | Refresh access token |
| GET, POST | `/api/endpoints/` | List/create own webhook endpoints |
| GET, PUT, PATCH, DELETE | `/api/endpoints/<id>/` | Retrieve/update/delete own endpoint |
| GET, POST | `/api/events/` | List/create own events |
| GET | `/api/events/<id>/` | Retrieve own event |
| GET | `/api/deliveries/attempts/` | List own delivery attempts |

Example endpoint body:

```json
{"name":"Orders receiver","url":"https://example.com/webhooks/orders","secret":"replace-with-a-long-secret","is_active":true}
```

Example event body:

```json
{"endpoint":1,"event_type":"order.created","payload":{"order_id":500},"idempotency_key":"order-500-created"}
```

The same `(endpoint, idempotency_key)` returns the existing event with HTTP 200. A new key returns HTTP 201. The same key on a different endpoint is valid. The database unique constraint is the final protection against duplicates under concurrent requests.

## Delivery worker

Run this command repeatedly (for example every minute via Windows Task Scheduler or cron):

```powershell
python manage.py process_due_events --limit 100
```

New events are due immediately. Failed transient attempts are rescheduled using 10, 20, 40, 80 seconds by default. The first delivery is attempt 1; a failure schedules the delay before attempt 2. The maximum number of attempts is 5 by default.

Receiver signature verification: calculate HMAC-SHA256 over the exact raw HTTP request body using the endpoint secret, then compare against the `sha256=<hex digest>` value in `X-HookRelay-Signature` using a constant-time comparison.

## Tests

```powershell
python manage.py test tests
```

Tests cover registration/JWT, ownership isolation, idempotency, cross-endpoint key scope, delivery status transitions and backoff calculations.

## Important operational notes
- This project uses SQLite for local development. Use PostgreSQL for production and run the migrations there.
- The management command is a simple polling worker. For production, move dispatch to a queue such as Celery and add monitoring/locking appropriate to the deployment.
- Delivery is at-least-once, not exactly-once. A receiver should deduplicate by event ID or its own idempotency mechanism because a timeout can occur after the receiver processed a request.
- Endpoint URLs are user-controlled. Before production, add SSRF protection (block loopback, private, link-local and metadata IP ranges; validate DNS and redirects), TLS policy, rate limits, audit logging, secret rotation/encryption and robust handling of `Retry-After` HTTP-date values.
- A worker crash after the event is marked processing can leave it stuck. Add a processing lease/recovery policy before production use.
- Do not use the development secret key or DEBUG=True in production.

## Web UI (React + Bootstrap)
Run three terminals:
1. `python manage.py runserver`
2. Delivery worker (PowerShell): `while ($true) { python manage.py process_due_events; Start-Sleep 5 }`
3. `cd frontend; npm install; npm run dev`, then open http://localhost:5173

The dev server proxies `/api` to Django, so no CORS setup is needed.
