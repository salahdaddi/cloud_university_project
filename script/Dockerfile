FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dependencies first: this layer is cached until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Do not run the application as root.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 5000

# 1) create tables / sample data (waits for PostgreSQL), 2) start gunicorn.
CMD ["sh", "-c", "python -c 'from app import init_db; init_db()' && exec gunicorn app:app --bind 0.0.0.0:${PORT:-5000} --workers 2 --timeout 120"]
