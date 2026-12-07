# Bulk Email Demo

Small demo of my design: personalised emails sent in parallel from a PostgreSQL job table.

- `schema.sql`: 3 tables (`customers`, `templates`, `email_jobs`). One job = one email to one customer.
- `demo.py`: creates jobs with template fallback, then 4 parallel workers send them.
  Workers claim 50 jobs with `FOR UPDATE SKIP LOCKED`, commit, then send, so they never wait on each other.
- Sending is simulated (appended to a list). Retries, crash recovery, Redis rate limiting and the
  HTTP API are in the design document only, not in this demo.

## Run
```bash
pip install "psycopg[binary]"
export DATABASE_URL=postgresql://postgres@localhost:5432/emails   # an empty database
python demo.py
```
