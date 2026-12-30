FROM node:24-alpine AS frontend-build

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./

RUN npm ci

COPY frontend/ ./

RUN npm run build

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY docker/prod/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

COPY --from=frontend-build /app/web/static ./web/static

RUN useradd --system --create-home app \
    && chown -R app:app /app

USER app

CMD ["python", "-m", "backend.bootstrap.main"]
