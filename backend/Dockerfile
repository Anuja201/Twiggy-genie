FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY scripts/ ./scripts/
COPY dataset/ ./dataset/
ENV PORT=8000
EXPOSE 8000
# Migrate, import the dataset (idempotent), then serve REST + /mcp from one process.
CMD ["sh", "-c", "alembic upgrade head && python scripts/import_dataset.py --dir dataset && uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
