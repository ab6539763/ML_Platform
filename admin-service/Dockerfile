# syntax=docker/dockerfile:1

FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# --- Builder ---
FROM base AS builder

RUN pip install hatchling

COPY platform-common /app/platform-common
COPY admin-service /app/admin-service

RUN pip install /app/platform-common /app/admin-service

# --- Runtime ---
FROM base AS runtime

COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY admin-service/alembic /app/alembic
COPY admin-service/alembic.ini /app/alembic.ini
COPY admin-service/src /app/src

ENV PYTHONPATH=/app/src
WORKDIR /app

EXPOSE 8009

HEALTHCHECK --interval=10s --timeout=5s --retries=3 \
    CMD curl -f http://localhost:8009/health || exit 1

CMD ["sh", "-c", "alembic upgrade head && python -m admin_service.seed && uvicorn admin_service.main:app --host 0.0.0.0 --port 8009"]
