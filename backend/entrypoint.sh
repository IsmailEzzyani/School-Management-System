#!/bin/sh
set -e

# Wait for PostgreSQL to accept connections.
python - <<'PY'
import asyncio, os, time
import asyncpg

url = os.environ.get("DATABASE_URL", "")
url = url.replace("postgresql+asyncpg://", "postgresql://")
for _ in range(60):
    try:
        asyncio.run(asyncpg.connect(url))
        break
    except Exception:
        time.sleep(1)
else:
    raise SystemExit("PostgreSQL did not become ready in time")
PY

alembic upgrade head
python seed.py
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
