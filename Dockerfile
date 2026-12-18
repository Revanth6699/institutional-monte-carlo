FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN useradd --create-home appuser
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt
COPY backend/ /app/backend/
COPY data/ /app/data/
COPY docs/ /app/docs/
RUN mkdir -p /app/backend/storage/raw /app/backend/storage/processed /app/backend/storage/cache /app/backend/storage/imports /app/backend/artifacts/models /app/backend/artifacts/reports /app/backend/artifacts/figures && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
CMD ["uvicorn","backend.api.main:app","--host","0.0.0.0","--port","8000"]
