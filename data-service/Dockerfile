# syntax=docker/dockerfile:1

FROM python:3.11-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

FROM base AS builder
RUN pip install hatchling
COPY platform-common /app/platform-common
COPY data-service /app/data-service
RUN pip install /app/platform-common /app/data-service

FROM base AS runtime
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY data-service/alembic /app/alembic
COPY data-service/alembic.ini /app/alembic.ini
COPY data-service/src /app/src
ENV PYTHONPATH=/app/src
WORKDIR /app
EXPOSE 8001
HEALTHCHECK --interval=10s --timeout=5s --retries=3 \
    CMD curl -f http://localhost:8001/health || exit 1
CMD ["sh", "-c", "alembic upgrade head && uvicorn data_service.main:app --host 0.0.0.0 --port 8001"]
