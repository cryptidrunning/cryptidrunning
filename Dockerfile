FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

COPY pyproject.toml README.md* ./
COPY src ./src

RUN pip install --no-cache-dir ".[cloud]"

EXPOSE 8000

CMD ["sh", "-c", "garmin-cloud --host 0.0.0.0 --port ${PORT:-8000}"]
