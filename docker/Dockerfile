# ── Stage 1: Build dependencies ──────────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ── Stage 2: Production image ────────────────────────────────
FROM python:3.11-slim

RUN addgroup --system aceest && adduser --system --ingroup aceest aceest

WORKDIR /app

COPY --from=builder /install /usr/local

# Copy app source from src/
COPY src/app.py .

RUN chown -R aceest:aceest /app

USER aceest

EXPOSE 5001

CMD ["python", "app.py"]
