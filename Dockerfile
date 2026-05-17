# syntax=docker/dockerfile:1.7

# --- builder ---
FROM python:3.11-slim AS builder
ENV PIP_NO_CACHE_DIR=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /build
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --upgrade pip && pip install --prefix=/install -r requirements.txt

# --- runtime ---
FROM python:3.11-slim AS runtime
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PATH="/usr/local/bin:$PATH"
RUN groupadd --system app && useradd --system --gid app --home /app app
WORKDIR /app
COPY --from=builder /install /usr/local
COPY src/ ./src/
COPY pyproject.toml ./
RUN mkdir -p /app/data /app/mlruns && chown -R app:app /app
USER app
EXPOSE 8000
CMD ["uvicorn", "studybot.main:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]
