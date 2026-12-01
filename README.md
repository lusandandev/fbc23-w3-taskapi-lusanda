# Task Tracker API

A REST API for task tracking with user accounts. Built with **Python 3.12**, **FastAPI**, **PostgreSQL 17**, **SQLAlchemy**, **Alembic**, and **Docker Compose**.

The project implements the fixed Week 3 specification in `docs/FBC23 - DEV - Week 3 Pt 1.pdf`.

---

## Run from a Fresh Clone

Docker with Docker Compose is the only software required on the host. The API dependencies are included as pre-downloaded wheels in `wheelhouse/`, so the API image does not need to contact PyPI during its build.

### 1. Copy the example environment file

**Linux / macOS:**
```bash
cp .env.example .env
```

**Windows PowerShell:**
```powershell
Copy-Item .env.example .env
```

### 2. Build and start the application
```bash
docker compose up --build -d
```

### 3. Check the services and API startup
```bash
docker compose ps
docker compose logs --tail=100 api
```

The API container waits for PostgreSQL's health check, runs `alembic upgrade head`, and then starts Uvicorn.

### 4. Access the running services
* **API Base URL:** `http://localhost:8000` *(the root path itself is not an endpoint)*
* **Swagger UI:** `http://localhost:8000/docs`
* **Database Health:** `http://localhost:8000/health`

> **Note for ARM Hosts:** The API service is pinned to `linux/amd64` because the committed wheelhouse contains CPython 3.12 Linux x86-64 wheels. On ARM hosts, Docker may use emulation.

### Managing Services

**Stop the services without deleting database data:**
```bash
docker compose down
```

**Reset the database and delete its persistent volume (destructive):**
```bash
docker compose down -v
```

> **Important:** If you change `POSTGRES_PASSWORD` in `.env` after the first start, the existing volume still holds the old password and the API will fail with a `password authentication failed` error. Run `docker compose down -v` and start again to apply the new password.

---

## Configuration

Copy `.env.example` to `.env`. Compose reads `.env` for variable substitution and passes the required values into the API and database containers.

* `.env` is ignored by Git and must never be committed.
* The values in `.env.example` are local-development placeholders, not production credentials.
* Replace the seed-user passwords before running the seed script.
* Use a newly generated JWT secret for any environment beyond a disposable local demonstration.

---

## Seed Demonstration Data

With the services running, set `SEED_USER1_PASSWORD` and `SEED_USER2_PASSWORD` in `.env` to local passwords of at least eight characters, then run:

```bash
docker compose exec api python -m scripts.seed
```

The script creates two users and three tasks. It hashes passwords before storing them and skips records that already exist, so it is safe to run repeatedly. 

> **Note:** The script does not change the password of a user that already exists. To use a different seed password, reset the volume first with `docker compose down -v`.

---

## API Endpoints

| Method | Path | Purpose | Success Status |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | Register a user | `201` |
| `POST` | `/auth/login` | Sign in and receive a token | `200` |
| `GET` | `/health` | Check database connectivity | `200` / `503` |
| `POST` | `/tasks` | Create a task | `201` + `Location` |
| `GET` | `/tasks` | List the signed-in user's tasks; optional `?status=` filter | `200` |
| `GET` | `/tasks/{task_id}` | Get one owned task | `200` |
| `PATCH` | `/tasks/{task_id}` | Partially update an owned task | `200` |
| `DELETE` | `/tasks/{task_id}` | Delete an owned task | `204` |

> **Authentication:** Every task endpoint requires `Authorization: Bearer <token>` obtained from `/auth/login`.

---

## Business Rules

* **Title:** Required and must contain 1–100 characters.
* **Status:** Must be `todo`, `in_progress`, or `done` (defaults to `todo`).
* **Ownership:** Tasks are scoped to the authenticated user. Attempting to access another user's task returns `404`.
* **Ordering:** Task lists are ordered by due date, soonest first; tasks without a due date appear last.
* **State Transitions:** A task marked `done` cannot be moved back to `todo` (`409`).
* **Error Handling:** 
  * Invalid request data returns `400`.
  * Missing or invalid authentication returns `401`.
  * Unexpected server errors return a safe generic message while details are logged on the server.

---

## Run Tests

### Automated Service-Layer Tests
Run the service-layer tests inside the API container (ensure the Docker Compose services are started first):

```bash
docker compose exec api pytest -q
```

The eight service-layer tests use a fake repository, so they do not require database access. Running them inside the API container ensures they use the same Python 3.12 environment and pinned dependencies as the application.

### Postman Collection
The Postman collection also exercises endpoint success and failure cases:
* **Location:** `postman/Task-Tracker-API.postman_collection.json`

Import the collection into Postman, start the Compose stack, and run the collection against `http://localhost:8000` (or the forwarded Codespaces port).

---

## Architecture

### Request Flow
```text
route → controller → service → repository → PostgreSQL
```

### Directory Structure
* `app/main.py`: Creates the FastAPI application, registers routers, middleware, and exception handlers.
* `app/routes`: HTTP routes, request dependencies, and authentication requirements.
* `app/controllers`: Translates service/domain outcomes into HTTP responses.
* `app/services`: Business rules; contains no SQL statements.
* `app/repositories`: SQLAlchemy queries and persistence logic.
* `app/schemas`: Pydantic request validation and response models.
* `app/infrastructure`: Password hashing and JWT helpers.
* `app/db`: Database engine and request-scoped SQLAlchemy sessions.
* `alembic/`: Versioned database schema migrations.

### Dependency Injection
FastAPI's `Depends` resolves the request's dependency graph. For task routes, the route depends on `get_task_controller`; that provider receives a database session from `get_db`, creates a repository, passes it to the service, and returns the controller. `get_db` yields the session and closes it after the request. The bearer-token dependency independently resolves the signed-in user's ID.

---

## Week 2 → Week 3 Learning Records

* Express-to-FastAPI mapping
* AI usage log
* Decision records

### Cut List
If time becomes constrained, optional log formatting and extra demonstration data can be dropped. Docker, PostgreSQL, FastAPI, migrations, authentication, required task behaviour, tests, and documentation are not cut-list items because they are hard requirements.
