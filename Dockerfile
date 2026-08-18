# syntax=docker/dockerfile:1

FROM python:3.13-slim AS base

# Prevent .pyc files and enable unbuffered stdout (important for container logs)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System deps needed to build psycopg2 and Pillow wheels
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps first (separate layer for better build caching).
# psycopg2-binary is commented out in requirements.txt (so local/SQLite dev
# installs don't need Windows build tools) — but Docker deployments are
# expected to connect to a real Postgres/Supabase database, so install it
# explicitly here. libpq-dev + gcc above give it what it needs to build.
COPY requirements.txt .
RUN pip install -r requirements.txt gunicorn psycopg2-binary==2.9.9

# Copy the rest of the application
COPY . .

# Create the uploads directory (not committed to the image build context normally,
# but this guards against a missing dir if .dockerignore excludes it)
RUN mkdir -p app/static/images/uploads

# Run as a non-root user
RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 5000

# Gunicorn with a sane worker count for a small/medium deployment.
# Increase --workers for higher traffic; see docker-compose.yml for how
# RATELIMIT_STORAGE_URI / CACHE_REDIS_URL should point at Redis once you
# run more than one worker, so limits/cache are shared correctly.
CMD ["gunicorn", "run:app", "--bind", "0.0.0.0:5000", "--workers", "3", "--timeout", "60", "--access-logfile", "-", "--error-logfile", "-"]
