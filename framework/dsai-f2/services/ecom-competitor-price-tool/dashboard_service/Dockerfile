FROM python:3.11-slim

WORKDIR /app

COPY dashboard_service ./dashboard_service
COPY shared ./shared
COPY .env ./

RUN pip install --no-cache-dir -r dashboard_service/requirements.txt

ENV PYTHONPATH=/app

CMD ["uvicorn", "dashboard_service.app.api.dashboard_api:app", "--host", "0.0.0.0", "--port", "8003"]
