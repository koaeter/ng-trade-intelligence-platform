FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml ./
COPY packages ./packages
COPY infrastructure ./infrastructure
COPY scanner_gateway ./scanner_gateway
RUN pip install --no-cache-dir . && useradd --create-home --uid 10002 scanner && chown -R scanner:scanner /app
USER scanner
EXPOSE 8080
CMD ["uvicorn", "scanner_gateway.app:app", "--host", "0.0.0.0", "--port", "8080"]
