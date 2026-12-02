# Task Tracker API

A REST API for task tracking with user accounts. Built with **Python 3.12**, **FastAPI**, **PostgreSQL 17**, **SQLAlchemy**, **Alembic**, and **Docker Compose**.

## Run from a Fresh Clone

Docker with Docker Compose is the only software required on the host. Application and test dependencies are stored in `wheelhouse/`; the Python image build installs them offline without contacting PyPI.

### 1. Configure the environment

**Linux / macOS / Codespaces:**
```bash
cp .env.example .env
```

**Windows PowerShell:**
```powershell
Copy-Item .env.example .env
```

Keep `.env` local and replace the example database password, JWT secret, and optional seed passwords. The `POSTGRES_TEST_DB` value identifies a separate database used only by API tests; do not set it to the same value as `POSTGRES_DB`.

### 2. Build, test, and start the application

```bash
docker compose up --build -d
```

The Docker build runs the fast unit/service tests before producing the API image. Compose then starts PostgreSQL, waits for it to become healthy, runs the complete test suite against the separate PostgreSQL test database, and starts the API only when tests pass and application line coverage is at least 80%.

Check the results:
```bash
docker compose ps
docker compose logs test
docker compose logs --tail=100 api
```

The API container waits for PostgreSQL, runs `alembic upgrade head`, and starts Uvicorn.

> **Existing Docker volume:** PostgreSQL's init script creates the test database only when the data volume is first initialised. When upgrading an older Week 3 volume, start the database first with `docker compose up -d db`, then create the test database once with `docker compose exec db createdb -U taskuser taskdb_test`, replacing the user/database names with the values in `.env`. Then run `docker compose up --build -d` again. Alternatively, `docker compose down -v` recreates the volume but permanently deletes its stored development data.

### 3. Access the running services

- **API Base URL:** `http://localhost:8000` (the root path itself is not an endpoint)
- **Swagger UI:** `http://localhost:8000/docs`
- **Database Health:** `http://localhost:8000/health`

> **Note for ARM Hosts:** The API service is pinned to `linux/amd64` because the committed wheelhouse contains CPython 3.12 Linux x86-64 runtime wheels. On ARM hosts, Docker may use emulation.

### Managing Services

Stop services without deleting database data:
```bash
docker compose down
```

Reset the database and delete its persistent volume (destructive):
```bash
docker compose down -v
```

If you change `POSTGRES_PASSWORD` after the volume has been initialised, the existing database still has its original password. Reset the volume or update the database password before restarting.

---

## API Endpoints

| Method | Path | Purpose | Success Status |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | Register a user | `201` |
| `POST` | `/auth/login` | Sign in and receive a token | `200` |
| `GET` | `/health` | Check database connectivity | `200` / `503` |
| `POST` | `/tasks` | Create a task | `201` + `Location` |
| `GET` | `/tasks` | List a page; optional `status`, `limit`, and `offset` | `200` |
| `GET` | `/tasks/overdue` | List the signed-in user's overdue unfinished tasks | `200` |
| `GET` | `/tasks/summary` | Return the signed-in user's status, overdue, and total counts | `200` |
| `GET` | `/tasks/{task_id}` | Get one owned task | `200` |
| `PATCH` | `/tasks/{task_id}` | Partially update an owned task | `200` |
| `DELETE` | `/tasks/{task_id}` | Delete an owned task | `204` |

Every task endpoint requires `Authorization: Bearer <token>` obtained from `/auth/login`.

### Pagination

`GET /tasks` accepts:

- `limit`: defaults to `10`; valid range is `1` to `50`.
- `offset`: defaults to `0`; must be zero or greater.
- `status`: optional `todo`, `in_progress`, or `done` filter.

The response shape is:
```json
{
  "tasks": [],
  "total": 0
}
```

`total` is counted after applying the status filter and before applying the page limit/offset. Results retain the Week 3 soonest-due-date-first order, with tasks without due dates last. Invalid pagination values return HTTP 400.

### Due-date rules

The project defines **today as the UTC calendar date**. Offset-aware timestamps are converted to UTC before comparison and storage; naive timestamps are treated as UTC. A due date earlier than today is rejected with HTTP 400 when a task is created or its due date is changed. A task already overdue may still have its title, description, or status updated when its due date is unchanged. The date provider is injected into `TaskService`, so unit tests can use a fixed date.

### Overdue and summary rules

- A task is overdue when it has a due date before today's UTC date and its status is not `done`.
- Tasks without a due date are excluded.
- `/tasks/overdue` returns only the signed-in user's tasks, ordered oldest due date first.
- `/tasks/summary` returns `todo`, `in_progress`, `done`, `overdue`, and `total` counts for the signed-in user. A user with no tasks receives zeros; the three status counts add up to total.


## Tests and Coverage

The suite has two layers, as required by Week 4.2:

1. **Unit/service tests** use an in-memory fake repository and a fixed/injected date provider. They need no database or network.
2. **API tests** use FastAPI `TestClient` against the separate PostgreSQL test database. They exercise routing, request validation, authentication, HTTP status codes, persistence, ownership, and data access together. Without `TEST_DATABASE_URL`, pytest intentionally skips these API tests; a run that skips them is not the full submission test.

### Run unit/service tests

Inside the test image or a Python environment with the pinned dependencies installed:
```bash
pytest -q -m "not api"
```

### Run the full PostgreSQL test and coverage gate

The Compose test service gets `TEST_DATABASE_URL` from the environment and refuses to use the development database. Run the complete suite with:
```bash
docker compose run --rm test pytest -q --cov=app --cov-report=term-missing --cov-fail-under=80
```

On a fresh `docker compose up --build`, the same test command is run automatically before the API service is allowed to start. A failing test or coverage below 80% prevents the API service from starting.

### Coverage scope

`.coveragerc` measures application modules under `app/`. Test files are outside that source tree; Alembic migrations are outside it; generated Python bytecode is not measured. The report lists missing application lines so the walkthrough can explain at least one uncovered area. The 80% figure is a minimum, not a substitute for meaningful assertions.

---


## Architecture

### Request flow
```text
route -> controller -> service -> repository -> PostgreSQL
```

### Directory structure

- `app/main.py`: creates the FastAPI application, registers routers, middleware, and exception handlers.
- `app/routes`: HTTP routes, request dependencies, and authentication requirements.
- `app/controllers`: translates service/domain outcomes into HTTP responses.
- `app/services`: business rules; contains no SQL statements.
- `app/repositories`: SQLAlchemy queries and persistence logic.
- `app/schemas`: Pydantic request validation and response models.
- `app/infrastructure`: password hashing and JWT helpers.
- `app/db`: database engine and request-scoped SQLAlchemy sessions.
- `alembic/`: versioned database schema migrations.
- `tests/`: fake-repository unit tests and PostgreSQL-backed API tests.

### Dependency injection

FastAPI's `Depends` resolves the request dependency graph. Task routes depend on `get_task_controller`; that provider receives a request-scoped database session from `get_db`, creates a repository, passes it to the service, and returns the controller. The test suite overrides the database dependency to connect to the isolated PostgreSQL test database and injects a fixed date provider for deterministic API date tests.

---
