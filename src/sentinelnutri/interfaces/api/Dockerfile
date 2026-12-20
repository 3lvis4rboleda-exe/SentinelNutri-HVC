FROM node:22-alpine AS sala6
WORKDIR /ui
COPY sala6/package*.json ./
RUN npm ci --no-audit --no-fund
COPY sala6/ ./
RUN npm run build

FROM python:3.11-slim

WORKDIR /app

# Dependencias del sistema para Playwright Chromium y compilación ligera
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq-dev \
    libatomic1 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    playwright install --with-deps chromium

COPY src/ ./src/
COPY database/migrations/V4__ssdm.sql ./database/migrations/
COPY --from=sala6 /ui/dist ./sala6/dist/
ENV PYTHONPATH=/app/src

EXPOSE 8000

CMD ["uvicorn", "sentinelnutri.interfaces.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

