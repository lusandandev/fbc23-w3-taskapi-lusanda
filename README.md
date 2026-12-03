# Task Tracker API

A REST API for tracking tasks with user accounts. Built with **Python 3.12**, **FastAPI**, **PostgreSQL 17**, **SQLAlchemy**, **Alembic**, and **Docker Compose**.

## Getting Started

You only need Docker and Docker Compose installed on your machine. All Python dependencies are saved locally in `wheelhouse/`, so Docker builds the app offline without needing to download packages from PyPI.

### 1. Set up your environment

**Linux / macOS / Codespaces:**
```bash
cp .env.example .env
```

**Windows PowerShell:**
```powershell
Copy-Item .env.example .env
```

Keep `.env` out of Git and swap out the example database password, JWT secret, and optional seed passwords for your own. Make sure `POSTGRES_TEST_DB` has a different name from `POSTGRES_DB` so your tests don't wipe out your main database.

### 2. Build, test, and run the app

```bash
docker compose up --build -d
```

Here is what happens when you run this:
1. Docker builds the image and runs the fast unit tests first.
2. Compose starts PostgreSQL and waits for it to be ready.
3. It runs the full test suite against your separate test database.
4. Once all tests pass and code coverage hits at least 80%, the API starts up, runs `alembic upgrade head`, and launches Uvicorn.

To check on your containers and logs:
```bash
docker compose ps
docker compose logs test
docker compose logs --tail=100 api
```

> **Upgrading from an older Week 3 volume?** PostgreSQL only creates the test database the very first time a volume is created. If you have an existing volume, start the database first (`docker compose up -d db`), create the test database manually (`docker compose exec db createdb -U taskuser taskdb_test`, adjusting names to match your `.env`), and then run `docker compose up --build -d`. You can also run `docker compose down -v` for a clean slate, though that will wipe your existing dev data.

### 3. Open the app

- **API Base URL:** `http://localhost:8000` (note: `/` itself does not have a route)
- **Interactive Docs (Swagger UI):** `http://localhost:8000/docs`
- **Health Check:** `http://localhost:8000/health`

> **Note for Apple Silicon / ARM users:** The API container is pinned to `linux/amd64` to match the pre-downloaded wheels in `wheelhouse/`. Docker will handle this automatically via emulation.

### Stopping and Resetting

Stop the containers while keeping your database data:
```bash
docker compose down
```

Stop everything and wipe the database completely:
```bash
docker compose down -v
```

*(Note: If you change `POSTGRES_PASSWORD` in `.env` after creating the database, the old password stays saved inside the volume. You'll need to wipe the volume or update the password inside Postgres before restarting.)*

---

## API Endpoints

| Method | Path | What it does | Success Status |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | Create a new user account | `201` |
| `POST` | `/auth/login` | Log in and get a JWT token | `200` |
| `GET` | `/health` | Check if the database is reachable | `200` / `503` |
| `POST` | `/tasks` | Create a new task | `201` + `Location` |
| `GET` | `/tasks` | Get a paginated list of your tasks (supports `status`, `limit`, `offset`) | `200` |
| `GET` | `/tasks/overdue` | List your unfinished overdue tasks | `200` |
| `GET` | `/tasks/summary` | Get counts of your tasks by status, overdue, and total | `200` |
| `GET` | `/tasks/{task_id}` | View one of your tasks | `200` |
| `PATCH` | `/tasks/{task_id}` | Update part of one of your tasks | `200` |
| `DELETE` | `/tasks/{task_id}` | Delete one of your tasks | `204` |

All `/tasks` endpoints require an `Authorization: Bearer <token>` header from `/auth/login`.

### Pagination

`GET /tasks` supports a few query parameters:

- `limit`: defaults to `10` (must be between `1` and `50`).
- `offset`: defaults to `0` (cannot be negative).
- `status`: optional filter (`todo`, `in_progress`, or `done`).

It returns data in this format:
```json
{
  "tasks": [],
  "total": 0
}
```

`total` reflects all tasks matching your status filter before pagination is applied. Tasks are sorted by soonest due date first, with tasks that have no due date at the bottom. Passing invalid pagination numbers returns an HTTP `400`.

### Due-date rules

- **"Today" means the current calendar date in UTC.**
- Timestamps with a timezone offset are converted to UTC; timestamps without one are assumed to be UTC.
- You cannot create a task with a due date in the past, or move an existing due date to a past date (returns HTTP `400`).
- If a task is already overdue, you can still edit its title, description, or status as long as you leave its due date alone.
- `TaskService` takes a date provider function so unit tests can easily simulate different dates.

### Overdue and summary rules

- A task is **overdue** if its due date is before today's UTC date and its status isn't `done`. Tasks without due dates are never overdue.
- `/tasks/overdue` only shows your own tasks, sorted with the oldest due dates first.
- `/tasks/summary` gives you counts for `todo`, `in_progress`, `done`, `overdue`, and `total` (where `todo + in_progress + done = total`). If you have no tasks yet, everything returns `0`.

---

## Testing & Coverage

The test suite is split into two layers:

1. **Unit & service tests:** Fast tests that use an in-memory fake repository and a fixed date. No database required.
2. **API tests:** Integration tests using FastAPI's `TestClient` against the separate PostgreSQL test database to verify routing, auth, validation, ownership, and database writes end-to-end. *(If `TEST_DATABASE_URL` isn't set, pytest skips these automatically).*

### Run only the fast unit tests

```bash
pytest -q -m "not api"
```

### Run the full test suite with coverage

```bash
docker compose run --rm test pytest -q --cov=app --cov-report=term-missing --cov-fail-under=80
```

Running `docker compose up --build` executes this exact command automatically. If any test fails or coverage drops below 80%, the API won't start.

### How coverage is measured

`.coveragerc` tracks code inside `app/` and ignores tests, Alembic migrations, and Python bytecode. The terminal report highlights any uncovered lines so they are easy to inspect and explain during code reviews.

---

## Project Structure

### How a request flows
```text
route -> controller -> service -> repository -> PostgreSQL
```

### Folders & files

- `app/main.py`: Sets up the FastAPI app, routers, middleware, and error handlers.
- `app/routes`: Defines HTTP endpoints, auth checks, and request dependencies.
- `app/controllers`: Turns service results into HTTP responses.
- `app/services`: Holds the core business logic (no raw SQL here).
- `app/repositories`: Handles SQLAlchemy database queries.
- `app/schemas`: Pydantic models for validating requests and shaping responses.
- `app/infrastructure`: Password hashing and JWT token helpers.
- `app/db`: Database connection setup and session management.
- `alembic/`: Database migration scripts.
- `tests/`: Unit tests (fake repo) and API tests (PostgreSQL).

### How dependencies work

FastAPI's `Depends` ties everything together per request. Routes ask for `get_task_controller`, which grabs a database session from `get_db`, builds a repository, hands it to the service, and returns the controller. During tests, we override these dependencies to point to the test database and inject a fixed clock.
