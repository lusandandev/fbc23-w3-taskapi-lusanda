# Task Tracker Frontend

This Next.js frontend is connected to the Week 4.2 FastAPI Task API in the parent repository.

## Run locally in Codespaces

Start the API and PostgreSQL services from the repository root:

```bash
cp .env.example .env
docker compose up --build -d
```

Create the demonstration users using the credentials configured in `.env`:

```bash
docker compose exec api python -m scripts.seed
```

Then start the frontend in a second terminal:

```bash
cd web
npm ci
npm run dev
```

Open the forwarded port 3000. The Next.js rewrite proxies browser requests from `/api/*` to the FastAPI service at `http://127.0.0.1:8000` by default. Set `FASTAPI_ORIGIN` when the API is hosted elsewhere.

## API integration

The frontend uses the FastAPI contracts directly:

- `POST /auth/login` returns `access_token`.
- `GET /tasks` returns `{ tasks, total }` and accepts `limit`, `offset`, and `status`.
- `GET /tasks/summary` returns status, overdue and total counts.
- `GET /tasks/overdue` returns the signed-in user's overdue tasks.
- Task statuses are `todo`, `in_progress`, and `done`.

The frontend does not include the old Week 1 Express API. All task data and authentication are provided by the FastAPI backend.
