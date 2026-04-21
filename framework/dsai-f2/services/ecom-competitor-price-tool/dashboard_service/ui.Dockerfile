FROM python:3.11-slim

WORKDIR /app

COPY dashboard_service ./dashboard_service
COPY shared ./shared
COPY .env ./

RUN pip install --no-cache-dir -r dashboard_service/requirements.txt

ENV PYTHONPATH=/app

CMD ["streamlit", "run", "dashboard_service/app/ui/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
