# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:0.13.12 AS uv

FROM python:3.14-slim AS base

COPY --from=uv /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

COPY pyproject.toml uv.lock ./

# Development image: dev dependencies (ruff, pytest) and the project sources.
FROM base AS development

RUN uv sync --frozen --no-install-project

COPY backend ./backend
RUN uv sync --frozen

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# Production builder: only runtime dependencies.
FROM base AS builder

RUN uv sync --frozen --no-install-project --no-dev

COPY backend ./backend
RUN uv sync --frozen --no-dev

FROM python:3.14-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

RUN addgroup --system sigot \
    && adduser --system --ingroup sigot sigot

COPY --from=builder /opt/venv /opt/venv
COPY --chown=sigot:sigot backend /app

USER sigot

EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
