FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv
FROM python:3.13-slim@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534 AS base
COPY --from=uv /uv /usr/local/bin/uv
ENV PATH="/repo/apps/backend/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 UV_LINK_MODE=copy
WORKDIR /repo/apps/backend
COPY apps/backend/pyproject.toml apps/backend/uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev
COPY apps/backend/app app
COPY apps/backend/migrations migrations
COPY apps/backend/alembic.ini ./

FROM base AS test
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked
COPY apps/backend/tests tests
COPY apps/backend/export_contract.py ./
COPY packages/api-contracts /repo/packages/api-contracts
CMD ["python","-m","pytest","-q"]

FROM base AS runtime
RUN mkdir /run/intake && chown 10001 /run/intake && chmod 700 /run/intake
USER 10001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
