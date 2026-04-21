FROM python:3.11-slim

WORKDIR /app

# copy requirements
COPY ingestion_service/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# copy full project (shared modules also needed)
COPY . .

EXPOSE 8001

CMD ["uvicorn", "ingestion_service.app.api:app", "--host", "0.0.0.0", "--port", "8001"]
