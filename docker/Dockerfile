FROM python:3.11-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends build-essential curl && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install dependencies via pip + requirements.txt
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . /app

# Non-root user
RUN useradd -m appuser
USER appuser

# Apply migrations online, then start app
CMD alembic upgrade head && \
    gunicorn app.main:app -k uvicorn.workers.UvicornWorker -c docker/gunicorn_conf.py
