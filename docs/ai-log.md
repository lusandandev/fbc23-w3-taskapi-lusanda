# AI Usage Log

## Earlier project work

### Docker build and offline dependency installation

**AI tool used:** Google Gemini.

**What I used AI for:** I used Google Gemini to diagnose repeated Docker build failures while `pip install -r requirements.txt` tried to reach PyPI. The Codespace terminal returned HTTP 200 from `pypi.org`, but pip inside Docker timed out. Additional checks showed that a Docker container could open TCP connections but timed out during TLS handshakes to `pypi.org` and `files.pythonhosted.org`; TLS to `example.com` worked. Host networking did not resolve the issue.

**What I accepted:** I accepted the wheelhouse workaround: download precompiled wheels from the Codespace terminal, then install them from the build context with pip's `--no-index` and `--find-links` options. The Docker image uses Python 3.12 while the Codespace interpreter was Python 3.14.2, so the download was explicitly targeted to CPython 3.12.

**Commands used:**

First, download the packages in `requirements.txt` for the Docker target:

```bash
python -m pip download \
  --only-binary=:all: \
  --dest wheelhouse \
  --platform manylinux_2_28_x86_64 \
  --platform manylinux_2_17_x86_64 \
  --platform manylinux2014_x86_64 \
  --python-version 3.12 \
  --implementation cp \
  --abi cp312 \
  --abi abi3 \
  --abi none \
  -r requirements.txt
```

The first download did not include the compatible `greenlet` wheel required by SQLAlchemy, so it was downloaded separately:

```bash
python -m pip download \
  --only-binary=:all: \
  --dest wheelhouse \
  --platform manylinux_2_28_x86_64 \
  --platform manylinux_2_24_x86_64 \
  --platform manylinux_2_17_x86_64 \
  --platform manylinux2014_x86_64 \
  --python-version 3.12 \
  --implementation cp \
  --abi cp312 \
  --abi abi3 \
  --abi none \
  greenlet
```

**What I changed or verified:** I added the wheelhouse to the Docker build and installed packages offline. I added `platform: linux/amd64` to the API service so the build target matches the downloaded Linux x86-64 wheels. The image then built successfully; Compose started PostgreSQL as healthy; Alembic applied the initial migration; and Uvicorn started listening on port 8000. The wheelhouse must remain in the repository while the Dockerfile relies on offline installation.

### Repository and submission review

**AI tool used:** Google Gemini.

**What I used AI for:** I used Google Gemini to check the project against the Week 3 deliverables.

### Router and controller structure

**AI tool used:** Google Gemini.

**What I used AI for:** I used Google Gemini to help decide how to structure the code. FastAPI handles routing and controller duties together, so I was confused and my first plan was thin routers in `/routers` with services and repositories behind them. I checked that plan with my senior engineer.

**What I accepted and changed:** I then changed it. After asking Gemini, I separated routers from controllers, as in Week 2's MVC structure, so routers handle HTTP only and controllers translate service errors into HTTP responses. I then used it to explain how best to structure the project and how the files map to each other in Python.

## Tests 

### Review and implementation assistance

**AI tool used:** Google Gemini + The Google Search AI Overview

**What I used AI for:** I provided the Week 4.2 brief, and asked for it to create a sprint backlog for me. I then used Gemini to compare my existing project with the new requirements and the required tests. I only had service level tests when we started. I then used the Google AI Overview to plan changes that would fit the existing repository structure rather than replacing everything that had been built so far.

**What I used the suggestions for:**:

- **NR-1 – Pagination:** Add `limit` and `offset`, validate their ranges, preserve the status filter and due-date ordering, and return the total matching count.

- **NR-3 – Overdue tasks:** Return only the authenticated user's tasks with a due date before today's UTC date and a status other than `done`, ordered most overdue first.
  
I left out the NR-5 feature out of the implementation because i wanted to buy time for the scenario we would get Thursday morning. 

### Test design 

**What I used AI for:** I used Google Gemini to help identify test cases for the new behaviour, organise unit tests and PostgreSQL API tests, and review whether the tests asserted observable results rather than only checking that a fake was called.

**What I accepted:** The API tests use FastAPI's `TestClient` with a separate PostgreSQL test database. The test plan in `docs/week42-test-plan.md` records the specified scenarios and additional cases.

**What I checked:** An initial API smoke run exposed a test data setup issue: the new API correctly rejected creating tasks with dates in the past, but some overdue-task tests needed pre-existing overdue records. The test setup was adjusted to seed those existing records directly in the isolated test database. The purpose was to test overdue-task behaviour without weakening the new creation rule.

**What I verified myself in the Codespace:** On 2026-12-03, from a fresh test workspace, I ran:

```bash
cp .env.example .env
docker compose config
docker compose up --build -d
docker compose logs test
docker compose ps -a
```

The observed test output was:

```text
52 passed, 1 warning in 8.48s
Required test coverage of 80% reached. Total coverage: 97.28%
```

The coverage report showed **97.28%** application line coverage against the required **80%** minimum. The PostgreSQL test container exited with code `0`, the database container was healthy, and the API container was running.

The single warning i got was a Starlette/AnyIO deprecation warning. It did not fail the test run.

### Documentation assistance

**What I used AI for:** I used Google Gemini to review the documentation I had as of late Wednesday against the assignment and draft the update to this AI log.

