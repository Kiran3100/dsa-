FROM python:3.11-slim

WORKDIR /app

COPY analytics_service ./analytics_service
COPY shared ./shared
COPY .env ./

RUN pip install --no-cache-dir -r analytics_service/requirements.txt

ENV PYTHONPATH=/app

CMD ["uvicorn", "analytics_service.app.api:app", "--host", "0.0.0.0", "--port", "8002"]
