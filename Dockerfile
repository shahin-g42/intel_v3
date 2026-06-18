ARG SERVICE_MODULE=intel_core

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install system deps + CA certificates
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl build-essential ca-certificates && \
    rm -rf /var/lib/apt/lists/* && \
    update-ca-certificates

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy workspace — all packages needed for uv sync
COPY pyproject.toml uv.lock ./
COPY packages/ ./packages/

# Install dependencies (disable SSL verification for corporate networks)
RUN UV_HTTP_NO_VERIFY=true uv sync --frozen --no-dev

# Which service module to run
ARG SERVICE_MODULE=intel_core
ENV SERVICE_MODULE=${SERVICE_MODULE}

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD curl -f http://localhost:8000/health/live || exit 1

CMD ["sh", "-c", "uv run uvicorn ${SERVICE_MODULE}.server:app --host 0.0.0.0 --port 8000"]
