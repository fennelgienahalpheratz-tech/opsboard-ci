# Multi-stage build: keeps build tooling (gcc, headers needed for
# psycopg2) out of the final image, so the shipped image is smaller
# and has a reduced attack surface.
FROM python:3.12-slim AS builder

WORKDIR /build
RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

COPY app ./app

FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends libpq5 && rm -rf /var/lib/apt/lists/*

# Run as a non-root user — the image runs as UID 10001 by default,
# matching the runAsNonRoot requirement set in k8s/backend-deployment.yaml.
RUN useradd --uid 10001 --create-home appuser
COPY --from=builder /root/.local /home/appuser/.local
COPY --from=builder /build/app /app/app
WORKDIR /app

ENV PATH=/home/appuser/.local/bin:$PATH \
    PYTHONUNBUFFERED=1

USER appuser
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
