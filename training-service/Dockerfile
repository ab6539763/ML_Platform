# syntax=docker/dockerfile:1

FROM python:3.11-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

FROM base AS builder
RUN pip install hatchling
COPY platform-common /app/platform-common
COPY algorithm-zoo /app/algorithm-zoo
COPY training-service /app/training-service
RUN pip install /app/platform-common /app/algorithm-zoo /app/training-service

FROM base AS runtime
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY training-service/alembic /app/alembic
COPY training-service/alembic.ini /app/alembic.ini
COPY training-service/src /app/src
COPY algorithm-zoo/src /app/algorithm-zoo-src
ENV PYTHONPATH=/app/src:/app/algorithm-zoo-src
WORKDIR /app
EXPOSE 8003
HEALTHCHECK --interval=10s --timeout=5s --retries=3 \
    CMD curl -f http://localhost:8003/health || exit 1
CMD ["sh", "-c", "alembic upgrade head && uvicorn training_service.main:app --host 0.0.0.0 --port 8003"]
