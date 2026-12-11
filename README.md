# Text-to-SQL Analytics Agent

Ask a business question in plain English, get back the SQL, the result table and a chart.
Built with **LangGraph**, **FastAPI** and **React**.

```
question ─▶ get_schema ─▶ generate SQL ─▶ validate + execute ─┬─▶ finalize (chart) ─▶ response
                                  ▲                            │ error
                                  └──────── fix SQL ◀──────────┘ (up to 3 retries)
```

## How it works

- **Schema-aware prompting**: tables, columns, foreign keys and sample values for low-cardinality
  columns (e.g. `status` is one of `completed, shipped, ...`) are put in the prompt.
- **Self-correcting loop**: if the query fails, the error message goes back to the model, which
  rewrites it. After `MAX_RETRIES` it gives up and shows every failed attempt in the UI.
- **Guardrails** (defence in depth):
  1. DB connection is read-only (SQLite `mode=ro`; for Postgres a `SELECT`-only role, see
     `backend/scripts/init_postgres.sql`, plus `default_transaction_read_only`).
  2. `sqlglot` parses the generated SQL: exactly one statement, must be a `SELECT`/`UNION`,
     no DDL/DML/`INTO`/dangerous functions. Violations are not retried.
  3. A `LIMIT` is added or capped to `MAX_ROWS`.
  4. Queries are killed after `QUERY_TIMEOUT_SECONDS`.
- **Charts**: picked from the result shape (time-like x axis → line, few categories → pie, else bar).

## Run it

```bash
cp .env.example .env            # add your ANTHROPIC_API_KEY

# backend
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/seed_db.py       # creates the demo shop.db
uvicorn app.main:app --reload   # http://localhost:8000

# frontend (new terminal)
cd frontend
npm install && npm run dev      # http://localhost:5173
```

The demo db is a small shop: `customers`, `products`, `orders`, `order_items`.

## Tests

```bash
cd backend && pytest
```

Covers the guardrails (including injection-style and destructive queries), the read-only
connection, row cap, timeout, and the agent's retry loop (with a scripted fake LLM).

## Evaluation

`eval/questions.json` has 50 hand-written questions with gold SQL (47 answerable ones and 3 that must
be refused: a delete, a drop and an off-topic question). A question passes when the agent's result
rows match the gold query's rows (order ignored).

```bash
python eval/run_eval.py --check   # sanity check: every gold query runs
python eval/run_eval.py           # runs the agent for real (needs an API key), writes eval/results.json
```

## Layout

```
backend/app/     agent.py (LangGraph), guardrails.py, db.py, schema.py, charts.py, main.py
backend/tests/   pytest suite
backend/scripts/ seed_db.py, init_postgres.sql
eval/            questions + runner
frontend/src/    React UI (Vite, Recharts)
```
