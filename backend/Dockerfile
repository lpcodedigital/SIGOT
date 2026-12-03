# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:0.13.12 AS uv

FROM python:3.14-slim AS builder

COPY --from=uv /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

COPY backend ./backend
RUN uv sync --frozen --no-dev

FROM python:3.14-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

RUN addgroup --system sigot \
    && adduser --system --ingroup sigot sigot

COPY --from=builder /app/.venv /app/.venv
COPY --chown=sigot:sigot backend /app

USER sigot

EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
