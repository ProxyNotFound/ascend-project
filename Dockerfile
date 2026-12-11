FROM node:24-alpine AS frontend-build

WORKDIR /workspace/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential pkg-config default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt
COPY backend/ /app/backend/
COPY frontend/templates/ /app/frontend/templates/
COPY frontend/static/ /app/frontend/static/
COPY --from=frontend-build /workspace/frontend/static/css/app.css /app/frontend/static/css/app.css

WORKDIR /app/backend
EXPOSE 8000
CMD ["gunicorn", "ascend.wsgi:application", "--bind", "0.0.0.0:8000"]
