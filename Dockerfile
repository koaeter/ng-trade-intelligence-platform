# Build the React workspace before copying it into the API image.
FROM node:22-bookworm-slim AS web-build
WORKDIR /build/apps/web
COPY apps/web/package.json ./
RUN npm install --no-audit --no-fund
COPY apps/web/ ./
RUN npm run build

FROM python:3.11-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

COPY pyproject.toml ./
COPY apps ./apps
COPY packages ./packages
COPY infrastructure ./infrastructure
COPY migrations ./migrations
COPY alembic.ini ./
COPY scripts ./scripts
COPY --from=web-build /build/apps/web/dist ./apps/web/dist

RUN pip install --no-cache-dir .

RUN useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && python scripts/seed_master_data.py && python scripts/seed_nigerian_source_registry.py && if [ \"${TRADE_R2_STARTUP_SMOKE_CHECK:-0}\" = \"1\" ]; then TRADE_R2_SMOKE_NON_BLOCKING=1 python scripts/verify_r2_storage.py; fi && exec uvicorn apps.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
