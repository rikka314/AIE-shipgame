# syntax=docker/dockerfile:1
FROM python:3.11-slim AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ backend/
COPY frontend/ frontend/
COPY src/config/constants.py src/config/constants.py
COPY src/__init__.py src/__init__.py

EXPOSE 8000

# Gunicorn entrypoint (Flask app)
CMD ["gunicorn", "backend.app:app", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "4"]
